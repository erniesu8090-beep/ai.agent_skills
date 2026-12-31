# 三端客戶端接線、測試與交付指南

## 1. 兩段式測試與驗證流程

### 第一段：脫離 AI 單獨測通 Server
1. **靜態規範檢查**：執行本技能提供的腳本，確認無 `stdout` print 污染與設定檔格式錯誤：
   ```bash
   python "<本技能所在目錄>/scripts/mcp_scaffold.py" check --path "<MCP專案目錄>"
   ```
2. **單元測試**：執行該 MCP 專案的 `.venv` 測試：
   ```bash
   .venv\Scripts\python.exe -m pytest
   ```
   - 若工具包含 **MCP Elicitation**，單元測試可用簡易 mock `Context` 覆蓋 `accept`、`decline`、`cancel` 與無回信通道例外（`NoBackChannelError`）路徑。
3. **互動式協定檢測（選用，有 Node.js 環境時）**：使用 MCP 官方 Inspector 實際模擬客戶端呼叫工具、檢視 Schema 與實測 Elicitation 互動表單彈窗：
   ```bash
   npx @modelcontextprotocol/inspector .venv\Scripts\python.exe src/<pkg>/server.py
   ```

### 第二段：接進本機 AI 工具實測

> 務必指向該 MCP 專案**自己的 `.venv` Python 執行檔**（例如 `<專案絕對路徑>/.venv/Scripts/python.exe`），不要指向全域 `python`。

---

## 2. 三大本機工具設定檔對照

### (1) Antigravity（全域或外掛）
- **設定位置**：`~/.gemini/config/mcp_config.json`（或打包進 Plugin 的 `mcp_config.json`）
- **本機 Stdio 範例**：
  ```json
  {
    "mcpServers": {
      "my-mcp-server": {
        "command": "<專案絕對路徑>/.venv/Scripts/python.exe",
        "args": ["<專案絕對路徑>/src/<pkg>/server.py"],
        "env": {
          "PYTHONUTF8": "1"
        }
      }
    }
  }
  ```
- **遠端 Streamable HTTP 範例**：
  ```json
  {
    "mcpServers": {
      "my-remote-mcp": {
        "url": "https://example.com/mcp"
      }
    }
  }
  ```
- **UI 檢查位置**：Antigravity 右上角 **Additional Options (`...`) > MCP Servers** 確認已連線且工具清單正確出現。

### (2) OpenCode（`opencode.jsonc`）
- **注意差異**：頂層鍵名是 **`"mcp"`**（不是 `mcpServers`），且本機類型用 **`"type": "local"`**、命令放成陣列 **`"command": [...]`**、環境變數叫 **`"environment"`**。
- **設定位置**：`~/.config/opencode/opencode.jsonc`（或專案根目錄 `opencode.jsonc`）
- **本機 Stdio 範例**：
  ```jsonc
  {
    "mcp": {
      "my-mcp-server": {
        "type": "local",
        "command": [
          "<專案絕對路徑>/.venv/Scripts/python.exe",
          "<專案絕對路徑>/src/<pkg>/server.py"
        ],
        "environment": {
          "PYTHONUTF8": "1"
        },
        "enabled": true
      }
    }
  }
  ```

### (3) Claude Code（`.mcp.json`）
- **注意差異**：遠端 HTTP 端點必須明確加上 **`"type": "http"`**，否則會被判定為 `stdio` 格式錯誤。
- **設定位置**：專案根目錄 `.mcp.json`（或使用者層 `~/.claude.json`）
- **本機 Stdio / 遠端 HTTP 範例**：
  ```json
  {
    "mcpServers": {
      "my-mcp-server": {
        "type": "stdio",
        "command": "<專案絕對路徑>/.venv/Scripts/python.exe",
        "args": ["<專案絕對路徑>/src/<pkg>/server.py"],
        "env": {
          "PYTHONUTF8": "1"
        }
      }
    }
  }
  ```

---

## 3. 後續進階交接（何時交棒其他技能）

1. **想為工具加上對話內／側邊欄互動 UI**：
   MCP Server 本體測通後，若想讓回傳結果渲染成可點擊介面，改為載入 Antigravity 內建的 **`mcp-app-development`** 技能（加入 `ui://` HTML 資源與 `@modelcontextprotocol/ext-apps`）。
2. **想把 MCP ＋ 操作 Skill ＋ 注意規則打包成一鍵開關套件**：
   在 Antigravity 直接呼叫內建 **`/plugin`** 技能，將 `mcp_config.json`、對應操作 Skill 與 `rules/AGENTS.md` 打包成單一 Plugin（記得將 Server 名稱加上外掛前綴，避免與其他全域設定撞名）。
