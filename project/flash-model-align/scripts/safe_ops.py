"""
flash-model-file-organizer 安全檔案操作執行器（零第三方依賴，相容 Python 3.10+，跨 Windows／Linux／macOS）。

提供三個子指令：
  - apply  : 讀取 plan.json，支援 --dry-run 預覽（跳過整檔 SHA-256 提速）、>240 字元長路徑警戒、衝突避讓與自動寫入還原清單（JSON Manifest）
  - verify : 依還原清單逐筆檢查目標檔案存在性、檔案大小與 SHA-256 一致性
  - undo   : 依還原清單反向還原移動／改名／隔離檔案；複製產物移入 _待確認刪除_/undo_copies/
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

VALID_ACTIONS = {"copy", "move", "rename", "quarantine"}
MOVE_ACTIONS = {"move", "rename", "quarantine"}
CHUNK_SIZE = 1024 * 1024
LONG_PATH_THRESHOLD = 240


def to_os_path(path: Path) -> str:
    """回傳實際供作業系統 I/O 使用的路徑；Windows 自動補上長路徑前綴（\\\\?\\ 或 \\\\?\\UNC\\）。"""
    raw = str(path)
    if sys.platform != "win32":
        return raw
    if raw.startswith("\\\\?\\"):
        return raw
    abs_str = os.path.abspath(raw)
    if abs_str.startswith("\\\\?\\"):
        return abs_str
    if abs_str.startswith("\\\\"):
        return "\\\\?\\UNC\\" + abs_str[2:]
    return "\\\\?\\" + abs_str


def path_key(path: Path) -> str:
    """產生用於同路徑比對與預留集合的正規化鍵值（相容長路徑與大小寫）。"""
    abs_str = os.path.abspath(str(path))
    if abs_str.startswith("\\\\?\\UNC\\"):
        abs_str = "\\\\" + abs_str[8:]
    elif abs_str.startswith("\\\\?\\"):
        abs_str = abs_str[4:]
    return os.path.normcase(abs_str)


def compute_sha256(path: Path) -> str:
    """分塊計算檔案 SHA-256。"""
    digest = hashlib.sha256()
    with open(to_os_path(path), "rb") as f:
        for chunk in iter(lambda: f.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def unique_path(dst: Path, reserved: set[str] | None = None) -> Path:
    """若目標路徑已存在或已被同批操作預留，依序於檔名尾端補上 _1、_2。"""
    reserved_set = reserved or set()
    if not os.path.exists(to_os_path(dst)) and path_key(dst) not in reserved_set:
        return dst
    idx = 1
    while True:
        candidate = dst.with_name(f"{dst.stem}_{idx}{dst.suffix}")
        if not os.path.exists(to_os_path(candidate)) and path_key(candidate) not in reserved_set:
            return candidate
        idx += 1


def default_manifest_path(plan_path: Path) -> Path:
    """產生含時間戳的預設還原清單路徑。"""
    stamp = datetime.now().astimezone().strftime("%Y%m%d_%H%M%S")
    return Path(os.path.abspath(str(plan_path))).parent / f"operation_manifest_{stamp}.json"


def load_json(path: Path) -> dict[str, Any]:
    """以 UTF-8 讀取 JSON 檔案並確保頂層為 dict。"""
    with open(to_os_path(path), "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise TypeError(f"JSON 頂層必須是物件：{path}")
    return data


def save_json(path: Path, data: dict[str, Any]) -> None:
    """以 UTF-8 寫入格式化 JSON 檔案。"""
    os.makedirs(to_os_path(path.parent), exist_ok=True)
    with open(to_os_path(path), "w", encoding="utf-8") as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2))


def cmd_apply(args: argparse.Namespace) -> int:
    plan_path = Path(args.plan)
    if not os.path.isfile(to_os_path(plan_path)):
        print(f"ERROR: 找不到計畫檔：{plan_path}", file=sys.stderr)
        return 1

    plan = load_json(plan_path)
    raw_ops = plan.get("operations")
    if not isinstance(raw_ops, list):
        print("ERROR: plan.json 缺少 operations 清單。", file=sys.stderr)
        return 1

    dry_run: bool = bool(args.dry_run)
    on_conflict: str = args.on_conflict
    manifest_path = Path(args.manifest) if args.manifest else default_manifest_path(plan_path)

    records: list[dict[str, Any]] = []
    ok_count = 0
    skip_count = 0
    error_count = 0
    long_path_count = 0
    planned_targets: set[str] = set()

    for idx, item in enumerate(raw_ops, start=1):
        if not isinstance(item, dict):
            records.append(
                {
                    "index": idx,
                    "action": "",
                    "src": "",
                    "dst": "",
                    "actual_dst": "",
                    "sha256": "",
                    "size_bytes": 0,
                    "long_path_warning": False,
                    "status": "error",
                    "reason": "",
                    "error": "operation 項目必須是 JSON 物件",
                }
            )
            error_count += 1
            continue

        action = str(item.get("action", "")).strip()
        src = Path(str(item.get("src", "")))
        dst = Path(str(item.get("dst", "")))
        reason = str(item.get("reason", ""))

        rec: dict[str, Any] = {
            "index": idx,
            "action": action,
            "src": str(src),
            "dst": str(dst),
            "actual_dst": "",
            "sha256": "",
            "size_bytes": 0,
            "long_path_warning": False,
            "status": "error",
            "reason": reason,
            "error": "",
        }

        if action not in VALID_ACTIONS:
            rec["error"] = f"不支援的 action：{action}（允許：{sorted(VALID_ACTIONS)}）"
            error_count += 1
            records.append(rec)
            continue

        src_os = to_os_path(src)
        if not os.path.isfile(src_os):
            rec["error"] = f"來源檔案不存在：{src}"
            error_count += 1
            records.append(rec)
            continue

        if path_key(src) == path_key(dst):
            rec["error"] = "來源與目標路徑相同，禁止自覆蓋"
            error_count += 1
            records.append(rec)
            continue

        target = dst
        conflict = os.path.exists(to_os_path(target)) or path_key(target) in planned_targets
        if conflict:
            if on_conflict == "skip":
                rec["status"] = "skipped"
                rec["error"] = "目標已存在，依設定略過"
                skip_count += 1
                records.append(rec)
                continue
            if on_conflict == "error":
                rec["error"] = f"目標已存在：{target}"
                error_count += 1
                records.append(rec)
                continue
            # rename 策略：同時避開磁碟既有檔案與同批 dry-run 已規劃路徑
            target = unique_path(dst, planned_targets)

        if path_key(target) == path_key(src):
            rec["error"] = "解析後的實際目標與來源相同，禁止自覆蓋"
            error_count += 1
            records.append(rec)
            continue

        resolved_target_str = os.path.abspath(str(target))
        if len(resolved_target_str) > LONG_PATH_THRESHOLD:
            rec["long_path_warning"] = True
            long_path_count += 1

        size_bytes = os.stat(src_os).st_size
        rec["actual_dst"] = str(target)
        rec["size_bytes"] = size_bytes
        planned_targets.add(path_key(target))

        if dry_run:
            # 乾跑模式跳過整檔 SHA-256 計算，以維持大量目錄掃描速度
            rec["status"] = "dry_run"
            records.append(rec)
            continue

        try:
            rec["sha256"] = compute_sha256(src)
            target_os = to_os_path(target)
            os.makedirs(to_os_path(target.parent), exist_ok=True)
            if action == "copy":
                shutil.copy2(src_os, target_os)
            else:
                shutil.move(src_os, target_os)
            rec["status"] = "ok"
            ok_count += 1
        except OSError as exc:
            rec["error"] = str(exc)
            error_count += 1
        records.append(rec)

    summary = {
        "total": len(records),
        "ok": ok_count,
        "skipped": skip_count,
        "error": error_count,
        "long_path_warnings": long_path_count,
    }

    if dry_run:
        print("=== DRY-RUN 預覽（未異動任何檔案，未寫入 manifest，已跳過整檔 SHA-256） ===")
        for rec in records:
            dst_label = rec["actual_dst"] or rec["dst"]
            suffix = f" | ERROR: {rec['error']}" if rec["error"] else ""
            if rec["long_path_warning"]:
                target_len = len(os.path.abspath(dst_label))
                suffix += f" | 🔴 LONG_PATH(>{LONG_PATH_THRESHOLD}): {target_len} chars"
            print(f"[{rec['status']}] {rec['action']}: {rec['src']} -> {dst_label}{suffix}")
        print(
            f"SUMMARY: total={summary['total']} skipped={skip_count} "
            f"error={error_count} long_path_warnings={long_path_count}"
        )
        return 1 if error_count > 0 else 0

    manifest = {
        "schema_version": 1,
        "created_at": datetime.now().astimezone().isoformat(),
        "description": str(plan.get("description", "")),
        "plan_path": os.path.abspath(str(plan_path)),
        "on_conflict": on_conflict,
        "summary": summary,
        "operations": records,
    }
    save_json(manifest_path, manifest)

    manifest_abs = os.path.abspath(str(manifest_path))
    print("=== APPLY 執行完成 ===")
    print(
        f"TOTAL: {summary['total']} | OK: {ok_count} | SKIPPED: {skip_count} "
        f"| ERRORS: {error_count} | LONG_PATH_WARNINGS: {long_path_count}"
    )
    if long_path_count > 0:
        print(
            f"WARNING: 共有 {long_path_count} 筆目標完整路徑超過 {LONG_PATH_THRESHOLD} 字元，"
            "建議縮短中間層資料夾名稱以免部分程式無法開啟。"
        )
    print(f"MANIFEST: {manifest_abs}")
    py_cmd = "py -3.13" if sys.platform == "win32" else "python3"
    print(f'UNDO_CMD: {py_cmd} "{os.path.abspath(__file__)}" undo --manifest "{manifest_abs}"')
    return 1 if error_count > 0 else 0


def cmd_verify(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest)
    if not os.path.isfile(to_os_path(manifest_path)):
        print(f"ERROR: 找不到還原清單：{manifest_path}", file=sys.stderr)
        return 1

    manifest = load_json(manifest_path)
    ops = manifest.get("operations")
    if not isinstance(ops, list):
        print("ERROR: manifest 缺少 operations 清單。", file=sys.stderr)
        return 1

    verified = 0
    missing = 0
    mismatch = 0

    for rec in ops:
        if not isinstance(rec, dict) or rec.get("status") != "ok":
            continue
        actual_dst = Path(str(rec.get("actual_dst", "")))
        actual_dst_os = to_os_path(actual_dst)
        expected_hash = str(rec.get("sha256", ""))
        expected_size = rec.get("size_bytes")
        if not os.path.isfile(actual_dst_os):
            missing += 1
            print(f"MISSING: {actual_dst}")
            continue
        if isinstance(expected_size, int) and not isinstance(expected_size, bool) and expected_size >= 0:
            actual_size = os.stat(actual_dst_os).st_size
            if actual_size != expected_size:
                mismatch += 1
                print(f"SIZE_MISMATCH: {actual_dst} (expected={expected_size}, actual={actual_size})")
                continue
        actual_hash = compute_sha256(actual_dst)
        if expected_hash and actual_hash != expected_hash:
            mismatch += 1
            print(f"HASH_MISMATCH: {actual_dst}")
            continue
        verified += 1

    print("=== VERIFY 核對結果 ===")
    print(f"VERIFIED: {verified} | MISSING: {missing} | HASH_MISMATCH: {mismatch}")
    return 1 if (missing > 0 or mismatch > 0) else 0


def cmd_undo(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest)
    if not os.path.isfile(to_os_path(manifest_path)):
        print(f"ERROR: 找不到還原清單：{manifest_path}", file=sys.stderr)
        return 1

    manifest = load_json(manifest_path)
    ops = manifest.get("operations")
    if not isinstance(ops, list):
        print("ERROR: manifest 缺少 operations 清單。", file=sys.stderr)
        return 1

    dry_run: bool = bool(args.dry_run)
    undo_copy_dir = (
        Path(args.undo_copy_dir)
        if args.undo_copy_dir
        else Path(os.path.abspath(str(manifest_path))).parent / "_待確認刪除_" / "undo_copies"
    )

    restored = 0
    copies_quarantined = 0
    errors = 0
    reserved: set[str] = set()

    for rec in reversed(ops):
        if not isinstance(rec, dict) or rec.get("status") != "ok":
            continue
        action = str(rec.get("action", ""))
        src = Path(str(rec.get("src", "")))
        actual_dst = Path(str(rec.get("actual_dst", "")))
        actual_dst_os = to_os_path(actual_dst)

        if not os.path.isfile(actual_dst_os):
            print(f"ERROR: 找不到待還原目標：{actual_dst}")
            errors += 1
            continue

        if action == "copy":
            target = unique_path(undo_copy_dir / actual_dst.name, reserved)
            reserved.add(path_key(target))
            if dry_run:
                print(f"[dry_run] QUARANTINE_COPY: {actual_dst} -> {target}")
                copies_quarantined += 1
                continue
            try:
                os.makedirs(to_os_path(target.parent), exist_ok=True)
                shutil.move(actual_dst_os, to_os_path(target))
                copies_quarantined += 1
            except OSError as exc:
                print(f"ERROR: 無法隔離複製產物 {actual_dst} -> {exc}")
                errors += 1
        elif action in MOVE_ACTIONS:
            src_os = to_os_path(src)
            if os.path.exists(src_os) or path_key(src) in reserved:
                print(f"ERROR: 原路徑已存在其他檔案或已預留，拒絕覆寫：{src}")
                errors += 1
                continue
            reserved.add(path_key(src))
            if dry_run:
                print(f"[dry_run] RESTORE: {actual_dst} -> {src}")
                restored += 1
                continue
            try:
                os.makedirs(to_os_path(src.parent), exist_ok=True)
                shutil.move(actual_dst_os, src_os)
                restored += 1
            except OSError as exc:
                print(f"ERROR: 無法還原 {actual_dst} -> {src} ({exc})")
                errors += 1
        else:
            print(f"ERROR: 未知的 action：{action}")
            errors += 1

    label = "DRY-RUN 模擬還原" if dry_run else "UNDO 還原完成"
    print(f"=== {label} ===")
    print(
        f"RESTORED: {restored} | COPIES_QUARANTINED: {copies_quarantined} | ERRORS: {errors}"
    )
    if copies_quarantined > 0:
        print(f"UNDO_COPY_DIR: {os.path.abspath(str(undo_copy_dir))}")
    return 1 if errors > 0 else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="safe_ops.py",
        description="flash-model-file-organizer 安全檔案操作執行器（apply / verify / undo）",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_apply = sub.add_parser("apply", help="依 plan.json 執行檔案操作並輸出還原清單")
    p_apply.add_argument("--plan", required=True, help="plan.json 路徑")
    p_apply.add_argument("--manifest", help="自訂 operation_manifest.json 輸出路徑")
    p_apply.add_argument("--dry-run", action="store_true", help="僅預覽，不異動檔案且跳過整檔 SHA-256")
    p_apply.add_argument(
        "--on-conflict",
        choices=("rename", "skip", "error"),
        default="rename",
        help="目標檔案已存在時的處理策略（預設 rename）",
    )
    p_apply.set_defaults(func=cmd_apply)

    p_verify = sub.add_parser("verify", help="依還原清單檢查目標檔案與 SHA-256")
    p_verify.add_argument("--manifest", required=True, help="operation_manifest.json 路徑")
    p_verify.set_defaults(func=cmd_verify)

    p_undo = sub.add_parser("undo", help="依還原清單反向還原異動")
    p_undo.add_argument("--manifest", required=True, help="operation_manifest.json 路徑")
    p_undo.add_argument("--dry-run", action="store_true", help="僅預覽還原動作")
    p_undo.add_argument("--undo-copy-dir", help="複製產物隔離目錄（預設 manifest 同層 _待確認刪除_/undo_copies）")
    p_undo.set_defaults(func=cmd_undo)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
