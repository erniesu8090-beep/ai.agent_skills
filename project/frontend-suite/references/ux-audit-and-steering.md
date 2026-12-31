# UX Audit, Steering Commands & Offline Design Search

> [!NOTE]
> **目錄（Table of Contents）**
> 1. [方向調控指令對照表（`bolder` / `quieter` / `distill` / `harden`）](#1-方向調控指令對照表bolder--quieter--distill--harden)
> 2. [認知負荷診斷與 P0–P3 嚴重度評分](#2-認知負荷診斷與-p0p3-嚴重度評分)
> 3. [離線 BM25 設計知識庫（`scripts/search.py` + `data/*.csv`）](#3-離線-bm25-設計知識庫scriptssearchpy--datacsv)
> 4. [參考來源](#4-參考來源)

本指南用於兩種時機：**（一）開工前用離線知識庫精準查詢產業色票與 UX 準則**；**（二）初版完成後依據使用者調控指令或認知負荷標準執行結構性精修與抗壓測試**。

---

## 1. 方向調控指令對照表（`bolder` / `quieter` / `distill` / `harden`）

當使用者對現有介面下達以下微調指令時，依對應操作流程精準調整，避免誤傷周邊或把畫面打回平庸模板：

| 調控指令 | 核心意圖 | 必做執行步驟 | 禁止誤觸的反效果 |
|---|---|---|---|
| **`bolder`**（更鮮明大膽） | 放大**指定區段**的表現力，拉齊與全站最強視覺張力的距離 | 1. **嚴格鎖定範圍**：只改指定區段，不動相鄰區塊與已定調的色系／字體系統。<br>2. 把既有的字級對比、標誌性細節（Signature Move）或真實圖示開到滿格。 | 禁止靠堆疊發光陰影、彩虹漸層、粒子特效或全面重寫整頁來偽裝大膽。 |
| **`quieter`**（更沉穩降噪） | 降低過度飽和、過度對比或動畫喧賓奪主的疲勞感，同時保留個性 | 1. **依模式調整**：`Persuade` 頁增加留白、收斂調色盤並保留核心觀點；`Operate` 頁移除多餘背景色塊與邊框，讓工具退居任務背後。<br>2. 僅保留 1–2 個重點元素粗體／高對比，其餘退回 Secondary / Muted。 | 禁止直接把畫面退化成「白底黑字灰框」的毫無個性樣板。 |
| **`distill`**（去蕪存菁） | 消除視覺雜訊、重複資訊與多餘選擇，找出核心 20% 價值 | 1. **找出唯一主目標**：每個畫面只留 1 個主動作與 1–2 個次要動作。<br>2. **漸進式揭露**：把次要設定收進摺疊面板、抽屜或分頁；刪除兩處重複出現的說明與裝飾線條。 | 禁止刪掉使用者完成主要任務所需的關鍵脈絡，導致必須反覆切換頁面找資訊；並禁止對具備互動或腳本切換狀態規則的元素，僅因外觀含發光效果就整塊刪除。 |
| **`harden`**（邊界抗壓加固） | 確保介面在極端資料、錯誤斷線與多語系環境下依然不破版 | 1. **極端文字**：測試 100 字長標題（`min-width: 0`、ellipsis／`line-clamp`）、無資料空狀態與千筆長列表。<br>2. **斷網與錯誤**：實作 Loading 骨架、明確錯誤說明＋重試按鈕、破壞性操作二次確認。<br>3. **語系與縮放**：檢查 `200%` 瀏覽器縮放與手機輸入框 `≥ 16px`（防 iOS Safari 自動放大）；多語系顯示文字大小寫轉換須採 locale-aware API（如土耳其語 `i`→`İ` 用 `toLocaleUpperCase`），程式鍵值與 URL 參數則維持純 `toLowerCase()`。 | 禁止只用完美長度的假資料測試，忽略 Flex/Grid 子元素缺少 `min-width: 0` 撐爆版面。 |

---

## 2. 認知負荷診斷與 P0–P3 嚴重度評分

### 2.1 三種認知負荷（Cognitive Load）檢核
人類工作記憶在同一時間最多只能穩定處理 **≤ 4 個決策項目**。審查表單、設定頁或儀表板時，逐一檢核下列 8 項：

1. **單一焦點（Single focus）**：主任務是否不會被閃爍徽章或不相干推薦區塊干擾？
2. **資訊分塊（Chunking ≤ 4）**：導覽群組、表單段落或選單是否維持每組 ≤ 4 個選項？
3. **視覺鄰近性（Grouping）**：相關項目之間距是否明顯小於不同群組之間距？
4. **層級一眼可辨（Hierarchy）**：不靠讀文字，視覺上是否立刻區分出主／次／輔助資訊？
5. **一次一件事（One thing at a time）**：複雜流程是否拆成清楚步驟而非全部攤在同頁？
6. **精簡選項（Minimal choices）**：任一決策點同時呈現的可見按鈕是否 ≤ 4 個？
7. **免記憶橋接（No memory bridge）**：使用者在 Step 3 決策時，還需要靠背誦 Step 1 的資訊嗎？
8. **漸進揭露（Progressive disclosure）**：進階選項是否依需求才展開？

- **評分標準**：失敗 `0–1` 項為良好；`2–3` 項為中度負荷（建議盡快拆解）；**`≥ 4` 項為高度過載（阻塞級缺陷，須先 `distill` 再交付）**。

### 2.2 審查問題 P0–P3 分級
- **P0（阻塞發布）**：無法完成核心任務、對比度 `< 4.5:1` 看不清、手機 `375px` 嚴重破版溢位、Console 拋出未處理例外。
- **P1（應立即修復）**：缺乏鍵盤 Focus 框、觸控目標 `< 44px`、缺乏錯誤或空狀態回饋、認知負荷失敗 `≥ 4` 項。
- **P2（排入優化）**：文案内含二代 AI 套話、圓角未符合嵌套公式、細微間距不在 4px 網格。
- **P3（潤飾建議）**：語氣微調、進階鍵盤快捷鍵提示。
- **缺陷逐條編號紀律**：審查交付時每個缺陷獨立編號（`F1`、`F2`…）並以固定欄位（`ID | 嚴重度 | 位置 | 問題 | 修法`）完整列出，不將多個問題打包省略，以便下一輪逐項追蹤收斂。
- **無實機渲染環境備案**：若專案暫時無法啟動瀏覽器或開發伺服器，優先檢視已提交的視覺基準截圖（golden / fixture screenshots），先核對截圖目標與新鮮度是否對齊目前最新的 Token、CSS、元件與素材，再比對主題／變體差異，並於審查報告標明為靜態／基準截圖審查。

---

## 3. 離線 BM25 設計知識庫（`scripts/search.py` + `data/*.csv`）

本技能於 `data/` 目錄內建 **11 份精選離線 CSV 知識庫**（總計 900+ 筆資料），搭配零依賴檢索腳本 `scripts/search.py` 可在不連網狀態下秒查專業設計與工程建議。

### 支援檢索領域一覽

| `--domain` | 來源檔案 | 筆數 | 適用情境 |
|---|---|---|---|
| `color` | `colors.csv` | 194 | 依產品類型查詢完整 19 欄位語意色票（Primary / Card / Muted / Border / Ring） |
| `ux` | `ux-guidelines.csv` | 141 | 查詢無障礙、表單、導覽、捲動、觸控等 UX 正反範例與程式碼 |
| `product` | `products.csv` | 194 | 依產品領域取得推薦風格、Landing Page 骨架與儀表板配置 |
| `style` | `styles.csv` | 89 | 查詢特定設計流派關鍵字、特效與實作檢核表 |
| `typography` | `typography.csv` | 74 | 查詢字體搭檔、Google Fonts 連結與 Tailwind Font 設定 |
| `icons` | `icons.csv` | 105 | 查詢常用圖示的 Lucide import 與語意定位 |
| `react` | `react-performance.csv` | 45 | 檢查 React 渲染瓶頸、Bundle、Hydration 效能與 RSC 安全地雷 |
| `landing` | `landing.csv` | 34 | 查詢 Landing Page 區塊順序與轉換率配置 |
| `app` | `app-interface.csv` | 32 | 查詢後台／工具操作介面規範 |
| `chart` | `charts.csv` | 25 | 依數據特徵挑選正確圖表與 A11y 替代文字方案 |
| `motion` | `motion.csv` | 20 | 查詢互動微動畫參數、觸發方式與效能注意事項 |

### 常用查詢指令範例

```bash
# 查看所有支援領域與實際筆數
py -3.13 scripts/search.py --list-domains

# 查詢金融儀表板的色票配置
py -3.13 scripts/search.py "fintech dashboard" --domain color --max-results 2

# 查詢觸控目標與表單錯誤處理 UX 準則
py -3.13 scripts/search.py "touch target" --domain ux --max-results 3

# 跨所有領域同時搜尋（適合規劃初期探索方向）
py -3.13 scripts/search.py "healthcare booking" --domain all --max-results 2

# 支援繁／簡中文與日文高頻產品別名，以及 #RRGGBB 色碼反查
py -3.13 scripts/search.py "管理後台" --domain product --max-results 2
py -3.13 scripts/search.py "#2563EB" --domain color --max-results 2
```

---

## 4. 參考來源

- **方向調控詞彙（`bolder` / `quieter` / `distill` / `harden`）與認知負荷評分**：整合改編自 `impeccable`（`critique-rubric.md`、`bolder.md`、`quieter.md`、`distill.md`、`harden.md`）。
- **離線 BM25 檢索資料庫（`data/*.csv`）**：精選取自 `ui-ux-pro-max-skill` 核心領域資料集並以純標準庫重寫零依賴查詢器。
