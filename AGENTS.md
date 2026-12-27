# ai.agent_skills

> 接手工作前先讀 `PROGRESS.md`。
> 寫給 AI 看的專案規則。全域通用規則（語言、.venv、編碼、機密）已在全域規則檔，這裡只寫本專案特有的內容。

## 專案用途

各 AI Agent（Claude Code、Antigravity、OpenCode）的技能母本庫（與 `ai.agent_rules` 規則母本庫對稱）。
集中維護全域技能母本（`global/opencode-runner`、`global/system-remnant-audit`、`global/codex-imagegen-bridge`、`global/notebooklm`、`global/flash-model-align`、`global/frontend-suite`、`global/deep-research`）與專案備用技能母本（`project/` 辦公文檔、研究視覺化、視差敘事、生圖、影音等），供跨專案複用與部署。

## 目標執行環境

- 開發在：住家開發機／公司開發機
- 執行在：住家開發機／公司開發機／管制機（依技能性質分流）

## 業務規則

- 倉庫採用實體二分目錄結構：`global/`（全域通用技能）與 `project/`（專案專屬備用技能）。
- 每個技能為該分類下的獨立子資料夾，根目錄必須具備 `SKILL.md`（包含 YAML frontmatter：name、description）。
- 全域技能維護以本倉庫為單一真實來源（SSOT），全域部署一律透過本倉庫之 `deploy_global_skills.bat` / `deploy_global_skills.sh` 執行。

## 不可更動的部分

- 現有技能對外規範的呼叫參數與安全旗標（如 OpenCode 的 `--agent plan`、`--auto`、`< nul`，以及 Codex `codex exec` 的 `--skip-git-repo-check --sandbox workspace-write` 與管線 `-` / `stdin=subprocess.DEVNULL` 防卡死規範）不可隨意刪改。

## 修改後的驗證方式

1. 確認各技能目錄結構完整，`SKILL.md` 格式符合標準 frontmatter（可用 `python .agents/skills/skill-creator/scripts/quick_validate.py <skill_dir>` 驗證）。
2. 檢查 Python 腳本語法正確與唯讀健檢可執行：`python -m py_compile project/gemini-web-imagegen/scripts/gemini_web_gen.py global/system-remnant-audit/scripts/audit_remnants.py global/flash-model-align/scripts/safe_ops.py global/frontend-suite/scripts/slop_lint.py project/research-visuals/scripts/nb3.py` 及 `python global/system-remnant-audit/scripts/audit_remnants.py`。
3. 執行全域技能部署測試：`cmd /c "echo. | deploy_global_skills.bat"`，確認部署結果符合本機身分——非管制機自動偵測 Claude Code 與 Codex（有裝才部署至 `~/.claude/skills/` 與 `~/.codex/skills/`，有裝 Codex 才部署 `codex-imagegen-bridge`；加 `--all` 可強制全裝四大目錄）；管制機（自動偵測 `GEMINI.md` 之 `THIS MACHINE: controlled` 或傳入 `controlled` 參數）僅同步 Antigravity 與 OpenCode 兩家，並略過 `codex-imagegen-bridge`。支援 `NO_PAUSE=1` 略過結束暫停。
4. 確保無機密檔案（如 cookies.json、.env）被納入版控。
