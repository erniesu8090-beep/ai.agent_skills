"""將資料夾或長文件清洗合併成適合人工上傳 NotebookLM 的 Markdown 來源包。

特色：
- 100% Python 標準庫，零第三方相依。
- 自動略過版本控制、虛擬環境與常見機密／憑證檔案。
- 自動清洗 BOM、控制字元與過多空行，並支援依字元上限自動分卷。
- 產出包含完整目錄索引（TOC）、統計摘要與建議提問詞的乾淨 Markdown。
"""

from __future__ import annotations

import argparse
import fnmatch
import io
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

DEFAULT_EXTS: tuple[str, ...] = (
    ".md",
    ".txt",
    ".csv",
    ".json",
    ".py",
    ".log",
    ".yaml",
    ".yml",
)

IGNORED_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        ".venv",
        "venv",
        "__pycache__",
        "node_modules",
        ".mypy_cache",
        ".ruff_cache",
        ".pytest_cache",
        "dist",
        "build",
    }
)

SENSITIVE_PATTERNS: tuple[str, ...] = (
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "cookies.json",
    "*secret*",
    "*credential*",
    "id_rsa*",
    "id_ed25519*",
)

CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
EXCESS_BLANK_RE = re.compile(r"\n{3,}")

SUGGESTED_PROMPTS: tuple[str, ...] = (
    "1. **總覽摘要**：請依目錄索引整理本來源包的核心結論（最多 5 點），每點標註對應的原始檔名。",
    "2. **跨文件差異與衝突**：比對各來源檔案之間，是否有數據、定義、版本或流程互相矛盾之處？請列成對照表。",
    "3. **待決與風險清單**：找出資料中尚未定案、假設條件不明或潛在風險項目，並依影響程度排序。",
    "4. **可執行行動項目**：整理成具體檢查清單（含前置條件與驗收標準；原文未提及者請標記「原文未提及」）。",
    "5. **主管彙報大綱**：若要進行 5 分鐘簡報，請提出 5 頁大綱，每頁附 1 句核心主張與引用來源。",
)


@dataclass(frozen=True)
class SourceEntry:
    """單一已清洗的來源文件項目。"""

    rel_path: str
    content: str
    char_count: int
    est_tokens: int


def is_sensitive_filename(name: str) -> bool:
    """判斷檔名是否疑似機密或憑證檔（保留 .env.example 範例檔）。"""
    lower = name.lower()
    if lower == ".env.example":
        return False
    return any(fnmatch.fnmatch(lower, pattern) for pattern in SENSITIVE_PATTERNS)


def clean_text(raw: str) -> str:
    """清洗 BOM、換行符號、不可見控制字元與過多連續空行。"""
    text = raw.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    text = CONTROL_CHAR_RE.sub("", text)
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    text = EXCESS_BLANK_RE.sub("\n\n", text)
    return text.strip()


def estimate_tokens(text: str) -> int:
    """粗估 Token 數量（中英混雜經驗值：約 2.5 字元 / token）。"""
    if not text:
        return 0
    return max(1, int(len(text) / 2.5))


def collect_files(target: Path, allowed_exts: set[str]) -> tuple[list[Path], list[Path]]:
    """收集可收錄檔案，並回傳（收錄清單, 因機密規則略過清單）。"""
    if not target.exists():
        raise FileNotFoundError(f"找不到輸入路徑：{target}")

    included: list[Path] = []
    skipped_sensitive: list[Path] = []

    if target.is_file():
        if is_sensitive_filename(target.name):
            skipped_sensitive.append(target)
        else:
            included.append(target)
        return included, skipped_sensitive

    for path in sorted(target.rglob("*")):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(target).parts
        if any(part in IGNORED_DIRS for part in rel_parts[:-1]):
            continue
        if is_sensitive_filename(path.name):
            skipped_sensitive.append(path)
            continue
        if path.suffix.lower() not in allowed_exts:
            continue
        included.append(path)

    return included, skipped_sensitive


def read_and_clean_entries(base: Path, files: list[Path]) -> list[SourceEntry]:
    """讀取並清洗全部來源檔案。"""
    entries: list[SourceEntry] = []
    base_dir = base if base.is_dir() else base.parent
    for file_path in files:
        raw = file_path.read_text(encoding="utf-8", errors="replace")
        cleaned = clean_text(raw)
        if not cleaned:
            continue
        rel_str = file_path.relative_to(base_dir).as_posix()
        entries.append(
            SourceEntry(
                rel_path=rel_str,
                content=cleaned,
                char_count=len(cleaned),
                est_tokens=estimate_tokens(cleaned),
            )
        )
    return entries


