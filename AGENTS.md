# ai.agent_skills

> 接手工作前先讀 `PROGRESS.md`。
> 寫給 AI 看的專案規則。全域通用規則（語言、.venv、編碼、機密）已在全域規則檔，這裡只寫本專案特有的內容。

## 專案用途

各 AI Agent（Claude Code、Antigravity、OpenCode）的技能母本庫（與 `ai.agent_rules` 規則母本庫對稱）。
目前 `global/` 留空（保留 `global/.gitkeep` 備用，改由按需開關）；所有技能母本（含 `opencode-runner`、`system-remnant-audit`、`codex-imagegen-bridge`、`notebooklm`、`flash-model-align`、`frontend-suite`、`deep-research`、`document-skills` 等）統一收納於 `project/`，供跨專案按需複製或側欄開關。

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

1. 確認各技能目錄結構完整，`SKILL.md` 格式符合標準 frontmatter（可用 `python .agents/skills/skill-creator/scripts/quick_validate.py <skill_dir> --strict` 驗證）。
2. 檢查 Python 腳本語法正確與工具可執行：`python -m py_compile` 涵蓋 `scripts/pack4gemini.py`、`scripts/check_upstream.py` 及各技能 `scripts/*.py`；執行 `python project/system-remnant-audit/scripts/audit_remnants.py`、`python project/frontend-suite/scripts/search.py "fintech dashboard" --domain color --max-results 2`、`python project/frontend-suite/scripts/audit_ui.py --self-test`、`python project/code2image-suite/scripts/render_html_png.py --self-test`、`python project/code2video-suite/scripts/make_frame_grid.py --self-test`、`python project/audio-tts-suite/scripts/tts_mix.py --self-test` 及 `python scripts/pack4gemini.py --list`。
3. 執行部署測試：`cmd /c "set NO_PAUSE=1 && deploy_global_skills.bat"`，確認腳本動態掃描 `global/`（目前為空時顯示略過），並將已降回 `project/` 的本機舊全域副本安全移至資源回收筒；若未來有技能放回 `global/`，仍依本機身分自動分流（管制機僅部署 Antigravity 與 OpenCode 兩家，略過 `codex-imagegen-bridge`；非管制機自動偵測 Claude Code 與 Codex，加 `--all` 可強制全裝四大目錄）。支援 `NO_PAUSE=1` 略過結束暫停。
4. 確保無機密檔案（如 cookies.json、.env）或暫存檔（`__pycache__`、`upload2gemini/*.zip`）被納入版控。
