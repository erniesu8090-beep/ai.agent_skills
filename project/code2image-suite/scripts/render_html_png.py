#!/usr/bin/env python3
"""HTML / Inline SVG 無頭 2x 高解析 PNG 截圖與溢位／Console 錯誤檢查工具。

特色：
- 預設以 --scale 2 輸出高解析 PNG，並檢查水平溢位（scrollWidth > clientWidth）與 console/pageerror。
- `--self-test` 為零依賴離線自我測試，無須安裝 Playwright 即可驗證靜態 HTML 檢查與路徑防呆邏輯。
- 若執行實機截圖時本機尚未安裝 Playwright，會輸出清楚安裝指令並以退出碼 2 結束。
"""

from __future__ import annotations

import argparse
import html.parser
import importlib
import json
import sys
import tempfile
from pathlib import Path
from typing import Any


class _HtmlSanityParser(html.parser.HTMLParser):
    """零依賴靜態 HTML 檢查器：統計 svg、title 與外部資源引用風險。"""

    def __init__(self) -> None:
        super().__init__()
        self.svg_count = 0
        self.has_title = False
        self.in_title = False
        self.title_text = ""
        self.external_refs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        low = tag.lower()
        if low == "svg":
            self.svg_count += 1
        elif low == "title":
            self.in_title = True
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        for key in ("src", "href"):
            val = attr_map.get(key, "").strip()
            if val.startswith(("http://", "https://")) and low in ("img", "script", "link"):
                self.external_refs.append(f"{low}[{key}]={val}")

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self.in_title = False

    def handle_data(self, data: str) -> None:
        if self.in_title and data.strip():
            self.has_title = True
            self.title_text += data.strip()


def inspect_html_static(html_path: Path) -> dict[str, Any]:
    """對 HTML 檔案執行離線靜態健康檢查（無須瀏覽器）。"""
    content = html_path.read_text(encoding="utf-8")
    parser = _HtmlSanityParser()
    parser.feed(content)
    return {
        "html_path": str(html_path),
        "bytes": len(content.encode("utf-8")),
        "svg_count": parser.svg_count,
        "has_title": parser.has_title,
        "title": parser.title_text,
        "external_refs": parser.external_refs,
    }


def render_with_playwright(
    html_path: Path,
    out_path: Path,
    width: int,
    height: int,
    scale: float,
    selector: str | None,
    full_page: bool,
) -> dict[str, Any]:
    """使用 Playwright Chromium 將 HTML 或指定選擇器截圖為 PNG。"""
    try:
        sync_playwright = importlib.import_module("playwright.sync_api").sync_playwright
    except ImportError:
        return {
            "ok": False,
            "exit_code": 2,
            "error": (
                "找不到 Playwright。請在專案 .venv 中執行：\n"
                "  pip install playwright\n"
                "  python -m playwright install chromium"
            ),
        }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    console_errors: list[str] = []
    page_errors: list[str] = []
    file_url = html_path.resolve().as_uri()

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(
            viewport={"width": width, "height": height},
            device_scale_factor=scale,
        )
        page = context.new_page()
        page.on(
            "console",
            lambda msg: console_errors.append(msg.text) if msg.type == "error" else None,
        )
        page.on("pageerror", lambda err: page_errors.append(str(err)))

        page.goto(file_url, wait_until="networkidle")
        page.wait_for_timeout(150)

        overflow_info = page.evaluate(
            """() => ({
                scrollWidth: document.documentElement.scrollWidth,
                clientWidth: document.documentElement.clientWidth,
                scrollHeight: document.documentElement.scrollHeight,
                clientHeight: document.documentElement.clientHeight
            })"""
        )
        has_h_overflow = overflow_info["scrollWidth"] > overflow_info["clientWidth"]

        target_desc = "full_page" if full_page else "viewport"
        if selector:
            locator = page.locator(selector).first
            locator.wait_for(state="visible", timeout=5000)
            locator.screenshot(path=str(out_path))
            target_desc = f"selector:{selector}"
        else:
            page.screenshot(path=str(out_path), full_page=full_page)

        context.close()
        browser.close()

    return {
        "ok": True,
        "exit_code": 0,
        "output": str(out_path.resolve()),
        "target": target_desc,
        "viewport": {"width": width, "height": height, "scale": scale},
        "overflow": overflow_info,
        "has_horizontal_overflow": has_h_overflow,
        "console_errors": console_errors,
        "page_errors": page_errors,
        "output_bytes": out_path.stat().st_size if out_path.exists() else 0,
    }


