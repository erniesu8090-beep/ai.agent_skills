# MCP（Model Context Protocol）開發與接線參考指南

> 本文件整理自工作區實務討論與官方規格查證（2026-11-20；2026-12-02 遷入 `mcp-builder/references/` 並對齊現行倉庫分工）。
> 依現行架構定案，自研獨立 MCP Server 專案置於 `tools.projects/`（如 `tools.projects/agy.usage_monitor`）或對應業務群組下（如 `reverse.projects/rea`），不另建 `mcp.projects/` 大倉。

---

## 1. 先判斷：該做成「MCP」還是「CLI ＋ Skill」？

| 類型 | 核心特性 | 最適合情境 |
|---|---|---|
| **Python CLI ＋ Skill** | 無常駐進程、不佔用工具 Schema Token，僅於觸發時載入。 | 本機讀寫檔案、轉檔、資料處理、單機自動化腳本。 |
| **MCP Server** | 結構化 Tool Schema、支援跨 AI 工具共用同一份服務、可長連線或帶 OAuth／遠端存取。 | 對接外部 API／資料庫／內網服務、跨 **Antigravity / OpenCode / Claude Code** 共用，或需搭配對話內互動介面（MCP App）。 |

---

## 2. Antigravity 官方與工作區現有輔助技能分工

| 技能 | 位置／來源 | 用途與適用範圍 |
|---|---|---|
| **`mcp-builder`** | `ai.agent_skills/project/mcp-builder/`（開新 MCP 專案時複製到該專案 `.agents/skills/`） | 專為本機開發環境（**Antigravity、OpenCode、Claude Code**）設計，協助用 **Python 3.13（獨立 `.venv` ＋ `FastMCP`）**建立、靜態檢查並接線標準 MCP Server。 |
| **`mcp-app-development`** | Antigravity 內建技能 | 當 MCP 工具需要**對話內、側邊欄或全頁互動 UI**（`ui://` 單檔 HTML ＋ `@modelcontextprotocol/ext-apps`）時使用（後端測通後再銜接）。 |
| **`/plugin`** | Antigravity 內建技能 | 想把 `mcp_config.json` ＋ 操作用 `skills/` ＋ 常駐 `rules/AGENTS.md`（＋ Logo）打包成可一鍵開關的 Antigravity 外掛套件時使用。 |
| **`/skill-creator`** | `ai.agent_skills/project/skill-creator/` | 製作純技能包（`SKILL.md`）專用，嚴格對齊 **Antigravity ＋ OpenCode ＋ Gemini App** 三平台交集；不負責寫 MCP 程式碼。 |

---

## 3. 跨平台支援範圍（MCP Server 成品 vs 創作技能）

| 產物／傳輸類型 | Antigravity | OpenCode | Claude Code | Gemini App 網頁版（`gemini.google.com`） |
|---|---|---|---|---|
| **本機 Stdio MCP**<br>（最常見：本機 Python `.venv` 子進程） | **支援** | **支援** | **支援** | **不支援**（網頁端無法啟動本機程式） |
| **遠端 Streamable HTTP MCP**<br>（部署為公開 HTTPS `/mcp`） | **支援**（**不支援**舊版 `/sse` 2024-11-05） | **支援** | **支援** | **支援（有條件）**（須透過 Streamable HTTP URL 並搭配 OAuth 2.1 + PKCE 等驗證） |
| **MCP App（`ui://` 互動前端）** | **原生支援** | 未查證是否支援介面渲染（標準工具呼叫支援） | 未查證是否支援介面渲染（標準工具呼叫支援） | 未查證是否支援介面渲染 |
| **MCP Elicitation（Form / URL Mode，2026-07-28 MRTR）** | **支援** | **支援** | **支援** | 依遠端 Streamable HTTP 實作與網頁端支援而定（未實測） |

---

## 4. 建立完整 MCP 的四階段開發流程

