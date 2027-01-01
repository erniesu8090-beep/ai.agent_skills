# AI Agent Skills (ai.agent_skills)

本倉庫為各 AI Coding Agent（Claude Code、Antigravity、OpenCode）的**技能母本庫（Skills Templates）**。

與規則母本庫 [`ai.agent_rules`](../ai.agent_rules/) 形成完全對稱的分工架構：
- **`ai.agent_rules`**：管 Agent 行為規則（Rules）與專案文件範本（`AGENTS.md`、`PROGRESS.md`、`SPEC.md`）。
- **`ai.agent_skills`**：管 Agent 外掛能力（Skills）與工具呼叫流程母本。

---

## 技能架構（二分法）

本工作區採用最簡二分架構，不設額外中間層：

| 技能分類 | 範圍與生命週期 | 存放與部署方式 | 收錄技能 |
|---|---|---|---|
| **全域技能 (Global)** | 跨所有專案通用、所有 Agent 隨時調用的規範與核心能力。 | 由本倉庫一鍵部署至使用者全域目錄：<br>• `~/.claude/skills/`<br>• `~/.gemini/config/skills/`<br>• `~/.codex/skills/`（不含 `codex-imagegen-bridge`）<br>• `~/.config/opencode/skills/` | • （目前留空，保留 `global/.gitkeep` 備用，改由按需開關） |
| **專案專屬技能 (Project-specific)** | 僅特定業務專案會用到的專用工具與流程母本（亦可透過側欄開關按需啟用）。 | 平時於本倉庫作為**備用範本**；當特定專案需要時，複製至該專案的 `.agents/skills/` 內隨專案 Git 倉庫版控。 | • `project/opencode-runner/`<br>• `project/system-remnant-audit/`<br>• `project/codex-imagegen-bridge/`<br>• `project/notebooklm/`<br>• `project/flash-model-align/`<br>• `project/frontend-suite/`<br>• `project/deep-research/`<br>• `project/document-skills/`<br>• `project/notebook-suite/`<br>• `project/cli-creator/`<br>• `project/gh-fix-ci/`<br>• `project/gemini-web-imagegen/`<br>• `project/google-flow-bridge/`<br>• `project/threejs/`<br>• `project/research-visuals/`<br>• `project/nano-banana-parallax/`<br>• `project/code2image-suite/`<br>• `project/code2video-suite/`<br>• `project/audio-tts-suite/`<br>• `project/mcp-builder/`<br>• `project/deploy-nas/`<br>• `project/gemini-app2agy-style/`<br>• `project/godot-suite/`（16 合 1）<br>• `project/game-dev-suite/`（8 合 1）<br>• `project/project-governance-suite/`（3 合 1） |

---

## 技能清單

