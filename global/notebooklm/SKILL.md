---
name: notebooklm
description: 透過 notebooklm-py (notebooklm CLI 與 Python API) 自動化操作 Google NotebookLM，包含建立筆記本、匯入來源、深度網路研究、對話問答、產出並下載 Podcast 語音、影片、簡報 PPTX、資訊圖表、心智圖、資料表與測驗學習卡。當使用者明確呼叫 /notebooklm、提及 notebooklm-py，或要求將資料整理為 Podcast、語音總覽、學習卡、測驗、心智圖、簡報或資訊圖表時觸發。
---

# NotebookLM 自動化指南（notebooklm-py）

本技能規範透過 `notebooklm` CLI（`notebooklm-py`）及 Python API 自動化操作 Google NotebookLM，涵蓋多項網頁版未開放的功能（如匯出可編輯 `.pptx` 簡報、單頁改圖、測驗/學習卡轉 Markdown/JSON、心智圖 JSON 與資料表 CSV 匯出、批次下載等）。

## 1. 安裝與認證檢查

### 安裝套件（若本機尚未安裝）
```bash
pip install "notebooklm-py[browser]"
# Python 3.12 以下若需從瀏覽器直接擷取 Cookie 可加裝：
pip install "notebooklm-py[cookies]"
```
> 注意：`[cookies]`（依賴 `rookiepy`）在 Python 3.13+ 常建置失敗，遇 3.13+ 請略過並改用 `notebooklm login` 互動登入；請勿直接從 GitHub `main` 分支安裝未釋出版本。

### 認證驗證（執行任務前必做）
**嚴格要求使用 `--test --json`**（單用 `--json` 只會檢查本地 Cookie 檔格式是否合法，不會連線驗證，容易誤判）：
```bash
notebooklm auth check --test --json
```
- 通過條件：回傳 JSON 同時包含 `"status": "ok"` 與 `"checks.token_fetch": true`。
- 首次登入或憑證失效：執行 `notebooklm login`（開啟瀏覽器完成 Google 登入，儲存 `storage_state.json`）。
- 無視窗 / 瀏覽器 Cookie 擷取（需 `[cookies]`）：
  - `notebooklm auth inspect --browser chrome`（唯讀查看可用帳號）
  - `notebooklm login --browser-cookies 'chrome::Profile 1'` 或 `'firefox::Work'`
- 憑證過期原地刷新（不建新設定檔）：
  - `notebooklm auth refresh`（伺服器端刷新 SIDTS，適合排程保活）
  - `notebooklm auth refresh --browser-cookies chrome`（從已重登的瀏覽器更新現有設定檔）
- 注意：`notebooklm status` 只顯示目前選取的筆記本上下文，**不能**用來檢查登入狀態。

## 2. 多代理並發與無頭環境隔離

- **並發安全（重要）**：CLI 會在 `context.json` 記錄當前選取的筆記本。多個代理同時操作若共用設定檔並執行 `notebooklm use` 會互相覆蓋。
  - **解法 1（最推薦）**：所有針對特定筆記本的指令一律明確傳入 `-n <notebook_id>`（或 `--notebook <notebook_id>`），使用完整 UUID 以免前綴衝突。
  - **解法 2**：透過環境變數隔離：`NOTEBOOKLM_PROFILE=agent-1` 或 `NOTEBOOKLM_HOME=/path/to/dir`。
- **無頭 / CI / 沙盒環境**：可在有桌面的電腦先 `notebooklm login` 取得 `storage_state.json`，再以 `notebooklm --storage /path/to/storage_state.json list` 或環境變數 `NOTEBOOKLM_AUTH_JSON` 載入。
- **機密保護**：`storage_state.json` 與 `NOTEBOOKLM_AUTH_JSON` 等同 Google 帳號憑證，**嚴禁**寫入程式、日誌或納入 Git 版控。

## 3. 自動化執行權限邊界

- **可直接自動執行（免確認）**：
  - 唯讀查詢：`status`、`auth check`、`auth inspect`、`list`、`source list`、`artifact list`、`language list/get`、`profile list`、`doctor`、`suggest-prompts`、`history`（不帶 `--save`）、`research status`。
  - 無破壞性刷新/建立/提問：`auth refresh`、`create`、`source add`、`ask "..."`（不帶 `--save-as-note` 或 `--new`）、`language set`、`profile create/switch`、`use <id>`（僅限單代理）。
  - 子代理內的等待指令：`source wait`、`artifact wait`、`research wait`。