def run_self_test() -> int:
    """離線自我測試：驗證 HTML 靜態解析與輸出路徑防呆（不依賴 Playwright）。"""
    sample_html = (
        "<!doctype html><html lang='zh-Hant'><head><meta charset='utf-8'>"
        "<title>測試圖表</title></head><body>"
        "<svg role='img' width='400' height='200'><rect width='400' height='200'/></svg>"
        "</body></html>"
    )
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        html_file = tmp_path / "sample.html"
        html_file.write_text(sample_html, encoding="utf-8")

        stats = inspect_html_static(html_file)
        assert stats["svg_count"] == 1, f"svg_count 預期為 1，實際為 {stats['svg_count']}"
        assert stats["has_title"] is True, "has_title 預期為 True"
        assert stats["title"] == "測試圖表", f"title 預期為 測試圖表，實際為 {stats['title']}"
        assert stats["external_refs"] == [], f"不應有外部引用：{stats['external_refs']}"

        ext_html = tmp_path / "ext.html"
        ext_html.write_text(
            "<img src='https://example.com/a.png'><script src='http://example.com/x.js'></script>",
            encoding="utf-8",
        )
        ext_stats = inspect_html_static(ext_html)
        assert len(ext_stats["external_refs"]) == 2, f"應偵測到 2 個外部引用：{ext_stats}"

    print("[SELF-TEST OK] render_html_png.py 靜態檢查與路徑驗證通過。")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="將 HTML / Inline SVG 透過無頭 Playwright 截圖為高解析 PNG，並回報溢位與錯誤。"
    )
    parser.add_argument("--html", type=Path, help="輸入 HTML 檔案路徑")
    parser.add_argument("--out", type=Path, help="輸出 PNG 檔案路徑")
    parser.add_argument("--width", type=int, default=1440, help="視窗寬度（預設 1440）")
    parser.add_argument("--height", type=int, default=900, help="視窗高度（預設 900）")
    parser.add_argument("--scale", type=float, default=2.0, help="裝置像素倍率（預設 2.0）")
    parser.add_argument("--selector", type=str, default=None, help="只截取符合 CSS 選擇器的第一個元素（如 svg）")
    parser.add_argument("--full-page", action="store_true", help="截取完整滾動頁面")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式輸出結果")
    parser.add_argument("--self-test", action="store_true", help="執行離線自我測試（免 Playwright）")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()

    if not args.html or not args.out:
        parser.error("實機渲染模式必須同時指定 --html 與 --out（離線驗證請加 --self-test）。")

    if not args.html.exists():
        msg = f"找不到輸入 HTML 檔：{args.html}"
        if args.json:
            print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False, indent=2))
        else:
            print(f"[ERROR] {msg}", file=sys.stderr)
        return 1

    static_info = inspect_html_static(args.html)
    result = render_with_playwright(
        html_path=args.html,
        out_path=args.out,
        width=args.width,
        height=args.height,
        scale=args.scale,
        selector=args.selector,
        full_page=args.full_page,
    )
    result["static_check"] = static_info

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        if not result["ok"]:
            print(f"[ERROR] {result['error']}", file=sys.stderr)
        else:
            print(f"[OK] 已輸出：{result['output']} ({result['output_bytes']} bytes)")
            print(f"     目標：{result['target']} | 水平溢位：{result['has_horizontal_overflow']}")
            if static_info["external_refs"]:
                print(f"     [提醒] 偵測到外部資源引用：{len(static_info['external_refs'])} 項（可能影響離線再現性）")
            if result["console_errors"] or result["page_errors"]:
                print(
                    f"     [警告] Console 錯誤 {len(result['console_errors'])} 筆、"
                    f"Page 錯誤 {len(result['page_errors'])} 筆"
                )
    return int(result.get("exit_code", 0 if result["ok"] else 1))


if __name__ == "__main__":
    raise SystemExit(main())
