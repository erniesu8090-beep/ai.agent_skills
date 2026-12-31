---
name: opencode-runner
description: 調用 OpenCode CLI 作為獨立子代理（Subagent）執行跨引擎唯讀審查、代碼檢查或獨立比對任務。當使用者提到「OpenCode 審查」、「調用 OpenCode」、「換模型挑錯」、「獨立比對」、「交叉驗證」，或在大改動/高風險邏輯（登入、權限、金流、檔案刪除）完成後需要獨立審查時載入。提供安全唯讀鎖定（--agent plan）、stdin 空輸入防卡死封裝、動態工作池並行控制與模型選用建議。
---

# OpenCode CLI Runner (子代理執行器)

本 Skill 提供將 OpenCode 當作外部獨立子代理（Subagent）調用時的執行指引、模型選用建議與防卡死命令規範。

## 適用情境

- **唯讀代碼挑錯與審查**：完成大改動或高風險邏輯（登入、權限、金流、檔案刪除）後，呼叫獨立模型換角度挑錯。
- **獨立模組比對與分析**：單次、非互動式的檔案分析或技術驗證，不污染主對話的上下文。

## 命令調用安全規範（防卡死與唯讀鎖定）

在終端機或背景子進程執行 OpenCode CLI 時，為避免 CLI 因等待 stdin EOF 輸入信號而無限期卡住，**並強制鎖定唯讀權限避免竄改檔案**，必須遵循以下格式（預設帶入 Plan 唯讀模式與 DeepSeek V4.1 Flash Free + High）：

### 1. Windows (CMD / PowerShell)
```cmd
cmd /c "set OPENCODE_DISABLE_CLAUDE_CODE=1 && opencode run --agent plan -m opencode/deepseek-v4.1-flash-free#high --auto \"<任務提示詞>\" < nul"
```

> **Windows `.CMD` 參數截斷避坑**：npm 安裝的 `opencode.CMD` 以 `%*` 轉傳參數，遇到提示詞內換行符（`\n`）會直接截斷後續內容。以腳本派發長提示詞或多重子代理時，優先直呼 `%APPDATA%\npm\node_modules\@opencode\cli\bin\opencode.exe`（搭 `stdin=subprocess.DEVNULL` 與 `env["OPENCODE_DISABLE_CLAUDE_CODE"] = "1"`），並保持提示詞單行。

### 2. Linux / macOS (Bash / Zsh)
```bash
OPENCODE_DISABLE_CLAUDE_CODE=1 opencode run --agent plan -m opencode/deepseek-v4.1-flash-free#high --auto "<任務提示詞>" < /dev/null
```

### 核心參數解析：
- `OPENCODE_DISABLE_CLAUDE_CODE=1`：**【阻斷回退載入】** 防止 OpenCode 自動回退掃描 `~/.claude/skills/` 與 `CLAUDE.md`，避免無關技能與規則佔用免費版 20 萬上下文額度。
- `--agent plan`：**【核心唯讀鎖定】** 強制指定 OpenCode 內建的 Plan 規劃模式，從底層沒收所有檔案修改工具，保證子代理絕不變更或覆寫任何專案檔案。
- `--auto`：自動確認所有非高危操作，避免在無人值守時跳出互動提示而停滯。
- `< nul` / `< /dev/null`：強制導向空輸入，確保 stdin 立即傳送 EOF 信號，不卡死背景執行緒。

---

## 子代理數量與派工規範（動態工作池 Worker Pool：線上最多 3 個）

為防止打穿 OpenCode 免費閘道的動態容量池導致 429 限速（`Rate limit exceeded`），並兼顧執行效率與時間最佳化，多子代理調用遵循「**階梯式錯峰啟動 ＋ 動態工作池（Worker Pool，線上上限 3 個）**」機制：

- **預設數量**：**1 個**（日常單檔挑錯、讀大檔或一般審查，派 1 個子代理即可完成）。
- **多子代理需求**：依任務複雜度或使用者指定，**總任務數量不設死上限**（例如可派 4～5 個獨立視角審查）。
- **執行方式（動態工作池機制）**：
  1. **階梯式錯峰啟動**：多個任務同時發起時，**各進程啟動間隔 5～10 秒**，避免在同一微秒向 API 端點發出連線衝擊（防 Burst Rate Limit）。
  2. **線上並行上限 3 個（Concurrency Limit = 3）**：在背景同時運行的子代理**最多維持 3 個**，確保端點連線池穩定與本機資源健康。
  3. **動態遞補（Sliding Window）**：當線上任一子代理完成執行並退出後，**立即自動補上隊列中的下一個子代理**，直到所有子代理全數完成。
  4. **非同步背景收集與收網**：各子代理在背景執行並將審查結果獨立輸出至系統臨時目錄（如 `$env:TEMP\opencode_review_*.txt` 或 `/tmp/opencode_review_*.txt`，避免在專案根目錄產生暫存垃圾），全數完成後由主代理一次收斂並彙整回報。

---

## 模型選用指引

未特別指定時，**一律預設採用「DeepSeek V4.1 Flash Free + High」**：

1. **預設首選：OpenCode Free DeepSeek**（`opencode/deepseek-v4.1-flash-free#high`）：
   - **配置**：模型 `opencode/deepseek-v4.1-flash-free`，思考深度指定為 `#high`。
   - **優點**：免扣額度、具備高思考深度（High effort），最適合唯讀審查與抓漏。
   - **注意**：Context 上限為 20 萬 tokens；採用動態共享容量池，嚴格遵守上述線上最多 3 個並行之動態工作池規範。
2. **其他自選或本機模型**：
   - 使用者可視需要指定其他模型（例如本機 Ollama、GLM Free 或其他已配置的推論引擎）。
3. **管制機環境限制**：
   - 在公司內部管制機（`controlled`）上，因外網受限，**嚴禁調用需要未授權外部網路連線的 API（例如 OpenRouter 等）**，僅可使用本機或核准之網路通道。

---

## 任務提示詞最佳實踐

1. **堅持唯讀審查**：提示詞開頭明確要求「請只檢查並挑出程式碼瑕疵、邏輯漏洞或風險，不要直接修改檔案」。
2. **精簡輸出格式**：要求「以繁體中文（台灣）條列疑點與建議修改方向（附帶檔名與行號）」，避免子代理輸出冗長贅字，方便主代理快速收網決策。
3. **限定讀取範圍省 Token**：派工時直接列出目標檔名／路徑與審查重點，要求聚焦指定檔案、禁止無關全倉掃描，避免免費版 20 萬上下文被大量工具讀取消耗。
4. **單行化與任務識別置頂（多子代理必守）**：提示詞一律壓成純單行（不含 `\n`／`\r`），並將「`【任務 X/N：主題】` 與專屬目標檔案清單」放在最開頭，避免被 Windows `.CMD` 截斷。