- **執行前須先向使用者確認**：
  - 破壞性/變更狀態：`delete`、`source delete`、`source delete-by-title`、`source clean`、`note delete`、`artifact delete`、`label delete`、`share remove`、`auth logout`、`clear`、`profile delete`、`ask --new`、`research cancel <run_id>`（確認後可加 `--yes` / `-y` 跳過互動提示）。
  - 長時間或高配額消耗：`generate *`（易受限速且耗時）。
  - 寫入本機檔案或筆記：`download *`、`ask --save-as-note`、`history --save`。
  - 主對話中的 `artifact wait` / `source wait` / `research wait`（建議改派子代理等待，避免阻塞主對話）。

## 4. 核心 CLI 指令速查

| 任務 | 指令範例 |
|---|---|
| 列出 / 建立 / 刪除筆記本 | `notebooklm list --json` / `create "標題" --json` / `delete -n <id> --yes` |
| 加入來源（網址 / 檔案 / YT） | `notebooklm source add "https://..." --json` / `source add ./doc.pdf` |
| 查看來源與全文 | `notebooklm source list -n <id> --json` / `source fulltext <src_id> --json` |
| 等待來源處理完成 | `notebooklm source wait <src_id> -n <id> --timeout 600` |
| 標籤管理（分類來源） | `notebooklm label list` / `label create "主題"` / `label add <label> <src_id>` |
| 標籤篩選來源 | `notebooklm source list --label <label_id_or_name>` |
| 網路 / Drive 深度研究 | `notebooklm source add-research "主題" --mode deep --no-wait`（`--from web\|drive`） |
| 匯入研究結果 | `notebooklm research status -n <id>` / `research wait -n <id> --import-all` |
| 問答（附引用 / 存筆記） | `notebooklm ask "問題" -n <id> --json` / `--save-as-note --note-title "標題"` |
| 指定特定來源問答 | `notebooklm ask "問題" -s <src_id1> -s <src_id2>` |
| 長提示詞讀檔（防超長截斷） | `notebooklm ask --prompt-file ./q.txt`（亦支援 `generate` 與 `add-research`） |
| 產出結果列表 / 等待 / 刪除 | `notebooklm artifact list -n <id> --json` / `artifact wait <aid>` / `artifact delete <aid> --yes` |
| 語系設定（全域帳號設定） | `notebooklm language list` / `language get` / `language set zh_Hant` |
| 設定檔管理 | `notebooklm profile list` / `profile create work` / `notebooklm -p work list` |
| 環境健檢 | `notebooklm doctor` / `notebooklm doctor --fix` |

- **支援來源類型**：PDF、YouTube 網址、網頁 URL、Google 文件、純文字、Markdown、Word、EPUB、音訊、影片、圖片（上限依帳號方案：免費 50、Plus 100、Pro 300、Ultra 600）。
- **語系注意事項**：`language set` 會影響整個 Google 帳號的所有筆記本；若只想單次指定語言，請在生成指令加 `--language zh_Hant`（繁中）或 `en`/`ja`/`zh_Hans`；加上 `--local` 則僅寫入本地設定不同步伺服器。

## 5. 內容生成與進階匯出（Web UI 以外能力）

常用共用參數：`-n <notebook_id>`、`-s <source_id>`（限縮來源）、`--language <code>`、`--json`、`--retry N`（自動重試限速，不支援 `mind-map`）、`--prompt-file <path>`。

