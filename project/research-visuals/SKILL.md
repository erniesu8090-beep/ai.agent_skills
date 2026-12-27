---
name: research-visuals
description: Research report visuals turning verified evidence into subtractive charts, diagrams, hardware cutaways, editorial or science illustrations, and maps using HTML/SVG or Gemini image tools. Keep tables native; skip visuals on text-only asks or when prose suffices.
license: Apache-2.0
metadata:
  author: Google Gemini
  origin: google-gemini/demolab (localized)
  version: "1.0.0"
---

# Research Visuals（研究報告減法視覺化）

將已查證的證據轉化為高可讀性的減法視覺圖表：先以單一無框主體滿版呈現，只有「拿掉它會影響理解」時才加外框與裝飾。

> **本機生圖工具在地化說明**：
> 本技能源自 `google-gemini/demolab`（Apache-2.0），原附 `scripts/nb3.py` 走 `GEMINI_API_KEY`（`gemini-nano-banana-3` Interactions API）。在本機環境請依下列優先順序選擇生圖路徑：
> 1. **有 `GEMINI_API_KEY` 且需要原生透明去背 PNG（`background: "transparent"`）**：先讀 [`references/nano-banana-3.md`](references/nano-banana-3.md)，再用 `python scripts/nb3.py`。
> 2. **無 `GEMINI_API_KEY` 時**：遵循全域規則第 9 節順序（Antigravity 內建 `image-generator` → `gemini-web-imagegen`），不擅自呼叫未同意的付費 API。
> 3. **無生圖工具或精確數據圖表**：一律改用純 HTML/SVG 渲染。

## 克制原則與視覺路由

- **數量克制**：純文字需求出 **0 張**並停止；文字為主的主題出 **0–2 張**；其餘報告出 **2–4 張**不同類型的視覺圖表。
- **依類型分流**：
  - **表格與規格矩陣**：一律寫成原生 Markdown 或 HTML 表格，絕不轉成 PNG。
  - **量化圖表、精確數據、時間軸與軟體流程圖**：撰寫獨立 HTML（內嵌 CSS 與 SVG，禁用外部 URL 或 matplotlib），再用無頭 Chrome 擷取 2x 圖：
    ```text
    google-chrome --headless=new --disable-gpu --no-sandbox --force-device-scale-factor=2 --window-size=960,640 --hide-scrollbars --screenshot=visuals/01_<slug>.png file://<abs.html>
    ```
    （Windows 可將 `google-chrome` 替換為系統 Chrome 執行檔路徑。）此方式同時也是沒有生圖工具或 API key 時的安全退路。
  - **平面示意圖、UI 線框、分類樹與空間配置**：先以生圖工具產生快速構圖參考草稿（不放入最終 HTML），再以 HTML/SVG 精確重建文字與幾何比例；不可用來畫量化圖表。若需提升完稿質感，可先渲染已驗證的 HTML/SVG 草稿，再交給生圖工具微調外觀（要求逐字保留所有文字、單位、箭頭與比例）。
  - **剖面圖、硬體組裝與解剖標註**：產生無文字的透明去背主體圖（transparent cutout），等比例置於平面 HTML 畫布上，再於外側留白處以細線引導線（hairline leader lines）與無框 HTML 文字標註。**嚴禁直接在不透明點陣圖上蓋文字。**
  - **地圖、生物與自然科學**：可直接以生圖工具生成並僅保留簡短標籤（若需要精確座標位置，先畫已驗證的 HTML/SVG 草稿再精修）。
  - **創意形式**：依主題彈性採用等角爆炸圖（exploded isometric）、建築剖面、編輯隱喻、歷史／物理場景或質感工作室插圖；細節須忠於已查證事實，底色與報告一致，精確數據集仍留在 HTML/SVG。

## 減法工藝與完稿審查

- **畫布表面與色彩**：整份報告使用統一平坦底色（HTML 與生圖背景一致）。白底報告預設純白 `#FFFFFF`（柔和中性可選 `#F5F5F7`）、主文字 `#111111`、次文字 `#575B5F`、細線 `#D8DCE0`；簡報深色版可用霧面深黑 `#0B0D11`。支援元素用中性灰，重點結論只用 **1 種克制強調色**（多序列圖表才加第 2 色）。以留白或細線分群，**禁用**卡片外框、陰影、漸層、粗色邊條、副標、全大寫眉標、裝飾膠囊、圖表編號與畫布內來源註腳。
- **排版與標籤**：最多 1 行陳述句式標題（sentence case；單獨主體剖面圖或正文已點名者可省略）。使用簡潔無襯線字、等寬對齊數字（`tabular-nums`）、正確 Unicode 上下標；僅字面程式碼用等寬字。跨線文字加純底色 halo。直接標註長條與端點，每個指標只顯示一次；文字精煉不浮誇，禁原始 slug、巢狀括號與破折號。倍數旁並陳原始數字，避免雙 Y 軸（改用對齊小多重圖 small multiples），刻度須等距（對數或斷軸須明確標示），僅繪製已驗證數據點且不重複相鄰表格。
- **完稿與自查**：HTML 原始檔（`visuals/01_<slug>.html`）、中間檔（`_draft`、`_comp`、`_cutout`）與最終 PNG 皆集中放 `visuals/`。先做一輪減法刪掉多餘標記並放大主體，再逐張打開最終 PNG 檢查：拼字、引導線落點、箭頭方向、刻度、圖例配色、單位、裁切與是否與筆記／內文完全一致。有誤時修 1 次、退回 HTML/SVG 或直接捨棄。在 `report.md` 以相對路徑嵌入（`![Declarative title](visuals/01_<slug>.png)`）並於下方加一行斜體 `*Sources: ...*`，必要時產出 base64 內嵌版 `report.html`。