def split_into_volumes(entries: list[SourceEntry], max_chars: int) -> list[list[SourceEntry]]:
    """依單卷字元上限將來源條目切分為一或多個分卷。"""
    if max_chars <= 0:
        raise ValueError("--max-chars 必須為正整數")
    if not entries:
        return []

    volumes: list[list[SourceEntry]] = []
    current: list[SourceEntry] = []
    current_chars = 0

    for entry in entries:
        if current and current_chars + entry.char_count > max_chars:
            volumes.append(current)
            current = [entry]
            current_chars = entry.char_count
        else:
            current.append(entry)
            current_chars += entry.char_count

    if current:
        volumes.append(current)
    return volumes


def format_volume_markdown(
    title: str,
    entries: list[SourceEntry],
    part_index: int,
    total_parts: int,
) -> str:
    """組合單卷來源包 Markdown（含標題、目錄索引、正文與建議提問詞）。"""
    total_chars = sum(item.char_count for item in entries)
    total_tokens = sum(item.est_tokens for item in entries)
    heading = f"{title}（第 {part_index}/{total_parts} 卷）" if total_parts > 1 else title

    lines: list[str] = [
        f"# {heading}",
        "",
        "> 本來源包由 `pack_notebooklm_sources.py` 清洗合併，供人工檢視後手動上傳至 NotebookLM。",
        "",
        "## 統計摘要",
        "",
        f"- 收錄檔案數：{len(entries)}",
        f"- 清洗後總字元數：{total_chars:,}",
        f"- 估計 Token 數：約 {total_tokens:,}",
        "",
        "## 目錄索引（TOC）",
        "",
        "| # | 來源路徑 | 字元數 | 估計 Token |",
        "|---|---|---|---|",
    ]

    for idx, entry in enumerate(entries, start=1):
        lines.append(f"| {idx} | `{entry.rel_path}` | {entry.char_count:,} | {entry.est_tokens:,} |")

    lines.append("")
    lines.append("---")
    lines.append("")

    for idx, entry in enumerate(entries, start=1):
        lines.append(f"## 來源 {idx}：{entry.rel_path}")
        lines.append("")
        suffix = Path(entry.rel_path).suffix.lower()
        if suffix in {".py", ".json", ".yaml", ".yml", ".csv", ".log"}:
            lang = suffix.lstrip(".")
            lines.append(f"```{lang}")
            lines.append(entry.content)
            lines.append("```")
        else:
            lines.append(entry.content)
        lines.append("")
        lines.append("---")
        lines.append("")

    lines.append("## 建議提問詞（上傳後可直接貼上使用）")
    lines.append("")
    lines.extend(SUGGESTED_PROMPTS)
    lines.append("")
    return "\n".join(lines)


