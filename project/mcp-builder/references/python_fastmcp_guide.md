# Python 3.13 + FastMCP 開發規範與最佳實踐

## 1. 環境隔離與專案結構

1. **獨立 `.venv`（禁止全域裝套件）**：
   - Windows：`py -3.13 -m venv .venv` → `.venv\Scripts\python.exe -m pip install -r requirements.txt`
   - Linux：`uv venv --python 3.13 --seed .venv` 或 `python3.13 -m venv .venv`
2. **路徑與編碼**：
   - 使用 `pathlib.Path(__file__).resolve()` 推算專案根目錄，不硬編碼磁碟代號（`C:\`、`D:\`）。
   - 文字讀寫明確帶 `encoding="utf-8"`。
3. **機密管理**：
   - API Key、Token 與帳密一律放 `.env` 並由 `python-dotenv` 讀取，同步維護 `.env.example` 與 `.gitignore`。

---

## 2. Stdio 傳輸鐵律：絕對禁止污染 `stdout`

在 `stdio` 模式下，MCP Client（Antigravity / OpenCode / Claude Code）透過子進程的 `stdin` / `stdout` 收發 **JSON-RPC** 訊息：
- **任何 `print(...)` 輸出到 `stdout` 都會破壞 JSON 解析並導致伺服器斷線。**
- **正確寫法**：
  - 使用標準庫 `logging.basicConfig(stream=sys.stderr, ...)`。
  - 若真的需要 `print()`，必須強制寫 `print(..., file=sys.stderr)`。
  - 呼叫外部函式庫若會偷印字到 `stdout`，執行前用 `contextlib.redirect_stdout(sys.stderr)` 導向 `stderr`。

---

## 3. Tool 設計與 Pydantic 輸入驗證

### 3-1 工具粒度與命名
- **以工作流切分工具，不要把 REST API 端點 1:1 搬過來**：把「查詢 + 分頁 + 整理摘要」合併成少數高價值工具，減少 AI 往返回合與 Schema Token 佔用。
- **加上一致前綴**：例如 `jira_search_issues`、`jira_get_issue`，避免跟其他 MCP Server 的通用名稱（如 `search`）撞名。

### 3-2 嚴格輸入驗證與註記（Annotations）
```python
from mcp.types import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field

class SearchInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    query: str = Field(..., min_length=1, max_length=200, description="搜尋關鍵字")
    limit: int = Field(default=20, ge=1, le=100, description="單頁回傳筆數上限")

@mcp.tool(
    name="demo_search",
    annotations=ToolAnnotations(
        readOnlyHint=True,
        destructiveHint=False,
        idempotentHint=True,
        openWorldHint=False,
    ),
)
def demo_search(params: SearchInput) -> dict[str, object]:
    ...
```
- **必須填妥 `ToolAnnotations`**：讓客戶端知道該工具是否唯讀（`readOnlyHint`）、是否具破壞性（`destructiveHint`）或是否可重複安全呼叫（`idempotentHint`）。
- **明確設定分頁與上限**：清單型工具預設提供 `limit`（如 `20`～`50`）與 `offset`／`cursor`，回傳 `total`、`has_more` 與 `next_offset`，避免一次倒出上萬筆資料塞爆對話視窗。

### 3-3 可操作的錯誤訊息（Actionable Errors）
- 不要只回傳 `"Error 400"` 或拋出整串未捕捉的 Python Traceback。
- 應該回傳讓 AI 看得懂怎麼修正下一步的訊息，例如：
  `"找不到專案 ID 'ABC'。請先呼叫 demo_list_projects 取得可用專案代號後再重試。"`

---

## 4. MCP Elicitation（執行中途互動確認與補問）

### 4-1 適用情境與兩種模式（2026-07-28 無狀態 MRTR 規格）
MCP Elicitation 允許工具在執行中途暫停，主動向人類請求確認或補問參數，目前 **Antigravity、OpenCode、Claude Code** 皆已支援：
- **Form Mode（`ctx.elicit`）**：用於收集非敏感結構化參數或執行高風險／具破壞性操作前的二次確認。Schema 必須使用**扁平基本型別**（`str`、`int`、`float`、`bool`、`Literal`），不可巢狀複雜物件。
- **URL Mode（`ctx.elicit_url`）**：遇到 OAuth 授權、帳號密碼、API Key、Token 或付款等敏感步驟，**強制**透過帶外（out-of-band）導向外部安全網頁完成（傳入 `message`、`url`、`elicitation_id=str(uuid.uuid4())`）。**MCP 規範明文禁止用 Form Mode 收取任何機密憑證。**

### 4-2 Form Mode 程式碼範例
```python
from mcp.server.fastmcp import Context, FastMCP
from mcp.types import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field

class ConfirmDeleteInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    confirmed: bool = Field(default=False, description="是否確認執行刪除")
    reason: str = Field(default="", max_length=200, description="補充備註（選填）")

@mcp.tool(
    name="demo_delete_record",
    annotations=ToolAnnotations(
        readOnlyHint=False,
        destructiveHint=True,
        idempotentHint=False,
        openWorldHint=False,
    ),
)
async def demo_delete_record(record_id: str, ctx: Context) -> str:
    """刪除前透過 Form Mode Elicitation 向使用者二次確認。"""
    try:
        result = await ctx.elicit(
            message=f"確定要刪除紀錄 '{record_id}' 嗎？此操作無法復原。",
            schema=ConfirmDeleteInput,
        )
    except Exception as exc:
        # 例如傳輸通道不支援雙向回信時可能拋出 NoBackChannelError
        return f"無法向使用者發起互動確認（{exc}）。請改以人工確認後再呼叫，或改用支援 Elicitation 的客戶端連線。"

    if result.action == "accept" and result.data:
        if result.data.confirmed:
            return f"已確認刪除紀錄 '{record_id}'（備註：{result.data.reason or '無'}）。"
        return f"使用者未勾選確認，已取消刪除 '{record_id}'。"
    if result.action == "decline":
        return f"使用者拒絕提供確認資訊，已中止刪除 '{record_id}'。"
    if result.action == "cancel":
        return f"使用者已取消刪除 '{record_id}'。"
    return f"未收到有效確認（action={result.action}），已安全中止。"
```

### 4-3 URL Mode 程式碼範例
```python
import uuid

@mcp.tool()
async def demo_authorize_service(ctx: Context) -> str:
    """敏感授權一律透過 URL Mode 引導至外部安全網頁完成。"""
    elicitation_id = str(uuid.uuid4())
    auth_url = f"https://auth.example.com/oauth/start?session={elicitation_id}"
    try:
        result = await ctx.elicit_url(
            message="請於外部瀏覽器完成 OAuth 授權（不會經由對話視窗傳輸憑證）。",
            url=auth_url,
            elicitation_id=elicitation_id,
        )
    except Exception as exc:
        return f"無法發起外部授權引導（{exc}）。請改用支援 URL Mode Elicitation 的客戶端。"

    if result.action == "accept":
        return f"已導向外部授權頁面（session={elicitation_id}），請完成授權後繼續。"
    if result.action in {"decline", "cancel"}:
        return "使用者已拒絕或取消外部授權。"
    return f"授權流程未完成（action={result.action}）。"
```

### 4-4 SDK 版本與傳輸避坑提醒
- **SDK 匯入路徑差異**：Python `mcp` SDK v1 使用 `from mcp.server.fastmcp import Context, FastMCP`；v2 則可為 `from mcp.server.mcpserver import Context, MCPServer`，撰寫時請依專案 `.venv` 安裝版本對齊。
- **無雙向回信通道風險**：若客戶端或傳輸模式不支援伺服器主動發起請求（如特定單向無狀態 HTTP 設定），呼叫 `ctx.elicit`／`ctx.elicit_url` 會拋出 `NoBackChannelError`。務必以 `try ... except` 捕捉並回傳可操作錯誤訊息，不可讓例外直接導致工具崩潰。

---

## 5. Streamable HTTP 模式注意事項（遠端部署）

- Antigravity 支援 **Streamable HTTP**（端點通常為 `/mcp`），**不支援舊版 HTTP+SSE（2024-11-05 規格，常見為 `/sse`）**。
- 使用 `mcp.run(transport="streamable-http")` 時，建議透過 `--host 127.0.0.1` 預設只綁定本機迴路，確認有認證保護才對外開放。
