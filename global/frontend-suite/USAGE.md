# frontend-suite 使用說明（給人看的速查表）

> 本技能已升格為**全域技能**，由 `ai.agent_skills/deploy_global_skills.bat`（或 `.sh`）自動同步至四大 AI Agent 全域目錄；AI 讀取的正式規格在同目錄的 `SKILL.md`。

---

## 一、全域安裝位置

執行 `deploy_global_skills.bat`（Windows）或 `sh deploy_global_skills.sh`（Linux/macOS）後，會自動部署至：
- Antigravity：`~/.gemini/config/skills/frontend-suite/`
- Claude Code：`~/.claude/skills/frontend-suite/`
- Codex：`~/.codex/skills/frontend-suite/`
- OpenCode：`~/.config/opencode/skills/frontend-suite/`

目錄結構：

```text
<Agent 全域技能目錄>\frontend-suite\
  ├── SKILL.md
  ├── USAGE.md
  ├── references\
  ├── scripts\
  ├── themes\
  └── examples\
```

> **提醒**：剛部署更新後，建議**開一個新對話**（或直接說「請先讀 `frontend-suite` 技能」），讓 Agent 重新載入最新版本。

---

## 二、四種模式常用指令（可直接複製改字）

點名 `frontend-suite` 是最穩、最不會漏讀規範的下法：

### 1. Mode A｜從零做新網頁／儀表板
> 「用 `frontend-suite` 幫我做一個 ○○ 網頁／儀表板，先定三維度氣氛光譜並寫一份 `DESIGN.md`，再從首屏（Hero）開始做。」

### 2. Mode B｜Audit 唯讀健檢（只查不改）
> 「用 `frontend-suite` 的 Audit 模式檢查 `index.html`，跑一下 `slop_lint.py` 幫我抓 AI 味和破版，先出報告不要改檔。」

### 3. Mode C｜Redesign 安全翻新既有網頁
> 「用 `frontend-suite` 的 Redesign 模式翻新這個介面，原本的按鈕、表單和資料都不能壞，改完跑 `slop_lint.py` 驗證。」

### 4. Mode D｜Study 設計 DNA 萃取與反推 `DESIGN.md`
> 「用 `frontend-suite` 的 Study 模式讀這包專案的程式碼（或我貼的參考截圖），幫我產出一份 `DESIGN.md` 放專案根目錄。」

---

## 三、自動觸發與手動跑檢查腳本

- **自動觸發**：放對路徑後，對話中提到「設計網頁 / 儀表板 / 介面翻新 / 去 AI 味 / 檢查版面」時，AI 通常會自動載入 `SKILL.md`；但若希望嚴格走完整流程（`DESIGN.md`、`slop_lint.py`、不變條約），開頭直接加上「用 `frontend-suite`…」最保險。
- **手動執行靜態去 AI 味檢查**（純 Python 3 標準庫，免裝 Node.js）：
  ```powershell
  # 基礎掃描（僅 FLOOR 違規會回傳 exit code 1）
  python .agents/skills/frontend-suite/scripts/slop_lint.py index.html

  # 嚴格模式（連 REFLEX 警訊也視為不通過）
  python .agents/skills/frontend-suite/scripts/slop_lint.py .\src --strict-reflex

  # 輸出 JSON 格式報告
  python .agents/skills/frontend-suite/scripts/slop_lint.py index.html --json
  ```