def write_volumes(
    out_path: Path,
    title: str,
    volumes: list[list[SourceEntry]],
) -> list[Path]:
    """寫出所有分卷 Markdown 檔案並回傳輸出路徑清單。"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    total_parts = len(volumes)
    written: list[Path] = []

    for idx, volume in enumerate(volumes, start=1):
        if total_parts == 1:
            target = out_path
        else:
            target = out_path.with_name(f"{out_path.stem}_part{idx:02d}{out_path.suffix or '.md'}")
        content = format_volume_markdown(title, volume, idx, total_parts)
        target.write_text(content, encoding="utf-8")
        written.append(target)

    return written


def parse_exts(raw: str) -> set[str]:
    """解析逗號分隔的副檔名清單。"""
    result: set[str] = set()
    for part in raw.split(","):
        ext = part.strip().lower()
        if not ext:
            continue
        if not ext.startswith("."):
            ext = f".{ext}"
        result.add(ext)
    return result


def run_self_test() -> int:
    """執行離線自我測試，驗證清洗、排除機密、目錄與自動分卷邏輯。"""
    with tempfile.TemporaryDirectory(prefix="nlm_pack_test_") as tmp_dir:
        root = Path(tmp_dir)
        docs = root / "docs"
        docs.mkdir()
        (docs / "alpha.md").write_text("\ufeff# Alpha\r\n\r\n\r\n內容 A\x07\n", encoding="utf-8")
        (docs / "beta.txt").write_text("內容 B" * 20, encoding="utf-8")
        (docs / "config.yaml").write_text("mode: safe\n", encoding="utf-8")
        (docs / ".env").write_text("API_KEY=SHOULD_NOT_BE_INCLUDED\n", encoding="utf-8")
        (docs / "client_secret.json").write_text('{"token":"x"}', encoding="utf-8")
        (docs / ".env.example").write_text("API_KEY=\n", encoding="utf-8")

        cache_dir = docs / "__pycache__"
        cache_dir.mkdir()
        (cache_dir / "ignored.py").write_text("print('ignore')\n", encoding="utf-8")

        exts = set(DEFAULT_EXTS) | {".example"}
        files, skipped = collect_files(docs, exts)
        rel_names = sorted(p.relative_to(docs).as_posix() for p in files)
        skipped_names = sorted(p.name for p in skipped)

        assert ".env" in skipped_names, f"應略過 .env，實際：{skipped_names}"
        assert "client_secret.json" in skipped_names, f"應略過機密 JSON，實際：{skipped_names}"
        assert "__pycache__/ignored.py" not in rel_names, "不應收錄 __pycache__"
        assert "alpha.md" in rel_names and "beta.txt" in rel_names, f"漏收檔案：{rel_names}"

        entries = read_and_clean_entries(docs, files)
        alpha = next(item for item in entries if item.rel_path == "alpha.md")
        assert "\ufeff" not in alpha.content, "未移除 UTF-8 BOM"
        assert "\x07" not in alpha.content, "未移除控制字元"
        assert "\n\n\n" not in alpha.content, "未壓縮多餘空行"

        volumes = split_into_volumes(entries, max_chars=80)
        assert len(volumes) >= 2, f"應切分為多卷，實際：{len(volumes)}"

        out_file = root / "out" / "bundle.md"
        written = write_volumes(out_file, "測試來源包", volumes)
        assert len(written) == len(volumes)
        combined = "\n".join(p.read_text(encoding="utf-8") for p in written)
        assert "目錄索引（TOC）" in combined
        assert "建議提問詞" in combined
        assert "SHOULD_NOT_BE_INCLUDED" not in combined

    print("[self-test] 通過：清洗、機密排除、目錄索引與自動分卷皆正常。")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="將資料夾或長文件清洗合併成帶目錄索引與建議提問詞的 NotebookLM Markdown 來源包。"
    )
    parser.add_argument("--input", type=Path, help="輸入檔案或資料夾路徑")
    parser.add_argument("--out", type=Path, help="輸出 Markdown 來源包路徑")
    parser.add_argument("--title", default="NotebookLM 來源包", help="來源包標題")
    parser.add_argument(
        "--max-chars",
        type=int,
        default=400_000,
        help="單卷最大字元數上限（預設 400000，超過自動分卷）",
    )
    parser.add_argument(
        "--exts",
        default=",".join(DEFAULT_EXTS),
        help="允許收錄的副檔名清單（逗號分隔）",
    )
    parser.add_argument("--dry-run", action="store_true", help="僅預覽收錄清單與估計字數，不寫檔")
    parser.add_argument("--self-test", action="store_true", help="執行內建離線自我測試")
    return parser


def main(argv: list[str] | None = None) -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    if isinstance(sys.stderr, io.TextIOWrapper):
        sys.stderr.reconfigure(encoding="utf-8")

    args = build_parser().parse_args(argv)
    if args.self_test:
        return run_self_test()

    if not args.input or not args.out:
        print("錯誤：未指定 --self-test 時，必須同時提供 --input 與 --out。", file=sys.stderr)
        return 2

    allowed_exts = parse_exts(args.exts)
    files, skipped = collect_files(args.input, allowed_exts)
    if skipped:
        skipped_list = ", ".join(p.name for p in skipped)
        print(f"[安全略過] 已排除疑似機密檔案：{skipped_list}")

    entries = read_and_clean_entries(args.input, files)
    if not entries:
        print("警告：找不到符合條件的文字內容，未產生輸出檔。")
        return 1

    volumes = split_into_volumes(entries, args.max_chars)
    total_chars = sum(item.char_count for item in entries)
    total_tokens = sum(item.est_tokens for item in entries)
    print(
        f"掃描完成：{len(entries)} 個檔案，總字元 {total_chars:,}，估計 Token {total_tokens:,}，"
        f"將分為 {len(volumes)} 卷。"
    )

    if args.dry_run:
        for idx, volume in enumerate(volumes, start=1):
            vol_chars = sum(item.char_count for item in volume)
            names = ", ".join(item.rel_path for item in volume)
            print(f"  - 第 {idx} 卷（{vol_chars:,} 字元）：{names}")
        return 0

    written = write_volumes(args.out, args.title, volumes)
    for path in written:
        print(f"[已寫入] {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
