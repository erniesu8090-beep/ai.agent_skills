---
name: code2image-suite
description: "純程式碼轉圖片、出版級圖表、數據視覺化、海報靜圖、確定性生成藝術（p5.js）與可編輯 Excalidraw 架構圖全功能套件；整合 Anthropic（canvas-design、algorithmic-art）、OpenAI（build-web-data-visualization）、Google（research-visuals 減法數據圖表／2x 截圖規範）、diagram-design 與 excalidraw-diagram-skill 精華，免第三方付費訂閱。當需要用 HTML/SVG、p5.js、D3/Vega-Lite/Matplotlib 或 .excalidraw JSON 產出高解析靜態圖片、架構圖、統計圖表、海報封面或生成藝術時使用。"
license: Apache-2.0
---

# Code2Image Suite（程式碼轉圖片、圖表與靜態視覺全功能套件）

以確定性程式碼驅動圖片產出，徹底解決一般像素生圖模型常見的「文字亂碼、數據失真、改一字整張重抽」痛點。全部工具與規範皆為開源、免第三方付費訂閱。

> **與既有技能的分工**：
> - **`global/document-skills`**：處理 Word／Excel／PPT／PDF 檔案本身與文件**內嵌配圖**（`references/engineering-report-style.md` 含 `research-visuals` 減法數據圖表與 2x SVG 截圖規範）。
> - **`project/frontend-suite`**：處理可互動的**網站、Landing Page、後台儀表板與 Web App**。
> - **本技能（`code2image-suite`）**：專攻獨立匯出的**靜態高解析 PNG／SVG 圖表、架構圖、海報封面、p5.js 生成藝術與可二次手動微調的 `.excalidraw` JSON**。

## 五支柱路由表

依任務目標按需載入對應指南，切勿一次全讀：

| 支柱 | 適用情境 | 核心指南 | 整合上游 |
|---|---|---|---|
| **1. 出版級靜態圖表** | 系統架構圖、流程圖、時序圖、狀態機、時間軸、去 Mermaid 草稿味之 HTML+SVG 靜圖 | `references/editorial-diagrams.md` | `cathrynlavery/diagram-design` |
| **2. 數據視覺化與批判審查** | 統計圖表選型、誤差棒與信賴區間、UML／C4／ERD／BPMN 架構圖、無障礙與色盲韌性 | `references/data-visualization.md` | `openai/plugins`（`build-web-data-visualization`）＋串連 `google-gemini/demolab`（`research-visuals`） |
| **3. 海報靜圖與生成藝術** | 品牌海報、知識封面、高質感靜圖（`90% 視覺 / 10% 文字`），以及 p5.js 確定性生成藝術 | `references/poster-and-generative-art.md` | `anthropics/skills`（`canvas-design`、`algorithmic-art`） |
| **4. 可編輯架構圖 JSON** | 需要主管／團隊後續手動拖拉微調的 `.excalidraw` 白板架構圖（含 Evidence Artifacts） | `references/excalidraw-diagrams.md` | `coleam00/excalidraw-diagram-skill` |
| **5. Draw.io XML 與精靈圖集** | 可於 Draw.io 編輯的原生 `.drawio` XML 架構圖，以及確定性網格對齊像素精靈圖集（Sprite Sheet） | `references/drawio-and-sprites.md` | `Next AI Draw.io`＋`hatch-pet` 規範 |
| **6. 2x 無頭截圖與溢位檢查** | 將 HTML／Inline SVG 轉存為高解析 PNG，並自動檢查溢位與 Console 錯誤 | `scripts/render_html_png.py` | 本庫零依賴封裝（需 Playwright 時按需安裝） |

## 黃金工作流（4 步閉環）

### Step 1：選對引擎與輸出格式
- **精準文字與出版級排版圖** → HTML + Inline SVG（`references/editorial-diagrams.md`）→ 用 `scripts/render_html_png.py` 以 `--scale 2` 匯出 PNG。
- **需要讀取 CSV／Excel 零誤差統計數據** → Vega-Lite／Observable Plot／D3（網頁）或 Matplotlib／Plotly（Python），並套用 `references/data-visualization.md` 批判檢核。
- **海報封面／極簡視覺** → 先寫 4–6 段美學哲學再實作（`references/poster-and-generative-art.md`）。
- **需要人類二次拖拉微調** → 產出 `.excalidraw` v2 JSON（`references/excalidraw-diagrams.md`）。
- **需要固定種子重現的藝術背景** → p5.js 單檔 HTML（強制 `randomSeed(seed)` 與 `noiseSeed(seed)`）。

### Step 2：嚴守量化設計與數據紀律
- **數據獨立成檔**：數字先寫進獨立 `.json`／`.csv`，繪圖程式碼只讀取該檔，禁止手打散落數字。
- **標題即主張（Claim Title）**：標題寫出要驗證的洞見，拒絕無焦點的卡片牆與「AI 氛圍雜訊」。
- **密度與留白**：單張架構圖節點 ≤ 9、箭頭 ≤ 12、`accent` 色 ≤ 2；座標與間距守 4px grid。
- **字型與中文防雷**：支援繁體中文環境的系統無襯線／Noto Sans CJK 後備字型，避免無字型導致方塊亂碼或文字截斷。

### Step 3：確定性渲染與 2x 無頭截圖
使用內附腳本將 HTML 或 Inline SVG 渲染為 2x 高解析 PNG，並自動檢查水平溢位與 Console 錯誤：

- Windows：`python scripts/render_html_png.py --html out/diagram.html --out out/diagram.png --scale 2`
- Linux／macOS：`python3 scripts/render_html_png.py --html out/diagram.html --out out/diagram.png --scale 2`
- 若只想截取特定 `<svg>` 元素，加上 `--selector svg`；離線測試環境可加 `--self-test` 驗證腳本邏輯。

### Step 4：目視讀圖稽核與精修上限
- 產出 PNG 後**務必讀圖檢查**：文字是否截斷或重疊、箭頭是否穿盒、留白是否失衡、色盲對比度是否足夠。
- **減法精修**：發現缺陷時以調整座標、擴框、拉開留白或刪減冗餘元素為主，禁止不斷疊加濾鏡或裝飾框。
- 靜態圖最多修 **2 輪**（Excalidraw 複雜圖 **2–4 輪**）；同一問題連續兩次修不好即停損回報。
