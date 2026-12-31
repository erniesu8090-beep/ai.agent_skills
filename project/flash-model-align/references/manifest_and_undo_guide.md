# Manifest 還原清單格式與跨平台安全執行指南

本文件說明 `scripts/safe_ops.py` 所使用的 `plan.json` 與 `operation_manifest_<時間>.json` 格式、跨平台指令、衝突與隔離慣例、Google Drive 批次紀錄格式，以及無外部腳本時的純 Python 替代範本。

## 目錄

1. [plan.json 輸入格式](#1-planjson-輸入格式)
2. [operation_manifest 輸出格式](#2-operation_manifest-輸出格式)
3. [safe_ops.py 跨平台指令速查](#3-safe_opspy-跨平台指令速查)
4. [衝突處理、隔離慣例與 Windows 防雷](#4-衝突處理隔離慣例與-windows-防雷)
5. [大規模檔案效能進階策略](#5-大規模檔案效能進階策略)
6. [Google Drive 批次異動還原紀錄格式](#6-google-drive-批次異動還原紀錄格式)
7. [純 Python 備用範本（apply / verify / undo）](#7-純-python-備用範本apply--verify--undo)

---

## 1. `plan.json` 輸入格式

供本機 `scripts/safe_ops.py apply --plan plan.json` 讀取。支援四種 `action`：

- `copy`：複製檔案至 `dst`（保留來源檔，空間充足時預設優先使用）。
- `move`：移動檔案至 `dst`（自動建立父目錄）。
- `rename`：改名或同磁碟／跨目錄移轉至 `dst`。
- `quarantine`：隔離移入 `_待確認刪除_/<分類>/` 目錄（本質為可還原的移動）。

```json
{
  "description": "整理備份照片、文件改名與隔離重複音樂",
  "operations": [
    {
      "action": "copy",
      "src": "./workspace/raw/IMG_20240101_120000.jpg",
      "dst": "./workspace/sorted/2024/2024-01/IMG_20240101_120000.jpg",
      "reason": "[檔案實讀] EXIF 拍攝時間 2024-01-01"
    },
    {
      "action": "rename",
      "src": "./workspace/docs/53754.pdf",
      "dst": "./workspace/docs/國際金融市場焦點_20240313.pdf",
      "reason": "[檔案實讀] PDF 第 1 頁標題與日期"
    },
    {
      "action": "quarantine",
      "src": "./workspace/music/01 - 範例歌曲_1.mp3",
      "dst": "./workspace/_待確認刪除_/重複音樂/01 - 範例歌曲_1.mp3",
      "reason": "[檔案實讀] 與原檔 SHA-256 完全相同"
    }
  ]
}
```

## 2. `operation_manifest` 輸出格式

每次 `apply`（非 `--dry-run`）會自動寫入 `operation_manifest_<YYYYMMDD_HHMMSS>.json`（UTF-8）：

```json
{
  "schema_version": 1,
  "created_at": "2026-12-19T12:45:00+08:00",
  "description": "整理備份照片、文件改名與隔離重複音樂",
  "plan_path": "./workspace/plan.json",
  "on_conflict": "rename",
  "summary": {
    "total": 3,
    "ok": 3,
    "skipped": 0,
    "error": 0,
    "long_path_warnings": 0
  },
  "operations": [
    {
      "action": "copy",
      "src": "./workspace/raw/IMG_20240101_120000.jpg",
      "dst": "./workspace/sorted/2024/2024-01/IMG_20240101_120000.jpg",
      "actual_dst": "./workspace/sorted/2024/2024-01/IMG_20240101_120000.jpg",
      "sha256": "...",
      "size_bytes": 123456,
      "long_path_warning": false,
      "status": "ok",
      "reason": "[檔案實讀] EXIF 拍攝時間 2024-01-01",
      "error": ""
    }
  ]
}
```

### 欄位說明

- `actual_dst`：實際落點路徑。若遇到同名衝突並套用 `rename` 策略，會記錄加上 `_1`、`_2` 後的真實檔名，`verify` 與 `undo` 一律以 `actual_dst` 為準。
- `long_path_warning`：目標完整路徑是否超過 **240 字元**（`summary.long_path_warnings` 累計筆數）。若為 `true`，建議縮短中間層資料夾名稱，避免搬完後部分程式（如 Office）無法開啟。
- `--dry-run` 行為：為了兼顧大量目錄掃描速度，`--dry-run` 僅讀取檔案大小與檢查長路徑警戒，**不會**計算整檔 SHA-256；正式 `apply` 時才會計算雜湊並寫入 `manifest` 供 `verify` 核對。
- `status`：`ok`（已完成）、`skipped`（已略過）、`error`（失敗，原因見 `error`）、`dry_run`（乾跑預覽）。
- `undo` 行為：
  - `move` / `rename` / `quarantine`：反向順序移回 `src`（若 `src` 已被其他檔案佔用或已在同批還原預留，則記錄 error 不覆寫）。
  - `copy`：貫徹兩段式隔離原則，**不永久刪除檔案**，而是移至 `_待確認刪除_/undo_copies/`（同批次同名會以 `_1`、`_2` 避讓）。

## 3. `safe_ops.py` 跨平台指令速查

`scripts/safe_ops.py` 僅使用 Python 標準函式庫（Python 3.10+），在 Windows、Linux、macOS 與雲端環境皆可直接執行（Linux／macOS／雲端用 `python3`；Windows 本機用 `py -3.13`）：

```bash
# 1. 乾跑預覽（不建立資料夾、不動任何檔案）
python3 scripts/safe_ops.py apply --plan plan.json --dry-run

# 2. 正式執行並產出 operation_manifest_YYYYMMDD_HHMMSS.json
python3 scripts/safe_ops.py apply --plan plan.json --on-conflict rename

# 3. 驗證每個成功項目的檔案存在、大小與 SHA-256
python3 scripts/safe_ops.py verify --manifest operation_manifest_YYYYMMDD_HHMMSS.json

# 4. 預覽還原（乾跑）
python3 scripts/safe_ops.py undo --manifest operation_manifest_YYYYMMDD_HHMMSS.json --dry-run

# 5. 正式反向還原
python3 scripts/safe_ops.py undo --manifest operation_manifest_YYYYMMDD_HHMMSS.json
```

> Windows 本機請將上方 `python3` 替換為 `py -3.13`。

## 4. 衝突處理、隔離慣例與 Windows 防雷

- **同名衝突（`--on-conflict`）**：
  - `rename`（預設）：保留原副檔名，於檔名尾端依序加上 `_1`、`_2`、`_3`。
  - `skip`：略過不覆寫，`status` 記為 `skipped`。
  - `error`：直接記為 `error`，不更動任何檔案。
- **雜檔分流與隔離資料夾命名**：
  - 統一使用 `_待確認刪除_/<分類>/`（例如 `重複照片`、`重複音樂`、`重複文件`、`系統雜檔`、`undo_copies`）。
  - 系統雜檔與 Office 鎖定暫存檔（`Thumbs.db`、`.DS_Store`、`~$*`、`sync.ffs_db`）於**複製模式**預設略過不動；於**搬移模式**且經確認清理舊夾時才移入隔離區。`desktop.ini` 維持原位不動。
- **空資料夾清理**：獨立於搬移任務之外，必須先唯讀列出清單與排除範圍，確認後再刪除空目錄。
- **Windows 長路徑支援（240 字元警戒線）**：
  - 乾跑時凡目標完整路徑超過 **240 字元**，應醒目標紅提醒縮短中間層目錄。
  - Python 執行檔案 I/O 時（`safe_ops.py` 已內建），本機路徑加上 `\\?\` 前綴、網路共享（UNC）路徑加上 `\\?\UNC\` 前綴，而寫入 JSON `manifest` 仍保持人類可讀的乾淨路徑。
- **跨平台特殊字元與 PowerShell 5.1 三大防雷**：
  - Python 端一律使用 `pathlib.Path`／`os`／`shutil`，避免拼裝 Shell 字串處理含括號 `()`、中括號 `[]`、波浪號 `~`、空白或 Unicode 異體字的檔名。
  - 若產出 Windows PowerShell 5.1 腳本或指令，務必遵守三條規則：
    1. **路徑操作一律使用 `-LiteralPath`**（`Move-Item`、`Copy-Item`、`Test-Path`、`Get-Item`），避免 `[`、`]` 被誤判為萬用字元。
    2. **建目錄改用 .NET 原生語法**：PowerShell 5.1 的 `New-Item` **沒有** `-LiteralPath` 參數，建立含括號／特殊符號目錄請用 `[System.IO.Directory]::CreateDirectory($dir) | Out-Null`。
    3. **含中文 `.ps1` 必須存為 UTF-8 with BOM（`EF BB BF`）**：否則 PowerShell 5.1 會誤以 Big5 解讀導致引號／括號語法毀損；交付前可用 `[System.Management.Automation.Language.Parser]::ParseFile` 驗證零語法錯誤。
  - **Windows 捷徑（`.lnk`）驗證註記**：捷徑名稱或目標路徑含特殊 Unicode／康熙部首字元時，`WScript.Shell` 可能回傳空路徑而誤判失效，驗證時應改用 `Shell.Application` 讀取實際目標路徑。

```powershell
if (-not (Test-Path -LiteralPath $dst)) {
    [System.IO.Directory]::CreateDirectory((Split-Path -LiteralPath $dst -Parent)) | Out-Null
    Move-Item -LiteralPath $src -Destination $dst
}
```

## 5. 大規模檔案效能進階策略

面對數千至數萬個檔案或網路磁碟（NAS）整理時，建議套用以下實測優化原則：

1. **掃描優先用 `os.scandir()`**：一次取得檔名與檔案大小，禁用 `os.walk()` 搭配逐檔 `os.path.getsize()`；網路磁碟先做 1–2 層淺層盤點，避免遞迴算總容量卡住。
2. **先比大小、疑似衝突才算 SHA-256**：去重與同名衝突比對時，先比較檔案大小；只有在目的地存在同名且同大小（疑似衝突）時才讀取整檔計算 SHA-256，省下大量網路讀取時間。
3. **乾跑計畫持久化**：大型任務先將 `--dry-run` 結果輸出為計畫 JSON（如 `dryrun_plan_*.json`），正式執行直接讀取免重掃。
4. **同磁碟／同網路磁碟原子搬移優化**：在同一磁碟或同一台網路磁碟執行**搬移（Move）**，且乾跑已確認「零衝突、零長路徑異常」時，先隔離已知雜檔，再改用目錄層級原子搬移（`os.replace`）整夾移動，避免逐檔搬移耗時過久。
5. **大量跨網複製防限速分批子行程**：若單一 Python 行程持續複製數千檔至網路磁碟時出現漸進降速（常見於端點防毒對單一高頻讀寫行程限速），可將任務清單寫成 JSON，由主控腳本透過 `subprocess.run` **每 500 筆啟動一個乾淨子行程**（僅預掃本批目標目錄，並將結果追加寫入 `.jsonl` 支援斷點續跑）。

## 6. Google Drive 批次異動還原紀錄格式

透過 Gemini App 整理 Google Drive 資料夾（更名、移動、隔離重複檔）時，由於操作不在本機檔案系統，建議同步產出一份 `drive_manifest_<YYYYMMDD_HHMMSS>.json` 或 CSV 對照表，記錄以下欄位以利人工或後續反查還原：

| 欄位 | 說明 |
| :--- | :--- |
| `action` | `rename`／`move`／`copy`／`quarantine` |
| `old_title` / `new_title` | 異動前後的檔案名稱 |
| `old_folder` / `new_folder` | 異動前後所屬資料夾名稱（重複檔移入 `_待確認刪除_`） |
| `reason` | 來源標註（`[檔案實讀]`／`[網路查證]`／`[無法辨識—維持原名]`） |
| `status` | `ok`／`skipped`／`error` |

## 7. 純 Python 備用範本（apply / verify / undo）

在 Gemini App 任務模式（雲端微虛擬機）沒有 `scripts/safe_ops.py` 時，直接改用下列零依賴範本執行，並將產出的 `operation_manifest_*.json` 一併提供給使用者檢查：

```python
from __future__ import annotations

import hashlib
import json
import os
import shutil
from datetime import datetime
from pathlib import Path

LONG_PATH_THRESHOLD = 240


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def unique_path(dst: Path, reserved: set[Path] | None = None) -> Path:
    reserved_set = reserved or set()
    if not dst.exists() and dst.resolve() not in reserved_set:
        return dst
    idx = 1
    while True:
        cand = dst.with_name(f"{dst.stem}_{idx}{dst.suffix}")
        if not cand.exists() and cand.resolve() not in reserved_set:
            return cand
        idx += 1


def apply_plan(
    operations: list[dict],
    manifest_path: Path,
    dry_run: bool = True,
    description: str = "",
) -> dict:
    records = []
    reserved: set[Path] = set()
    ok = skipped = err = long_path_warnings = 0
    for op in operations:
        action = op["action"]
        src = Path(op["src"])
        dst = Path(op["dst"])
        rec = {
            "action": action,
            "src": str(src),
            "dst": str(dst),
            "actual_dst": "",
            "sha256": "",
            "size_bytes": 0,
            "long_path_warning": False,
            "status": "error",
            "reason": op.get("reason", ""),
            "error": "",
        }
        if not src.is_file():
            rec["error"] = "來源檔案不存在"
            err += 1
            records.append(rec)
            continue
        if src.resolve() == dst.resolve():
            rec["error"] = "來源與目標為同一路徑，禁止自覆蓋"
            err += 1
            records.append(rec)
            continue
        target = unique_path(dst, reserved)
        if target.resolve() == src.resolve():
            rec["error"] = "解析後的實際目標與來源相同，禁止自覆蓋"
            err += 1
            records.append(rec)
            continue
        if len(os.path.abspath(str(target))) > LONG_PATH_THRESHOLD:
            rec["long_path_warning"] = True
            long_path_warnings += 1
        reserved.add(target.resolve())
        rec["actual_dst"] = str(target)
        rec["size_bytes"] = src.stat().st_size
        if dry_run:
            rec["status"] = "dry_run"
            records.append(rec)
            continue
        try:
            rec["sha256"] = sha256_file(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            if action == "copy":
                shutil.copy2(src, target)
            elif action in {"move", "rename", "quarantine"}:
                shutil.move(str(src), str(target))
            else:
                raise ValueError(f"不支援的 action: {action}")
            rec["status"] = "ok"
            ok += 1
        except Exception as exc:  # noqa: BLE001
            rec["error"] = str(exc)
            err += 1
        records.append(rec)

    manifest = {
        "schema_version": 1,
        "created_at": datetime.now().astimezone().isoformat(),
        "description": description,
        "on_conflict": "rename",
        "summary": {
            "total": len(records),
            "ok": ok,
            "skipped": skipped,
            "error": err,
            "long_path_warnings": long_path_warnings,
        },
        "operations": records,
    }
    if not dry_run:
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return manifest


def verify_manifest(manifest_path: Path) -> dict:
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    checked = passed = failed = 0
    failures: list[dict] = []

    for rec in data.get("operations", []):
        if rec.get("status") != "ok":
            continue
        checked += 1
        actual_dst = Path(rec["actual_dst"])
        if not actual_dst.is_file():
            failed += 1
            failures.append({"path": str(actual_dst), "reason": "目標檔案不存在"})
            continue
        actual_size = actual_dst.stat().st_size
        actual_hash = sha256_file(actual_dst)
        if actual_size != rec.get("size_bytes") or actual_hash != rec.get("sha256"):
            failed += 1
            failures.append({"path": str(actual_dst), "reason": "檔案大小或 SHA-256 不符"})
            continue
        passed += 1

    return {"checked": checked, "passed": passed, "failed": failed, "failures": failures}


def undo_manifest(manifest_path: Path, quarantine_dir: Path | None = None) -> dict:
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    qdir = quarantine_dir or (manifest_path.parent / "_待確認刪除_" / "undo_copies")
    reserved: set[Path] = set()
    restored = quarantined = err = 0
    for rec in reversed(data.get("operations", [])):
        if rec.get("status") != "ok":
            continue
        action = rec["action"]
        src = Path(rec["src"])
        actual_dst = Path(rec["actual_dst"])
        if not actual_dst.is_file():
            err += 1
            continue
        if action == "copy":
            target = unique_path(qdir / actual_dst.name, reserved)
            reserved.add(target.resolve())
            qdir.mkdir(parents=True, exist_ok=True)
            shutil.move(str(actual_dst), str(target))
            quarantined += 1
        elif action in {"move", "rename", "quarantine"}:
            if src.exists() or src.resolve() in reserved:
                err += 1
                continue
            reserved.add(src.resolve())
            src.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(actual_dst), str(src))
            restored += 1
    return {"restored": restored, "copies_quarantined": quarantined, "error": err}
```
