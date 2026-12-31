---
name: notebooklm
description: 透過 notebooklm-py (notebooklm CLI 與非同步 Python API) 操作 Google NotebookLM，支援認證診斷、筆記本與來源管理、深度研究、引用問答，以及產出並匯出 Podcast、影片、簡報 PPTX、資訊圖表、心智圖、資料表與測驗學習卡。當使用者呼叫 /notebooklm、提及 notebooklm-py、notebooklm CLI 或相關自動化需求時觸發（不用於一般 Gemini API）。
---

# NotebookLM 自動化指南（notebooklm-py v0.8.7）

優先使用 `notebooklm` CLI 搭配 `--json` 與明確 UUID 執行代理工作流；僅在開發應用程式碼或 CLI 無法表達時，使用型別安全的非同步 Python API。

## 1. 環境安裝與認證機制

### 安裝套件（需 Python 3.10+）
```bash
pip install "notebooklm-py[browser]"
pip install "notebooklm-py[cookies]"   # 選用：瀏覽器 Cookie 擷取（Python 3.13+ 可能建置失敗）
pip install "notebooklm-py[headless]"  # 選用：無頭伺服器 master_token 登入
```
- 若系統 `pip` 出現 `externally-managed-environment`，**勿用** `--break-system-packages`，改用 `uv tool install "notebooklm-py[browser]"` 或 `pipx`；請從 PyPI 或發行標籤安裝，勿直接裝未釋出的 `main` 分支。

### 認證驗證與修復（重要差異）
```bash
notebooklm auth check --test --json           # 實測連線驗證（預設可能自動修復並寫回 Cookie）
notebooklm auth check --test --passive --json # 嚴格唯讀診斷（失敗排查時務必加 --passive）
```
- 通過條件：JSON 同時滿足 `.status == "ok"` 且 `.checks.token_fetch == true`（單用 `--json` 未實測連線不可信）。`notebooklm status` 只看選取的筆記本上下文，不能驗證登入。
- **一般互動登入**：`notebooklm login`；若僅 Cookie 過期可原地執行 `notebooklm auth refresh`（或 `--browser-cookies <browser>`；`auth inspect --browser <browser>` 可先唯讀檢視帳號）。
- **無頭 / CI 耐用憑證（推薦 `master_token.json`）**：
  - 在可信工作機執行 `notebooklm login --master-token --account <email>`，部署 `~/.notebooklm/profiles/<profile>/master_token.json`（權限 `0600`）。
  - CI 若透過 `NOTEBOOKLM_MASTER_TOKEN_JSON` 傳入，套件不會直接讀該環境變數，須寫入對應 profile 的 `master_token.json`（`0600`）、`unset` 變數後執行 `notebooklm auth refresh` 簽發 `storage_state.json`。
  - `NOTEBOOKLM_AUTH_JSON` 僅作短期備援，會繞過 `master_token` 自動續簽機制。
- **機密保護**：`master_token.json`、`storage_state.json` 與 `NOTEBOOKLM_AUTH_JSON` 皆屬帳號憑證，嚴禁印出、寫入日誌或納入 Git 版控（`master_token` 改密碼後仍有效，外洩須立即撤銷）。

## 2. 操作不變數與並發隔離

1. **取用完整 UUID**：一律加 `--json` 取得 ID（`create` 取 `.notebook.id`、`source add` 取 `.source.id`、`generate *` 取 `.task_id`、`add-research` 取 `.poll_task_id // .task_id`）。
2. **並發隔離**：自動化與多代理流程**禁止依賴** `notebooklm use`，所有筆記本指令必傳 `-n/--notebook <id>`，並為每個並發工作指派獨立 `NOTEBOOKLM_PROFILE=agent-<id>`（新 profile 須複製 `master_token.json` 並 mint Storage；**嚴禁多代理共用同一個可寫 `storage_state.json`**）。
3. **來源就緒閘門**：`source add` 回傳不含處理狀態，問答或生成前必對每個來源執行 `source wait <src_id> -n <nb>`，直到 exit `0` 且 `status == "ready"`。
4. **產出精確綁定**：非同步生成取得 `.task_id` 後，以位置參數傳給 `artifact wait <id> -n <nb>`，下載必帶 `-a <artifact_id> -n <nb>`（勿猜測最新一筆）。**例外**：`generate mind-map`（含預設 `--kind interactive`）會由 CLI 自行輪詢完成並回傳 `{mind_map, note_id, kind}`，**不可**再接 `artifact wait`。
5. **研究任務追蹤**：平行或重疊研究必加 `--run-id <research_run_id>`；`research wait --import-all` 的 `--timeout` 為輪詢與匯入重試各自預算（總耗時可能達設定值兩倍），匯入後須再對 `.imported_sources[].id` 跑 `source wait`。

## 3. 授權邊界（使用者意圖為準，勿將無提示視為同意）

- **可直接執行**：唯讀診斷與查詢（`status`、`usage`、`auth check --passive`、`auth inspect`、`list`、`source list`、`artifact list`、`language list/get`、`profile list`、`collection list`、`doctor`、`suggest-prompts`、`suggest-next-steps`、`history`、`research status`）及使用者明確要求的建立筆記本、加入來源、純問答。
- **須先經使用者確認**：
  - 破壞性/變更狀態：`delete`、`source delete`、`source delete-by-title`、`source clean`、`note delete`、`artifact delete`、`label delete`、`collection delete`、`share remove`、`auth logout`、`clear`、`profile delete`、`research cancel`、`ask --new`（同意後加 `--yes`/`-y`；注意 `ask --new --json` 與 `share remove --json` 會無提示直接執行）。
  - **`language set`**：會更改整個帳號的全域輸出語系（改優先於生成指令使用 `--language` 單次覆蓋）。
  - **高耗時/配額/寫檔操作**：`generate *`、前景長時間 `wait`、`download *`、`research wait --import-all`、`ask --save-as-note`、`history --save`。

