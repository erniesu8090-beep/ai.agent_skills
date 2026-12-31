# Draw.io XML 可編輯架構圖與像素精靈圖集組裝指南

> 整合來源：`Next AI Draw.io`（mxGraph XML 規範）與 OpenAI `hatch-pet` 確定性像素精靈圖集（Sprite Sheet）網格鎖定與裁切標準。

## 目錄

- [1. Draw.io XML 可編輯架構圖指南（`Next AI Draw.io`）](#1-drawio-xml-可編輯架構圖指南next-ai-drawio)
- [2. 像素精靈圖集組裝規範（`hatch-pet` 網格鎖定標準）](#2-像素精靈圖集組裝規範hatch-pet-網格鎖定標準)

---

## 1. Draw.io XML 可編輯架構圖指南（`Next AI Draw.io`）

當交付對象需要直接在 Draw.io（`app.diagrams.net` 或桌面版）拖拉修改節點、顏色與文字時，優先產出未壓縮的原始 `.drawio` XML 檔案。

### 1.1 強制檔案骨架

```xml
<mxfile host="Electron" modified="2026-01-01T00:00:00.000Z" agent="code2image-suite" version="24.0.0" type="device">
  <diagram id="arch-page-1" name="System Architecture">
    <mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="1169" pageHeight="827" math="0" shadow="0">
      <root>
        <!-- 規則 1：根容器固定 id="0"，無 parent -->
        <mxCell id="0" />
        <!-- 規則 2：預設繪圖圖層固定 id="1"，parent="0" -->
        <mxCell id="1" parent="0" />
        <!-- 後續所有節點、容器與連線置於此 -->
      </root>
    </mxGraphModel>
  </diagram>
</mxfile>
```

### 1.2 `mxCell` 關鍵防呆規則

- **保留 ID**：`id="0"` 與 `id="1"` 永遠固定，不可刪除或挪作形狀使用。
- **唯一語意 ID**：所有後續 `mxCell` 必須具備唯一字串 ID（例：`api_gateway`、`edge_client_to_gw`）。
- **屬性互斥**：形狀／容器必須標記 `vertex="1"`；連線必須標記 `edge="1"`，**嚴禁在同一元素混用**。
- **父子容器層級**：一般節點設 `parent="1"`；放在 VPC／群組容器內的子節點，`parent` 設為該容器的 `id`。
- **樣式字串結尾**：`style="..."` 為分號分隔的鍵值對，**結尾務必保留分號 `;`**。

### 1.3 常用架構圖樣式範本

- **一般服務節點**：`rounded=1;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;fontStyle=1;`
- **群組／網段容器**：`rounded=0;whiteSpace=wrap;html=1;fillColor=none;strokeColor=#666666;dashed=1;verticalAlign=top;align=left;spacingLeft=10;fontStyle=1;`
- **資料庫圓柱體**：`shape=cylinder3;whiteSpace=wrap;html=1;boundedLbl=1;size=15;fillColor=#ffe6cc;strokeColor=#d79b00;`
- **正交轉折連線**：`edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;html=1;`

### 1.4 分層排版座標參考（避免重疊與穿盒）

- **座標系**：左上角為 `(0, 0)`，`x` 向右遞增、`y` 向下遞增。
- **Top-Down 四層預設 Y 帶**：
  - 客戶端／入口層：`Y = 40–100`
  - Gateway／負載均衡層：`Y = 180–240`
  - 應用服務／運算層：`Y = 320–420`
  - 資料庫／儲存層：`Y = 520–620`
- **同層水平間距**：同層服務均分 X 軸，標準寬度 `140–180px`、高度 `60px`，相鄰間距至少保留 `40–60px` 給正交連線走線。
- **容器外框計算**：若子節點橫跨 `X = 200` 到 `600`，父容器起點應向左外擴（如 `X = 180`），寬度至少 `460px` 並額外預留頂部標題高度。
- **XML 完整性驗證**：寫檔後務必用 `xml.etree.ElementTree` 解析確認無未跳脫的 `&`、`<`、`>` 字元或標籤未閉合。

---

## 2. 像素精靈圖集組裝規範（`hatch-pet` 網格鎖定標準）

製作遊戲角色動畫、互動桌面寵物或 UI 連續幀精靈圖集（Sprite Sheet）時，必須遵守嚴格的確定性網格與透明裁切規範，否則執行期切片會出現抖動、裁切或殘影。

### 2.1 標準畫布與網格規格

| 格式版本 | 單格尺寸（`W × H`） | 欄 × 列 | 總解析度（像素） | 用途說明 |
|---|---|---|---|---|
| **v1 基礎版** | `192 × 208 px` | `8 × 9` | `1536 × 1872 px` | 72 格槽位（核心狀態：待機、奔跑、揮手、工作中、錯誤等） |
| **v2 擴充版** | `192 × 208 px` | `8 × 11` | `1536 × 2288 px` | 88 格槽位（新增第 9–10 列，供 16 方向順時針注視姿態） |

- **檔案格式**：一律輸出無損 **PNG** 或 **WebP**，強制保留完整 Alpha 透明通道。
- **客製規格原則**：若專案採用其他單格尺寸（如 `64×64`、`128×128`），仍須鎖定「固定整數格寬 × 固定整數格高、無間距、完全可被欄列數整除」。

### 2.2 裁切、對齊與透明邊界紀律

1. **零間距緊密拼接（No Gutters）**：單格之間**嚴禁**加入邊框線、分隔線、Padding 空白帶或任何文字標籤／格號。
2. **重心與腳底基準一致（Centroid / Anchor Lock）**：連續動畫幀的角色腳底基準線或重心必須鎖定在格子內同一個相對座標；呼吸或跳躍動作只能圍繞該穩定錨點上下微動，避免播放時出現「左右瞬間瞬移」的抖動。
3. **100% 透明底與零色偏溢漏**：
   - 背景區域必須為完全透明（`alpha = 0`），嚴禁殘留綠幕／灰底色塊或半透明邊緣雜訊。
   - **嚴禁跨格溢漏**：單幀筆畫與陰影不得超出所屬 `192 × 208` 邊界，避免相鄰動作切片時帶入隔壁殘影。
   - **未啟用槽位全透明**：該列實際動畫幀數少於 8 格時，後方多餘空格必須保持 100% 透明。

### 2.3 組裝後自動化 QA 核對項目

- 確認影像總寬高精確等於 `單格寬 × 欄數` 與 `單格高 × 列數`。
- 逐格檢查四邊 1px 邊界是否誤含不透明像素（偵測角色被切頭／切腳或跨格沾黏）。
- 將圖集切回單幀並拼成帶底色預覽圖或動態 GIF 目視播放，確認無抖動、無殘影、無去背鋸齒白邊。