| 技能目錄 | 名稱 | 分類 | 來源 | 說明 |
|---|---|---|---|---|
| `project/opencode-runner/` | OpenCode CLI Runner | 專案備用 | 自訂 | 提供 OpenCode 子代理唯讀審查（`--agent plan`）、防卡死調用（`< nul`）與動態工作池安全規範。 |
| `project/system-remnant-audit/` | System Remnant Audit | 專案備用 | 自訂 | 一鍵唯讀盤點四大 AI Agent 家目錄（`.gemini`、`.claude`、`.codex`、`.config/opencode`）、Windows AppData 舊版快取與工作列 Jump Lists 歷史殘骸，先報清單再經確認移入回收筒。 |
| `project/codex-imagegen-bridge/` | Codex Image Generation Bridge | 專案備用 | 自訂 | 跨工具（Antigravity、Claude Code、OpenCode）調用本機 `codex exec` + `$imagegen` 生圖橋接規範；採管線 `-` 傳參與無 BOM UTF-8 編碼防 stdin 卡死及 `codex.cmd` 引號拆參。 |
| `project/notebooklm/` | NotebookLM Automation (`notebooklm-py`) | 專案備用 | 社群精選 (`teng-lin/notebooklm-py`) | 透過 `notebooklm` CLI 與 Python API 自動化操作 Google NotebookLM：認證檢查與隔離、來源匯入與深度研究、問答引用、產出並匯出 Podcast、影片、簡報 PPTX、資訊圖表、心智圖、資料表與測驗學習卡。 |
| `project/flash-model-align/` | Flash Model Align | 專案備用 | 自訂 | 高速／輕量模型與 Gemini App 執行檔案整理、改名、去重與資料清洗時的五步安全護欄，含唯讀盤點預設方案表、三檔位對齊開關、防「一句 OK 爆衝」、可還原 JSON manifest 執行器 `safe_ops.py` 與兩段式隔離區。 |
| `project/frontend-suite/` | Frontend Suite (UI/UX, Anti-Slop, Theming & Testing) | 專案備用 | Anthropic 官方 + Google `demolab` (`gemini-frontend-design`) + `unslop` + `hallmark` v2 + `stitch-skills` | 前端 GUI 排版與去 AI 味五合一套件：整合 `gemini-frontend-design` 首屏格式分流、3 字級紀律與零裝飾雜訊、三維度氣氛光譜與 `DESIGN.md` 七段式規格書、9 步翻修、Hallmark v2 品質閘門與純 Python `slop_lint.py`、11 領域離線 BM25 `search.py`、Playwright 6 視窗 `audit_ui.py`、10 款主題色票與 React 18 + shadcn 單檔打包。 |
| `project/deep-research/` | Deep Research | 專案備用 | Google Gemini (`google-gemini/demolab`) | 平行派發多個 `research`/`browser` 子代理調查複雜主題、查證一手來源與原始數據，最後彙整成附可點擊引用與「未解分歧」區塊的報告（零外部 API 依賴）。 |
| `project/research-visuals/` | Research Visuals | 專案備用 | Google Gemini (`google-gemini/demolab`, 在地化) | 研究報告減法視覺化工具：`deep-research` 搭檔，表格保留原生 Markdown/HTML、精確數據圖表以純 HTML/SVG 搭無頭 Chrome 2x 截圖、硬體剖面採透明去背圖＋HTML 細線標註；附 `scripts/nb3.py`（有 `GEMINI_API_KEY` 時使用，否則依全域規則第 9 節或退回 HTML/SVG）。 |
| `project/nano-banana-parallax/` | Nano Banana Parallax | 專案備用 | Google Gemini (`google-gemini/demolab`) | 打造捲動驅動之 4K 多層 2.5D 視差敘事網站（需 Node.js + `sharp` + Playwright 與 Nano Banana 3 原生透明 PNG API）。 |
| `project/document-skills/` | Document Skills Suite (Office & PDF) | 專案備用 | Anthropic 官方 | Office 與 PDF 全功能處理套件：涵蓋 Word 排版、Excel 試算表與 recalc 公式重算、PPT 投影片生成、PDF 提取與表單填寫。 |
| `project/notebook-suite/` | Notebook Suite (Jupyter & Colab GPU) | 專案備用 | OpenAI 官方 + 自訂 | Jupyter 與 Google Colab 雲端 GPU 筆記本全功能雙支柱套件：涵蓋 Colab 雲端 GPU（L4/A100/G4）互動表單骨架、獨立環境隔離、執行痕跡清理與 AST 語法驗證，以及本機實驗分析型（experiment）與教學導向型（tutorial）筆記本鷹架生成。 |
| `project/cli-creator/` | CLI Creator | 專案備用 | OpenAI 官方 | 建立高品質、可由命令行直接調用、輸出穩定 JSON、具備良好錯誤代碼與伴生 Skill 的標準化 CLI 工具。 |
| `project/gh-fix-ci/` | GitHub PR Checks & CI Fixer | 專案備用 | OpenAI 官方 | 排查並修復 GitHub Actions 失敗的 PR checks，自動提取錯誤日誌摘要、擬定修復計畫並驗證。 |
| `project/gemini-web-imagegen/` | Gemini Web Image Generator CLI | 專案備用 | 自訂 | 沿用 gemini.google.com 網頁登入額度的免 API 金鑰 2K 生圖與圖生圖工具（需要時放入專案）。 |
| `project/google-flow-bridge/` | Google Flow Bridge | 專案備用 | 自訂 | 自動化調用 Google Flow 生成 Nano Banana 2K 圖片或 Veo MP4 影片（需要時放入專案）。 |
| `project/threejs/` | Three.js r188 Web 3D Suite | 專案備用 | 自訂 | Three.js r188 現代 Web 3D 開發與模型檢視器指引（涵蓋 Import Map 單檔架構、WebGL/WebGPU 現代渲染規範、GLTF 載入、r188 棄用防坑清單與離線環境支援）。 |
| `project/code2image-suite/` | Code2Image Suite | 專案備用 | Anthropic / OpenAI / Google / `diagram-design` / `excalidraw-diagram-skill` | 純程式碼轉高解析靜圖、出版級 HTML+SVG 架構圖、統計數據圖表、海報與 p5.js 生成藝術、可編輯 `.excalidraw` JSON 與 Draw.io XML（附 `scripts/render_html_png.py` 2x 截圖與 `.geminiignore`）。 |
| `project/code2video-suite/` | Code2Video Suite | 專案備用 | `hyperframes` / `remotion` / `manim_skill` / `threejs-skills` / `claude-motion` | 純程式碼轉影片與動效套件（HyperFrames 免訂閱首選、Remotion、Manim CE、Three.js 3D 與 GIF），含動效曲線、音效對拍與 `scripts/make_frame_grid.py` 抽幀拼圖自檢。 |
| `project/audio-tts-suite/` | Audio & TTS Suite | 專案備用 | 參考 `captjt/skill-tts` | 聲音先行管線：多引擎 TTS 選型、時間軸 JSON 契約與 FFmpeg `-16 LUFS`／`sidechaincompress` BGM 閃避混音（附 `scripts/tts_mix.py` 與 `.geminiignore`）。 |
| `project/mcp-builder/` | Python MCP Server Builder | 專案備用 | 自訂（參考 Anthropic 規格） | Python FastMCP 開發、MCP Elicitation（Form/URL Mode）、AST 防呆檢查骨架工具 `scripts/mcp_scaffold.py` 與三端接線指南。 |
| `project/deploy-nas/` | Deploy NAS (Container & Reverse Relay) | 專案備用 | 自訂 | 內網 NAS 容器部署（Python 3.13 + UTC+8 + Compose + `.dockerignore`）、WebSync 保護與反向中繼快遞模式指南。 |
| `project/gemini-app2agy-style/` | Antigravity Engineering Discipline (Gemini App) | 專案備用 | 自訂 | 專供 Google Gemini App（對話／任務通用版）的工程紀律技能：先規劃確認、三級查證反幻覺、遠端實測停損與類 Artifact 結構化交付。 |
| `project/godot-suite/` | Godot 4.7 Suite (16-in-1) | 專案備用 | 社群／既有全域整併 | Godot 4.7 十六合一路由套件（2D/3D、GDScript、C#、場景節點、訊號、物理、動畫、音訊、UI Control、TileMap、Shader、多人連線、匯出、資源與無頭測試，附 `scripts/check_godot_project.py`）。 |
| `project/game-dev-suite/` | Game Dev Suite (8-in-1) | 專案備用 | 社群／既有全域整併 | 跨引擎通用遊戲開發八合一路由套件（音訊設計、遊戲 AI 與尋路、打擊感、UI/UX、輸入緩衝與無障礙、效能預算、存檔版本遷移與著色器）。 |
| `project/project-governance-suite/` | Project Governance Suite (3-in-1) | 專案備用 | 自訂（借鏡 Lauren Tan / @poteto `pstack` 理念） | 專案治理三核心路由套件：整合設計原則（`/design-principles` 衝突取捨規則與硬約束升格）、專案目標（`/project-goals` 子系統量化指標與 Non-goals）與實證調研（`/empirical-research` 最小成本原型驗證與回寫閉環）。 |

