---
name: mcp-builder
description: "建立、設計、檢查並接入跨工具共用的本機 Python MCP Server（Model Context Protocol）。當使用者想從零開發 MCP Server、把現有腳本或外部 API 封裝成 FastMCP 工具、導入 MCP Elicitation（互動確認與表單／URL 引導）、設定 Stdio 或 Streamable HTTP 傳輸、排查 MCP stdout 斷線與連線設定錯誤，或將自建 MCP 接入 Antigravity、OpenCode、Claude Code 時務必載入並執行。"
---

# MCP Builder（Python 3.13 FastMCP 開發與三端接線技能）

協助在 **Antigravity、OpenCode、Claude Code** 本機開發環境下，以 Python 3.13（獨立 `.venv` ＋ `FastMCP`）建立結構嚴謹、可跨工具共用的 MCP Server，並完成靜態防呆與實測接線。

> **核心原則**：先判斷是否真的需要做成 MCP；確定要做時，先用骨架腳本建立乾淨的 `.venv` 專案，嚴守 Stdio 不污染 `stdout`、先獨立測通再接進客戶端的兩段式驗證。

---

## 執行流程

### 1. 先評估「該做 MCP 還是 CLI ＋ Skill」
動手前先做快速分流：
- **建議改用 Python CLI ＋ Skill**：只需本機單機讀寫檔案、轉檔或批次處理，且沒有要跨多種 Agent 共用長連線工具介面。
- **適合做成 MCP**：需要讓 Antigravity／OpenCode／Claude Code 共用結構化 API、對接外部服務／資料庫／內網系統，或後續想搭配 `mcp-app-development` 製作對話互動介面。

### 2. 釐清規格並決定存放與傳輸方式
確認四件事後再建專案（大專案依規則先寫 `SPEC.md`）：
1. **工具清單（Tools）**：每個工具的名稱（帶一致前綴）、輸入參數、是否唯讀／具破壞性，以及回傳欄位精簡原則（大清單必做分頁與截斷）。
2. **傳輸模式**：
   - **本機共用首選 `stdio`**：各工具各自以子進程啟動 `.venv` Python 執行。
   - **遠端／跨機或給 Gemini App 網頁版使用**：須架設為 **Streamable HTTP**（`/mcp` 端點＋認證），Antigravity 不支援舊版 `/sse`。
3. **機密與環境**：API Key、帳密一律放 `.env`（同步維護 `.env.example`），禁止寫死於程式碼或設定檔明文。
4. **進階需求分流**：若需要互動前端 UI（`ui://`），後端測通後交棒給 Antigravity 內建 **`mcp-app-development`**；若要連同操作手冊打包成一鍵開關外掛，最後交棒給內建 **`/plugin`**。
5. **互動確認（MCP Elicitation）**：若工具執行中途需要補問參數或確認高風險操作，將人在迴圈（HITL）防護下沉到工具本身——非敏感補問／危險操作確認走 **Form Mode（`ctx.elicit`）**，OAuth／帳密／API Key／付款等敏感流程強制走 **URL Mode（`ctx.elicit_url`）**。

### 3. 用骨架腳本初始化專案（避免手寫漏欄位）
執行本技能附帶的純標準函式庫腳本 [`mcp_scaffold.py`](./scripts/mcp_scaffold.py)（Windows 用 `python` 或 `py -3.13`，Linux／macOS 用 `python3`）：

```bash
python "<本技能所在目錄>/scripts/mcp_scaffold.py" init --name "<mcp-project-name>" --out "<輸出父目錄>" --transport both [--with-elicitation]
```

- 會自動建立 `SPEC.md`、`requirements.txt`、`.env.example`、`.gitignore`、`src/<pkg>/server.py`、`tests/test_server.py` 與 `configs/` 下三端設定檔範本。
- 加上選用旗標 `--with-elicitation` 時，會在 `server.py` 與 `tests/test_server.py` 一併生成 Form Mode 互動確認工具與對應單元測試範本。
- 接續在新建專案目錄建立獨立 `.venv` 並安裝相依套件：
  ```bash
  python -m venv .venv
  .venv\Scripts\python.exe -m pip install -r requirements.txt
  ```

### 4. 實作工具並遵守 FastMCP 規範
實作細節參閱 [`python_fastmcp_guide.md`](./references/python_fastmcp_guide.md)，重點不可違反：
- **Stdio 絕對不可寫入 `stdout`**：所有日誌一律使用 `logging` 導向 `sys.stderr`（或 `print(..., file=sys.stderr)`）。
- **輸入使用 Pydantic `BaseModel`**（`extra="forbid"`、清楚的 `Field(description=...)`），並為每個工具正確標註 `ToolAnnotations`（`readOnlyHint`、`destructiveHint`、`idempotentHint`、`openWorldHint`）。
- **回傳可操作錯誤訊息**：失敗時告知 AI 下一步可改用哪個參數或前置工具，不直接丟出未處理的長篇 Traceback。
- **Elicitation 紅線**：Form Mode（`ctx.elicit`）僅限扁平基本型別（`str`/`int`/`float`/`bool`/`Literal`），**嚴禁收集密碼、API Key、Token 或付款資料**（敏感授權一律改用 `ctx.elicit_url`）；必須完整處理 `accept`／`decline`／`cancel` 並捕捉無回信通道錯誤（如 `NoBackChannelError`）回傳可操作提示。

### 5. 兩段式檢查與三端接線實測
完整開發總覽與四階段分工可參閱 [`mcp_development_planning.md`](./references/mcp_development_planning.md)；詳細設定格式與排查方式參閱 [`client_configs_and_testing.md`](./references/client_configs_and_testing.md)：
1. **靜態防呆檢查**（抓出忘記導向 `stderr` 的 `print`、缺 `encoding="utf-8"`、硬編碼路徑、`.gitignore` 漏排除、Form Mode 敏感欄位／漏處理 `action` 檢查與設定檔錯誤）：
   ```bash
   python "<本技能所在目錄>/scripts/mcp_scaffold.py" check --path "<MCP專案目錄>"
   ```
2. **單元測試與本機接線**：執行 `.venv\Scripts\python.exe -m pytest`，通過後將 `configs/` 對應片段填入目標客戶端設定（留意三家格式差異：Antigravity 用 `mcpServers`、OpenCode 用 `mcp` ＋ `"type": "local"` ＋陣列 `command`、Claude Code 遠端端點必填 `"type": "http"`），最後於客戶端實際觸發工具確認連線成功。
