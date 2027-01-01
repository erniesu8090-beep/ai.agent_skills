# Three.js / WebGL r188 與 PIL 程式化 GIF 指南

> 整合來源：`CloudAI-X/threejs-skills`（MIT）、`openai/plugins`（`game-studio` 3D 管線）與 `anthropics/skills`（`slack-gif-creator`）。涵蓋網頁即時 3D 展示動畫，以及免 FFmpeg 的輕量 Python PIL 動態 GIF 製作。

## 目錄

- [1. Three.js / WebGL（r188 現代架構）](#1-threejs--webglr188-現代架構)
- [2. Three.js 必守棄用替換與地雷清單](#2-threejs-必守棄用替換與地雷清單)
- [3. PIL 程式化 GIF 製作（Slack GIF Creator）](#3-pil-程式化-gif-製作slack-gif-creator)

---

## 1. Three.js / WebGL（r188 現代架構）

- **現代模組載入**：一律使用 **ES Module ＋ `<script type="importmap">`**，明確映射 `three` 與 `three/addons/`（WebGPU 專案另加 `three/webgpu`、`three/tsl`）。
- **關注點分離**：複雜展示或互動專案將 `simulation/`（邏輯與狀態）與 `render/`（場景與鏡頭）分離，文字 HUD 交給 DOM 覆蓋層處理。
- **3D 資產優先序**：首選 `GLB / glTF 2.0`（搭配 `GLTFLoader`、`DRACOLoader`、`KTX2Loader`）。
- **標準渲染器設定**：
  - `WebGLRenderer`：`setPixelRatio(Math.min(window.devicePixelRatio, 2))`、`ACESFilmicToneMapping`、`PCFShadowMap`。
  - `WebGPURenderer`：**必先 `await renderer.init()`**，並搭配 TSL（`positionLocal`、`time`、`oscSine`）。
- **動畫迴圈**：統一使用 `THREE.Timer`（`timer.connect(document)`）搭配 `renderer.setAnimationLoop(animate)`、`AnimationClip`、`AnimationMixer`、`AnimationAction`。

---

## 2. Three.js 必守棄用替換與地雷清單

舊教學與舊模型記憶極常踩中以下過時 API：

| 舊寫法（禁用／已棄用） | 現代正確寫法（r188+） |
|---|---|
| `THREE.Clock` | `THREE.Timer`（每幀先 `timer.update()` 再讀 `getDelta()` / `getElapsed()`） |
| `PCFSoftShadowMap` | `PCFShadowMap` |
| `examples/jsm/...` | `three/addons/...` |
| `build/three.min.js` | ES Module + `importmap` |
| 手動 `requestAnimationFrame` | `renderer.setAnimationLoop(animate)` |
| `renderAsync` | `await renderer.init()` 後走標準 `render` |
| `LightProbe` | `LightProbeGrid` |
| 舊版 WebGL 後處理 pass / shader（r188 已移除 27 個） | Node / TSL 後處理管線 |
| TSL `material.positionNode` 內對 `SkinnedMesh` 用 `positionLocal` | `positionGeometry` |
| WebGPU `trackTimestamp` | `GPUTimer` |

其他高頻地雷：
- **`mixer.update(delta)` 順序**：必須**早於**任何手動覆寫骨骼角度的程式，否則修改會被下一行動畫更新蓋掉。
- **KeyframeTrack 長度**：`values` 陣列長度必須嚴格等於 `times.length × valueSize`。
- **骨架模型複製**：複製帶骨架模型必須用 **`SkeletonUtils.clone()`**（一般 `.clone()` 會共用同一組骨架造成連動錯亂）。
- **重播單次動畫**：呼叫 `action.reset()`，而非 `clip.resetDuration()`。
- **記憶體釋放**：`mesh.dispose()` 不會自動釋放子層或 geometry/material/texture，必須 `traverse` 逐一 `dispose()`。
- **視錐剔除誤判**：頂點位移或 `InstancedMesh` / `SkinnedMesh` 變形後，記得執行 `computeBoundingSphere()` 或設 `frustumCulled = false`。
- **WebGPU 透明背景**：畫布預設透明，記得明確設定 `scene.background`。
- **CubeCamera 自拍**：呼叫 `CubeCamera.update()` 前先隱藏反射物件自身網格。
- **LOD 平滑過渡（r188）**：啟用 `LOD.transition = true` 可搭配 TSL（`lodTransition` / `lodDither`）做到平滑交叉淡入淡出，避免單幀幾何跳變。
- **除錯工具**：觀察 `renderer.info`（Draw Calls / 三角形數）與 `renderer.info.resources`（r188 資源配置追蹤），複雜著色器異常可用 SpectorJS 檢查。

> **註**：若需把即時 Three.js 畫面轉成 MP4，需搭配瀏覽器螢幕錄製或逐幀 `canvas.toDataURL()` 匯出 PNG 序列後由 FFmpeg 封裝（固定步長 `delta` 以確保不掉幀）。

---

## 3. PIL 程式化 GIF 製作（Slack GIF Creator）

適合製作教學微動效、狀態圖示、表情包與輕量循環示意圖（依賴 `pillow`、`imageio`、`numpy`）。

### 建議規格表

| 用途 | 尺寸 | 時長 | FPS | 色彩數（`num_colors`） |
|---|---|---|---|---|
| 貼圖／Emoji | `128 × 128` | `< 3 秒` | `10–15` | `48` |
| 訊息／文件動態圖卡 | `480 × 480` | `2–6 秒` | `15–24` | `64–128` |

### 動畫與緩動原則
- 使用 `math.sin` / `math.cos` 設計無縫循環（脈衝縮放 `0.8–1.2` 倍、平滑擺動、呼吸光圈）。
- 搭配標準緩動曲線（`ease_in`、`ease_out`、`ease_in_out`、`bounce_out`、`elastic_out`、`back_out`）避免機械式線性移動。
- 旋轉使用 `Image.BICUBIC` 保持邊緣平滑；淡入淡出使用 `Image.blend`。

### 必守紅線與縮檔五大手段
- **嚴禁依賴 Emoji 字型**：跨作業系統渲染極不可靠，請以 `width >= 2` 粗線條、幾何多邊形與漸層自行繪製。
- **檔案太大時的縮檔順序**：① 降 FPS → ② 降色彩數（最低 `48`）→ ③ 縮小尺寸（如 `128×128`）→ ④ 移除連續重複幀（`remove_duplicates=True`）→ ⑤ 啟用調色盤最佳化。