> **來源說明**：
> - **Anthropic 官方**：引用自 Anthropic 官方開源技能庫 [`anthropics/skills`](https://github.com/anthropics/skills)。
> - **Hallmark v2**：吸收整合自 [`Nutlope/hallmark`](https://github.com/Nutlope/hallmark)（MIT 授權）之去 AI 味品質閘門與操作模式精華。
> - **OpenAI 官方**：引用自 OpenAI 官方開源技能庫 [openai/skills](https://github.com/openai/skills)。
> - **社群精選**：`project/frontend-suite/references/unslop-audit.md` 改編並精簡自 Damir Sokolovsky（`@heydamir`）之 [`heydamir/unslop`](https://github.com/heydamir/unslop)（CC BY 4.0 授權）。
> - **Google Gemini DemoLab**：`project/deep-research/`、`project/frontend-suite/references/gemini-frontend-design.md`、`project/research-visuals/` 與 `project/nano-banana-parallax/` 收錄或改編自 [`google-gemini/demolab`](https://github.com/google-gemini/demolab)（Apache-2.0 授權）。
> - **Stitch Skills（離線精華）**：`project/frontend-suite/references/design-system-spec.md` 與 `slop_lint.py` 4 條新增規則吸收並去 MCP 化改編自 Google Labs [`google-labs-code/stitch-skills`](https://github.com/google-labs-code/stitch-skills)（Apache-2.0 授權）。
> - **自訂**：本工作區依特定工作流或跨引擎需求自研之專案與全域規範。
> - **專案治理三核心（理念參考）**：`project/project-governance-suite/` 參考 Lauren Tan（`@poteto` / `pstack`）提出之 `/design-principles`、`/project-goals`、`/empirical-research` 三大核心 Skill 理念在地化設計。

---

## 使用與部署方式

### 1. 全域技能部署與舊副本清理（動態掃描 `global/`）
目前 `global/` 留空（保留 `global/.gitkeep` 備用），所有技能均收納於 `project/` 按需開關。執行：
- **Windows**：雙擊或執行 `deploy_global_skills.bat`
- **Linux / macOS**：執行 `sh deploy_global_skills.sh`

腳本會**動態掃描 `global/`**：為空時自動略過部署，並將已降回 `project/` 的本機舊全域副本（`~/.gemini/config/skills/`、`~/.config/opencode/skills/`、`~/.claude/skills/`、`~/.codex/skills/`）**安全移至資源回收筒**。未來若有技能放回 `global/`，仍會依電腦身分自動分流（管制機僅部署 Antigravity 與 OpenCode；開發機自動偵測 Claude Code 與 Codex，可傳入 `controlled` / `--all` 覆寫）。

### 2. 專案專屬技能取用（本機各專案）
當特定專案（如影音創作、前端網頁、辦公自動化或逆向專案）需要特定技能時，直接複製該技能資料夾至專案根目錄的 `.agents/skills/`：
```powershell
# 範例 1：將前端 GUI 排版美化套件複製至網頁專案
Copy-Item -Recurse project\frontend-suite ..\my_web_app\.agents\skills\

# 範例 2：將辦公文檔全功能套件複製至股票助理專案
Copy-Item -Recurse project\document-skills ..\tw.stock_assistant\.agents\skills\

# 範例 3：將生圖技能複製至短影音專案
Copy-Item -Recurse project\gemini-web-imagegen ..\media.projects\short.video_studio\.agents\skills\
```
放入後隨該專案的 Git 倉庫進行提交與同步，完全不依賴外部全域環境。

> **速查說明**：`frontend-suite` 常用模式指令範例可直接參閱 [`project/frontend-suite/USAGE.md`](project/frontend-suite/USAGE.md)。

> **註**：本母本庫專案（`ai.agent_skills`）已於 `.agents/skills/skill-creator/` 保留單份極簡強化版技能製作工具（`SKILL.md`、`init_skill.py`、`quick_validate.py`、`package_skill.py`，支援 24KB 上限與單行 `description` 嚴格檢查及 `--gemini` 潔淨打包），常駐支援母本庫之技能擴充、格式驗證與打包。

### 3. 安裝至 Google Gemini 官方網頁版 / 手機 App (gemini.google.com)
Google Gemini 官方應用程式已全面將 Gems 升級為 **Skills（技能）** 架構，原生支援 `agentskills.io` 開放標準的 `SKILL.md`。

> **⚠️ Gemini 官方 App 檔案格式白名單限制**：
> 官方上傳介面目前**僅支援五種檔案類型**：**`PDF`、`CSV`、`PY`、`TXT`、`MD`**。
> 若資料夾中夾帶 Python 編譯快取（`__pycache__/*.pyc`）、網頁檔（`.html`）或結構描述檔（`.xml`、`.xsd`），系統將拒絕上傳並提示不支援該類型。

#### 上傳方式 A：單檔選取上傳（最推薦、最輕量）
Gemini 雲端 App 主要是依據 Markdown 專家指南來引導雲端模型行為，直接選取文件最快速：
1. 瀏覽器造訪 [gemini.google.com](https://gemini.google.com) ➜ 點選左側 **「Skills」** ➜ 點選 **「新增技能（Create Skill / +）」**。
2. 點選 **「選取 檔案（Select Files）」**：
   - 安裝 `skill-creator`：選取 `.agents/skills/skill-creator/SKILL.md` 即可。
   - 安裝 `document-skills`：選取 `project/document-skills/SKILL.md` 以及 `references/` 底下的 4 個指南（`docx.md`、`xlsx.md`、`pptx.md`、`pdf.md`）。
3. 檢查名稱與觸發描述無誤後，點選 **「儲存 / 啟用」**。

#### 上傳方式 B：自選潔淨 `.zip` 打包（`pack4gemini`）
1. 雙擊根目錄 `pack4gemini.vbs`（無黑框）或 `pack4gemini.bat` 開啟勾選視窗；無桌面環境時執行 `python scripts/pack4gemini.py --cli`（支援 `--list`、`--skills a,b`、`--all`），產出至 `upload2gemini/`（已被 `.gitignore` 忽略）。
2. 產出的 `*_gemini.zip` 會自動排除系統暫存與非白名單檔、將 `SKILL.md` 放壓縮檔根目錄、寫入 **UTC 時間戳**（防 UTC+8 被誤判未來時間），並讀取技能根目錄 `.geminiignore` 排除本機重型腳本。

#### 上游更新追蹤（維護用）
根目錄 `scripts/upstream_sources.json` 記錄開源上游 GitHub 基準 SHA，可用 `python scripts/check_upstream.py [--skill <目標技能>] [--json]` 唯讀比對更新，人工合併後再以 `--mark-synced <source_id>` 更新基準。

#### 對話調用方式
- **手動調用**：在任何 Gemini 對話框輸入 `@技能名稱`（例如 `@document-skills 請幫我做一份財務報表 Excel`）。
- **自動觸發**：直接輸入需求（如「產出 16:9 簡報投影片」或「設計一個新的 Agent Skill」），Gemini 將自動匹配並載入該技能規範。
