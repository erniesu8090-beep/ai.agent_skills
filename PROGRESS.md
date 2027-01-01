# PROGRESS　進度與交接

> 最後更新：2027-01-01（住家開發機）
> 新對話接手：先讀 `AGENTS.md` → 本檔

## 一、目前階段

**維護中**。

- 最後一次 commit：`13c5140`（docs(progress): 記錄 11/12 前端去 AI 美學規範架構定案與進度交接）

已完成：

1. 建立 Git 倉庫、`AGENTS.md`、`README.md`。
2. 收納三大共用技能：`gemini-web-imagegen`、`google-flow-bridge`、`opencode-runner`。
3. 全面清點本機（住家開發機 home）全域、外掛與各專案技能安裝位置與清冊。
4. 確立二分架構（全域唯一 `opencode-runner`；多媒體、辦公與前端排版技能保留為專案備用庫）。
5. 與 `ai.agent_rules` 徹底獨立解耦：`ai.agent_rules` 刪除 `templates/skills/` 與部署邏輯；建立本倉庫之 `deploy_global_skills.bat` 與 `deploy_global_skills.sh`，通過三大全域目錄部署驗證。
6. 收納 Anthropic 官方文檔四件套（`xlsx`、`pdf`、`docx`、`pptx`）與 `skill-creator` 至 `project/` 專案備用母本庫，作為跨專案調用與進階辦公/技能開發範本。
7. 清理專案根目錄搬移殘留之快取資料夾，確保倉庫結構嚴格遵循 `global/` 與 `project/` 二分規範。
8. 為本專案 `ai.agent_skills` 安裝 `.agents/skills/skill-creator`，作為本倉庫開發、優化與評測 Agent 技能之常駐專案技能。
9. 將辦公文檔四件套（Word、Excel、PPT、PDF）重構合併為單一聚合技能 `project/document-skills/`，採 Router 架構分流與共用 `scripts/office/` 去重，並安全移除原分散目錄。
10. 依據 `/skill-creator` 標準將前端 GUI 美學四件套（`frontend-design`、`theme-factory`、`web-artifacts-builder`、`webapp-testing`）重構合併為單一聚合技能 `project/frontend-suite/`，採四本柱 Router 架構分流與資源整合。
11. 移除 `global/frontend-design/` 並移入 `_pending_delete_/`，更新 `deploy_global_skills.bat` / `.sh`，加入自動清理各 Agent 下線技能邏輯，全域技能收斂為唯一之 `opencode-runner`。
12. 將 Web 3D 檢視器技能 `threejs` 自 `ai.agent_rules` 遷入 `project/threejs/` 作為專案備用母本，補齊雙庫解耦與 README 技能清單（2026-11-10）。
13. 前端 UI「去 AI 樣板味」美學規範入全域規則（2026-11-12）：經使用者確認採「美學規範入全域規則，重型套件留專案備用」架構，將「暖米白底色、石墨炭灰、機能邊條編碼、克制圓角」等反 AI 樣板原則寫入 `ai.agent_rules/global_rules.md` 第 7 節並完成全域派發；`project/frontend-suite/` 完整 React+shadcn+Playwright 套件則維持專案備用庫按需取用。
14. 將外層 `colab-notebook`（Google Colab 雲端 GPU 筆記本技能）與既有 `project/jupyter-notebook` 合併重構為單一雙支柱聚合技能 `project/notebook-suite/`，採 Router 架構分流本機 Jupyter（實驗/教學）與雲端 Colab GPU 筆記本，並將原目錄安全移入 `_pending_delete_/`（2026-11-14）。
15. 新增全域技能 `global/system-remnant-audit/`（含 `SKILL.md` 與跨平台唯讀盤點腳本 `scripts/audit_remnants.py`），並升級 `deploy_global_skills.bat` / `.sh` 支援同步 `scripts/` 子目錄至四大 Agent 全域技能目錄（2026-11-14）。
16. 單份極簡瘦身 `skill-creator` 並通過全庫驗證（2026-11-14）：移除重複之 `project/skill-creator/` 與 `.agents/skills/skill-creator/` 內重型 Eval 評測模組（移入 `_pending_delete_/`），僅留單份核心規範（`SKILL.md`、無第三方相依之 `quick_validate.py`、`package_skill.py`）；同步微調 `global/opencode-runner/SKILL.md` description 移除角括號，使全庫 11 個技能全數通過 `quick_validate.py` 驗證並完成四大 Agent 全域部署，更新 `AGENTS.md`、`README.md` 與 `PROGRESS.md`。
17. 納管並修補全域生圖橋接技能 `global/codex-imagegen-bridge/`（2026-11-14）：追查今日 `作圖風格` 專案 `codex exec` 卡死在 `Reading additional input from stdin...` 與雙引號遭 `codex.cmd` 拆散問題，將 `codex-imagegen-bridge` 正式收入 `global/` 統一維護，改為無 BOM UTF-8 管線傳參（`$prompt | codex exec ... -`）並補齊 Python `subprocess.DEVNULL` 與禁用 `--dangerously-skip-permissions` 規範；更新 `deploy_global_skills.bat` / `.sh` 部署至 Antigravity、Claude Code、OpenCode 三大全域目錄並通過全庫驗證。
18. 升級 `.agents/skills/skill-creator/` 為跨平台極簡強化版並統一單行 `description`（2026-11-14）：吸收整合三平台版核心腳本（`init_skill.py`、`quick_validate.py`、`package_skill.py`，不納入重型與缺檔之 `eval-viewer/` 與 `agents/`），補齊五大平台（Antigravity、Claude Code、Codex、OpenCode、Gemini App）規範，新增 24KB 上限、單行 `description` 嚴格檢查與 `--gemini` 白名單打包；同步將 `project/notebook-suite/SKILL.md` 改為單行 `description`，通過全庫 12/12 `--strict` 驗證與腳本實測。
19. 吸收 `heydamir/unslop` 精華併入 `project/frontend-suite/`（2026-11-21）：經評估不整包引入（剔除 32KB 原文中的 Story video、RTL 與展示圖庫），將其 AI 味診斷表、Heavy/Light/No slop 分級、5 行方向門檻與 9 道順序翻修量化規範濃縮寫入 `project/frontend-suite/references/unslop-audit.md`（保留 CC BY 4.0 `@heydamir` 署名並與全域第 7 節美學協調），更新 `project/frontend-suite/SKILL.md` 雙模式分流與 `README.md` 來源說明，全庫驗證與全域部署回歸通過。
20. 吸收 `Nutlope/hallmark` v2 去 AI 味精華並與 `unslop` 雙向整併至 `project/frontend-suite/`（2026-11-23）：整合 Pre-flight 真實素材盤點、Hero 先行隔離審查、Floor/Reflex/Finish 三級品質閘門與 Audit/Redesign/Study 模式至 `references/anti-slop-gates.md`；新增免 Node 相依的純 Python 靜態去 AI 味檢查腳本 `scripts/slop_lint.py`；於 `references/webapp-testing.md` 補齊多寬度 RWD 溢出檢查流程，並與 `unslop-audit.md` 之 9 步翻修順序完成 SKILL 路由整併，通過 `--strict` 驗證與樣本 HTML 實測。
21. 吸收 `google-labs-code/stitch-skills`（Apache-2.0）離線精華併入 `project/frontend-suite/`（2026-12-06）：剔除與全域美學衝突之大圓角與無限微動畫，新增 `references/design-system-spec.md`（三維度氣氛光譜、`DESIGN.md` 七段式規格書範本、既有原始碼離線反推流程與口語轉 UI 術語對照表）；於 `references/anti-slop-gates.md` 與 `scripts/slop_lint.py` 補齊 `h-screen-ios-jump`、`ai-slash-year-label`、`scroll-filler-text`、`layout-thrashing-transition` 4 條靜態檢查規則，並同步更新 `SKILL.md`、`README.md` 與 `PROGRESS.md`。
22. 納管並濃縮繁中化 `global/notebooklm/`（`notebooklm-py` CLI v0.8.7，2026-12-11）：針對本機 `notebooklm.exe` v0.8.7 最新版官方技能進行濃縮繁中化，產出符合 24KB 上限與單行 `description` 規範之 `global/notebooklm/SKILL.md`（納入 `master_token.json` 無頭認證、`--passive` 唯讀診斷、`source wait` exit 2 vs `artifact`/`research wait` exit 1 區分、`language set` 權限邊界、`mind-map` 免 `artifact wait`、`--run-id` 並發研究、`usage`/`copy`/`collection`/`artifact retry` 新指令與 `resolve_chat_reference_passage()` Python API）；更新 `deploy_global_skills.bat` / `.sh`、`README.md` 與 `AGENTS.md`，並完成 `--strict` 驗證與四大 Agent 全域同步。
23. 收錄全域技能 `global/flash-model-align/`（2026-12-20）：從參考資料夾完整收錄 `SKILL.md`、`.geminiignore`、`references/manifest_and_undo_guide.md` 與 `scripts/safe_ops.py`（排除 `__pycache__`），將 Windows Python 指令由 `py -3.13` 修正為跨版本相容的 `python`（相容 Python 3.10+）；升級 `deploy_global_skills.bat` / `.sh` 支援同步 `references/` 子目錄至四大 Agent，並同步更新 `AGENTS.md`、`README.md` 與通過驗證。
24. 全套收錄 `google-gemini/demolab`、`frontend-suite` 升格全域並取消暖米白寫死（2026-12-27）：將 `project/frontend-suite/` 整包移至 `global/frontend-suite/`，整合 `gemini-frontend-design`（首屏依用途分流、3 字級紀律、`tabular-nums`、零裝飾雜訊與依主題選色）並放寬 `SKILL.md`、`anti-slop-gates.md`、`design-system-spec.md`、`unslop-audit.md` 與 `slop_lint.py` 寫死之暖米白/炭黑預設與純白底警告；收錄 `global/deep-research/`、`project/research-visuals/`（在地化生圖優先順序）與 `project/nano-banana-parallax/`（拆分 `references/parallax-engineering.md` 使主 `SKILL.md` 低於 24KB）；升級 `deploy_global_skills.bat`/`.sh` 支援 `USAGE.md`、`themes/`、`examples/` 並聯動更新 `ai.agent_rules`。
25. 參考並吸收外部 `ai-skill` 分支全套精華（2026-12-31）：收入 6 個新技能至 `project/`（`code2image-suite`、`code2video-suite`、`audio-tts-suite`、`mcp-builder`、`deploy-nas`、`gemini-app2agy-style`）；雙向融合升級 6 個既有技能（`.agents/skills/skill-creator` 補齊 `.geminiignore`/UTC 時間戳/資料夾名核對、`global/frontend-suite` 補入 11 領域離線 BM25 `search.py` + `data/*.csv` 與 6 視窗 `audit_ui.py` 並維持主題中立、`global/flash-model-align` 吸收防截斷/總數閉環/`-LiteralPath`/公文民國年月日模式與 `safe_ops.py` 長路徑、`project/document-skills` 同步上游更新與工程報告排版/NotebookLM 打包、`global/opencode-runner` 補 `OPENCODE_DISABLE_CLAUDE_CODE=1` 與限定範圍、`global/system-remnant-audit` 吸收深層陳舊子目錄巡檢與遞迴 `.bak` 分組）；導入 `scripts/pack4gemini.py`（+`.bat`/`.vbs`）與 `scripts/check_upstream.py`；升級 `deploy_global_skills.bat`/`.sh` 支援 `data/` 與 `.geminiignore` 同步，通過全庫嚴格驗證、腳本測試與全域部署回歸。
26. 對齊外部版清空 `global/` 改為按需開關（2026-12-31）：將原 `global/` 內 7 個技能全數移至 `project/`（保留 `global/.gitkeep` 備用）；升級 `deploy_global_skills.bat`/`.sh` 為動態掃描 `global/`（空時略過），並將已降回 `project/` 的本機舊全域副本安全移至資源回收筒；同步更新 `scripts/upstream_sources.json`、`project/code2image-suite/SKILL.md`、`AGENTS.md`、`README.md` 與本檔。
27. 收錄 24 個 Godot／遊戲開發全域技能至 `project/` 並移出全域（2026-12-31）：將原 `~/.gemini/config/skills/` 中的 8 個通用遊戲開發技能與 16 個 Godot 4.7 技能複製進 `project/`（將 `description` 收斂為單行以通過 `--strict`），再將全域原件安全移至 Windows 資源回收筒（全域僅留 `prompt-audit`）；全庫 47/47 通過 `quick_validate.py --strict`。
28. 整併 24 個遊戲／Godot 技能為雙 Router 聚合套件（2026-12-31）：將 16 個 `godot-*` 整併為 `project/godot-suite/`（31 份參考檔 + `scripts/check_godot_project.py`），將 8 個通用遊戲開發技能整併為 `project/game-dev-suite/`（17 份參考檔），修正內部相對連結後 0 斷鏈，並將原 24 個分散資料夾移至 Windows 資源回收筒。
29. 新增專案治理三核心 Router 聚合套件 `project/project-governance-suite/`（2027-01-01）：整合 Lauren Tan（`@poteto` / `pstack`）提出之 `/design-principles`、`/project-goals`、`/empirical-research` 三支柱指南與即用範本，明訂與既有 `AGENTS.md`/`SPEC.md`/`PROGRESS.md` 的分工邊界與回寫閉環，並通過 `quick_validate.py --strict`、斷鏈檢查與 `pack4gemini.py --list` 驗證。
30. 升級對齊 Three.js r188 規範（2027-01-01）：將 `project/threejs/SKILL.md` 由 r170 升至 r188（CDN 改 `three@0.188.0`、範本改 `PCFShadowMap` / `ACESFilmicToneMapping` / `THREE.Timer` + `setAnimationLoop`，補 WebGPU/TSL 入口與 r188 棄用對照表，原 r170 繁中文件保留為基礎觀念參考）；同步於 `project/code2video-suite/references/threejs-and-gif-guide.md` 補齊 r188 破壞性變更（`LightProbeGrid`、移除 27 個舊後處理 pass、TSL `positionGeometry`、`GPUTimer`、`LOD.transition`、`renderer.info.resources`），並更新 `README.md` 與本檔。

