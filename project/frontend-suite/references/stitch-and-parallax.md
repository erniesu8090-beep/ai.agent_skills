# Google Stitch 接力整合與 2.5D 視差網頁指南

> 整合來源：`google-labs-code/stitch-skills`（含 `stitch-loop` 多頁接力精華與 `Stitch Design` 外掛交接 SOP）與 `nano-banana-parallax` 2.5D 捲動視差網頁規範。

## 目錄

- [1. `stitch-loop` 多頁接力開發模式（Baton Pattern）](#1-stitch-loop-多頁接力開發模式baton-pattern)
- [2. Google Stitch（`Stitch Design` 外掛）→ `frontend-suite` 驗收交接 SOP](#2-google-stitchstitch-design-外掛--frontend-suite-驗收交接-sop)
- [3. `nano-banana-parallax`（2.5D 捲動視差網頁）指引](#3-nano-banana-parallax25d-捲動視差網頁指引)

---

## 1. `stitch-loop` 多頁接力開發模式（Baton Pattern）

當需要連續建置多頁網站且確保跨頁視覺不漂移時，採用「接力棒（Baton）」檔案驅動每一輪生成與整合：

### 關鍵狀態檔案（建議置於專案 `.stitch/`）

| 檔案 | 職責 |
|---|---|
| `.stitch/DESIGN.md` | 全站視覺契約（色階、字型、圓角、Surface Mode）；每次呼叫生成皆必須附上 |
| `.stitch/SITE.md` | 網站願景、Stitch 專案 ID、**既有 Sitemap**（防重複建頁）與待建 Roadmap |
| `.stitch/metadata.json` | 專案 ID、各畫面 ID、`sourceUri`、尺寸與畫布座標快照 |
| `.stitch/next-prompt.md` | 接力棒檔案：YAML frontmatter 指定目標 `page:`，內文寫明該頁結構與設計系統區塊 |

### 單輪接力執行紀律

1. **先讀接力棒與上下文**：解析 `.stitch/next-prompt.md` 取得 `page`，同時核對 `SITE.md` Sitemap（避免重建既有頁面）與 `DESIGN.md`。
2. **先探測 MCP 版本，超時不盲重試**：
   - 先用 `list_tools` 確認 Stitch MCP 屬於 **V2**（`project_create` / `canvas_list` / `file_get` / `conversation_send_message`）或 **V1**（`create_project` / `generate_screen_from_text` / `download_file`）。
   - 生成呼叫若遇**逾時，禁止立即重試**（避免產生重複畫面）：V2 改查 `conversation_list` / `canvas_list`；V1 等待約 3 分鐘後查一次 `list_screens`，仍未出現則附上專案連結請使用者於網頁開啟載入。
3. **資產下載先確認覆寫**：若本機 `.stitch/designs/{page}.html` 或 `.png` 已存在，先詢問使用者要沿用舊檔或重新下載。下載完成後一律透過 MCP 下載工具取得，避免直接用 `curl` 抓取受限臨時網址。
4. **整合與更新接力棒**：將頁面移入站點輸出目錄、修正相對資源路徑、接通既有導覽佔位連結（如 `href="#"`），最後**更新 `.stitch/next-prompt.md` 指向下一頁**。

---

## 2. Google Stitch（`Stitch Design` 外掛）→ `frontend-suite` 驗收交接 SOP

Google Stitch 擅長快速產出高擬真視覺初稿；`frontend-suite` 負責將初稿收斂為可上線、無 AI 破綻、通過多視窗檢查的正式前端。標準交接四步如下：

1. **契約落地（設計系統同步）**：
   - 將 Stitch 產出的色票、字型比例、間距與圓角規則同步寫入專案根目錄 `DESIGN.md`（對齊 `frontend-suite` 跨對話視覺記憶）。
   - 核對中性灰階（`Graphite` / `Warm` / `Ink`）與單一強調色，移除重複或無意義的裝飾顏色。
2. **靜態匯出與元件重構**：
   - 從 Stitch 匯出之靜態 HTML / CSS 視為「設計草稿」，移入專案元件架構時保留語意標籤（`header`、`nav`、`main`、`button`）與無障礙屬性，避免殘留固定寫死寬高。
   - 若需要完整互動與表單狀態，改以 React + TypeScript + Tailwind + shadcn/ui 實作（見 `references/web-artifacts.md`）。
3. **執行 9 步紅線改造（Unslop）**：
   - 依序巡檢 `Spacing → Color → Icons → Copy → Type → Layout → Details → Visuals → Motion`（見 `references/design-principles.md`），清除一代與二代 AI 文案破綻、補齊 `::selection`、`:focus-visible`、`tabular-nums` 與嵌套圓角公式。
4. **6 視窗 Playwright 自動驗收**：
   - 執行 `scripts/audit_ui.py` 檢查 `375 / 480 / 768 / 1024 / 1280 / 1440px` 水平溢位、`<44px` 觸控目標、Tab 焦點框、WCAG 2.1 文字對比度與 Console 錯誤，附截圖檢視後才交付。

---

## 3. `nano-banana-parallax`（2.5D 捲動視差網頁）指引

透過原生透明 RGBA 圖層搭配捲動驅動位移，打造景深明確且低效能損耗的 2.5D 故事型網頁（Scrollytelling）。

### 3.1 四層 Z-Stack 規劃

| 圖層 | 命名建議 | 透明度 | 建議視差速度 (`data-speed`) | 內容職責 |
|---|---|---|---|---|
| Layer 1 | `z-scene`（背景） | 不透明 | `0.1` | 天空、遠景、主環境；須先移除前景物件避免捲動分離後重影 |
| Layer 2 | `z-mid`（中景） | 透明 PNG | `0.4` | 柱體、次要結構、遠方植栽或背景資訊卡 |
| Layer 3 | `z-near`（主體／標題） | 透明 PNG / DOM | `0.7` | 主視覺物件與「Z 夾層」巨幅標題文字 |
| Layer 4 | `z-fore`（前景） | 透明 PNG | `1.2` | 貼近鏡頭的虛化前景物、框架或微粒（移動最快） |

### 3.2 生圖與素材邊界防雷

- **先定主背景，再拆透明圖層**：先產生 `16:9` 主背景盤面（保留中央文字負空間），後續前景層皆以主背景作為光影、透視與色溫參考，明確要求「純透明背景、無白底、無背景填充」。
- **預留 5%–10% 出血邊緣（Bleed）**：各圖層捲動時會相對位移，素材四周務必保留 5%–10% 超出畫布的出血量，防止快速捲動露出接縫或黑邊。

### 3.3 CSS 與 JavaScript 實作骨架

- **容器設定**：外層舞台使用 `position: sticky; top: 0; height: 100vh; overflow: hidden;`；各圖層加上 `will-change: transform;`。
- **Z 夾層標題**：使用 `clamp(3rem, min(11vw, 18dvh), 10rem)` 與 `pointer-events: none;`，置於中景與主體／前景之間營造空間穿插感。
- **流暢捲動引擎**：統一用 `window.requestAnimationFrame` 搭配 `{ passive: true }` 監聽 `scroll`，以 `translate3d(0, y, 0)` 更新位置（只觸發 GPU 合成，不觸發 Layout 重排）。
- **無障礙降級（必做）**：偵測 `window.matchMedia('(prefers-reduced-motion: reduce)').matches`；若使用者開啟減少動態效果，停用視差捲動監聽並維持靜態平衡構圖。

### 3.4 視差網頁 QA 檢核

- **動態文字對比度**：捲動至 0%、25%、50%、75%、100% 五個位置，透過 `scripts/audit_ui.py` 或 Playwright 截圖檢查 Z 夾層文字在背景位移後是否仍維持足夠 WCAG 對比度（大字 `≥ 3.0:1`、內文 `≥ 4.5:1`）。
- **行動裝置驗證**：於 `375px` 寬度確認無水平溢位、圖層裁切不遮蔽主體關鍵部位。