## 4. 核心指令與 Web UI 以外進階能力

遇到版本細節不確定時，以本機 `notebooklm <subcommand> --help` 為準：

| 任務 | 指令範例 |
|---|---|
| 算力用量查詢 | `notebooklm usage --json` / `usage --categories` |
| 筆記本清單 / 建立 / 複製 / 刪除 | `notebooklm list --json` / `create "標題" --json` / `copy <id>` / `delete -n <id> --yes` |
| 加入來源 / 備援抓取 / 等待 | `notebooklm source add <input> -n <nb> --json`（URL 可搭 `--fallback-fetch`）/ `source wait <src> -n <nb>` |
| 來源全文 / 清單 / 搜尋 / 標籤 | `notebooklm source fulltext <src> -n <nb> --json` / `source list --label <label>` / `label create "主題"` |
| 集合管理（群組筆記本） | `notebooklm collection list` / `collection create "名稱"` / `collection add <col> <nb>` |
| 深度研究（不阻塞與追蹤） | `notebooklm source add-research "主題" -n <nb> --mode deep --no-wait --json` / `research wait -n <nb> --run-id <rid> --import-all` |
| 問答 / 延伸問題 / 讀長提示 | `notebooklm ask "問題" -n <nb> -s <src> --json` / `suggest-next-steps` / `ask --prompt-file ./q.txt` |
| 產出清單 / 等待 / 失敗重試 | `notebooklm artifact list -n <nb> --json` / `artifact wait <aid> -n <nb>` / `artifact retry <aid> -n <nb>` |
| 語系與 MCP / 技能檢查 | `notebooklm language get` / `notebooklm mcp install` / `notebooklm skill status --json` |

### 生成與匯出對照（支援 `--language`、`--retry N`、`--prompt-file` 依子指令而定）
- **Podcast 語音**：`generate audio --format [deep-dive|brief|critique|debate] --length [short|default|long]` → `download audio ./out.m4a`
- **解說影片**：`generate video --format [explainer|brief|cinematic|short] --style [...]` → `download video ./out.mp4`（`cinematic` 採 Veo 3，忽略 `--style`、耗時 30–40 分且需 Google AI Ultra）
- **簡報投影片**：`generate slide-deck --format [detailed|presenter] --length [default|short]` → `download slide-deck ./slides.pptx --format pptx`（可匯出可編輯 `.pptx`；單頁修改用 `generate revise-slide "指示" --artifact <id> --slide 0`；無 `--orientation` 旗標，須在提示詞寫如 `"8 pages in 9:16 portrait layout"` 且改頁無法改變方向）
- **資訊圖表**：`generate infographic --orientation [landscape|portrait|square] --detail [concise|standard|detailed] --style [...]` → `download infographic ./info.png`
- **文字報告**：`generate report --format [briefing-doc|study-guide|blog-post|custom] --append "補充"` → `download report ./report.md`（`--append` 僅對內建格式有效，`custom` 須將提示詞傳入位置參數）
- **心智圖 / 資料表**：`generate mind-map --kind [interactive|note-backed]` → `download mind-map ./map.json`；`generate data-table "描述"` → `download data-table ./data.csv`
- **測驗 / 學習卡**：`generate quiz` / `generate flashcards --difficulty [easy|medium|hard] --quantity [fewer|standard|more]` → `download quiz --format [json|markdown|html] quiz.md`（可加 `--all` 批次下載）

## 5. Python API 基準與引用定位

`NotebookLMClient.from_storage()` 為非同步 context manager（**不可** await），單一事件迴圈可重入但非執行緒安全：

```python
import asyncio
from notebooklm import NotebookLMClient, resolve_chat_reference_passage

async def main(url: str) -> None:
    async with NotebookLMClient.from_storage() as client:
        nb = await client.notebooks.create("Research: topic")
        src = await client.sources.add_url(nb.id, url)
        await client.sources.wait_until_ready(nb.id, src.id, timeout=600)
        ans = await client.chat.ask(nb.id, "Summarize", source_ids=[src.id])
        if ans.references:
            passage = await resolve_chat_reference_passage(client, nb.id, ans.references[0])
```
- 對話引用 `start_char`/`end_char` 為結構化文件 UTF-16 offset（非平面 `SourceFulltext.content`），一律優先使用 `resolve_chat_reference_passage()`（內部自動退回 `find_citation_context()`）。公開命名空間包含 `notebooks`、`sources`、`chat`、`research`、`artifacts`、`mind_maps`、`notes`、`settings`、`sharing`、`labels`、`collections`。

## 6. 結束碼、狀態值與失敗排查

- **結束碼（Branch on exit code first）**：`0` 成功；一般錯誤為 `1`；**僅 `source wait` 逾時回傳 `2`**，而 **`artifact wait` 與 `research wait` 逾時回傳 `1`**（並輸出 `{"status": "timeout", "error": "..."}`）。
- **生命週期狀態**：sources 為 `unknown`/`preparing`/`processing` → `ready` 或 `error`；artifacts 為 `pending`/`in_progress` → `completed`、`failed`、`removed` 或 `not_found`（剛建立可能短暫未列出）。
- **唯讀診斷順序**：先跑 `notebooklm auth check --test --passive --json`、`notebooklm list --json`、`source list`、`artifact list`、`research status --run-id <id>` 確認狀態；遇限速失敗之產出可保留 ID 並先查 `notebooklm artifact retry <id> -n <nb> --help`（經使用者同意再重試）；遇協定錯誤記錄版本與指令，勿擅自編造繞道解法。