| 類型 | 生成指令與關鍵選項 | 下載指令與格式 |
|---|---|---|
| **Podcast 語音** | `generate audio "提示" --format [deep-dive\|brief\|critique\|debate] --length [short\|default\|long]` | `download audio ./out.m4a` |
| **解說影片** | `generate video "提示" --format [explainer\|brief\|cinematic\|short] --style [auto\|classic\|whiteboard\|kawaii\|anime\|watercolor\|retro-print\|heritage\|paper-craft\|custom]` | `download video ./out.mp4` |
| **簡報投影片** | `generate slide-deck "提示" --format [detailed\|presenter] --length [default\|short]` | `download slide-deck ./slides.pptx --format pptx`（或 `.pdf`） |
| **單頁簡報修改** | `generate revise-slide "修改指示" --artifact <id> --slide 0 --wait` | 改完後重新下載整份簡報 |
| **資訊圖表** | `generate infographic --orientation [landscape\|portrait\|square] --detail [concise\|standard\|detailed] --style [...]` | `download infographic ./info.png` |
| **文字報告** | `generate report --format [briefing-doc\|study-guide\|blog-post\|custom] --append "補充"` | `download report ./report.md` |
| **心智圖** | `generate mind-map --kind [interactive\|note-backed]`（預設 `interactive`） | `download mind-map ./map.json` |
| **資料表** | `generate data-table "欄位與整理需求"`（必填描述） | `download data-table ./data.csv` |
| **測驗 / 學習卡** | `generate quiz` / `generate flashcards`（`--difficulty [easy\|medium\|hard] --quantity [fewer\|standard\|more]`） | `download quiz --format [json\|markdown\|html] quiz.md` |

### 進階避坑與技巧
1. **簡報 9:16 直式排版**：`slide-deck` 沒有 `--orientation` 旗標，需在位置參數提示詞寫明如 `"Create exactly 8 pages in 9:16 vertical portrait layout"`；`revise-slide` 無法改變頁面方向，若偶發掉回橫式須整份重產。
2. **報告 `--append` 限制**：`--append` 僅適用於內建範本；若用 `--format custom`，請直接把完整提示詞當位置參數傳入（此模式下 `--append` 會被忽略）。
3. **電影級影片 (`--format cinematic`)**：使用 Veo 3 產出紀錄片風格畫面，會忽略 `--style`，耗時約 30–40 分鐘且需 Google AI Ultra 訂閱。
4. **批次下載**：`notebooklm download <type> --all` 可一次下載同類型所有產出。

## 6. JSON 解析與非同步等待策略

### 常見 JSON 欄位與 Python 引用定位
- `create --json` 取 `.notebook.id`；`source add --json` 取 `.source.id`（剛加入時不含 `status`，需再用 `source list --json` 或 `source wait` 確認變為 `ready`）；`generate * --json` 取 `.task_id`。
- 對話引用定位（`cited_text` 常為片段，需用以下方法找上下文）：
```python
fulltext = await client.sources.get_fulltext(notebook_id, ref.source_id)
matches = fulltext.find_citation_context(ref.cited_text)
```

### 耗時評估與結束代碼（Exit Codes）
- **結束代碼**：`0` 成功、`1` 失敗（查無項目或處理錯誤）、`2` 逾時（僅 `wait` 指令）。
- **典型耗時與建議 `--timeout`**：
  - 筆記 / `mind-map --kind note-backed`：即時
  - `add-research --mode fast`：30 秒–2 分鐘（`180`）
  - 來源索引處理：30 秒–10 分鐘（`600`）
  - 測驗 / 學習卡 / 報告 / 資料表：5–15 分鐘（`900`）
  - Podcast 語音：10–20 分鐘（`1200`）
  - 深度研究 (`--mode deep`)：15–30+ 分鐘（`1800`）
  - 影片生成：15–45 分鐘（`2700`）
- **不阻塞原則**：執行 `generate *` 或 `--mode deep --no-wait` 取得 ID 後即刻回報使用者，若需自動等待並下載，應委派背景子代理執行 `wait` 與 `download`。

## 7. 錯誤排除與已知限制

| 錯誤現象 | 原因 | 處置方式 |
|---|---|---|
| 認證 / Cookie 錯誤 | 憑證過期 | 執行 `notebooklm auth check --test --json`，無效則 `notebooklm auth refresh` 或 `notebooklm login` |
| `No notebook context` | 未指定筆記本 | 指令補上 `-n <notebook_id>`（或單代理用 `notebooklm use <id>`） |
| `GENERATION_FAILED` / `No result found for RPC ID` | Google 端限速 | 音訊、影片、測驗、學習卡、資訊圖表與簡報較易觸發限速；等待 5–10 分鐘後重試，或改用網頁版 |
| 下載失敗 | 尚未產出完成 | 先跑 `notebooklm artifact list` 確認狀態為 `completed` |
| RPC 協定錯誤 | Google 介面改版 | 更新 `notebooklm-py` 套件版本（`pip install -U notebooklm-py`） |
