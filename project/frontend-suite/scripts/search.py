#!/usr/bin/env python3
"""零依賴離線 BM25 UI/UX 設計知識檢索器（frontend-suite）。

使用 Python 3 標準函式庫讀取同技能資料夾下 `data/*.csv`，提供離線快速查詢：
- 194 種產業色票（colors.csv）
- 141 條 UX 準則（ux-guidelines.csv）
- 視覺風格、字體配對、圖表選型、Landing Page 架構、產品設計、圖示、動效、App 介面與 React 效能。
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Windows cp950 終端安全切換 UTF-8 輸出
if sys.stdout and sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
if sys.stderr and sys.stderr.encoding and sys.stderr.encoding.lower() != "utf-8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
TOKEN_RE = re.compile(r"[a-z0-9]+|[\u4e00-\u9fff]")
HEX_COLOR_RE = re.compile(r"#[0-9a-fA-F]{6}")
CJK_CHAR_RE = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff]")
ASCII_WORD_RE = re.compile(r"[A-Za-z0-9_]")

# 繁／簡中文與日文高頻產品、風格與 UI 搜尋別名（對齊上游並補齊台灣常用繁體詞彙）
QUERY_ALIASES: dict[str, str] = {
    # 繁體中文
    "管理後台": "admin dashboard panel saas",
    "後台管理": "admin dashboard panel saas",
    "分析儀表板": "analytics dashboard kpi metric",
    "數據分析": "analytics dashboard data metric",
    "資料分析": "analytics dashboard data metric",
    "儀表板": "dashboard analytics saas",
    "電子商務": "ecommerce store shopping retail",
    "電商": "ecommerce store shopping retail",
    "網店": "ecommerce store shopping retail",
    "網購": "ecommerce store shopping retail",
    "購物網站": "ecommerce store shopping retail",
    "商城": "ecommerce store shopping retail",
    "金融科技": "fintech finance banking",
    "金融": "fintech finance banking",
    "銀行": "banking fintech finance",
    "醫療": "healthcare medical clinic",
    "診所": "healthcare medical clinic",
    "醫院": "healthcare hospital medical",
    "線上教育": "education learning course",
    "線上課程": "education learning course",
    "教育": "education learning course",
    "人工智慧": "ai artificial intelligence chatbot",
    "聊天機器人": "ai chatbot automation",
    "社群媒體": "social media community app",
    "房地產": "real estate property housing",
    "房產": "real estate property housing",
    "旅遊": "travel tourism booking hotel",
    "飯店": "hotel hospitality booking",
    "旅館": "hotel hospitality booking",
    "餐飲": "restaurant food delivery menu",
    "餐廳": "restaurant food delivery menu",
    "外送": "restaurant food delivery order",
    "健身": "fitness gym workout health",
    "遊戲": "gaming esports game",
    "作品集": "portfolio personal showcase creative",
    "網路安全": "cybersecurity security",
    "資訊安全": "cybersecurity security",
    "資安": "cybersecurity security",
    "專案管理": "productivity project task workflow",
    "知識庫": "knowledge base documentation",
    "美容": "beauty spa salon wellness",
    "深色模式": "dark mode",
    "暗黑模式": "dark mode",
    "極簡": "minimalism clean",
    "玻璃擬態": "glassmorphism glass",
    "繁體中文": "chinese traditional",
    "正體中文": "chinese traditional",
    "簡體中文": "chinese simplified",
    # 簡體中文
    "管理后台": "admin dashboard panel saas",
    "后台管理": "admin dashboard panel saas",
    "分析仪表盘": "analytics dashboard kpi metric",
    "数据分析": "analytics dashboard data metric",
    "仪表盘": "dashboard analytics saas",
    "电子商务": "ecommerce store shopping retail",
    "电商": "ecommerce store shopping retail",
    "网店": "ecommerce store shopping retail",
    "银行": "banking fintech finance",
    "医疗": "healthcare medical clinic",
    "诊所": "healthcare medical clinic",
    "医院": "healthcare hospital medical",
    "在线教育": "education learning course",
    "人工智能": "ai artificial intelligence chatbot",
    "聊天机器人": "ai chatbot automation",
    "社交媒体": "social media community app",
    "房地产": "real estate property housing",
    "房产": "real estate property housing",
    "旅游": "travel tourism booking hotel",
    "酒店": "hotel hospitality booking",
    "餐饮": "restaurant food delivery menu",
    "餐厅": "restaurant food delivery menu",
    "外卖": "restaurant food delivery order",
    "游戏": "gaming esports game",
    "网络安全": "cybersecurity security",
    "项目管理": "productivity project task workflow",
    "知识库": "knowledge base documentation",
    "极简": "minimalism clean",
    "繁体中文": "chinese traditional",
    "简体中文": "chinese simplified",
    # 日文
    "ecサイト": "ecommerce store shopping retail",
    "ネットショップ": "ecommerce store shopping retail",
    "通販": "ecommerce store shopping retail",
    "分析ダッシュボード": "analytics dashboard kpi metric",
    "ダッシュボード": "dashboard analytics saas",
    "管理画面": "admin dashboard panel saas",
    "フィンテック": "fintech finance banking",
    "クリニック": "healthcare medical clinic",
    "ヘルスケア": "healthcare health medical app",
    "不動産": "real estate property housing",
    "旅行": "travel tourism booking hotel",
    "ホテル": "hotel hospitality booking",
    "レストラン": "restaurant food delivery menu",
    "飲食店": "restaurant food delivery menu",
    "フィットネス": "fitness gym workout health",
    "ゲーム": "gaming esports game",
    "ポートフォリオ": "portfolio personal showcase creative",
    "チャットボット": "ai chatbot automation",
    "ソーシャルメディア": "social media community app",
    "プロジェクト管理": "productivity project task workflow",
}


def _build_alias_rules() -> tuple[list[tuple[re.Pattern[str], str]], re.Pattern[str]]:
    """依詞長由長到短建立邊界感知別名替換規則與快速預檢正則。"""
    sorted_items = sorted(QUERY_ALIASES.items(), key=lambda item: len(item[0]), reverse=True)
    rules: list[tuple[re.Pattern[str], str]] = []
    patterns: list[str] = []
    for variant, canonical in sorted_items:
        if CJK_CHAR_RE.search(variant):
            left = r"(?<![A-Za-z0-9_])" if ASCII_WORD_RE.match(variant[0]) else ""
            right = r"(?![A-Za-z0-9_])" if ASCII_WORD_RE.match(variant[-1]) else ""
            pattern_str = f"{left}{re.escape(variant)}{right}"
            replacement = f" {canonical} "
        else:
            pattern_str = rf"(?<!\w){re.escape(variant)}(?!\w)"
            replacement = canonical
        rules.append((re.compile(pattern_str, re.IGNORECASE), replacement))
        patterns.append(pattern_str)
    candidate_re = re.compile("(?:" + "|".join(patterns) + ")", re.IGNORECASE)
    return rules, candidate_re


_ALIAS_RULES, _ALIAS_CANDIDATE_RE = _build_alias_rules()


def expand_query_aliases(query: str) -> str:
    """將繁／簡中文與日文高頻產品關鍵字展開為對應英文檢索詞。"""
    if not query or not _ALIAS_CANDIDATE_RE.search(query):
        return query
    expanded = query
    for pattern, replacement in _ALIAS_RULES:
        expanded = pattern.sub(replacement, expanded)
    return expanded


@dataclass(frozen=True)
class DomainSpec:
    """定義單一 CSV 領域的檔案位置、權重搜尋欄位與顯示欄位。"""

    file: str
    description: str
    search_cols: tuple[str, ...]
    output_cols: tuple[str, ...]
    auto_keywords: tuple[str, ...]


DOMAIN_CONFIG: dict[str, DomainSpec] = {
    "color": DomainSpec(
        file="colors.csv",
        description="194 種產業語意色票（Primary / Accent / Surface / Border / Destructive）",
        search_cols=("Product Type", "Notes"),
        output_cols=(
            "Product Type", "Primary", "On Primary", "Secondary", "Accent",
            "On Accent", "Background", "Foreground", "Card", "Muted",
            "Muted Foreground", "Border", "Destructive", "Ring", "Notes",
        ),
        auto_keywords=("color", "palette", "hex", "theme", "dark", "light", "色票", "配色", "色彩"),
    ),
    "ux": DomainSpec(
        file="ux-guidelines.csv",
        description="141 條網頁與跨平台 UX 準則（含 Do / Don't 與好壞程式範例）",
        search_cols=("Category", "Issue", "Platform", "Description"),
        output_cols=(
            "Category", "Issue", "Platform", "Severity", "Description",
            "Do", "Don't", "Code Example Good", "Code Example Bad",
        ),
        auto_keywords=(
            "ux", "accessibility", "a11y", "touch", "focus", "contrast",
            "form", "error", "loading", "empty", "navigation", "無障礙", "表單", "對比",
        ),
    ),
    "style": DomainSpec(
        file="styles.csv",
        description="89 種設計風格流派、特效關鍵字與適配場景",
        search_cols=("Style Category", "Type", "Keywords", "Best For", "AI Prompt Keywords"),
        output_cols=(
            "Style Category", "Type", "Keywords", "Primary Colors", "Secondary Colors",
            "Effects & Animation", "Best For", "Do Not Use For", "Performance",
            "Accessibility", "Preferred Mode", "Implementation Checklist",
        ),
        auto_keywords=("style", "minimal", "brutalism", "editorial", "bento", "glass", "風格", "極簡"),
    ),
    "typography": DomainSpec(
        file="typography.csv",
        description="74 組專業字體配對（含 Google Fonts URL 與 Tailwind 設定）",
        search_cols=("Font Pairing Name", "Category", "Mood/Style Keywords", "Best For", "Heading Font", "Body Font"),
        output_cols=(
            "Font Pairing Name", "Category", "Heading Font", "Body Font",
            "Mood/Style Keywords", "Best For", "Google Fonts URL", "Tailwind Config", "Notes",
        ),
        auto_keywords=("font", "typography", "serif", "sans", "mono", "pairing", "字體", "字型", "襯線"),
    ),
    "chart": DomainSpec(
        file="charts.csv",
        description="25 種數據型態與圖表選型、無障礙降級建議",
        search_cols=("Data Type", "Keywords", "Best Chart Type", "When to Use", "Accessibility Notes"),
        output_cols=(
            "Data Type", "Best Chart Type", "Secondary Options", "When to Use",
            "When NOT to Use", "Color Guidance", "Accessibility Grade",
            "A11y Fallback", "Library Recommendation",
        ),
        auto_keywords=("chart", "graph", "data", "viz", "kpi", "dashboard", "bar", "line", "圖表", "數據"),
    ),
    "landing": DomainSpec(
        file="landing.csv",
        description="34 種 Landing Page 區塊順序與轉換最佳化模式",
        search_cols=("Pattern Name", "Aliases", "Keywords", "Section Order", "Conversion Optimization"),
        output_cols=(
            "Pattern Name", "Keywords", "Section Order",
            "Primary CTA Placement", "Color Strategy", "Conversion Optimization",
        ),
        auto_keywords=("landing", "hero", "cta", "conversion", "funnel", "pricing", "首頁", "行銷頁"),
    ),
    "product": DomainSpec(
        file="products.csv",
        description="194 種產業產品類型推薦風格、版型與儀表板配置",
        search_cols=("Product Type", "Keywords", "Primary Style Recommendation", "Key Considerations"),
        output_cols=(
            "Product Type", "Primary Style Recommendation", "Secondary Styles",
            "Landing Page Pattern", "Dashboard Style (if applicable)",
            "Color Palette Focus", "Key Considerations",
        ),
        auto_keywords=("saas", "fintech", "ecommerce", "clinic", "healthcare", "analytics", "crm", "產品"),
    ),
    "icons": DomainSpec(
        file="icons.csv",
        description="105 個常用介面圖示與 Lucide / Heroicons 導入程式碼",
        search_cols=("Category", "Icon Name", "Keywords", "Best For", "Library"),
        output_cols=("Category", "Icon Name", "Library", "Import Code", "Usage", "Best For", "Semantic Role"),
        auto_keywords=("icon", "lucide", "svg", "arrow", "menu", "search", "圖示"),
    ),
    "motion": DomainSpec(
        file="motion.csv",
        description="20 組互動動效時長、緩動參數與效能指引",
        search_cols=("Category", "Intensity Tier", "Keywords", "Trigger"),
        output_cols=(
            "Category", "Intensity Tier", "Trigger", "Duration", "Easing",
            "Do", "Don't", "Performance Notes",
        ),
        auto_keywords=("motion", "animation", "transition", "hover", "easing", "動效", "動畫"),
    ),
    "app": DomainSpec(
        file="app-interface.csv",
        description="32 條應用程式介面（Operate）細節規範",
        search_cols=("Category", "Issue", "Keywords", "Platform", "Description"),
        output_cols=(
            "Category", "Issue", "Platform", "Severity", "Description",
            "Do", "Don't", "Code Example Good",
        ),
        auto_keywords=("sidebar", "topbar", "table", "modal", "drawer", "toast", "app", "後台", "側欄"),
    ),
    "react": DomainSpec(
        file="react-performance.csv",
        description="45 條 React 渲染效能、狀態管理與安全檢查項",
        search_cols=("Category", "Issue", "Keywords", "Description"),
        output_cols=(
            "Category", "Issue", "Severity", "Description",
            "Do", "Don't", "Code Example Good", "Code Example Bad",
        ),
        auto_keywords=("react", "rerender", "memo", "bundle", "hydration", "state", "effect", "效能"),
    ),
}


def tokenize(text: str) -> list[str]:
    """將查詢或文件字串切分為小寫英數單字與單漢字 Token。"""
    if not text:
        return []
    return TOKEN_RE.findall(text.lower())


class BM25Index:
    """輕量零依賴 Okapi BM25 檢索索引。"""

    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.docs: list[list[str]] = []
        self.rows: list[dict[str, str]] = []
        self.doc_freqs: Counter[str] = Counter()
        self.avgdl: float = 0.0

    def fit(self, rows: list[dict[str, str]], search_cols: tuple[str, ...]) -> None:
        """針對指定 CSV 欄位建立 BM25 詞頻與逆文件頻率。"""
        self.rows = rows
        self.docs = []
        self.doc_freqs = Counter()

        for row in rows:
            combined = " ".join(row.get(col, "") for col in search_cols)
            tokens = tokenize(combined)
            self.docs.append(tokens)
            for term in set(tokens):
                self.doc_freqs[term] += 1

        total_len = sum(len(d) for d in self.docs)
        self.avgdl = (total_len / len(self.docs)) if self.docs else 1.0

    def score_all(self, query: str) -> list[tuple[float, dict[str, str]]]:
        """計算查詢字串與所有資料列之 BM25 分數並由高至低排序。"""
        q_tokens = tokenize(expand_query_aliases(query))
        if not q_tokens or not self.docs:
            return []

        n_docs = len(self.docs)
        scored: list[tuple[float, dict[str, str]]] = []
        for tokens, row in zip(self.docs, self.rows):
            if not tokens:
                continue
            tf_map = Counter(tokens)
            dl = len(tokens)
            score = 0.0
            for term in q_tokens:
                df = self.doc_freqs.get(term, 0)
                if df == 0:
                    continue
                idf = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
                tf = tf_map.get(term, 0)
                if tf == 0:
                    continue
                denom = tf + self.k1 * (1.0 - self.b + self.b * (dl / self.avgdl))
                score += idf * ((tf * (self.k1 + 1.0)) / denom)
            if score > 0.0:
                scored.append((score, row))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        return scored


def detect_domain(query: str) -> str:
    """依據查詢關鍵字自動推斷最合適的領域，預設回傳 product。"""
    if HEX_COLOR_RE.fullmatch(query.strip()):
        return "color"
    expanded = expand_query_aliases(query)
    combined_lower = f"{query} {expanded}".lower()
    tokens = set(tokenize(combined_lower))
    best_domain = "product"
    best_hits = 0
    for name, spec in DOMAIN_CONFIG.items():
        hits = sum(1 for kw in spec.auto_keywords if kw in tokens or kw in combined_lower)
        if hits > best_hits:
            best_hits = hits
            best_domain = name
    return best_domain


class DataFileError(Exception):
    """必要資料檔缺失、無法讀取或為空時拋出。"""


def _exit_with_error(message: str, as_json: bool = False) -> int:
    """輸出明確錯誤訊息並回傳非零結束碼（不靜默降級）。"""
    if as_json:
        print(json.dumps({"error": message}, ensure_ascii=False, indent=2))
    print(f"錯誤：{message}", file=sys.stderr)
    return 1


def load_csv_rows(csv_path: Path) -> list[dict[str, str]]:
    """以 UTF-8 讀取指定 CSV 檔為字典清單，缺檔／讀取失敗／空檔皆拋出 DataFileError。"""
    if not csv_path.is_file():
        raise DataFileError(f"找不到必要資料檔：{csv_path}")
    try:
        with csv_path.open("r", encoding="utf-8", newline="") as fh:
            rows = list(csv.DictReader(fh))
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        raise DataFileError(f"無法讀取必要資料檔：{csv_path}（{exc}）") from exc
    if not rows:
        raise DataFileError(f"必要資料檔為空：{csv_path}")
    return rows


def search_domain(
    domain: str,
    query: str,
    max_results: int = 3,
    data_dir: Path = DATA_DIR,
) -> dict[str, Any]:
    """對單一領域執行 BM25 查詢並回傳精簡欄位結果。"""
    if domain not in DOMAIN_CONFIG:
        raise ValueError(f"未知領域：{domain}。可用領域：{', '.join(DOMAIN_CONFIG)}")

    spec = DOMAIN_CONFIG[domain]
    rows = load_csv_rows(data_dir / spec.file)

    ranked: list[tuple[float, dict[str, str]]] = []
    if domain == "color" and HEX_COLOR_RE.fullmatch(query.strip()):
        hex_value = query.strip().lower()
        color_cols = [col for col in spec.output_cols if col not in ("Product Type", "Notes")]
        exact_matches = [
            (100.0, row)
            for row in rows
            if any((row.get(col) or "").strip().lower() == hex_value for col in color_cols)
        ]
        ranked = exact_matches[:max_results]

    if not ranked:
        index = BM25Index()
        index.fit(rows, spec.search_cols)
        ranked = index.score_all(query)[:max_results]

    items: list[dict[str, Any]] = []
    for score, row in ranked:
        projected = {col: row[col] for col in spec.output_cols if row.get(col)}
        items.append({"score": round(score, 3), "data": projected})

    return {
        "domain": domain,
        "source_file": spec.file,
        "total_rows": len(rows),
        "query": query,
        "results": items,
    }


def format_markdown(payload: dict[str, Any], truncate_at: int = 280) -> str:
    """將檢索結果格式化為易於 Agent 與人閱讀的 Markdown 清單。"""
    lines = [
        f"## 離線設計檢索結果 — `{payload['domain']}` ({payload['source_file']}, 共 {payload['total_rows']} 筆)",
        f"- **查詢關鍵字**：`{payload['query']}`",
    ]
    results = payload["results"]
    if not results:
        lines.append("- （無符合結果，請換用較精簡英文關鍵字或改用 `--domain all`）")
        return "\n".join(lines)

    for idx, item in enumerate(results, start=1):
        lines.append(f"\n### #{idx} (BM25 score: {item['score']})")
        for k, v in item["data"].items():
            val = str(v).replace("\n", " ").strip()
            if len(val) > truncate_at:
                val = val[:truncate_at] + "..."
            lines.append(f"- **{k}**：{val}")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """解析命令列參數。"""
    parser = argparse.ArgumentParser(
        description="零依賴離線 BM25 UI/UX 設計知識庫檢索器（支援 11 種設計與工程領域）"
    )
    parser.add_argument("query", nargs="?", help="搜尋關鍵字（建議使用英文關鍵字效果最佳）")
    parser.add_argument(
        "--domain",
        default="auto",
        help="指定領域名稱、auto（自動推斷）或 all（跨領域搜尋）",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=3,
        help="每個領域最多回傳筆數（預設：3）",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="以 JSON 格式輸出完整結構化結果",
    )
    parser.add_argument(
        "--list-domains",
        action="store_true",
        help="列出所有支援的設計檢索領域與資料筆數",
    )
    args = parser.parse_args(argv)
    if args.max_results <= 0:
        parser.error("--max-results 必須為正整數")
    if args.list_domains and args.query:
        parser.error("--list-domains 不可與搜尋關鍵字同時使用")
    return args


def main(argv: list[str] | None = None) -> int:
    """主進入點。"""
    args = parse_args(argv)

    if args.list_domains:
        try:
            lines: list[str] = ["可用的離線設計檢索領域："]
            for name, spec in DOMAIN_CONFIG.items():
                rows = load_csv_rows(DATA_DIR / spec.file)
                lines.append(f"  - {name:<11} ({len(rows):>3} 筆) | {spec.description}")
        except DataFileError as exc:
            return _exit_with_error(str(exc), args.json)
        print("\n".join(lines))
        return 0

    if not args.query:
        return _exit_with_error("請提供搜尋關鍵字，或使用 --list-domains 查看可用領域。", args.json)

    if args.domain == "all":
        all_payloads: list[dict[str, Any]] = []
        try:
            for name in DOMAIN_CONFIG:
                res = search_domain(name, args.query, max_results=args.max_results, data_dir=DATA_DIR)
                if res["results"]:
                    all_payloads.append(res)
        except DataFileError as exc:
            return _exit_with_error(str(exc), args.json)
        if args.json:
            print(json.dumps(all_payloads, ensure_ascii=False, indent=2))
        else:
            for p in all_payloads:
                print(format_markdown(p))
                print()
        return 0

    target_domain = detect_domain(args.query) if args.domain == "auto" else args.domain
    try:
        payload = search_domain(target_domain, args.query, max_results=args.max_results, data_dir=DATA_DIR)
    except (ValueError, DataFileError) as exc:
        return _exit_with_error(str(exc), args.json)

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(format_markdown(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