## 二、使用者已確認的事

- **前端 UI「去 AI 味」採美學入全域規則、重型套件留專案架構（2026-11-12 使用者確認）**：使用者重視介面視覺去 AI 樣板感（避免科技深藍、純白與紫藍漸層，偏好大林煉油廠儀表板式之暖米白底色、石墨深炭灰與機能性邊條）。定案將該核心美學與色票規範寫入 `ai.agent_rules` 全域規則，使所有 Agent 在任何專案或隨手寫 HTML 時皆能零額外 Token 負擔直覺套用；而具備 Vite、shadcn/ui 與 Playwright 之完整大型套件 `project/frontend-suite/` 仍維持專案專屬備用庫。
- **技能架構定案為二分法**：只區分「全域技能（Global）」與「專案專屬技能（Project-specific）」，不設中間領域層（2026-11-08 使用者確認）。
- **母本庫對稱定位**：本倉庫定位為各 AI Agent 的**技能母本庫**，與 `ai.agent_rules` 規則母本庫功能完全對稱；兩者各自獨立無相依（2026-11-08 使用者確認）。
- **全域技能收納項**：收納 `opencode-runner`（跨引擎唯讀審查規範）、`system-remnant-audit`（四大 Agent 與 Windows Jump Lists 唯讀歷史殘骸盤點，2026-11-14 新增）與 `codex-imagegen-bridge`（跨工具調用本機 Codex `$imagegen` 生圖橋接，2026-11-14 納管並修補 stdin 卡死與引號拆參）。全域真實維護母本定於 `ai.agent_skills\global\`。原 `frontend-design` 依使用者需求改為併入專案備用之 `project/frontend-suite/` 按需載入（2026-11-10 使用者確認）。
- **專案備用技能處置**：前端 GUI 美學全功能套件（`frontend-suite`）、辦公文檔四件套（`document-skills`）、生圖/影音（`gemini-web-imagegen`、`google-flow-bridge`）等確認屬專案專屬性質（非全域），保留在 `ai.agent_skills\project\` 作為備用與共用範本庫，待未來特定專案需要時再複製進該專案的 `.agents/skills/`（2026-11-08 及 2026-11-10 使用者確認）。原重複的 `project/skill-creator/` 已整併移除，僅於 `.agents/skills/skill-creator/` 保留單份極簡強化版（`SKILL.md`、`init_skill.py`、`quick_validate.py`、`package_skill.py`）作為本倉庫開發、驗證與打包工具（2026-11-14 使用者確認）。
- **專案專屬技能部署原則**：隨專案各自的 Git 倉庫版本控管與同步，免額外安裝腳本或全域設定。

## 三、待使用者決定（下次討論從這裡開始）

（目前沒有）

## 四、已查證的重要發現（本機技能清點總表）

### 1. 三大 AI Agent 全域技能安裝位置（User Global Skills）

三大 Agent 在本機的使用者全域技能目錄均已實測定位，目前均已安裝 `opencode-runner`：

| Agent | 全域技能安裝目錄 | 目前已安裝技能 | 說明 |
|---|---|---|---|
| **Antigravity** | `C:\Users\jagger\.gemini\config\skills\` | `opencode-runner` | Antigravity 全域自訂技能目錄 |
| **Claude Code** | `C:\Users\jagger\.claude\skills\` | `opencode-runner` | Claude Code 全域技能目錄 |
| **OpenCode** | `C:\Users\jagger\.config\opencode\skills\` | `opencode-runner` | OpenCode 全域技能目錄 |

---

### 2. Antigravity 平台內建與已啟用外掛技能（Platform Built-in & Plugins）

由 Antigravity 系統與安裝之外掛插件自動載入的技能：

#### (1) 系統內建技能（Built-in Skills）
- **安裝路徑**：`C:\Users\jagger\.gemini\antigravity\builtin\skills\`
- **技能清冊**：
  1. `agy-customizations`：Antigravity Customization System 完整指引與客製化擴充規範。
  2. `antigravity_guide`：Antigravity (AGY) 2.0 / CLI / IDE 完整操作與設定手冊。
  3. `automation`：互動式設計與建立排程背景自動化任務。
  4. `generative_ui`：生成式 UI 與互動式 HTML 元件渲染。
  5. `migrate-workflows`：將舊版 Workflows 自動遷移至現代 SKILL.md 架構。
  6. `permissioned-github`：授權 GitHub 工作流程與操作。
  7. `plugin`：外掛模組管理（建立、安裝、啟用、停用）。
  8. `run-workflow`：執行工作流程腳本。
  9. `ui-plugin-navigation`：UI 外掛側邊欄面板快捷導航。

#### (2) 已啟用外掛技能（Active Plugins Skills）
- **安裝路徑**：`C:\Users\jagger\.gemini\config\plugins\<plugin-name>\skills\`
- **技能清冊**：
  1. `android-cli-plugin`：`android-cli`、`compose-preview`、`device-hub`。
  2. `chrome-devtools-plugin`：`chrome-devtools`、`a11y-debugging`、`cookie-debugging`、`debug-optimize-lcp`、`memory-leak-debugging`、`troubleshooting`。
  3. `gcalendar`：`gcalendar`。
  4. `gdrive`：`gdrive`。
  5. `gemini-api`：`gemini-api-dev`、`gemini-live-api-dev`、`gemini-omni-flash-api`。
  6. `google-antigravity-sdk`：`google-antigravity-sdk`。
  7. `google-cloud-developer`：`gcloud`、`finding-google-skills`、`google-cloud-recipe-auth`、`google-cloud-recipe-onboarding`、`retrieving-developer-knowledge`。
  8. `gsheets`：`gsheets`。

#### (3) Antigravity IDE 專用插件技能
- **安裝路徑**：`C:\Users\jagger\.gemini\antigravity-ide\plugins\Google.securecoder.securecoder\skills\`
- **技能清冊**：SecureCoder 系列（`create_security_implementation_plan`、`determine_threat_model`、`generate_security_audit_report`、`run_poc`、`run_security_scanner`、`scan_dependencies` 等）。

---

### 3. 共用技能母本庫（Shared Skills Repository）

| 倉庫路徑 | 技能名稱 | 來源 | 說明 |
|---|---|---|---|
| `D:\AI_Workspace\ai.agent_skills\global\opencode-runner` | opencode-runner | 自訂 | 調用 OpenCode CLI 唯讀審查與比對規範（全域技能母本，開發機與管制機通用） |
| `D:\AI_Workspace\ai.agent_skills\global\system-remnant-audit` | system-remnant-audit | 自訂 | 四大 AI Agent 與 Windows Jump Lists 唯讀歷史殘骸健檢技能與 Python 腳本（全域技能母本） |
| `D:\AI_Workspace\ai.agent_skills\global\codex-imagegen-bridge` | codex-imagegen-bridge | 自訂 | 跨工具調用 Codex CLI `$imagegen` 生圖橋接規範（部署至 Antigravity、Claude Code、OpenCode，採管線 `-` 防 stdin 卡死） |
| `D:\AI_Workspace\ai.agent_skills\project\frontend-suite` | frontend-suite | Anthropic 官方 + `heydamir/unslop` + `Nutlope/hallmark` v2 + `stitch-skills` 離線精華 | 前端 GUI 排版與去 AI 味五合一套件（涵蓋美學防套版、三維度氣氛光譜與 `DESIGN.md` 規格書／原始碼反推、9 步有序翻修、`hallmark` Floor/Reflex/Finish 閘門與 Audit/Redesign/Study 模式、`slop_lint.py` 靜態檢查、10 款主題色票、React+shadcn 單檔打包、Playwright 多寬度驗證） |
| D:\AI_Workspace\ai.agent_skills\project\document-skills | document-skills | Anthropic 官方 | Office 與 PDF 全功能處理套件（Word 排版、Excel recalc 重算、PPT 生成、PDF 提取填表） |
| D:\AI_Workspace\ai.agent_skills\project\cli-creator | cli-creator | OpenAI 官方 | 建立高品質、可由命令行直接調用、輸出穩定 JSON、具備良好錯誤代碼與伴生 Skill 的標準化 CLI 工具 |
| D:\AI_Workspace\ai.agent_skills\project\gh-fix-ci | gh-fix-ci | OpenAI 官方 | 排查並修復 GitHub Actions 失敗的 PR checks，自動提取錯誤日誌摘要、擬定修復計畫並驗證 |
| D:\AI_Workspace\ai.agent_skills\project\notebook-suite | notebook-suite | OpenAI 官方 + 自訂 | Jupyter 與 Google Colab 雲端 GPU 筆記本全功能雙支柱套件（涵蓋 Colab GPU 摺疊表單骨架、清理與 AST 驗證，以及本機實驗/教學筆記本鷹架） |
| D:\AI_Workspace\ai.agent_skills\project\gemini-web-imagegen | gemini-web-imagegen | 自訂 | 免 API 金鑰 2K AI 生圖與圖生圖工具（專案備用母本，需要時放入特定專案） |
| D:\AI_Workspace\ai.agent_skills\project\google-flow-bridge | google-flow-bridge | 自訂 | 免 API 金鑰調用 Google Flow 生成 2K 圖片或 Veo 影片（專案備用母本，需要時放入特定專案） |

> 註：標示「Anthropic 官方」者引用自官方開源庫 [anthropics/skills](https://github.com/anthropics/skills)。
> 註：標示「OpenAI 官方」者引用自官方開源庫 [openai/skills](https://github.com/openai/skills)。

---

### 4. 業務專案自訂技能（Project-specific Skills）

在 `D:\AI_Workspace\` 各專案中，排除虛擬環境（`.venv` 第三方套件如 FastAPI、Playwright、Streamlit 自帶之技能）後，實際開發維護的自訂專案技能如下：

| 專案分類與路徑 | 技能名稱 | 說明 |
|---|---|---|
| **技能母本庫專案**<br>`D:\AI_Workspace\ai.agent_skills\.agents\skills\` | `skill-creator` | Agent Skills 骨架初始化（`init_skill.py`）、格式驗證（`quick_validate.py`）與潔淨打包（`package_skill.py`）極簡強化版常駐技能 |
| **短片影音專案**<br>`D:\AI_Workspace\media.projects\short.video_studio\agent\skills\` | `blender-previs` | 山獅霸 AI 短劇的 Blender 3D 空間白模預演、鏡位契約、布置圖鎖定與提示詞素材打包 |
| 同上 | `shanshiba-drama` | AI 短劇編劇與雙軌執行導演（V2.5 雙軌模式：原創/改編/抽幀逆向，排鏡表與提示詞流） |
| **逆向工程專案**<br>`D:\AI_Workspace\reverse.projects\rea\.agents\skills\` | `reverse-engineer-anything` | 本機、二進制、韌體、Electron 與瀏覽器目標的逆向工程與反編譯分析工具 |
| 同上 | `rea-tool-design` | REA 逆向輔助工具設計規格與指引 |
| 同上 | `rea-ci-tests-audit` | REA 持續整合與測試審核規範 |
| 同上 | `rea-changelog-update` | REA 變更日誌自動化維護規範 |

---

## 五、試過但無效的做法（接手者不要重複）

- （尚無無效記錄）
- 最後一個正常運作的 commit：`7af538f`

## 六、下一步

1. **依專案需求複製技能**：未來當其他專案有辦公文檔（`xlsx`/`pdf`/`docx`/`pptx`）、多媒體生圖（`gemini-web-imagegen`/`google-flow-bridge`）需求時，自本母本庫 `project/` 複製對應技能至該專案的 `.agents/skills/` 內隨專案版控。
2. **技能開發與優化**：利用本專案常駐之極簡版 `.agents/skills/skill-creator`，維持 `SKILL.md` 標準化撰寫、frontmatter 驗證與觸發描述最佳化。
3. **新增共用技能**：若開發出新的跨專案共用技能，在此建立獨立目錄、撰寫 `SKILL.md`，若屬全域技能則同步加入 `deploy_global_skills.bat` / `.sh` 的部署清單。

## 七、接手須知（環境與工具）

- **全域技能部署**：本倉庫執行 `deploy_global_skills.bat`（Windows）或 `sh deploy_global_skills.sh`（Linux/macOS）即可同步至各大 Agent 全域目錄。
- **全域技能目錄對照**：
  - Antigravity: `~/.gemini/config/skills/`
  - Claude Code: `~/.claude/skills/`
  - OpenCode: `~/.config/opencode/skills/`
- **專案技能放置規範**：直接放該專案的 `<專案根目錄>/.agents/skills/<skill-name>/`，隨專案 Git 倉庫版本控管。

## 八、修訂紀錄

| 日期 | 電腦 | 內容 |
|---|---|---|
| 2026-11-08 | 住家開發機 | 建立 PROGRESS.md，完成本機全域、Antigravity 內建/外掛、共用技能庫與專案技能的完整盤點 |
| 2026-11-08 | 住家開發機 | 確立二分架構（全域唯一 opencode-runner；生圖/影音保留為專案備用庫，需要再放） |
| 2026-11-08 | 住家開發機 | 與 ai.agent_rules 徹底獨立解耦：建立 deploy_skills 部署腳本，通過三大全域目錄驗證，更新母本庫文檔 |
| 2026-11-09 | 公司開發機 | 建立 global/ 與 project/ 實體分類資料夾，全面更新部署腳本、專案規則、說明文件與驗證路徑 |
| 2026-11-10 | 住家開發機 | 收納 Anthropic 官方 frontend-design 至 global/，更新 deploy_global_skills 與文件，完成三大 Agent 部署（Anthropic 官方技能） |
| 2026-11-10 | 住家開發機 | 收納 Anthropic 官方文檔四件套（xlsx, pdf, docx, pptx）與 skill-creator 至 project/ 備用母本庫，通過 Python 腳本編譯與 frontmatter 驗證；清理根目錄殘留之快取目錄 |
| 2026-11-10 | 住家開發機 | 為 ai.agent_skills 安裝 .agents/skills/skill-creator 專案技能；全面檢核校正 PROGRESS.md 與 README.md，更新 commit 雜湊與業務專案技能清單 |
| 2026-11-10 | 住家開發機 | 依據 /skill-creator 標準完成三大自訂技能（google-flow-bridge、gemini-web-imagegen、opencode-runner）之安全去識別化、路徑泛化、觸發描述打磨，並將部署腳本更名為 deploy_global_skills 且通過全域同步部署驗證 |
| 2026-11-10 | 住家開發機 | 將辦公文檔四件套合併為單一聚合技能 project/document-skills，去重共用 office 模組並通過全數 26 個腳本編譯與驗證 |
| 2026-11-10 | 住家開發機 | 查證 Google 官方最新 Gems to Skills 轉型規範，於 README.md 增補上傳資料夾至 Gemini 官方網頁/App 之完整操作步驟 |
| 2026-11-10 | 公司開發機 | 依據 /skill-creator 標準將前端美學四件套合併為單一聚合技能 project/frontend-suite/，採四本柱 Router 架構；移除 global/frontend-design/ 並更新部署腳本為僅部署 opencode-runner |
| 2026-11-10 | 住家開發機 | 調研 OpenAI 官方技能庫 openai/skills，收納 cli-creator、gh-fix-ci 與 jupyter-notebook 至 project/ 專案備用庫，完成多 Agent 中立化改寫與自動化驗證 |
| 2026-11-12 | 管制機 | 前端 UI 採「美學規範入全域規則，重型套件留專案備用」架構，將暖米底色、石墨炭灰與反套版原則寫入 global_rules.md 並完成三大 Agent 全域派發 |
| 2026-11-14 | 住家開發機 | 將外層 colab-notebook 與 project/jupyter-notebook 整合重構為雙支柱聚合技能 project/notebook-suite/，通過腳本編譯、validate --strict、new/clean 實測與部署驗證 |
| 2026-11-14 | 住家開發機 | 新增全域技能 global/system-remnant-audit/（SKILL.md 與唯讀健檢腳本 audit_remnants.py），升級 deploy_global_skills.bat/.sh 支援 scripts/ 同步並通過四大 Agent 全域部署與實測驗證 |
| 2026-11-14 | 住家開發機 | 移除重複之 project/skill-creator/ 並將 .agents/skills/skill-creator/ 瘦身為單份極簡版（僅留 SKILL.md、無相依版 quick_validate.py、package_skill.py），微調 opencode-runner description 通過全庫 11/11 驗證並同步部署四大 Agent，更新 AGENTS.md、README.md 與 PROGRESS.md |
| 2026-11-14 | 住家開發機 | 追查作圖風格專案 codex exec 卡死（Reading additional input from stdin...）與 codex.cmd 引號拆參問題，將 codex-imagegen-bridge 納入 global/ 統一修補為無 BOM UTF-8 管線傳參（-），更新 deploy_global_skills.bat/.sh 部署至三大 Agent 並通過全庫 12/12 驗證 |
| 2026-11-14 | 住家開發機 | 整合跨平台極簡強化版至 .agents/skills/skill-creator/（SKILL.md、init_skill.py、quick_validate.py、package_skill.py），補齊五大平台與 --gemini 打包支援，並將 project/notebook-suite/SKILL.md 改為單行 description 通過全庫 12/12 嚴格驗證 |
| 2026-11-21 | 住家開發機 | 吸收 heydamir/unslop 精華新增 references/unslop-audit.md（5 行方向門檻與 9 步有序翻修規範），並更新 SKILL.md、README.md 與 PROGRESS.md |
| 2026-11-23 | 管制機 | 吸收 Nutlope/hallmark v2 去 AI 味精華並整併 unslop 規範升級 project/frontend-suite/：新增 references/anti-slop-gates.md 與純 Python 腳本 scripts/slop_lint.py，完成 SKILL.md、design-principles.md、webapp-testing.md、README.md 與 PROGRESS.md 合併整併並推送 GitHub |
| 2026-12-06 | 住家開發機 | 吸收 google-labs-code/stitch-skills 離線精華併入 project/frontend-suite/：新增 references/design-system-spec.md（三維度氣氛光譜、DESIGN.md 七段式範本、原始碼反推與口語轉 UI 對照），擴充 anti-slop-gates.md 與 slop_lint.py 4 條新規則，完成 SKILL.md、README.md 與 PROGRESS.md 更新與完整自動驗證 |
| 2026-12-27 | 住家開發機 | 升級 `deploy_global_skills.bat` / `.sh` 支援自動偵測 Claude Code 與 Codex（未安裝者自動 `[SKIP]` 不建目錄，無 Codex 時略過 `codex-imagegen-bridge`），新增 `--all` 強制全裝與 `NO_PAUSE` 環境變數，並與 `ai.agent_rules` 連動對齊 |
| 2026-12-27 | 住家開發機 | 聯動 ai.agent_rules 全套收錄 google-gemini/demolab：將 frontend-suite 整合 gemini-frontend-design 並取消寫死暖米白/炭黑後整包升格至 global/；新增 global/deep-research、project/research-visuals 與 project/nano-banana-parallax（拆分 parallax-engineering.md 低於 24KB）；升級 deploy_global_skills.bat/.sh 並完成驗證與本機實裝 |
| 2026-12-31 | 住家開發機 | 吸收外部 `Downloads/ai-skill` 全套精華：收入 6 個新技能至 `project/`、雙向融合 6 個既有技能、導入 `pack4gemini` 與 `check_upstream` 工具、升級 `deploy_global_skills.bat/.sh` 支援 `data/` 與 `.geminiignore` 同步，通過全套驗證與部署回歸 |
| 2026-12-31 | 住家開發機 | 對齊外部版清空 `global/`（7 個技能全移至 `project/`，保留 `global/.gitkeep`）；升級 `deploy_global_skills.bat/.sh` 為動態掃描 `global/` 並將降回 `project/` 的舊全域副本安全移至資源回收筒；同步更新文件並完成全套驗證 |
| 2026-12-31 | 住家開發機 | 將 24 個 Godot 4.7／遊戲開發全域技能移入 `project/` 並修正單行 `description`，全域原件移至 Windows 資源回收筒（僅留 `prompt-audit`）；全庫 47/47 通過 `--strict` 驗證 |
| 2026-12-31 | 住家開發機 | 將 24 個技能整併為 `project/godot-suite/`（16 合 1）與 `project/game-dev-suite/`（8 合 1）Router 聚合套件，驗證 0 斷鏈與 `--strict` 通過後將原分散資料夾移至回收筒 |
| 2027-01-01 | 住家開發機 | 新增 `project/project-governance-suite/`（3 合 1）Router 聚合套件（整合 `/design-principles`、`/project-goals`、`/empirical-research` 三支柱指南與範本），同步更新 `README.md` 與本檔並通過嚴格驗證 |
| 2027-01-01 | 住家開發機 | 升級 `project/threejs/` 至 Three.js r188（對齊 `PCFShadowMap`、`THREE.Timer`、`setAnimationLoop` 與 WebGPU/TSL 入口，保留 r170 繁中文件作基礎參考），並補齊 `code2video-suite` 之 r188 破壞性變更，同步更新 `README.md` 與本檔 |
