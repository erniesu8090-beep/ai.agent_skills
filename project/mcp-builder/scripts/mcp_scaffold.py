#!/usr/bin/env python3
"""Python 3.13 MCP Server 專案骨架產生與靜態規範檢查腳本。

僅使用 Python 3 標準函式庫，跨平台支援 Windows / Linux / macOS：
1. `init`：建立符合 Python 3.13 + .venv + FastMCP 規範的 MCP Server 專案骨架，
   並附帶 Antigravity、OpenCode、Claude Code 三端設定檔範本。
2. `check`：以 AST 與結構規則靜態掃描目標 MCP 專案，抓出 Stdio `stdout`
   print 污染、缺 `encoding="utf-8"`、硬編碼磁碟路徑、`.gitignore` 漏排除機密、
   MCP Elicitation Form Mode 敏感欄位／`action` 處理缺失，以及三端 MCP 設定檔常見錯誤。
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

WINDOWS_DRIVE_RE = re.compile(r"^[A-Za-z]:[\\/]")
NAME_SANITIZE_RE = re.compile(r"[^a-z0-9-]+")
TEXT_OPEN_BINARY_FLAGS = ("b",)
ELICIT_SENSITIVE_FIELD_RE = re.compile(
    r"(?:^|_)(?:password|passwd|pwd|secret|api_?key|access_?token|refresh_?token|auth_?token|token|credentials?|private_?key|credit_?card|card_?number|cvv|otp|pin)(?:_|$)",
    re.IGNORECASE,
)
ELICIT_SENSITIVE_MSG_RE = re.compile(
    r"(?:password|api[\s_]?key|access[\s_]?token|secret[\s_]?key|密碼|金鑰|信用卡)",
    re.IGNORECASE,
)


@dataclass
class CheckFinding:
    """單筆靜態檢查結果。"""

    level: str  # "blocking" | "warning"
    category: str
    file: str
    line: int | None
    message: str


@dataclass
class CheckReport:
    """整體靜態檢查報告。"""

    target: str
    passed: bool
    scanned_py_files: int = 0
    scanned_config_files: int = 0
    findings: list[CheckFinding] = field(default_factory=list)


def _configure_stdio() -> None:
    """確保 Windows 終端機以 UTF-8 輸出訊息。"""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8")
            except OSError:
                pass


def _normalize_names(raw_name: str) -> tuple[str, str]:
    """將輸入名稱正規化為 `(kebab_name, snake_pkg)`。"""
    kebab = NAME_SANITIZE_RE.sub("-", raw_name.strip().lower()).strip("-")
    if not kebab:
        raise ValueError(f"無效的專案名稱：{raw_name!r}")
    snake = kebab.replace("-", "_")
    if snake[0].isdigit():
        snake = f"mcp_{snake}"
    return kebab, snake


def _render_spec_md(kebab_name: str, snake_pkg: str, with_elicitation: bool = False) -> str:
    """產生精簡版 MCP Server 規格起點檔。"""
    elicit_row = (
        f"| `{snake_pkg}_confirm_action` | 透過 Form Mode Elicitation 向使用者二次確認操作 | "
        "寫入／具破壞性（`destructiveHint=True`） | 僅限非敏感確認；須處理 `accept`／`decline`／`cancel` |\n"
        if with_elicitation
        else ""
    )
    elicit_note = (
        "\n- 若需收集 OAuth 授權、帳密、API Key 或付款資料，一律改用 URL Mode（`ctx.elicit_url`），嚴禁使用 Form Mode。"
        if with_elicitation
        else ""
    )
    return f"""# {kebab_name} 規格說明（SPEC）

> 開發完成並驗收後，可將穩定規格搬移至 `AGENTS.md` 與 `README.md` 後刪除本檔。

## 1. 專案目標與技術選擇

- **語言與套件**：Python 3.13（獨立 `.venv`）＋ `mcp`（FastMCP）＋ `pydantic`
- **傳輸方式**：預設 `stdio`（本機 Antigravity / OpenCode / Claude Code 共用）；選用 `streamable-http`（遠端 `/mcp`）
- **主程式入口**：`src/{snake_pkg}/server.py`

