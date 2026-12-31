# Manim CE 指南（數學、物理與演算法推演動畫）

> 整合來源：`adithya-s-k/manim_skill`（MIT）。使用純 Python ＋ Manim Community Edition ＋ FFmpeg 製作 3Blue1Brown 風格的精準公式推演與幾何教學動畫。

## 目錄

- [1. 三階段規劃工作流（manim-composer）](#1-三階段規劃工作流manim-composer)
- [2. 關鍵 CLI 指令與跨平台防雷](#2-關鍵-cli-指令與跨平台防雷)
- [3. 程式碼結構與排版防重疊守則](#3-程式碼結構與排版防重疊守則)
- [4. 嚴防版本混用紅線](#4-嚴防版本混用紅線)

---

## 1. 三階段規劃工作流（manim-composer）

寫 Python 場景前先走完三階段規劃，避免動畫變成無節奏的文字投影片：

1. **挖掘核心洞見**：這支影片要讓觀眾「突然看懂」哪一個關鍵直覺或推導轉折？
2. **釐清受眾與篇幅**：決定節奏快慢、數學符號深度與視覺隱喻（幾何圖形、座標變換或動態曲線）。
3. **撰寫 `scenes.md`**：規劃敘事弧線、每幕秒數，並鎖定一組 **4 色色盤**：
   - `Primary`（主元素）
   - `Secondary`（輔助／對照元素）
   - `Accent`（焦點變換／結論高亮）
   - `Background`（安靜低干擾底色）

---

## 2. 關鍵 CLI 指令與跨平台防雷

| 目的 | 指令 |
|---|---|
| 低畫質快速預覽（推薦開發期） | `manim -pql scene.py MyScene` |
| 中畫質確認 | `manim -pqm scene.py MyScene` |
| 高畫質交付（1080p） | `manim -pqh scene.py MyScene` |
| 4K 輸出 | `manim -pqk scene.py MyScene` |
| 輸出為 GIF | `manim --format gif -qm scene.py MyScene` |
| 檢查環境與 LaTeX/FFmpeg | `manim checkhealth` |
| 列出已裝外掛 | `manim plugins -l` |
| Jupyter Notebook 內嵌 | `%%manim -qm MyScene` |

- **Windows PATH 異常備案**：若直接呼叫 `manim` 找不到指令，一律改用 `python -m manim ...`（或 `py -3.13 -m manim ...`）。
- **文字渲染異常排查**：中文或文字框無法繪製時，優先檢查 `manimpango` 與系統中文字型（如 `Noto Sans CJK TC`）是否安裝正常。

---

## 3. 程式碼結構與排版防重疊守則

- 繼承對應場景類別：一般 2D 用 `Scene`、需要運鏡縮放用 `MovingCameraScene`、3D 空間推演用 `ThreeDScene`。
- 透過 `construct(self)` 建構 `Mobject`／`MathTex`／`VGroup`，以 `self.play(Create/Write/FadeIn/Transform/ReplacementTransform(...))` 搭配適度 `self.wait()` 推進節奏。
- **防重疊排版**：
  - 善用相對定位：`move_to`、`next_to`、`align_to`、`shift` 與 `VGroup.arrange`。
  - **漸進揭露**：一次只讓螢幕出現當前焦點，推導完畢用 `Transform` 或 `FadeOut` 清場，維持視覺連續性而非把所有公式堆滿螢幕。
- **自檢**：先以 `-pql` 產出低畫質影片，再用 `scripts/make_frame_grid.py --video <output.mp4>` 拼成九宮格檢查公式有沒有重疊或超出邊界，通過後才跑 `-pqh`。

---

## 4. 嚴防版本混用紅線

社群上有兩套名稱相近但 **API 不相容** 的分支，絕對不可混用：

| 項目 | Manim Community Edition（本指南預設） | 3b1b ManimGL（勿混用） |
|---|---|---|
| 匯入語法 | `from manim import *` | `from manimlib import *` |
| CLI 指令 | `manim` | `manimgl` |
| 公式物件 | `MathTex` | `Tex` |
| 場景基底 | `Scene` | `InteractiveScene` |
