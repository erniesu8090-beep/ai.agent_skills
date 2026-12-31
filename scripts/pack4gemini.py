#!/usr/bin/env python3
"""Gemini App 技能自選打包小工具（upload2gemini）。

預設開啟 tkinter 中文勾選視窗；若無桌面環境則自動退回終端編號選單。
底層統一呼叫 project/skill-creator/scripts/package_skill.py --gemini，
沿用嚴格驗證、白名單過濾、UTC 時間戳與 .geminiignore 規則。
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import tkinter as tk

REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = REPO_ROOT / "upload2gemini"
PACKAGER_SCRIPT = REPO_ROOT / ".agents" / "skills" / "skill-creator" / "scripts" / "package_skill.py"


@dataclass(frozen=True)
class SkillInfo:
    """單一技能的基本資訊。"""

    name: str
    category: str  # "global" 或 "project"
    path: Path
    description: str
    has_geminiignore: bool

    @property
    def zip_path(self) -> Path:
        return OUTPUT_DIR / f"{self.name}_gemini.zip"


def _parse_frontmatter(skill_md: Path) -> tuple[str, str]:
    """簡易解析 SKILL.md 的 YAML frontmatter（僅取 name 與 description）。"""
    try:
        text = skill_md.read_text(encoding="utf-8")
    except OSError:
        return skill_md.parent.name, ""

    match = re.match(r"^---\s*\r?\n(.*?)\r?\n---", text, flags=re.DOTALL)
    if not match:
        return skill_md.parent.name, ""

    name = skill_md.parent.name
    desc = ""
    for line in match.group(1).splitlines():
        stripped = line.strip()
        if stripped.startswith("name:"):
            val = stripped.split(":", 1)[1].strip().strip('"').strip("'")
            if val:
                name = val
        elif stripped.startswith("description:"):
            val = stripped.split(":", 1)[1].strip().strip('"').strip("'")
            if val and val not in {"|", ">", "|-", ">-"}:
                desc = val
    return name, desc


def _short_desc(desc: str, limit: int = 80) -> str:
    """截短描述文字供介面副標顯示。"""
    cleaned = " ".join(desc.split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 1] + "…"


def discover_skills(repo_root: Path = REPO_ROOT) -> list[SkillInfo]:
    """掃描 global/ 與 project/ 底下所有含 SKILL.md 的技能資料夾。"""
    skills: list[SkillInfo] = []
    for category in ("global", "project"):
        base_dir = repo_root / category
        if not base_dir.is_dir():
            continue
        for child in sorted(base_dir.iterdir(), key=lambda p: p.name.lower()):
            if not child.is_dir():
                continue
            skill_md = child / "SKILL.md"
            if not skill_md.is_file():
                continue
            parsed_name, desc = _parse_frontmatter(skill_md)
            # 仍以資料夾名稱為主識別，確保與 package_skill.py 輸出檔名一致
            display_name = child.name or parsed_name
            skills.append(
                SkillInfo(
                    name=display_name,
                    category=category,
                    path=child,
                    description=_short_desc(desc),
                    has_geminiignore=(child / ".geminiignore").is_file(),
                )
            )
    return skills


def run_packager(skill: SkillInfo, output_dir: Path = OUTPUT_DIR) -> tuple[bool, str]:
    """呼叫既有 package_skill.py --gemini 打包單一技能。"""
    if not PACKAGER_SCRIPT.is_file():
        return False, f"[ERROR] 找不到打包腳本：{PACKAGER_SCRIPT}"

    output_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable,
        "-X",
        "utf8",
        str(PACKAGER_SCRIPT),
        str(skill.path),
        str(output_dir),
        "--gemini",
    ]
    env = {
        **os.environ,
        "PYTHONUTF8": "1",
        "PYTHONIOENCODING": "utf-8",
    }
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            creationflags=creationflags,
            check=False,
        )
    except OSError as exc:
        return False, f"[ERROR] 執行打包腳本失敗（{skill.name}）：{exc}"

    parts: list[str] = []
    if proc.stdout.strip():
        parts.append(proc.stdout.strip())
    if proc.stderr.strip():
        parts.append(proc.stderr.strip())
    output = "\n".join(parts).strip()
    return proc.returncode == 0, output


def open_folder(folder: Path) -> None:
    """跨平台開啟輸出資料夾。"""
    folder.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        startfile = getattr(os, "startfile", None)
        if startfile is not None:
            startfile(str(folder))
            return
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(folder)])
        return
    subprocess.Popen(["xdg-open", str(folder)])


def _print_skill_list(skills: list[SkillInfo]) -> None:
    """於終端列印技能清單。"""
    if not skills:
        print("找不到任何技能（global/ 與 project/ 下皆無含 SKILL.md 的資料夾）。")
        return

    print(f"輸出資料夾：{OUTPUT_DIR}")
    print("-" * 72)
    for idx, skill in enumerate(skills, start=1):
        tags: list[str] = []
        if skill.has_geminiignore:
            tags.append(".geminiignore")
        if skill.zip_path.is_file():
            tags.append("已打包")
        tag_text = f" [{', '.join(tags)}]" if tags else ""
        print(f"{idx:>2}. [{skill.category:<7}] {skill.name}{tag_text}")
        if skill.description:
            print(f"    {skill.description}")


def _package_batch_cli(selected: list[SkillInfo]) -> int:
    """於終端批次打包選定技能。"""
    if not selected:
        print("未選擇任何技能。")
        return 0

    ok_count = 0
    fail_count = 0
    print(f"\n開始打包 {len(selected)} 個技能至 {OUTPUT_DIR} ...\n")
    for skill in selected:
        print(f"=== {skill.category}/{skill.name} ===")
        success, output = run_packager(skill, OUTPUT_DIR)
        if output:
            print(output)
        if success:
            ok_count += 1
        else:
            fail_count += 1
        print()

    print(f"完成：成功 {ok_count} 個，失敗 {fail_count} 個。")
    return 0 if fail_count == 0 else 1


def _parse_indices(raw: str, total: int) -> list[int] | None:
    """解析終端輸入的編號字串（支援逗號、空白與範圍如 1-3）。"""
    cleaned = raw.strip().lower()
    if cleaned == "all":
        return list(range(1, total + 1))

    result: list[int] = []
    seen: set[int] = set()
    for token in re.split(r"[,\s]+", cleaned):
        if not token:
            continue
        if "-" in token:
            bounds = token.split("-", 1)
            if not (bounds[0].isdigit() and bounds[1].isdigit()):
                return None
            start, end = int(bounds[0]), int(bounds[1])
            if start > end or start < 1 or end > total:
                return None
            for num in range(start, end + 1):
                if num not in seen:
                    seen.add(num)
                    result.append(num)
        elif token.isdigit():
            num = int(token)
            if num < 1 or num > total:
                return None
            if num not in seen:
                seen.add(num)
                result.append(num)
        else:
            return None
    return result


def run_cli_interactive(skills: list[SkillInfo]) -> int:
    """互動式終端編號選單（無 GUI 時的備援模式）。"""
    print("=== Gemini App 技能自選打包工具（終端模式） ===")
    _print_skill_list(skills)
    if not skills:
        return 1

    print("\n輸入要打包的編號（例：1,3,5 或 2-4；輸入 all 全選；q 離開）：")
    while True:
        try:
            raw = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n已取消。")
            return 0
        if not raw or raw.lower() in {"q", "quit", "exit"}:
            print("已離開。")
            return 0
        indices = _parse_indices(raw, len(skills))
        if indices is None or not indices:
            print("輸入格式不正確，請重新輸入編號（例如 1,3 或 all）或 q 離開。")
            continue
        selected = [skills[i - 1] for i in indices]
        return _package_batch_cli(selected)


def _enable_windows_dpi_awareness() -> None:
    """在 Windows 啟用高 DPI 感知，避免 tkinter 視窗與文字被系統拉伸模糊。"""
    if sys.platform != "win32":
        return
    import ctypes

    windll = getattr(ctypes, "windll", None)
    if windll is None:
        return
    try:
        shcore = getattr(windll, "shcore", None)
        if shcore is not None:
            shcore.SetProcessDpiAwareness(1)
            return
    except (AttributeError, OSError):
        pass
    try:
        user32 = getattr(windll, "user32", None)
        if user32 is not None:
            user32.SetProcessDPIAware()
    except (AttributeError, OSError):
        pass


# Graphite 中性灰階色票（對齊 frontend-suite Operate 模式，單一強調色）
THEMES: dict[str, dict[str, str]] = {
    "light": {
        "page_bg": "#fafafa",
        "header_bg": "#ffffff",
        "card_bg": "#ffffff",
        "raised_bg": "#f4f4f5",
        "hover_bg": "#f4f4f5",
        "selected_bg": "#eff6ff",
        "selected_border": "#93c5fd",
        "hairline": "#e4e4e7",
        "text_primary": "#171717",
        "text_secondary": "#525252",
        "text_muted": "#737373",
        "accent": "#2563eb",
        "accent_hover": "#1d4ed8",
        "accent_fg": "#ffffff",
        "disabled_bg": "#e4e4e7",
        "disabled_fg": "#a1a1aa",
        "positive_bg": "#dcfce7",
        "positive_fg": "#15803d",
        "negative_bg": "#fee2e2",
        "negative_fg": "#b91c1c",
        "badge_bg": "#f4f4f5",
        "badge_fg": "#525252",
        "log_bg": "#f4f4f5",
        "log_fg": "#27272a",
    },
    "dark": {
        "page_bg": "#141415",
        "header_bg": "#19191b",
        "card_bg": "#19191b",
        "raised_bg": "#232325",
        "hover_bg": "#232325",
        "selected_bg": "#172554",
        "selected_border": "#3b82f6",
        "hairline": "#2c2c2f",
        "text_primary": "#ededed",
        "text_secondary": "#a1a1a6",
        "text_muted": "#85858b",
        "accent": "#2563eb",
        "accent_hover": "#1d4ed8",
        "accent_fg": "#ffffff",
        "disabled_bg": "#27272a",
        "disabled_fg": "#71717a",
        "positive_bg": "#14532d",
        "positive_fg": "#4cc38a",
        "negative_bg": "#450a0a",
        "negative_fg": "#f87171",
        "badge_bg": "#27272a",
        "badge_fg": "#a1a1a6",
        "log_bg": "#0f0f10",
        "log_fg": "#d4d4d8",
    },
}

FILTER_OPTIONS: tuple[tuple[str, str], ...] = (
    ("all", "全部"),
    ("global", "全域"),
    ("project", "專案"),
    ("unpacked", "尚未打包"),
)

SEARCH_PLACEHOLDER = "搜尋技能名稱或說明… (Ctrl+F)"


class PackagerApp:
    """Gemini App 技能自選打包工具（Operate 模式 Graphite App Shell）。"""

    def __init__(self, root: tk.Tk) -> None:
        import tkinter as tk
        from tkinter import ttk

        self._tk = tk
        self._ttk = ttk
        self.root = root

        self.theme_name = "light"
        self.filter_key = "all"
        self.is_running = False
        self.log_expanded = False
        self.search_has_placeholder = True
        self.collapsed_groups: set[str] = set()

        self.skills_all: list[SkillInfo] = []
        self.visible_skills: list[SkillInfo] = []
        self.selected_names: set[str] = set()
        self.row_widgets: dict[str, dict[str, Any]] = {}
        self.group_headers: list[tk.Label] = []
        self.group_count_labels: dict[str, tk.Label] = {}
        self.wrap_labels: list[tk.Label] = []

        self._init_window()
        self._init_fonts()
        self._init_ttk_style()
        self._build_layout()
        self._bind_shortcuts()

        self.apply_theme(self.theme_name)
        self.refresh_skills(preserve_selection=False)

    def _palette(self) -> dict[str, str]:
        return THEMES[self.theme_name]

    def _init_window(self) -> None:
        self.root.title("Gemini App 技能打包工具 (upload2gemini)")
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        win_w = max(880, min(1080, int(screen_w * 0.62)))
        win_h = max(680, min(860, int(screen_h * 0.80)))
        pos_x = max(0, (screen_w - win_w) // 2)
        pos_y = max(0, (screen_h - win_h) // 2)
        self.root.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
        self.root.minsize(760, 560)

    def _init_fonts(self) -> None:
        if sys.platform == "win32":
            family = "Microsoft JhengHei UI"
            mono = "Consolas"
        else:
            family = "TkDefaultFont"
            mono = "TkFixedFont"
        self.font_title = (family, 13, "bold")
        self.font_body = (family, 10)
        self.font_body_bold = (family, 10, "bold")
        self.font_secondary = (family, 9)
        self.font_secondary_bold = (family, 9, "bold")
        self.font_meta = (family, 8)
        self.font_meta_bold = (family, 8, "bold")
        self.font_mono = (mono, 9)

    def _init_ttk_style(self) -> None:
        self.style = self._ttk.Style(self.root)
        try:
            self.style.theme_use("clam")
        except self._tk.TclError:
            pass

    def _make_flat_button(
        self,
        parent: tk.Misc,
        text: str,
        command: Callable[[], Any],
        *,
        font: tuple[Any, ...] | None = None,
        padx: int = 12,
        pady: int = 6,
    ) -> tk.Button:
        tk = self._tk
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            font=font or self.font_secondary,
            relief="flat",
            bd=0,
            highlightthickness=1,
            padx=padx,
            pady=pady,
            cursor="hand2",
            takefocus=1,
        )
        return btn

    def _build_layout(self) -> None:
        tk = self._tk
        ttk = self._ttk

        # 1. 頂欄（Topbar）
        self.topbar = tk.Frame(self.root, padx=16, pady=12)
        self.topbar.pack(fill="x")

        title_col = tk.Frame(self.topbar)
        title_col.pack(side="left", fill="x", expand=True)
        self.title_col = title_col

        self.lbl_title = tk.Label(
            title_col,
            text="Gemini App 技能打包",
            font=self.font_title,
            anchor="w",
        )
        self.lbl_title.pack(anchor="w")

        self.lbl_stats = tk.Label(
            title_col,
            text="",
            font=self.font_secondary,
            anchor="w",
        )
        self.lbl_stats.pack(anchor="w", pady=(2, 0))

        top_actions = tk.Frame(self.topbar)
        top_actions.pack(side="right")
        self.top_actions = top_actions

        self.btn_theme = self._make_flat_button(
            top_actions,
            "深色模式",
            self.toggle_theme,
            padx=12,
            pady=6,
        )
        self.btn_theme.pack(side="left", padx=(0, 8))

        self.btn_refresh = self._make_flat_button(
            top_actions,
            "重新整理 (F5)",
            lambda: self.refresh_skills(preserve_selection=True),
            padx=12,
            pady=6,
        )
        self.btn_refresh.pack(side="left")

        self.topbar_rule = tk.Frame(self.root, height=1)
        self.topbar_rule.pack(fill="x")

        # 2. 搜尋與篩選列（Filter Bar）
        self.filter_bar = tk.Frame(self.root, padx=16, pady=12)
        self.filter_bar.pack(fill="x")

        self.search_box = tk.Frame(self.filter_bar, highlightthickness=1, padx=8, pady=4)
        self.search_box.pack(side="left", fill="x", expand=True, padx=(0, 12))

        self.search_var = tk.StringVar(value="")
        self.search_entry = tk.Entry(
            self.search_box,
            textvariable=self.search_var,
            font=self.font_secondary,
            relief="flat",
            bd=0,
            highlightthickness=0,
        )
        self.search_entry.pack(side="left", fill="x", expand=True)
        self.search_entry.insert(0, SEARCH_PLACEHOLDER)
        self.search_entry.bind("<FocusIn>", self._on_search_focus_in)
        self.search_entry.bind("<FocusOut>", self._on_search_focus_out)
        self.search_entry.bind("<KeyRelease>", self._on_search_changed)

        self.btn_clear_search = tk.Label(
            self.search_box,
            text="×",
            font=self.font_body_bold,
            cursor="hand2",
            padx=4,
        )
        self.btn_clear_search.bind("<Button-1>", lambda _e: self.clear_search())

        self.segment_frame = tk.Frame(self.filter_bar, highlightthickness=1)
        self.segment_frame.pack(side="left", padx=(0, 12))

        self.filter_buttons: dict[str, tk.Button] = {}
        for key, label in FILTER_OPTIONS:
            btn = tk.Button(
                self.segment_frame,
                text=label,
                command=lambda k=key: self.set_filter(k),
                font=self.font_secondary,
                relief="flat",
                bd=0,
                highlightthickness=0,
                padx=12,
                pady=5,
                cursor="hand2",
            )
            btn.pack(side="left")
            self.filter_buttons[key] = btn

        self.btn_select_all = self._make_flat_button(
            self.filter_bar,
            "全選目前",
            self.select_visible,
            padx=10,
            pady=5,
        )
        self.btn_select_all.pack(side="left", padx=(0, 6))

        self.btn_clear_sel = self._make_flat_button(
            self.filter_bar,
            "清除勾選",
            self.clear_selection,
            padx=10,
            pady=5,
        )
        self.btn_clear_sel.pack(side="left")

        # 3. 主技能卡片清單（Scrollable List）
        self.list_container = tk.Frame(self.root, padx=16, pady=0)
        self.list_container.pack(fill="both", expand=True)

        self.list_border = tk.Frame(self.list_container, highlightthickness=1)
        self.list_border.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(self.list_border, highlightthickness=0, bd=0)
        self.list_scroll = ttk.Scrollbar(
            self.list_border,
            orient="vertical",
            command=self.canvas.yview,
            style="App.Vertical.TScrollbar",
        )
        self.scroll_inner = tk.Frame(self.canvas, padx=12, pady=8)

        self.scroll_inner.bind("<Configure>", self._on_scroll_inner_configure)
        self.canvas_window = self.canvas.create_window(
            (0, 0),
            window=self.scroll_inner,
            anchor="nw",
        )
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.configure(yscrollcommand=self.list_scroll.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.list_scroll.pack(side="right", fill="y")

        # 4. 可收合執行日誌抽屜（Collapsible Log）
        self.log_section = tk.Frame(self.root, padx=16, pady=8)
        self.log_section.pack(fill="x")

        self.log_box = tk.Frame(self.log_section, highlightthickness=1)
        self.log_box.pack(fill="x")

        self.log_header = tk.Frame(self.log_box, padx=12, pady=6, cursor="hand2")
        self.log_header.pack(fill="x")

        self.lbl_log_toggle = tk.Label(
            self.log_header,
            text="▸ 執行日誌",
            font=self.font_secondary_bold,
            anchor="w",
            cursor="hand2",
        )
        self.lbl_log_toggle.pack(side="left")

        self.lbl_log_summary = tk.Label(
            self.log_header,
            text="尚未執行打包",
            font=self.font_meta,
            anchor="e",
            cursor="hand2",
        )
        self.lbl_log_summary.pack(side="right")

        for widget in (self.log_header, self.lbl_log_toggle, self.lbl_log_summary):
            widget.bind("<Button-1>", lambda _e: self.toggle_log())

        self.log_body = tk.Frame(self.log_box)
        self.log_text = tk.Text(
            self.log_body,
            height=8,
            wrap="word",
            state="disabled",
            font=self.font_mono,
            relief="flat",
            bd=0,
            highlightthickness=0,
            padx=12,
            pady=8,
        )
        self.log_scroll = ttk.Scrollbar(
            self.log_body,
            orient="vertical",
            command=self.log_text.yview,
            style="App.Vertical.TScrollbar",
        )
        self.log_text.configure(yscrollcommand=self.log_scroll.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        self.log_scroll.pack(side="right", fill="y")

        # 5. 底部固定動作列（Action Bar）
        self.footer_rule = tk.Frame(self.root, height=1)
        self.footer_rule.pack(fill="x")

        self.footer = tk.Frame(self.root, padx=16, pady=12)
        self.footer.pack(fill="x")

        status_col = tk.Frame(self.footer)
        status_col.pack(side="left", fill="x", expand=True, padx=(0, 16))
        self.status_col = status_col

        self.lbl_status = tk.Label(
            status_col,
            text="請勾選要上傳到 Gemini App 的技能。",
            font=self.font_secondary,
            anchor="w",
        )
        self.lbl_status.pack(anchor="w")

        self.progress = ttk.Progressbar(
            status_col,
            orient="horizontal",
            mode="determinate",
            style="Accent.Horizontal.TProgressbar",
        )
        self._progress_visible = False

        footer_actions = tk.Frame(self.footer)
        footer_actions.pack(side="right")
        self.footer_actions = footer_actions

        self.btn_open = self._make_flat_button(
            footer_actions,
            "開啟輸出資料夾",
            lambda: open_folder(OUTPUT_DIR),
            padx=14,
            pady=8,
        )
        self.btn_open.pack(side="left", padx=(0, 8))

        self.btn_pack = self._make_flat_button(
            footer_actions,
            "打包已選技能",
            self.start_pack,
            font=self.font_secondary_bold,
            padx=16,
            pady=8,
        )
        self.btn_pack.pack(side="left")

        # 滾輪保護：依據滑鼠所在元件決定捲動清單或日誌
        self.root.bind_all("<MouseWheel>", self._on_mousewheel)
        self.root.bind_all("<Button-4>", self._on_mousewheel_linux)
        self.root.bind_all("<Button-5>", self._on_mousewheel_linux)

        # 按鈕 hover 微回饋
        self.btn_pack.bind("<Enter>", lambda _e: self._on_pack_hover(True))
        self.btn_pack.bind("<Leave>", lambda _e: self._on_pack_hover(False))

        self.append_log("準備就緒。請勾選技能後點擊「打包已選技能」。", "muted")

    def _bind_shortcuts(self) -> None:
        self.root.bind("<Control-f>", self._shortcut_search)
        self.root.bind("<Control-F>", self._shortcut_search)
        self.root.bind("<Control-a>", self._shortcut_select_all)
        self.root.bind("<Control-A>", self._shortcut_select_all)
        self.root.bind("<F5>", lambda _e: self.refresh_skills(preserve_selection=True))

    def _shortcut_search(self, _event: object) -> str:
        self.search_entry.focus_set()
        if not self.search_has_placeholder:
            self.search_entry.selection_range(0, "end")
        return "break"

    def _shortcut_select_all(self, _event: object) -> str | None:
        if self.root.focus_get() is self.search_entry:
            return None
        if not self.is_running:
            self.select_visible()
        return "break"

    def _on_scroll_inner_configure(self, _event: object) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event: object) -> None:
        width = getattr(event, "width", 0)
        if width <= 0:
            return
        self.canvas.itemconfigure(self.canvas_window, width=width)
        wrap_w = max(280, width - 96)
        for lbl in self.wrap_labels:
            if lbl.winfo_exists():
                lbl.configure(wraplength=wrap_w)

    def _is_inside_widget(self, widget: object, ancestor: object) -> bool:
        curr: object = widget
        while curr is not None:
            if curr is ancestor:
                return True
            curr = getattr(curr, "master", None)
        return False

    def _on_mousewheel(self, event: object) -> None:
        x_root = getattr(event, "x_root", None)
        y_root = getattr(event, "y_root", None)
        delta = getattr(event, "delta", 0)
        if x_root is None or y_root is None:
            return
        target = self.root.winfo_containing(x_root, y_root)
        if self.log_expanded and target is not None and self._is_inside_widget(target, self.log_text):
            return
        if target is not None and self._is_inside_widget(target, self.list_border):
            step = -1 * delta if sys.platform == "darwin" else int(-1 * (delta / 120))
            if step == 0:
                step = -1 if delta > 0 else 1
            self.canvas.yview_scroll(step, "units")

    def _on_mousewheel_linux(self, event: object) -> None:
        x_root = getattr(event, "x_root", None)
        y_root = getattr(event, "y_root", None)
        num = getattr(event, "num", 0)
        if x_root is None or y_root is None:
            return
        target = self.root.winfo_containing(x_root, y_root)
        if self.log_expanded and target is not None and self._is_inside_widget(target, self.log_text):
            return
        if target is not None and self._is_inside_widget(target, self.list_border):
            self.canvas.yview_scroll(-1 if num == 4 else 1, "units")

    def _on_search_focus_in(self, _event: object) -> None:
        if self.search_has_placeholder:
            self.search_has_placeholder = False
            self.search_entry.delete(0, "end")
            self.search_entry.configure(fg=self._palette()["text_primary"])

    def _on_search_focus_out(self, _event: object) -> None:
        if not self.search_var.get().strip():
            self.search_has_placeholder = True
            self.search_entry.delete(0, "end")
            self.search_entry.insert(0, SEARCH_PLACEHOLDER)
            self.search_entry.configure(fg=self._palette()["text_muted"])
            self.btn_clear_search.pack_forget()

    def _on_search_changed(self, _event: object) -> None:
        if self.search_has_placeholder:
            return
        if self.search_var.get():
            self.btn_clear_search.pack(side="right")
        else:
            self.btn_clear_search.pack_forget()
        self.render_list()

    def clear_search(self) -> None:
        self.search_has_placeholder = True
        self.search_var.set("")
        self.search_entry.delete(0, "end")
        self.search_entry.insert(0, SEARCH_PLACEHOLDER)
        self.search_entry.configure(fg=self._palette()["text_muted"])
        self.btn_clear_search.pack_forget()
        self.root.focus_set()
        self.render_list()

    def _current_query(self) -> str:
        if self.search_has_placeholder:
            return ""
        return self.search_var.get().strip().lower()

    def set_theme(self, mode: str) -> None:
        if mode not in THEMES:
            return
        self.theme_name = mode
        self.apply_theme(mode)

    def toggle_theme(self) -> None:
        self.set_theme("dark" if self.theme_name == "light" else "light")

    def set_filter(self, key: str) -> None:
        if key not in {k for k, _ in FILTER_OPTIONS}:
            return
        self.filter_key = key
        self._style_filter_buttons()
        self.render_list()

    def reset_filters(self) -> None:
        self.filter_key = "all"
        self.clear_search()
        self._style_filter_buttons()
        self.render_list()

    def toggle_group(self, category: str) -> None:
        if category in self.collapsed_groups:
            self.collapsed_groups.remove(category)
        else:
            self.collapsed_groups.add(category)
        self.render_list()

    def toggle_log(self, expand: bool | None = None) -> None:
        target = (not self.log_expanded) if expand is None else expand
        self.log_expanded = target
        if target:
            self.log_body.pack(fill="x")
            self.lbl_log_toggle.configure(text="▾ 執行日誌")
        else:
            self.log_body.pack_forget()
            self.lbl_log_toggle.configure(text="▸ 執行日誌")

    def _style_ttk(self, p: dict[str, str]) -> None:
        self.style.configure(
            "App.Vertical.TScrollbar",
            background=p["hairline"],
            troughcolor=p["card_bg"],
            bordercolor=p["card_bg"],
            arrowcolor=p["text_muted"],
            relief="flat",
        )
        self.style.map(
            "App.Vertical.TScrollbar",
            background=[("active", p["text_muted"]), ("pressed", p["text_secondary"])],
        )
        self.style.configure(
            "Accent.Horizontal.TProgressbar",
            troughcolor=p["hairline"],
            background=p["accent"],
            bordercolor=p["hairline"],
            lightcolor=p["accent"],
            darkcolor=p["accent"],
            thickness=6,
        )

    def _style_secondary_btn(self, btn: tk.Button, p: dict[str, str]) -> None:
        btn.configure(
            bg=p["raised_bg"],
            fg=p["text_primary"],
            activebackground=p["hairline"],
            activeforeground=p["text_primary"],
            highlightbackground=p["hairline"],
            highlightcolor=p["accent"],
            disabledforeground=p["disabled_fg"],
        )

    def _style_filter_buttons(self) -> None:
        p = self._palette()
        for key, btn in self.filter_buttons.items():
            if key == self.filter_key:
                btn.configure(
                    bg=p["accent"],
                    fg=p["accent_fg"],
                    activebackground=p["accent_hover"],
                    activeforeground=p["accent_fg"],
                    font=self.font_secondary_bold,
                )
            else:
                btn.configure(
                    bg=p["card_bg"],
                    fg=p["text_secondary"],
                    activebackground=p["hover_bg"],
                    activeforeground=p["text_primary"],
                    font=self.font_secondary,
                )

    def _update_pack_button(self) -> None:
        p = self._palette()
        count = len(self.selected_names)
        btn = self.btn_pack
        if self.is_running:
            btn.configure(
                text="打包中…",
                state="disabled",
                bg=p["disabled_bg"],
                fg=p["disabled_fg"],
                disabledforeground=p["disabled_fg"],
                highlightbackground=p["disabled_bg"],
                cursor="arrow",
            )
        elif count == 0:
            btn.configure(
                text="打包已選技能",
                state="disabled",
                bg=p["disabled_bg"],
                fg=p["disabled_fg"],
                disabledforeground=p["disabled_fg"],
                highlightbackground=p["disabled_bg"],
                cursor="arrow",
            )
        else:
            btn.configure(
                text=f"打包已選 ({count})",
                state="normal",
                bg=p["accent"],
                fg=p["accent_fg"],
                activebackground=p["accent_hover"],
                activeforeground=p["accent_fg"],
                highlightbackground=p["accent"],
                cursor="hand2",
            )

    def _on_pack_hover(self, entering: bool) -> None:
        if self.is_running or not self.selected_names:
            return
        p = self._palette()
        self.btn_pack.configure(bg=p["accent_hover"] if entering else p["accent"])

    def apply_theme(self, mode: str | None = None) -> None:
        if mode is not None and mode in THEMES:
            self.theme_name = mode
        p = self._palette()
        self._style_ttk(p)

        self.root.configure(bg=p["page_bg"])
        self.topbar.configure(bg=p["header_bg"])
        self.title_col.configure(bg=p["header_bg"])
        self.top_actions.configure(bg=p["header_bg"])
        self.lbl_title.configure(bg=p["header_bg"], fg=p["text_primary"])
        self.lbl_stats.configure(bg=p["header_bg"], fg=p["text_secondary"])
        self.topbar_rule.configure(bg=p["hairline"])

        self.btn_theme.configure(text="淺色模式" if self.theme_name == "dark" else "深色模式")
        self._style_secondary_btn(self.btn_theme, p)
        self._style_secondary_btn(self.btn_refresh, p)

        self.filter_bar.configure(bg=p["page_bg"])
        self.search_box.configure(
            bg=p["card_bg"],
            highlightbackground=p["hairline"],
            highlightcolor=p["accent"],
        )
        self.search_entry.configure(
            bg=p["card_bg"],
            fg=p["text_muted"] if self.search_has_placeholder else p["text_primary"],
            insertbackground=p["text_primary"],
        )
        self.btn_clear_search.configure(bg=p["card_bg"], fg=p["text_muted"])

        self.segment_frame.configure(
            bg=p["hairline"],
            highlightbackground=p["hairline"],
            highlightcolor=p["hairline"],
        )
        self._style_filter_buttons()
        self._style_secondary_btn(self.btn_select_all, p)
        self._style_secondary_btn(self.btn_clear_sel, p)

        self.list_container.configure(bg=p["page_bg"])
        self.list_border.configure(
            bg=p["card_bg"],
            highlightbackground=p["hairline"],
            highlightcolor=p["hairline"],
        )
        self.canvas.configure(bg=p["card_bg"])
        self.scroll_inner.configure(bg=p["card_bg"])

        self.log_section.configure(bg=p["page_bg"])
        self.log_box.configure(
            bg=p["header_bg"],
            highlightbackground=p["hairline"],
            highlightcolor=p["hairline"],
        )
        self.log_header.configure(bg=p["raised_bg"])
        self.lbl_log_toggle.configure(bg=p["raised_bg"], fg=p["text_primary"])
        self.lbl_log_summary.configure(bg=p["raised_bg"], fg=p["text_muted"])
        self.log_body.configure(bg=p["log_bg"])
        self.log_text.configure(
            bg=p["log_bg"],
            fg=p["log_fg"],
            insertbackground=p["log_fg"],
            selectbackground=p["selected_bg"],
            selectforeground=p["text_primary"],
        )
        self.log_text.tag_configure("ok", foreground=p["positive_fg"])
        self.log_text.tag_configure("err", foreground=p["negative_fg"])
        self.log_text.tag_configure("muted", foreground=p["text_muted"])
        self.log_text.tag_configure("header", foreground=p["text_primary"], font=self.font_mono)

        self.footer_rule.configure(bg=p["hairline"])
        self.footer.configure(bg=p["header_bg"])
        self.status_col.configure(bg=p["header_bg"])
        self.footer_actions.configure(bg=p["header_bg"])
        self.lbl_status.configure(bg=p["header_bg"], fg=p["text_secondary"])
        self._style_secondary_btn(self.btn_open, p)
        self._update_pack_button()

        self.render_list()

    def _update_group_selected_labels(self) -> None:
        for category, lbl in self.group_count_labels.items():
            if not lbl.winfo_exists():
                continue
            count = sum(
                1
                for s in self.visible_skills
                if s.category == category and s.name in self.selected_names
            )
            lbl.configure(text=f"已選 {count}" if count > 0 else "")

    def _update_stats(self) -> None:
        total = len(self.skills_all)
        packed = sum(1 for s in self.skills_all if s.zip_path.is_file())
        selected = len(self.selected_names)
        self.lbl_stats.configure(
            text=f"輸出至 upload2gemini/  ·  共 {total} 個技能  ·  已打包 {packed}  ·  已選 {selected}"
        )
        self._update_group_selected_labels()
        self._update_pack_button()

    def _filtered_skills(self) -> list[SkillInfo]:
        query = self._current_query()
        result: list[SkillInfo] = []
        for skill in self.skills_all:
            if self.filter_key == "global" and skill.category != "global":
                continue
            if self.filter_key == "project" and skill.category != "project":
                continue
            if self.filter_key == "unpacked" and skill.zip_path.is_file():
                continue
            if query:
                haystack = f"{skill.name} {skill.category} {skill.description}".lower()
                if query not in haystack:
                    continue
            result.append(skill)
        return result

    def refresh_skills(self, preserve_selection: bool = True) -> None:
        prev = set(self.selected_names) if preserve_selection else set()
        self.skills_all = discover_skills(REPO_ROOT)
        valid_names = {s.name for s in self.skills_all}
        self.selected_names = prev & valid_names
        self._update_stats()
        self.render_list()

    def _set_card_style(self, name: str, hovered: bool = False) -> None:
        refs = self.row_widgets.get(name)
        if not refs:
            return
        p = self._palette()
        selected = name in self.selected_names
        if selected:
            bg = p["selected_bg"]
            border = p["selected_border"]
        elif hovered:
            bg = p["hover_bg"]
            border = p["hairline"]
        else:
            bg = p["card_bg"]
            border = p["hairline"]

        card = refs["card"]
        card.configure(bg=bg, highlightbackground=border, highlightcolor=border)
        for key in ("body", "title_row"):
            refs[key].configure(bg=bg)
        refs["name_lbl"].configure(bg=bg, fg=p["text_primary"])
        desc_lbl = refs.get("desc_lbl")
        if desc_lbl is not None:
            desc_lbl.configure(bg=bg, fg=p["text_secondary"])

        cb = refs["checkbox"]
        if selected:
            cb.configure(
                text="✓",
                bg=p["accent"],
                fg=p["accent_fg"],
                highlightbackground=p["accent"],
            )
        else:
            cb.configure(
                text="",
                bg=p["card_bg"],
                fg=p["card_bg"],
                highlightbackground=p["text_muted"],
            )

    def _toggle_skill(self, name: str) -> None:
        if self.is_running:
            return
        if name in self.selected_names:
            self.selected_names.remove(name)
        else:
            self.selected_names.add(name)
        self._set_card_style(name, hovered=True)
        self._update_stats()

    def select_visible(self) -> None:
        if self.is_running:
            return
        for skill in self.visible_skills:
            self.selected_names.add(skill.name)
            self._set_card_style(skill.name, hovered=False)
        self._update_stats()

    def clear_selection(self) -> None:
        if self.is_running:
            return
        prev = list(self.selected_names)
        self.selected_names.clear()
        for name in prev:
            self._set_card_style(name, hovered=False)
        self._update_stats()

    def render_list(self) -> None:
        tk = self._tk
        p = self._palette()

        for widget in self.scroll_inner.winfo_children():
            widget.destroy()
        self.row_widgets.clear()
        self.group_headers.clear()
        self.group_count_labels.clear()
        self.wrap_labels.clear()

        self.visible_skills = self._filtered_skills()
        canvas_w = self.canvas.winfo_width()
        wrap_w = max(280, (canvas_w if canvas_w > 100 else 780) - 96)

        if not self.skills_all:
            empty = tk.Frame(self.scroll_inner, bg=p["card_bg"], pady=40)
            empty.pack(fill="x")
            tk.Label(
                empty,
                text="找不到任何可用技能（請確認 global/ 與 project/ 下皆含 SKILL.md）。",
                font=self.font_body,
                bg=p["card_bg"],
                fg=p["text_secondary"],
            ).pack()
            return

        if not self.visible_skills:
            empty = tk.Frame(self.scroll_inner, bg=p["card_bg"], pady=40)
            empty.pack(fill="x")
            tk.Label(
                empty,
                text="沒有符合搜尋或篩選條件的技能。",
                font=self.font_body,
                bg=p["card_bg"],
                fg=p["text_secondary"],
            ).pack(pady=(0, 8))
            btn_reset = self._make_flat_button(empty, "重設篩選", self.reset_filters, padx=14, pady=6)
            self._style_secondary_btn(btn_reset, p)
            btn_reset.pack()
            return

        groups = [
            ("global", "全域技能", [s for s in self.visible_skills if s.category == "global"]),
            ("project", "專案備用技能", [s for s in self.visible_skills if s.category == "project"]),
        ]
        first_group = True
        for category, group_title, items in groups:
            if not items:
                continue
            is_collapsed = category in self.collapsed_groups
            arrow = "▸" if is_collapsed else "▾"
            group_selected = sum(1 for s in items if s.name in self.selected_names)

            group_row = tk.Frame(
                self.scroll_inner,
                bg=p["card_bg"],
                padx=6,
                pady=4,
                cursor="hand2",
            )
            group_row.pack(fill="x", pady=(4 if first_group else 16, 4))
            first_group = False

            header = tk.Label(
                group_row,
                text=f"{arrow} {group_title}（{len(items)}）",
                font=self.font_secondary_bold,
                bg=p["card_bg"],
                fg=p["text_muted"],
                anchor="w",
                cursor="hand2",
            )
            header.pack(side="left")
            self.group_headers.append(header)

            count_lbl = tk.Label(
                group_row,
                text=f"已選 {group_selected}" if group_selected > 0 else "",
                font=self.font_meta_bold,
                bg=p["card_bg"],
                fg=p["accent"],
                anchor="e",
                cursor="hand2",
            )
            count_lbl.pack(side="right")
            self.group_count_labels[category] = count_lbl

            def _set_group_hover(
                hovered: bool,
                row_w: tk.Frame = group_row,
                h_lbl: tk.Label = header,
                c_lbl: tk.Label = count_lbl,
            ) -> None:
                hover_bg = p["hover_bg"] if hovered else p["card_bg"]
                row_w.configure(bg=hover_bg)
                h_lbl.configure(bg=hover_bg)
                c_lbl.configure(bg=hover_bg)

            for gw in (group_row, header, count_lbl):
                gw.bind("<Button-1>", lambda _e, cat=category: self.toggle_group(cat))
                gw.bind("<Enter>", lambda _e, fn=_set_group_hover: fn(True))
                gw.bind("<Leave>", lambda _e, fn=_set_group_hover: fn(False))

            if is_collapsed:
                continue

            for skill in items:
                card = tk.Frame(
                    self.scroll_inner,
                    highlightthickness=1,
                    padx=12,
                    pady=8,
                    cursor="hand2",
                )
                card.pack(fill="x", pady=4)

                checkbox = tk.Label(
                    card,
                    width=2,
                    height=1,
                    font=self.font_secondary_bold,
                    highlightthickness=1,
                    cursor="hand2",
                )
                checkbox.pack(side="left", anchor="n", padx=(0, 12), pady=(2, 0))

                body = tk.Frame(card, cursor="hand2")
                body.pack(side="left", fill="x", expand=True)

                title_row = tk.Frame(body, cursor="hand2")
                title_row.pack(fill="x")

                name_lbl = tk.Label(
                    title_row,
                    text=skill.name,
                    font=self.font_body_bold,
                    anchor="w",
                    cursor="hand2",
                )
                name_lbl.pack(side="left")

                cat_badge = tk.Label(
                    title_row,
                    text=skill.category,
                    font=self.font_meta,
                    bg=p["badge_bg"],
                    fg=p["badge_fg"],
                    padx=6,
                    pady=1,
                    cursor="hand2",
                )
                cat_badge.pack(side="left", padx=(8, 0))

                clickable: list[tk.Widget] = [card, checkbox, body, title_row, name_lbl, cat_badge]

                if skill.has_geminiignore:
                    ig_badge = tk.Label(
                        title_row,
                        text=".geminiignore",
                        font=self.font_meta,
                        bg=p["badge_bg"],
                        fg=p["badge_fg"],
                        padx=6,
                        pady=1,
                        cursor="hand2",
                    )
                    ig_badge.pack(side="left", padx=(6, 0))
                    clickable.append(ig_badge)

                if skill.zip_path.is_file():
                    packed_badge = tk.Label(
                        title_row,
                        text="已打包",
                        font=self.font_meta_bold,
                        bg=p["positive_bg"],
                        fg=p["positive_fg"],
                        padx=6,
                        pady=1,
                        cursor="hand2",
                    )
                    packed_badge.pack(side="left", padx=(6, 0))
                    clickable.append(packed_badge)

                desc_lbl: tk.Label | None = None
                if skill.description:
                    desc_lbl = tk.Label(
                        body,
                        text=skill.description,
                        font=self.font_secondary,
                        anchor="w",
                        justify="left",
                        wraplength=wrap_w,
                        cursor="hand2",
                    )
                    desc_lbl.pack(anchor="w", fill="x", pady=(4, 0))
                    self.wrap_labels.append(desc_lbl)
                    clickable.append(desc_lbl)

                self.row_widgets[skill.name] = {
                    "card": card,
                    "checkbox": checkbox,
                    "body": body,
                    "title_row": title_row,
                    "name_lbl": name_lbl,
                    "desc_lbl": desc_lbl,
                }
                self._set_card_style(skill.name, hovered=False)

                skill_name = skill.name
                for widget in clickable:
                    widget.bind("<Button-1>", lambda _e, n=skill_name: self._toggle_skill(n))
                    widget.bind("<Enter>", lambda _e, n=skill_name: self._set_card_style(n, hovered=True))
                    widget.bind("<Leave>", lambda _e, n=skill_name: self._set_card_style(n, hovered=False))

    def append_log(self, message: str, tag: str | None = None) -> None:
        self.log_text.configure(state="normal")
        if tag:
            self.log_text.insert("end", message + "\n", tag)
        else:
            self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _set_status(self, message: str, tone: str = "secondary") -> None:
        p = self._palette()
        color_map = {
            "secondary": p["text_secondary"],
            "ok": p["positive_fg"],
            "err": p["negative_fg"],
        }
        self.lbl_status.configure(text=message, fg=color_map.get(tone, p["text_secondary"]))

    def _set_controls_enabled(self, enabled: bool) -> None:
        state = "normal" if enabled else "disabled"
        for btn in (self.btn_refresh, self.btn_select_all, self.btn_clear_sel, self.btn_theme):
            btn.configure(state=state)
        for btn in self.filter_buttons.values():
            btn.configure(state=state)
        self.search_entry.configure(state=state)
        self._update_pack_button()

    def _show_progress(self, total: int) -> None:
        self.progress.configure(maximum=max(1, total), value=0)
        if not self._progress_visible:
            self.progress.pack(fill="x", pady=(6, 0))
            self._progress_visible = True

    def _hide_progress(self) -> None:
        if self._progress_visible:
            self.progress.pack_forget()
            self._progress_visible = False

    def start_pack(self) -> None:
        if self.is_running:
            return
        selected = [s for s in self.skills_all if s.name in self.selected_names]
        if not selected:
            self._set_status("請先勾選至少一個要打包的技能。", "err")
            return

        self.is_running = True
        self._set_controls_enabled(False)
        self.toggle_log(True)
        self._show_progress(len(selected))
        self.lbl_log_summary.configure(text=f"打包中 0/{len(selected)}")
        self._set_status(f"正在打包 {len(selected)} 個技能…", "secondary")

        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")
        self.append_log(f"準備打包 {len(selected)} 個技能至 {OUTPUT_DIR} ...", "muted")

        def worker() -> None:
            ok_count = 0
            fail_count = 0
            total = len(selected)
            for idx, skill in enumerate(selected, start=1):
                self.root.after(
                    0,
                    lambda s=skill, i=idx, t=total: (
                        self.append_log(f"\n=== [{i}/{t}] {s.category}/{s.name} ===", "header"),
                        self._set_status(f"正在打包 ({i}/{t})：{s.name}"),
                        self.lbl_log_summary.configure(text=f"打包中 {i - 1}/{t}"),
                    ),
                )
                success, output = run_packager(skill, OUTPUT_DIR)
                if output:
                    tag = "ok" if success else "err"
                    self.root.after(0, self.append_log, output, tag)
                if success:
                    ok_count += 1
                else:
                    fail_count += 1
                self.root.after(0, lambda v=idx: self.progress.configure(value=v))

            def finish() -> None:
                self.is_running = False
                self._hide_progress()
                self._set_controls_enabled(True)
                self.refresh_skills(preserve_selection=True)
                if fail_count == 0:
                    summary = f"完成：成功 {ok_count} 個技能，已輸出至 upload2gemini/。"
                    self.append_log(f"\n{summary}", "ok")
                    self.lbl_log_summary.configure(text=f"成功 {ok_count}")
                    self._set_status(summary, "ok")
                else:
                    summary = f"完成：成功 {ok_count} 個，失敗 {fail_count} 個（請查看執行日誌）。"
                    self.append_log(f"\n{summary}", "err")
                    self.lbl_log_summary.configure(text=f"成功 {ok_count} · 失敗 {fail_count}")
                    self._set_status(summary, "err")

            self.root.after(0, finish)

        threading.Thread(target=worker, daemon=True).start()


def run_gui() -> int:
    """啟動 tkinter 中文勾選視窗。"""
    _enable_windows_dpi_awareness()

    import tkinter as tk

    root = tk.Tk()
    PackagerApp(root)
    root.mainloop()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Gemini App 技能自選打包小工具（預設開啟勾選視窗，無 GUI 自動退回終端選單）。"
    )
    parser.add_argument("--list", action="store_true", help="僅列出所有可打包技能")
    parser.add_argument(
        "--skills",
        default="",
        help="以逗號分隔指定要打包的技能名稱（例：flash-model-file-organizer,document-skills）",
    )
    parser.add_argument("--all", action="store_true", help="打包全部技能")
    parser.add_argument("--cli", action="store_true", help="強制使用終端編號互動選單")
    args = parser.parse_args()

    skills = discover_skills(REPO_ROOT)

    if args.list:
        _print_skill_list(skills)
        return 0

    if args.all:
        return _package_batch_cli(skills)

    if args.skills:
        requested = [item.strip() for item in args.skills.split(",") if item.strip()]
        by_name = {s.name: s for s in skills}
        missing = [name for name in requested if name not in by_name]
        if missing:
            print(f"[ERROR] 找不到以下技能：{', '.join(missing)}")
            return 1
        selected = [by_name[name] for name in requested]
        return _package_batch_cli(selected)

    if args.cli:
        return run_cli_interactive(skills)

    try:
        import tkinter as tk
    except ImportError as exc:
        print(f"[INFO] 無法載入圖形介面模組（{exc}），改用終端選單模式。\n")
        return run_cli_interactive(skills)

    try:
        return run_gui()
    except tk.TclError as exc:
        print(f"[INFO] 無法啟動圖形介面（{exc}），改用終端選單模式。\n")
        return run_cli_interactive(skills)


if __name__ == "__main__":
    sys.exit(main())