## 2. 對外提供的 Tools

| Tool 名稱 | 用途 | 唯讀／寫入 | 需注意的邊界條件 |
|---|---|---|---|
| `{snake_pkg}_health_check` | 回報伺服器狀態與版本 | 唯讀（`readOnlyHint=True`） | 不可洩漏 `.env` 機密 |
{elicit_row}{elicit_note}
## 3. 環境變數與外部依賴

- 需要的機密／連線設定請列於 `.env.example`，實值放 `.env`（不進 Git）。
"""


def _render_server_py(
    kebab_name: str,
    snake_pkg: str,
    allow_http: bool,
    with_elicitation: bool = False,
) -> str:
    """產生 FastMCP 伺服器起點程式碼（所有 log 嚴格導向 stderr）。"""
    fastmcp_import = (
        "from mcp.server.fastmcp import Context, FastMCP"
        if with_elicitation
        else "from mcp.server.fastmcp import FastMCP"
    )
    elicit_block = (
        '''

class ConfirmActionInput(BaseModel):
    """Form Mode Elicitation 確認表單（僅限非敏感扁平欄位）。"""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    confirmed: bool = Field(default=False, description="是否確認執行此操作")
    note: str = Field(default="", max_length=200, description="補充備註（選填）")


@mcp.tool(
    name="__SNAKE_PKG___confirm_action",
    annotations=ToolAnnotations(
        readOnlyHint=False,
        destructiveHint=True,
        idempotentHint=False,
        openWorldHint=False,
    ),
)
async def confirm_action(target: str, ctx: Context) -> str:
    """示範在執行具破壞性操作前，透過 Form Mode Elicitation 向使用者二次確認。"""
    try:
        result = await ctx.elicit(
            message=f"確定要對目標 '{target}' 執行操作嗎？",
            schema=ConfirmActionInput,
        )
    except Exception as exc:
        logger.warning("Elicitation 呼叫失敗（可能無雙向回信通道）：%s", exc)
        return f"無法向使用者發起互動確認（{exc}）。請確認客戶端支援 Elicitation 後再試。"

    if result.action == "accept" and result.data:
        if result.data.confirmed:
            note_text = result.data.note or "無"
            return f"已確認對 '{target}' 執行操作（備註：{note_text}）。"
        return f"使用者未勾選確認，已取消對 '{target}' 的操作。"
    if result.action == "decline":
        return f"使用者拒絕提供確認資訊，已中止對 '{target}' 的操作。"
    if result.action == "cancel":
        return f"使用者已取消對 '{target}' 的操作。"
    return f"未收到有效確認（action={result.action}），已安全中止。"
'''
        if with_elicitation
        else ""
    )
    http_arg = (
        '    parser.add_argument(\n'
        '        "--transport",\n'
        '        choices=("stdio", "streamable-http"),\n'
        '        default="stdio",\n'
        '        help="MCP 傳輸方式（本機接線預設 stdio）",\n'
        '    )\n'
        '    parser.add_argument("--host", default="127.0.0.1", help="HTTP 綁定主機")\n'
        '    parser.add_argument("--port", type=int, default=8000, help="HTTP 連接埠")\n'
        if allow_http
        else ""
    )
    run_branch = (
        '    if args.transport == "streamable-http":\n'
        '        mcp.settings.host = args.host\n'
        '        mcp.settings.port = args.port\n'
        '        mcp.run(transport="streamable-http")\n'
        "    else:\n"
        '        mcp.run(transport="stdio")\n'
        if allow_http
        else '    mcp.run(transport="stdio")\n'
    )
    template = '''"""__KEBAB_NAME__ MCP Server 主程式。