### 階段 1：開立獨立專案（建議架構）
- 在 `tools.projects/`（或對應業務分類目錄）下為**每一支 MCP 各自開獨立子資料夾**（例如 `tools.projects/agy.usage_monitor`、`reverse.projects/rea`），各自維護獨立 `.git`、`.venv`、`SPEC.md` 與 `AGENTS.md`（符合工作區兩層內目錄與 GitSync 規範）。
- 可直接使用 `ai.agent_skills` 的骨架腳本初始化：
  ```bash
  py -3.13 "<ai.agent_skills>/project/mcp-builder/scripts/mcp_scaffold.py" init --name "<mcp-name>" --out "<工作區>/tools.projects" --transport both [--with-elicitation]
  ```
  > 若需要工具執行中途向使用者確認或補問參數，可加上 `--with-elicitation` 預先生成 Form Mode 互動確認工具與對應測試骨架。
- 建立獨立 Python 3.13 虛擬環境（不動全域 Python）：
  ```bash
  py -3.13 -m venv .venv
  .venv\Scripts\python.exe -m pip install -r requirements.txt
  ```

### 階段 2：實作後端 Server（FastMCP 關鍵規範）
1. **Stdio 絕對不可污染 `stdout`**：`stdout` 是 JSON-RPC 專屬通道，**所有除錯 log 必須寫到 `sys.stderr`**（使用 `logging.basicConfig(stream=sys.stderr, ...)` 或 `print(..., file=sys.stderr)`）。
2. **工具設計與驗證**：
   - 以工作流切分高價值工具（不要 1:1 照搬 REST API），工具名稱加上一致前綴避免撞名。
   - 使用 Pydantic `BaseModel`（`extra="forbid"`、清楚 `Field(description=...)`）與 `ToolAnnotations`（`readOnlyHint`、`destructiveHint`、`idempotentHint`、`openWorldHint`）。
   - 清單型查詢加上分頁／筆數上限；失敗時回傳可引導 AI 下一步修正的錯誤訊息，不丟未捕捉 Traceback。
3. **機密與路徑**：API Key／帳密放 `.env`（同步維護 `.env.example` 與 `.gitignore`）；路徑用 `pathlib.Path` 推算，文字開檔明確指定 `encoding="utf-8"`。
4. **執行中途互動確認（Elicitation）**：需要人在迴圈（HITL）二次確認或補問時，Form Mode（`ctx.elicit`）限非敏感扁平欄位並妥善處理 `accept`／`decline`／`cancel` 與無回信通道降級；機密憑證／OAuth 授權／付款強制走 URL Mode（`ctx.elicit_url`）。

### 階段 3：（選配）加上互動前端介面
- 若僅需文字／JSON 工具回傳，**跳過此階段**。
- 若需在對話中、側邊欄或全頁渲染互動 UI，觸發 Antigravity 內建 **`mcp-app-development`** 技能。

### 階段 4：兩段式驗證與打包接線
1. **第一段（脫離 AI 單獨測通）**：
   - 靜態檢查（抓 `stdout` print 污染、編碼、`.gitignore` 與設定格式）：
     ```bash
     py -3.13 "<ai.agent_skills>/project/mcp-builder/scripts/mcp_scaffold.py" check --path "<MCP專案目錄>"
     ```
   - 單元測試：`.venv\Scripts\python.exe -m pytest`
   - 協定檢測（選用，有 Node.js 時）：`npx @modelcontextprotocol/inspector .venv\Scripts\python.exe src/<pkg>/server.py`
2. **第二段（接進本機 AI 工具實測）**：
   - 確認設定檔指向該專案自己的 `.venv\Scripts\python.exe`（不要指向全域 Python），並於 Antigravity **Additional Options (`...`) > MCP Servers** 檢查工具列表與實測呼叫。
3. **打包成 Antigravity 外掛（選用）**：
   - 若要將 MCP ＋ 操作 Skill ＋ 注意規則整組一鍵開關，呼叫 **`/plugin`** 打包（MCP Server 名稱加上外掛前綴以免全域撞名）。
   - 詳細的三端（Antigravity / OpenCode / Claude Code）設定檔語法差異與疑難排解請見同目錄 [`client_configs_and_testing.md`](./client_configs_and_testing.md)。
