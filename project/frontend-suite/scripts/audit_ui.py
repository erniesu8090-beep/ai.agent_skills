#!/usr/bin/env python3
"""Playwright 多視窗自動化 UI 缺陷巡檢器（frontend-suite）。

功能：
1. 預設掃描 6 種響應式視窗寬度（375, 480, 768, 1024, 1280, 1440），自動產出全頁截圖。
2. 偵測水平溢位（scrollWidth > innerWidth）與元兇元素選擇器。
3. 偵測觸控目標過小（< 44x44px，針對互動控制項）。
4. 實測鍵盤 Tab 巡覽之 Focus 可見樣式（outline / box-shadow）。
5. 依 WCAG 2.1 相對亮度公式抽樣檢查文字與背景對比度（一般 >= 4.5:1，大字 >= 3.0:1）。
6. 攔截 console.error、pageerror 與失敗網路請求（HTTP >= 400）。
7. 產出結構化 audit_report.md 與 audit_report.json。
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

# Windows cp950 終端安全切換 UTF-8 輸出
if sys.stdout and sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
if sys.stderr and sys.stderr.encoding and sys.stderr.encoding.lower() != "utf-8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

DEFAULT_WIDTHS = (375, 480, 768, 1024, 1280, 1440)
DEFAULT_HEIGHT = 900
TOUCH_MIN_PX = 44.0
COLOR_RE = re.compile(
    r"rgba?\(\s*([0-9.]+)\s*[,\s]\s*([0-9.]+)\s*[,\s]\s*([0-9.]+)"
    r"(?:\s*[,/]\s*([0-9.]+%?))?\s*\)"
)


@dataclass
class ViewportAuditResult:
    """單一視窗寬度的巡檢結果摘要。"""

    width: int
    height: int
    screenshot_path: str | None = None
    scroll_width: int = 0
    inner_width: int = 0
    overflow_px: int = 0
    overflow_offenders: list[dict[str, Any]] = field(default_factory=list)
    small_touch_targets: list[dict[str, Any]] = field(default_factory=list)
    missing_focus_styles: list[dict[str, Any]] = field(default_factory=list)
    contrast_violations: list[dict[str, Any]] = field(default_factory=list)
    contrast_checked: int = 0
    console_errors: list[str] = field(default_factory=list)
    page_errors: list[str] = field(default_factory=list)
    failed_requests: list[str] = field(default_factory=list)


def parse_css_rgba(color_str: str) -> tuple[float, float, float, float] | None:
    """解析瀏覽器 getComputedStyle 回傳的 rgb()/rgba() 字串。"""
    if not color_str:
        return None
    stripped = color_str.strip().lower()
    if stripped == "transparent":
        return (0.0, 0.0, 0.0, 0.0)
    match = COLOR_RE.search(stripped)
    if not match:
        return None
    r = max(0.0, min(255.0, float(match.group(1))))
    g = max(0.0, min(255.0, float(match.group(2))))
    b = max(0.0, min(255.0, float(match.group(3))))
    alpha_raw = match.group(4)
    if alpha_raw is None:
        a = 1.0
    elif alpha_raw.endswith("%"):
        a = max(0.0, min(1.0, float(alpha_raw[:-1]) / 100.0))
    else:
        a = max(0.0, min(1.0, float(alpha_raw)))
    return (r, g, b, a)


def composite_rgba(
    fg: tuple[float, float, float, float],
    bg: tuple[float, float, float],
) -> tuple[float, float, float]:
    """依 Alpha 通道將前景色混合至不透明背景色。"""
    r, g, b, a = fg
    br, bg_c, bb = bg
    return (
        r * a + br * (1.0 - a),
        g * a + bg_c * (1.0 - a),
        b * a + bb * (1.0 - a),
    )


def _linearize_channel(channel_8bit: float) -> float:
    """依 WCAG 2.1 將 8-bit sRGB 色版轉為線性相對亮度分量。"""
    c = channel_8bit / 255.0
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(rgb: tuple[float, float, float]) -> float:
    """計算 WCAG 2.1 相對亮度 L（0.0 ~ 1.0）。"""
    r, g, b = rgb
    return (
        0.2126 * _linearize_channel(r)
        + 0.7152 * _linearize_channel(g)
        + 0.0722 * _linearize_channel(b)
    )


def wcag_contrast_ratio(
    fg_rgb: tuple[float, float, float],
    bg_rgb: tuple[float, float, float],
) -> float:
    """計算兩組不透明 RGB 色碼的 WCAG 2.1 對比度（1.0 ~ 21.0）。"""
    l1 = relative_luminance(fg_rgb)
    l2 = relative_luminance(bg_rgb)
    lighter = max(l1, l2)
    darker = min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def is_large_text(font_size_px: float, font_weight: str) -> bool:
    """判斷文字是否符合 WCAG 大字標準（>=24px，或粗體 >=18.66px）。"""
    weight_num = 400
    w = str(font_weight).strip().lower()
    if w == "bold":
        weight_num = 700
    elif w == "normal":
        weight_num = 400
    else:
        try:
            weight_num = int(float(w))
        except ValueError:
            weight_num = 400
    return font_size_px >= 24.0 or (weight_num >= 700 and font_size_px >= 18.66)


def resolve_effective_bg(bg_chain: list[str]) -> tuple[float, float, float]:
    """從元素本身一路往上層容器疊合半透明背景色，預設底色為白色。"""
    canvas: tuple[float, float, float] = (255.0, 255.0, 255.0)
    # 由最外層（接近 html/body）往內層（目標元素）逐層 Alpha 合成
    for color_str in reversed(bg_chain):
        parsed = parse_css_rgba(color_str)
        if parsed is None or parsed[3] <= 0.0:
            continue
        canvas = composite_rgba(parsed, canvas)
    return canvas


def _evaluate_contrast_samples(samples: list[dict[str, Any]]) -> tuple[int, list[dict[str, Any]]]:
    """計算瀏覽器回傳文字抽樣的 WCAG 對比度並回傳違規清單。"""
    violations: list[dict[str, Any]] = []
    checked = 0
    for item in samples:
        fg_parsed = parse_css_rgba(item.get("color", ""))
        if fg_parsed is None:
            continue
        bg_rgb = resolve_effective_bg(item.get("bgChain", []))
        fg_rgb = composite_rgba(fg_parsed, bg_rgb) if fg_parsed[3] < 1.0 else fg_parsed[:3]
        ratio = wcag_contrast_ratio(fg_rgb, bg_rgb)
        font_size = float(item.get("fontSize", 16.0))
        font_weight = str(item.get("fontWeight", "400"))
        large = is_large_text(font_size, font_weight)
        required = 3.0 if large else 4.5
        checked += 1
        if ratio < required:
            violations.append(
                {
                    "selector": item.get("selector", ""),
                    "text": item.get("text", ""),
                    "ratio": round(ratio, 2),
                    "required": required,
                    "fontSize": round(font_size, 1),
                    "fontWeight": font_weight,
                    "fg": f"rgb({int(fg_rgb[0])},{int(fg_rgb[1])},{int(fg_rgb[2])})",
                    "bg": f"rgb({int(bg_rgb[0])},{int(bg_rgb[1])},{int(bg_rgb[2])})",
                }
            )
    return checked, violations


_INSPECT_DOM_JS = """
() => {
  const describe = (el) => {
    if (!el || !el.tagName) return 'unknown';
    let s = el.tagName.toLowerCase();
    if (el.id) s += '#' + el.id;
    const cls = (typeof el.className === 'string' ? el.className : '')
      .trim().split(/\\s+/).filter(Boolean).slice(0, 2);
    if (cls.length) s += '.' + cls.join('.');
    return s;
  };

  const isVisible = (el) => {
    const style = window.getComputedStyle(el);
    if (style.display === 'none' || style.visibility === 'hidden' || parseFloat(style.opacity) === 0) {
      return false;
    }
    const rect = el.getBoundingClientRect();
    return rect.width > 0 && rect.height > 0;
  };

  // 1. 水平溢位檢測
  const innerWidth = window.innerWidth;
  const scrollWidth = document.documentElement.scrollWidth;
  const overflowOffenders = [];
  if (scrollWidth > innerWidth + 1) {
    const all = document.querySelectorAll('body *');
    for (const el of all) {
      if (!isVisible(el)) continue;
      const r = el.getBoundingClientRect();
      if (r.right > innerWidth + 1 || r.left < -1) {
        overflowOffenders.push({
          selector: describe(el),
          left: Math.round(r.left),
          right: Math.round(r.right),
          width: Math.round(r.width),
        });
        if (overflowOffenders.length >= 10) break;
      }
    }
  }

  // 2. 觸控目標 < 44px 檢測
  const interactiveSelector = 'a[href], button, input:not([type="hidden"]), select, textarea, [role="button"]';
  const smallTouchTargets = [];
  for (const el of document.querySelectorAll(interactiveSelector)) {
    if (!isVisible(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 44 || r.height < 44) {
      const label = (el.innerText || el.getAttribute('aria-label') || el.getAttribute('placeholder') || '').trim().slice(0, 32);
      smallTouchTargets.push({
        selector: describe(el),
        label,
        width: Math.round(r.width * 10) / 10,
        height: Math.round(r.height * 10) / 10,
      });
      if (smallTouchTargets.length >= 20) break;
    }
  }

  // 3. 文字對比度抽樣（取前 120 個可見文字容器）
  const contrastSamples = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null);
  const seenElements = new Set();
  let node;
  while ((node = walker.nextNode()) && contrastSamples.length < 120) {
    if (!node.nodeValue || !node.nodeValue.trim()) continue;
    const el = node.parentElement;
    if (!el || seenElements.has(el) || !isVisible(el)) continue;
    seenElements.add(el);
    const style = window.getComputedStyle(el);
    const bgChain = [];
    let cur = el;
    while (cur && cur.nodeType === 1) {
      bgChain.push(window.getComputedStyle(cur).backgroundColor);
      cur = cur.parentElement;
    }
    contrastSamples.push({
      selector: describe(el),
      text: node.nodeValue.trim().slice(0, 40),
      color: style.color,
      fontSize: parseFloat(style.fontSize) || 16,
      fontWeight: style.fontWeight || '400',
      bgChain,
    });
  }

  return {
    innerWidth,
    scrollWidth,
    overflowOffenders,
    smallTouchTargets,
    contrastSamples,
  };
}
"""

_READ_ACTIVE_FOCUS_JS = """
() => {
  const el = document.activeElement;
  if (!el || el === document.body || el === document.documentElement) {
    return null;
  }
  const s = window.getComputedStyle(el);
  let tag = el.tagName.toLowerCase();
  if (el.id) tag += '#' + el.id;
  const outlineW = parseFloat(s.outlineWidth) || 0;
  const hasOutline = s.outlineStyle !== 'none' && outlineW > 0;
  const hasShadow = s.boxShadow && s.boxShadow !== 'none';
  return {
    selector: tag,
    text: (el.innerText || el.getAttribute('aria-label') || '').trim().slice(0, 30),
    visibleFocus: Boolean(hasOutline || hasShadow),
    outline: `${s.outlineStyle} ${s.outlineWidth}`,
    boxShadow: s.boxShadow,
  };
}
"""


def _check_focus_styles(page: Any, max_tabs: int = 10) -> list[dict[str, Any]]:
    """模擬鍵盤 Tab 鍵並檢查前 N 個聚焦元素是否具可見 Focus 指示框。"""
    missing: list[dict[str, Any]] = []
    visited: set[str] = set()
    for _ in range(max_tabs):
        page.keyboard.press("Tab")
        info = page.evaluate(_READ_ACTIVE_FOCUS_JS)
        if not info:
            continue
        key = f"{info['selector']}|{info['text']}"
        if key in visited:
            continue
        visited.add(key)
        if not info["visibleFocus"]:
            missing.append(info)
    return missing


def run_browser_audit(
    target_url: str,
    widths: list[int],
    out_dir: Path,
    height: int = DEFAULT_HEIGHT,
    wait_ms: int = 300,
    take_screenshots: bool = True,
) -> list[ViewportAuditResult]:
    """使用 Playwright Chromium 巡檢指定網址於各視窗寬度的 UI 缺陷。"""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(
            "[錯誤] 未偵測到 Playwright 套件。\n"
            "請在目標專案的虛擬環境中執行以下指令後再重試：\n"
            "  pip install playwright\n"
            "  playwright install chromium\n"
            "若僅需驗證內建對比度與報表邏輯，可執行：py -3.13 scripts/audit_ui.py --self-test",
            file=sys.stderr,
        )
        raise SystemExit(2)

    out_dir.mkdir(parents=True, exist_ok=True)
    results: list[ViewportAuditResult] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        try:
            for width in widths:
                context = browser.new_context(viewport={"width": width, "height": height})
                page = context.new_page()
                console_errors: list[str] = []
                page_errors: list[str] = []
                failed_requests: list[str] = []

                page.on(
                    "console",
                    lambda msg, buf=console_errors: buf.append(msg.text)
                    if msg.type == "error"
                    else None,
                )
                page.on("pageerror", lambda err, buf=page_errors: buf.append(str(err)))
                page.on(
                    "response",
                    lambda resp, buf=failed_requests: buf.append(f"{resp.status} {resp.url}")
                    if resp.status >= 400
                    else None,
                )

                page.goto(target_url, wait_until="domcontentloaded")
                try:
                    page.wait_for_load_state("networkidle", timeout=8000)
                except Exception:
                    pass
                if wait_ms > 0:
                    page.wait_for_timeout(wait_ms)

                screenshot_rel: str | None = None
                if take_screenshots:
                    shot_path = out_dir / f"viewport_{width}px.png"
                    page.screenshot(path=str(shot_path), full_page=True)
                    screenshot_rel = shot_path.name

                dom_data = page.evaluate(_INSPECT_DOM_JS)
                checked, contrast_violations = _evaluate_contrast_samples(
                    dom_data.get("contrastSamples", [])
                )
                missing_focus = _check_focus_styles(page, max_tabs=10)

                inner_w = int(dom_data.get("innerWidth", width))
                scroll_w = int(dom_data.get("scrollWidth", width))

                results.append(
                    ViewportAuditResult(
                        width=width,
                        height=height,
                        screenshot_path=screenshot_rel,
                        scroll_width=scroll_w,
                        inner_width=inner_w,
                        overflow_px=max(0, scroll_w - inner_w),
                        overflow_offenders=dom_data.get("overflowOffenders", []),
                        small_touch_targets=dom_data.get("smallTouchTargets", []),
                        missing_focus_styles=missing_focus,
                        contrast_violations=contrast_violations,
                        contrast_checked=checked,
                        console_errors=console_errors,
                        page_errors=page_errors,
                        failed_requests=failed_requests,
                    )
                )
                context.close()
        finally:
            browser.close()

    return results


def summarize_issues(results: list[ViewportAuditResult]) -> dict[str, int]:
    """統計各類阻塞級與警告級缺陷數量。"""
    overflow_views = sum(1 for r in results if r.overflow_px > 0)
    mobile_small_targets = sum(
        len(r.small_touch_targets) for r in results if r.width <= 768
    )
    focus_gaps = sum(len(r.missing_focus_styles) for r in results)
    contrast_fails = sum(len(r.contrast_violations) for r in results)
    runtime_errors = sum(
        len(r.console_errors) + len(r.page_errors) + len(r.failed_requests)
        for r in results
    )
    return {
        "overflow_views": overflow_views,
        "mobile_small_targets": mobile_small_targets,
        "focus_gaps": focus_gaps,
        "contrast_fails": contrast_fails,
        "runtime_errors": runtime_errors,
        "blocking_total": overflow_views + runtime_errors + contrast_fails,
    }


def render_markdown_report(target: str, results: list[ViewportAuditResult]) -> str:
    """產出人類與 AI 皆易讀的 Markdown UI 巡檢報告。"""
    summary = summarize_issues(results)
    lines = [
        "# UI Multi-Viewport Audit Report",
        "",
        f"- **目標頁面**：`{target}`",
        f"- **檢查視窗**：{', '.join(str(r.width) + 'px' for r in results)}",
        f"- **水平溢位視窗數**：{summary['overflow_views']}",
        f"- **WCAG 對比度不足數**：{summary['contrast_fails']}",
        f"- **手機版觸控目標 `<44px` 數（<=768px）**：{summary['mobile_small_targets']}",
        f"- **缺少可見 Focus 樣式數**：{summary['focus_gaps']}",
        f"- **Console / Page / HTTP 錯誤數**：{summary['runtime_errors']}",
        "",
        "## 各寬度摘要",
        "",
        "| 寬度 | 水平溢位 | 觸控 `<44px` | Focus 缺失 | 對比違規 / 抽樣 | Runtime 錯誤 | 截圖 |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        rt = len(r.console_errors) + len(r.page_errors) + len(r.failed_requests)
        shot = r.screenshot_path or "(略過)"
        lines.append(
            f"| {r.width}px | {r.overflow_px}px | {len(r.small_touch_targets)} | "
            f"{len(r.missing_focus_styles)} | {len(r.contrast_violations)} / {r.contrast_checked} | "
            f"{rt} | {shot} |"
        )

    lines.append("")
    lines.append("## 詳細問題清單")
    for r in results:
        has_any = any(
            [
                r.overflow_offenders,
                r.small_touch_targets,
                r.missing_focus_styles,
                r.contrast_violations,
                r.console_errors,
                r.page_errors,
                r.failed_requests,
            ]
        )
        if not has_any:
            continue
        lines.append(f"\n### Viewport {r.width}px")
        if r.overflow_offenders:
            lines.append("- **水平溢位元兇**：")
            for o in r.overflow_offenders[:5]:
                lines.append(
                    f"  - `{o['selector']}` (left={o['left']}, right={o['right']}, width={o['width']})"
                )
        if r.contrast_violations:
            lines.append("- **WCAG 對比度不足**：")
            for c in r.contrast_violations[:8]:
                lines.append(
                    f"  - `{c['selector']}` 「{c['text']}」 對比 {c['ratio']}:1（需 ≥ {c['required']}:1，fg `{c['fg']}` / bg `{c['bg']}`）"
                )
        if r.small_touch_targets:
            lines.append("- **觸控目標小於 44×44px**：")
            for t in r.small_touch_targets[:8]:
                lines.append(
                    f"  - `{t['selector']}` {t['width']}×{t['height']}px 「{t['label']}」"
                )
        if r.missing_focus_styles:
            lines.append("- **Tab 聚焦缺少明顯外框或陰影**：")
            for f in r.missing_focus_styles[:8]:
                lines.append(f"  - `{f['selector']}` 「{f['text']}」 (outline: `{f['outline']}`)")
        for err in r.console_errors + r.page_errors + r.failed_requests:
            lines.append(f"- **Runtime / Network 錯誤**：`{err}`")

    return "\n".join(lines) + "\n"


def run_self_test() -> int:
    """無需 Playwright 的內建演算法自我測試。"""
    black_on_white = wcag_contrast_ratio((0, 0, 0), (255, 255, 255))
    assert abs(black_on_white - 21.0) < 0.05, f"黑底白字應約 21:1，實得 {black_on_white}"

    gray_on_white = wcag_contrast_ratio((115, 115, 115), (255, 255, 255))
    assert gray_on_white >= 4.5, f"#737373 於白底應 >=4.5:1，實得 {gray_on_white}"

    low_contrast = wcag_contrast_ratio((180, 180, 180), (255, 255, 255))
    assert low_contrast < 3.0, f"淺灰應低於 3:1，實得 {low_contrast}"

    eff_bg = resolve_effective_bg(["rgba(0, 0, 0, 0.5)", "rgb(255, 255, 255)"])
    assert all(abs(c - 127.5) < 0.5 for c in eff_bg), f"Alpha 疊合錯誤: {eff_bg}"

    checked, violations = _evaluate_contrast_samples(
        [
            {
                "selector": "p.bad",
                "text": "Low contrast",
                "color": "rgb(180, 180, 180)",
                "fontSize": 14,
                "fontWeight": "400",
                "bgChain": ["rgb(255, 255, 255)"],
            },
            {
                "selector": "p.good",
                "text": "Good contrast",
                "color": "rgb(23, 23, 23)",
                "fontSize": 16,
                "fontWeight": "400",
                "bgChain": ["rgb(250, 250, 250)"],
            },
        ]
    )
    assert checked == 2 and len(violations) == 1, "對比抽樣驗證失敗"

    sample_res = [ViewportAuditResult(width=375, height=900, scroll_width=375, inner_width=375)]
    md = render_markdown_report("self-test://ok", sample_res)
    assert "375px" in md and "UI Multi-Viewport Audit Report" in md

    print("audit_ui.py --self-test PASSED (WCAG 2.1 contrast, RGBA composite, report rendering)")
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """解析命令列參數。"""
    parser = argparse.ArgumentParser(
        description="Playwright 6 視窗寬度自動化 UI 缺陷巡檢器（截圖 / 溢位 / 觸控 / Focus / WCAG / Console）"
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--url", help="待檢查的本機或測試網頁 URL（例如 http://localhost:5173）")
    group.add_argument("--html", help="待檢查的靜態 HTML 檔案路徑（自動轉為 file:// URI）")
    parser.add_argument(
        "--widths",
        default=",".join(str(w) for w in DEFAULT_WIDTHS),
        help="以逗號分隔的檢查寬度清單（預設：375,480,768,1024,1280,1440）",
    )
    parser.add_argument(
        "--height",
        type=int,
        default=DEFAULT_HEIGHT,
        help=f"視窗高度像素（預設：{DEFAULT_HEIGHT}）",
    )
    parser.add_argument(
        "--out",
        default="ui_audit_report",
        help="輸出截圖與報告的目錄（預設：./ui_audit_report）",
    )
    parser.add_argument(
        "--wait-ms",
        type=int,
        default=300,
        help="頁面載入後額外等待的毫秒數（預設：300）",
    )
    parser.add_argument(
        "--no-screenshots",
        action="store_true",
        help="僅執行 DOM 與 WCAG 巡檢，不儲存 PNG 截圖",
    )
    parser.add_argument(
        "--no-fail",
        action="store_true",
        help="即使偵測到阻塞級缺陷亦回傳退出碼 0",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="執行免瀏覽器的內建演算法自我驗證",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """主進入點。"""
    args = parse_args(argv)
    if args.self_test:
        return run_self_test()

    if not args.url and not args.html:
        print("錯誤：請提供 --url <URL>、--html <HTML路徑> 或 --self-test。", file=sys.stderr)
        return 1

    if args.html:
        html_path = Path(args.html).expanduser().resolve()
        if not html_path.is_file():
            print(f"錯誤：找不到指定的 HTML 檔案：{html_path}", file=sys.stderr)
            return 1
        target = html_path.as_uri()
    else:
        target = args.url

    try:
        widths = [int(w.strip()) for w in args.widths.split(",") if w.strip()]
        if not widths or any(w <= 0 for w in widths):
            raise ValueError
    except ValueError:
        print(f"錯誤：--widths 格式無效：{args.widths}", file=sys.stderr)
        return 1

    out_dir = Path(args.out).expanduser().resolve()
    results = run_browser_audit(
        target_url=target,
        widths=widths,
        out_dir=out_dir,
        height=args.height,
        wait_ms=args.wait_ms,
        take_screenshots=not args.no_screenshots,
    )

    md_text = render_markdown_report(target, results)
    md_path = out_dir / "audit_report.md"
    json_path = out_dir / "audit_report.json"
    md_path.write_text(md_text, encoding="utf-8")
    json_path.write_text(
        json.dumps([asdict(r) for r in results], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    print(md_text)
    print(f"報告已寫入：{md_path}")
    print(f"JSON 數據：{json_path}")

    summary = summarize_issues(results)
    if summary["blocking_total"] > 0 and not args.no_fail:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