重要規範：
- Stdio 模式下 `stdout` 為 JSON-RPC 專屬通道，所有日誌一律透過 `logging` 寫往 `sys.stderr`。
- 路徑操作一律使用 `pathlib.Path`，開檔明確指定 `encoding="utf-8"`。
"""

from __future__ import annotations

import argparse
import logging
import os
from pathlib import Path
import sys

from dotenv import load_dotenv
__FAST_MCP_IMPORT__
from mcp.types import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
load_dotenv(PROJECT_ROOT / ".env")

logging.basicConfig(
    level=logging.INFO,
    stream=sys.stderr,
    format="[%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("__SNAKE_PKG__")

mcp = FastMCP("__KEBAB_NAME__")


class EchoInput(BaseModel):
    """示範用輸入結構：請依實際業務 Tool 替換或擴充。"""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    message: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="要處理或驗證的輸入文字。",
    )


@mcp.tool(
    name="__SNAKE_PKG___health_check",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def health_check() -> dict[str, str]:
    """檢查 MCP Server 是否正常運作並回傳基本環境狀態（不回傳任何機密）。"""
    env_ready = "yes" if os.getenv("API_KEY") else "not_set"
    return {
        "status": "ok",
        "server": "__KEBAB_NAME__",
        "api_key_configured": env_ready,
    }


@mcp.tool(
    name="__SNAKE_PKG___echo",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def echo(params: EchoInput) -> str:
    """示範帶有 Pydantic 參數驗證的唯讀工具（上線前請替換為正式工具）。"""
    logger.info("收到 echo 請求（長度=%d）", len(params.message))
    return f"已收到：{params.message}"
__ELICIT_BLOCK__


def main() -> None:
    """解析命令列參數並啟動 MCP Server。"""
    parser = argparse.ArgumentParser(description="__KEBAB_NAME__ MCP Server")
__HTTP_ARG__    args = parser.parse_args()
    _ = args
__RUN_BRANCH__

if __name__ == "__main__":
    main()
'''
    return (
        template.replace("__FAST_MCP_IMPORT__", fastmcp_import)
        .replace("__ELICIT_BLOCK__", elicit_block)
        .replace("__KEBAB_NAME__", kebab_name)
        .replace("__SNAKE_PKG__", snake_pkg)
        .replace("__HTTP_ARG__", http_arg)
        .replace("__RUN_BRANCH__", run_branch)
    )


def _render_test_py(kebab_name: str, snake_pkg: str, with_elicitation: bool = False) -> str:
    """產生基本單元測試骨架。"""
    elicit_imports = (
        "import asyncio\nfrom types import SimpleNamespace\n"
        if with_elicitation
        else ""
    )
    server_imports = (
        f"from {snake_pkg}.server import ConfirmActionInput, EchoInput, confirm_action, echo, health_check  # noqa: E402"
        if with_elicitation
        else f"from {snake_pkg}.server import EchoInput, echo, health_check  # noqa: E402"
    )
    elicit_tests = (
        '''

class _DummyElicitContext:
    """模擬 MCP Context 的簡易測試替身。"""

    def __init__(self, result: object | None = None, error: Exception | None = None) -> None:
        self._result = result
        self._error = error

    async def elicit(self, message: str, schema: object) -> object:
        _ = (message, schema)
        if self._error is not None:
            raise self._error
        return self._result


def test_confirm_action_elicitation() -> None:
    """確認 Form Mode Elicitation 的 accept、decline、cancel 與例外降級路徑。"""
    accepted = _DummyElicitContext(
        result=SimpleNamespace(
            action="accept",
            data=ConfirmActionInput(confirmed=True, note="單元測試"),
        )
    )
    assert "已確認對 'demo' 執行操作" in asyncio.run(confirm_action("demo", accepted))

    declined = _DummyElicitContext(result=SimpleNamespace(action="decline", data=None))
    assert "拒絕提供確認資訊" in asyncio.run(confirm_action("demo", declined))

    cancelled = _DummyElicitContext(result=SimpleNamespace(action="cancel", data=None))
    assert "已取消對 'demo' 的操作" in asyncio.run(confirm_action("demo", cancelled))

    broken = _DummyElicitContext(error=RuntimeError("no back channel"))
    assert "無法向使用者發起互動確認" in asyncio.run(confirm_action("demo", broken))
'''
        if with_elicitation
        else ""
    )
    return f'''"""{kebab_name} 基本單元測試。"""

from __future__ import annotations

{elicit_imports}from pathlib import Path
import sys

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

{server_imports}


def test_health_check() -> None:
    """確認 health_check 回傳預期結構且狀態為 ok。"""
    result = health_check()
    assert result["status"] == "ok"
    assert result["server"] == "{kebab_name}"


def test_echo() -> None:
    """確認 Pydantic 輸入模型與 echo 工具正常運作。"""
    result = echo(EchoInput(message="  hello mcp  "))
    assert result == "已收到：hello mcp"
{elicit_tests}'''


def _render_client_configs(kebab_name: str, snake_pkg: str) -> dict[str, str]:
    """產生 Antigravity、OpenCode、Claude Code 三端設定檔範本。"""
    agy_cfg = {
        "mcpServers": {
            kebab_name: {
                "command": "<專案路徑>/.venv/Scripts/python.exe",
                "args": ["<專案路徑>/src/" + snake_pkg + "/server.py"],
                "env": {"PYTHONUTF8": "1"},
            }
        }
    }
    opencode_cfg = {
        "$schema": "https://opencode.ai/config.json",
        "mcp": {
            kebab_name: {
                "type": "local",
                "command": [
                    "<專案路徑>/.venv/Scripts/python.exe",
                    "<專案路徑>/src/" + snake_pkg + "/server.py",
                ],
                "environment": {"PYTHONUTF8": "1"},
                "enabled": True,
            }
        },
    }
    claude_cfg = {
        "mcpServers": {
            kebab_name: {
                "type": "stdio",
                "command": "<專案路徑>/.venv/Scripts/python.exe",
                "args": ["<專案路徑>/src/" + snake_pkg + "/server.py"],
                "env": {"PYTHONUTF8": "1"},
            }
        }
    }
    return {
        "configs/antigravity_mcp_config.json": json.dumps(agy_cfg, ensure_ascii=False, indent=2) + "\n",
        "configs/opencode_mcp_snippet.jsonc": json.dumps(opencode_cfg, ensure_ascii=False, indent=2) + "\n",
        "configs/claude_mcp.json": json.dumps(claude_cfg, ensure_ascii=False, indent=2) + "\n",
    }


def init_project(
    raw_name: str,
    out_dir: Path,
    transport: str,
    force: bool,
    with_elicitation: bool = False,
) -> int:
    """在指定輸出目錄建立 MCP Server 專案骨架。"""
    kebab_name, snake_pkg = _normalize_names(raw_name)
    project_root = (out_dir / kebab_name).resolve()

    if project_root.exists() and any(project_root.iterdir()) and not force:
        print(f"[ERROR] 目標目錄已存在且非空：{project_root}（若要覆寫請加 --force）", file=sys.stderr)
        return 1

    allow_http = transport == "both"
    files: dict[str, str] = {
        "SPEC.md": _render_spec_md(kebab_name, snake_pkg, with_elicitation),
        "requirements.txt": "mcp>=1.0.0\npydantic>=2.0.0\npython-dotenv>=1.0.0\npytest>=8.0.0\n",
        ".env.example": "# 請複製為 .env 並填入實際值（.env 不可提交進 Git）\nAPI_KEY=\n",
        ".gitignore": ".env\n.env.*\n!.env.example\n.venv/\n__pycache__/\n*.pyc\n*.log\n",
        f"src/{snake_pkg}/__init__.py": f'"""{kebab_name} MCP Server 套件。"""\n',
        f"src/{snake_pkg}/server.py": _render_server_py(
            kebab_name, snake_pkg, allow_http, with_elicitation
        ),
        "tests/test_server.py": _render_test_py(kebab_name, snake_pkg, with_elicitation),
    }
    files.update(_render_client_configs(kebab_name, snake_pkg))

    for rel_path, content in files.items():
        target = project_root / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    print(f"[OK] 已建立 MCP 專案骨架：{project_root}")
    print("[NEXT] 建議指令（於專案目錄執行）：")
    print("  py -3.13 -m venv .venv")
    print("  .venv\\Scripts\\python.exe -m pip install -r requirements.txt")
    print("  .venv\\Scripts\\python.exe -m pytest")
    return 0


def _is_stderr_print(call: ast.Call) -> bool:
    """檢查 `print(...)` 是否明確指定 `file=sys.stderr`。"""
    for kw in call.keywords:
        if kw.arg == "file":
            unparsed = ast.unparse(kw.value)
            return "stderr" in unparsed
    return False


def _is_text_open_without_encoding(call: ast.Call) -> bool:
    """檢查文字模式 `open(...)` 是否缺少 `encoding` 參數。"""
    has_encoding = any(kw.arg == "encoding" for kw in call.keywords)
    if has_encoding:
        return False

    mode_val: str | None = None
    if len(call.args) >= 2 and isinstance(call.args[1], ast.Constant) and isinstance(call.args[1].value, str):
        mode_val = call.args[1].value
    else:
        for kw in call.keywords:
            if kw.arg == "mode" and isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                mode_val = kw.value.value
                break

    return not (mode_val is not None and any(flag in mode_val for flag in TEXT_OPEN_BINARY_FLAGS))


def _collect_class_fields(tree: ast.AST) -> dict[str, list[tuple[str, int]]]:
    """收集同一 Python 檔內各類別的註記欄位名稱與行號。"""
    class_fields: dict[str, list[tuple[str, int]]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            fields: list[tuple[str, int]] = []
            for stmt in node.body:
                if isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
                    fields.append((stmt.target.id, stmt.lineno))
            class_fields[node.name] = fields
    return class_fields


def _extract_call_arg(call: ast.Call, kw_names: tuple[str, ...], pos_index: int) -> ast.expr | None:
    """從函式呼叫取出指定關鍵字或位置參數表達式。"""
    for kw in call.keywords:
        if kw.arg in kw_names:
            return kw.value
    if len(call.args) > pos_index:
        return call.args[pos_index]
    return None


def _check_elicitation_usage(
    tree: ast.AST,
    rel: str,
    findings: list[CheckFinding],
) -> None:
    """檢查 MCP Elicitation 的 Form Mode 敏感欄位與 action 處理規範。"""
    class_fields = _collect_class_fields(tree)
    for fn in ast.walk(tree):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        elicit_calls: list[ast.Call] = []
        has_action_check = False
        for node in ast.walk(fn):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if node.func.attr in {"elicit", "elicit_form", "elicit_url"}:
                    elicit_calls.append(node)
            elif isinstance(node, ast.Attribute) and node.attr == "action":
                has_action_check = True
        if not elicit_calls:
            continue

        if not has_action_check:
            findings.append(
                CheckFinding(
                    "warning",
                    "elicitation_action_handling",
                    rel,
                    elicit_calls[0].lineno,
                    "呼叫 Elicitation 後未檢查 result.action；請明確處理 accept、decline 與 cancel 分支。",
                )
            )

        for call in elicit_calls:
            assert isinstance(call.func, ast.Attribute)
            if call.func.attr not in {"elicit", "elicit_form"}:
                continue

            schema_arg = _extract_call_arg(call, ("schema", "response_type"), 1)
            if isinstance(schema_arg, ast.Name) and schema_arg.id in class_fields:
                for field_name, field_line in class_fields[schema_arg.id]:
                    if ELICIT_SENSITIVE_FIELD_RE.search(field_name):
                        findings.append(
                            CheckFinding(
                                "blocking",
                                "elicitation_sensitive_schema",
                                rel,
                                field_line,
                                f"Form Mode Elicitation 的 Schema {schema_arg.id!r} 包含敏感欄位 {field_name!r}；"
                                "MCP 規範嚴禁以 Form Mode 收集憑證／金鑰／付款資料，請改用 ctx.elicit_url(...)。",
                            )
                        )

            msg_arg = _extract_call_arg(call, ("message",), 0)
            if (
                isinstance(msg_arg, ast.Constant)
                and isinstance(msg_arg.value, str)
                and ELICIT_SENSITIVE_MSG_RE.search(msg_arg.value)
            ):
                findings.append(
                    CheckFinding(
                        "warning",
                        "elicitation_sensitive_message",
                        rel,
                        call.lineno,
                        "Form Mode Elicitation 提示訊息疑似向使用者索取敏感憑證／金鑰；敏感授權請改用 ctx.elicit_url(...)。",
                    )
                )


def _check_python_file(py_path: Path, root: Path, findings: list[CheckFinding]) -> None:
    """對單一 Python 檔執行 AST 規範與安全檢查。"""
    rel = py_path.relative_to(root).as_posix()
    try:
        source = py_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        findings.append(CheckFinding("blocking", "encoding", rel, None, f"檔案非 UTF-8 編碼：{exc}"))
        return

    try:
        tree = ast.parse(source, filename=str(py_path))
    except SyntaxError as exc:
        findings.append(CheckFinding("blocking", "syntax", rel, exc.lineno, f"Python 語法錯誤：{exc.msg}"))
        return

    is_test_file = rel.startswith("tests/") or py_path.name.startswith("test_")
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == "print":
                if not is_test_file and not _is_stderr_print(node):
                    findings.append(
                        CheckFinding(
                            "blocking",
                            "stdio_stdout",
                            rel,
                            node.lineno,
                            "偵測到未指定 file=sys.stderr 的 print()；Stdio MCP 不可輸出雜訊到 stdout。",
                        )
                    )
            elif (
                isinstance(node.func, ast.Name)
                and node.func.id == "open"
                and _is_text_open_without_encoding(node)
            ):
                findings.append(
                    CheckFinding(
                        "warning",
                        "encoding",
                        rel,
                        node.lineno,
                        "文字模式 open() 建議明確指定 encoding=\"utf-8\"。",
                    )
                )
        elif (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and WINDOWS_DRIVE_RE.match(node.value)
        ):
            findings.append(
                CheckFinding(
                    "warning",
                    "hardcoded_path",
                    rel,
                    node.lineno,
                    f"偵測到疑似硬編碼磁碟路徑：{node.value!r}，建議改用 pathlib.Path 推算。",
                )
            )

    if not is_test_file:
        _check_elicitation_usage(tree, rel, findings)


def _check_gitignore_and_env(root: Path, findings: list[CheckFinding]) -> None:
    """檢查機密檔案隔離（.gitignore 與 .env.example）。"""
    gitignore = root / ".gitignore"
    if not gitignore.exists():
        findings.append(CheckFinding("warning", "secrets", ".gitignore", None, "缺少 .gitignore（應排除 .env、.venv/、__pycache__/）。"))
    else:
        gi_text = gitignore.read_text(encoding="utf-8", errors="replace")
        for token in (".env", ".venv"):
            if token not in gi_text:
                findings.append(CheckFinding("blocking", "secrets", ".gitignore", None, f".gitignore 未排除 {token}。"))

    if (root / ".env").exists() and not (root / ".env.example").exists():
        findings.append(CheckFinding("warning", "secrets", ".env.example", None, "專案存在 .env 但缺少 .env.example 範本。"))


def _check_config_file(cfg_path: Path, root: Path, findings: list[CheckFinding]) -> None:
    """驗證 MCP 設定檔（JSON 語法、Claude http type 與棄用 SSE 端點警示）。"""
    rel = cfg_path.relative_to(root).as_posix()
    try:
        raw = cfg_path.read_text(encoding="utf-8")
        data = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        findings.append(CheckFinding("blocking", "config_json", rel, None, f"設定檔不是合法 JSON：{exc}"))
        return

    servers = data.get("mcpServers") if isinstance(data, dict) else None
    if isinstance(servers, dict):
        is_claude = cfg_path.name in {".mcp.json", "claude_mcp.json"}
        for srv_name, srv_cfg in servers.items():
            if not isinstance(srv_cfg, dict):
                continue
            url = srv_cfg.get("url") or srv_cfg.get("serverUrl")
            if isinstance(url, str):
                if url.rstrip("/").endswith("/sse"):
                    findings.append(
                        CheckFinding(
                            "warning",
                            "legacy_sse",
                            rel,
                            None,
                            f"伺服器 {srv_name!r} 使用 /sse 端點；Antigravity 僅支援 Streamable HTTP（常見為 /mcp）。",
                        )
                    )
                if is_claude and srv_cfg.get("type") not in {"http", "streamable-http"}:
                    findings.append(
                        CheckFinding(
                            "blocking",
                            "claude_http_type",
                            rel,
                            None,
                            f"Claude Code 設定中伺服器 {srv_name!r} 使用 url 時須明確設定 \"type\": \"http\"。",
                        )
                    )


def check_project(target_dir: Path, as_json: bool) -> int:
    """執行 MCP 專案靜態檢查並輸出結果。"""
    root = target_dir.resolve()
    if not root.is_dir():
        print(f"[ERROR] 目標目錄不存在：{root}", file=sys.stderr)
        return 1

    findings: list[CheckFinding] = []
    excluded_dirs = {".venv", "venv", "__pycache__", ".git", "node_modules"}

    py_files = [
        p
        for p in root.rglob("*.py")
        if not any(part in excluded_dirs for part in p.relative_to(root).parts)
    ]
    for py_path in sorted(py_files):
        _check_python_file(py_path, root, findings)

    _check_gitignore_and_env(root, findings)

    cfg_files = [
        p
        for p in root.rglob("*.json")
        if not any(part in excluded_dirs for part in p.relative_to(root).parts)
        and ("mcp" in p.name.lower())
    ]
    for cfg_path in sorted(cfg_files):
        _check_config_file(cfg_path, root, findings)

    has_blocking = any(f.level == "blocking" for f in findings)
    report = CheckReport(
        target=str(root),
        passed=not has_blocking,
        scanned_py_files=len(py_files),
        scanned_config_files=len(cfg_files),
        findings=findings,
    )

    if as_json:
        print(json.dumps(asdict(report), ensure_ascii=False, indent=2))
    else:
        print(f"[CHECK] {root}")
        print(f"[STATS] Python 檔：{report.scanned_py_files} 份｜MCP JSON 設定：{report.scanned_config_files} 份")
        for item in findings:
            loc = f"{item.file}:{item.line}" if item.line else item.file
            tag = "ERR" if item.level == "blocking" else "WARN"
            print(f"[{tag}] ({item.category}) {loc} -> {item.message}")
        if report.passed:
            print("[OK] MCP 專案靜態規範檢查通過。")
        else:
            print("[FAIL] 發現阻斷性問題，請先修正。", file=sys.stderr)

    return 0 if report.passed else 1


def main() -> int:
    """CLI 入口點。"""
    _configure_stdio()
    parser = argparse.ArgumentParser(description="Python 3.13 MCP Server 骨架與靜態檢查工具")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="建立新的 Python 3.13 MCP Server 專案骨架")
    p_init.add_argument("--name", required=True, help="MCP 專案名稱（建議 kebab-case，例如 company-jira-mcp）")
    p_init.add_argument("--out", default=".", help="輸出父目錄（預設為目前目錄）")
    p_init.add_argument(
        "--transport",
        choices=("stdio", "both"),
        default="both",
        help="產出支援的傳輸模式（both 預設提供 stdio 與 --transport streamable-http）",
    )
    p_init.add_argument("--force", action="store_true", help="目標目錄非空時仍覆寫檔案")
    p_init.add_argument(
        "--with-elicitation",
        action="store_true",
        help="於 server.py 與 tests/ 內建 MCP Elicitation（Form Mode）互動確認範例工具與測試",
    )

    p_check = sub.add_parser("check", help="靜態檢查 MCP 專案（stdout 污染、編碼、機密、Elicitation 與設定檔）")
    p_check.add_argument("--path", default=".", help="目標 MCP 專案目錄（預設為目前目錄）")
    p_check.add_argument("--json", action="store_true", help="改以 JSON 格式輸出檢查結果")

    args = parser.parse_args()
    if args.command == "init":
        return init_project(
            args.name,
            Path(args.out),
            args.transport,
            args.force,
            args.with_elicitation,
        )
    return check_project(Path(args.path), args.json)


if __name__ == "__main__":
    raise SystemExit(main())
