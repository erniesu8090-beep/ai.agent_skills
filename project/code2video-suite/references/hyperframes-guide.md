# HyperFrames 指南（Apache-2.0 免訂閱首選）

> 整合來源：`heygen-com/hyperframes`（Apache-2.0，純開源免付費訂閱；亦獲 OpenAI 官方外掛目錄收錄）。用標準 **HTML / CSS / GSAP 時間軸** 直接在本機無頭瀏覽器渲染 MP4，適合產品發布片、數據科普、動態文字短片與互動簡報（Slideshow）。

## 目錄

- [1. 專案結構與核心架構](#1-專案結構與核心架構)
- [2. 標準開發與渲染工作流](#2-標準開發與渲染工作流)
- [3. 關鍵 CLI 指令速查](#3-關鍵-cli-指令速查)
- [4. 必守紅線與常見地雷](#4-必守紅線與常見地雷)
- [5. 互動 Slideshow 模式注意事項](#5-互動-slideshow-模式注意事項)

---

## 1. 專案結構與核心架構

- **`index.html`**：根組合（Root Composition），預設 `1920×1080 @ 30fps`，透過 `data-duration` 定義總秒數，掛載各場景與共用資源。
- **`compositions/`**：各分鏡子場景，使用 `<template>` 與 `#root` 封裝。
- **`assets/`**：本機圖片、影片、音訊與字型檔（**路徑一律用 `assets/...`，勿加前導 `/`**）。
- **時間軸註冊**：每個場景必須建立暫停狀態（paused）的 GSAP timeline，並註冊至全域：
  ```javascript
  window.__timelines["<data-composition-id>"] = tl;
  ```

---

## 2. 標準開發與渲染工作流

嚴格按以下順序推進，避免盲目渲染浪費時間：

1. **環境健檢**：先執行 `doctor --json` 確認本機瀏覽器與 FFmpeg 就緒（若缺瀏覽器用 `browser ensure`）。
2. **撰寫場景 HTML/CSS/GSAP**：依 `data-start`、`data-duration` 切分 `.clip` 片段與子元素動畫。
3. **靜態檢查**：跑 `lint` 與 `check --json` 找出時間軸與資產路徑錯誤。
4. **截圖驗收**：用 `snapshot --at`／`--range`／`--composition` 輸出關鍵影格，讀圖確認畫面無重疊與裁切（也可配合 `scripts/make_frame_grid.py --images ...` 拼圖檢視）。
5. **預覽確認**：用 `preview --background` 啟動預覽，待使用者確認視覺方向。
6. **正式渲染**：確認後才執行 `render --quality delivery -o out.mp4`（草稿階段用 `draft` 加快速度）。

---

## 3. 關鍵 CLI 指令速查

| 目的 | 指令 |
|---|---|
| 建立專案骨架 | `npx hyperframes init <dir> --skip-skills` |
| 檢查環境與依賴 | `npx hyperframes doctor --json`（補瀏覽器：`npx hyperframes browser ensure`） |
| 檢查既有網頁轉素材 | `npx hyperframes capture <url> --json` |
| 靜態語法與合約檢查 | `npx hyperframes lint` 與 `npx hyperframes check --json` |
| 擷取關鍵幀驗收 | `npx hyperframes snapshot --at 0,2,5`（亦支援 `--range`、`--composition`） |
| 調整時間軸 | `npx hyperframes timeline move\|trim\|split\|set\|apply\|undo` |
| 背景即時預覽 | `npx hyperframes preview --background` |
| 播放互動簡報 | `npx hyperframes present <dir>` |
| 渲染 MP4 影片 | `npx hyperframes render --quality draft\|looks\|delivery -o out.mp4` |
| 轉錄與媒體處理 | `npx hyperframes transcribe`、`npx hyperframes media-treatment` |

> **註**：本套件只使用本機免費渲染指令，**不依賴付費的 `cloud render`**。

---

## 4. 必守紅線與常見地雷

- **`.clip` 動畫鐵律**：每個 `.clip` 必設 `data-start` 與 `data-duration`（單位：秒）；**嚴禁對 `.clip` 直接 tween `display`、`visibility` 或 `autoAlpha`**，應改為動畫 `.clip` 內的子元素（巢狀圖層隱藏才使用 `autoAlpha`）。
- **確定性鐵律**：嚴禁 `Date.now()`、無種子 `Math.random()`、渲染期網路請求、計時器與 `repeat: -1` 無限循環。
- **效能與變形鐵律**：避免 CSS `transform` 與 GSAP 同時控制同一元素；動畫一律改用 `transform`／`opacity`，**避免逐幀動畫 `left`、`top`、`width`、`height`**。
- **媒體元素限制**：嚴禁自行呼叫媒體 `play()`、`pause()`、`seek` 或加上 `crossorigin`；`<video>` 有聲音時才設 `data-has-audio="true"`，`<audio>` 必須帶唯一 `id`。
- **字體與安全區**：字體僅限內建字體或 `@font-face` 指向 `assets/fonts/`；排版嚴守 **90% 動態安全區** 與 **80% 字幕安全區**。

---

## 5. 互動 Slideshow 模式注意事項

在頂層 scene 加入 `<script type="application/hyperframes-slideshow+json">`（支援 `slides`、`fragments` 絕對秒數、`hotspots`、`slideSequences` 分支），並搭配 `<hyperframes-slideshow>` 與 `<hyperframes-player>` 互動播放。

- **嚴禁地雷**：互動 Slideshow **不可執行 `render` 輸出 MP4**（會只保留第一幕並靜默截斷）。
- **堆疊頁隱藏**：隱藏的非當前頁面必須同時設定 `opacity: 0; visibility: hidden; pointer-events: none`。
