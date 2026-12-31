---
name: code2video-suite
description: "純程式碼轉影片與動效全功能套件，涵蓋 HyperFrames（Apache-2.0 免訂閱 HTML/CSS/GSAP 直出 MP4）、Remotion（React 公式算幀，含個人／企業商用授權紅線）、Manim CE（數學與科學推演動畫）、Three.js / WebGL r188 3D 展示與 PIL 程式化 GIF；內建確定性三條鐵律與 Frame Grid 抽幀拼圖自檢腳本，免第三方付費訂閱。當需要用程式碼生成科普動畫、產品宣傳短片、數學推演、3D 互動展示影片或動態 GIF 時使用。"
license: Apache-2.0
---

# Code2Video Suite（程式碼轉影片、動效與 3D 展示全功能套件）

以確定性程式碼與時間軸驅動影片渲染，再透過「**抽幀拼圖（Frame Grid）**」交由 AI 目視自檢修正，解決 LLM 看不到連續畫面、一鍵出片易走樣的問題。

> **免付費授權分流紅線**：
> - **公司商用／預設首選**：**HyperFrames**（Apache-2.0 開源免訂閱）、**Manim CE**（MIT）、**Three.js**（MIT）、**PIL GIF**（開源）。
> - **個人／開源／非營利／≤ 3 人團隊**：亦可使用 **Remotion**；若用於 **4 人以上營利公司商用專案**，依法須購買 Remotion 企業授權，請改選 **HyperFrames**（細節見 `references/remotion-guide.md`）。
> - **適用邊界**：需要寫實真人／實景影片素材時改用實拍或外部影音工具；需要精準文字、數據公式、可控時間軸與批次重渲染時用本技能。

## 五大路線路由表

依任務需求按需載入對應指南，切勿一次全讀：

| 路線 | 適用情境 | 核心指南 | 整合上游 |
|---|---|---|---|
| **0. 共通紀律與 QA 閉環** | 不翻車三條鐵律、數據獨立成檔、先樣片後全片、聲音當「時鐘」、Frame Grid 打分 | `references/video-fundamentals-and-qa.md` | PDF 實戰提煉（必讀核心） |
| **1. HyperFrames（首選）** | 產品發布、數據科普、動態文字短片、互動 Slideshow；純 HTML/CSS/GSAP 直出 MP4 | `references/hyperframes-guide.md` | `heygen-com/hyperframes`（Apache-2.0） |
| **2. Remotion（授權分流）** | 高度 React 元件化、批次資料套版、精準公式算幀（**公司商用須留意授權**） | `references/remotion-guide.md` | `remotion-dev/skills` |
| **3. Manim CE（數理動畫）** | 數學公式推演、物理／工程原理教學、演算法視覺化（純 Python） | `references/manim-guide.md` | `adithya-s-k/manim_skill`（MIT） |
| **4. Three.js 3D 與 GIF** | 網頁即時 3D 互動展示（r188／WebGPU）與輕量 PIL 程式化 GIF 動圖 | `references/threejs-and-gif-guide.md` | `CloudAI-X/threejs-skills`＋`openai/plugins`（`game-studio`）＋`anthropics/skills`（`slack-gif-creator`） |
| **5. 動效曲線、音效對拍與檢查迴圈** | `timeline.json` 單一時鐘、貝茲／彈簧曲線表、視覺事件→音效對照、`-14 LUFS` 響度與 Contact Sheet 檢查 | `references/motion-sound-and-review.md` | `whaleyxbt/claude-motion` |
| **6. 抽幀拼圖自檢腳本** | 把 MP4 或多張關鍵幀拼成帶時間碼的 Frame Grid 九宮格供 AI 讀圖評分 | `scripts/make_frame_grid.py` | 本庫封裝（FFmpeg / Pillow） |

## 黃金工作流（5 步閉環）

### Step 1：先確認規格與授權
在提示詞與計畫中明確寫死：解析度（如 `1920×1080` 或 `1080×1920`）、幀率（`30fps` 或 `60fps`）、時長、輸出路徑與目標引擎；若為公司業務專案，預設選 **HyperFrames**（Apache-2.0）或 **Manim CE**（MIT）。

### Step 2：鎖定不翻車三條確定性紀律
1. **禁讀系統時間**：不可使用 `Date.now()`、`performance.now()` 或無上限迴圈。
2. **亂數固定種子**：所有亂數、粒子與抖動必須帶固定 `seed`。
3. **禁渲染中途動態載入外部素材**：字體、圖片、音訊與數據一律放進本機 `assets/` 或獨立 `.json` 檔案。

### Step 3：先對齊分鏡與關鍵樣片
不要一開始就渲染整支長片。先輸出分鏡／文字結構，或先渲染 **關鍵靜幀／前 15 秒樣片**，確認版面、字體、色彩與節奏無誤再跑全片。

### Step 4：產出 Frame Grid 抽幀拼圖自檢
渲染後（或抽關鍵幀後），執行內附工具拼接帶時間碼的聯絡表：

- Windows：`python scripts/make_frame_grid.py --video out/video.mp4 --out out/grid.png --count 9 --cols 3`
- Linux／macOS：`python3 scripts/make_frame_grid.py --video out/video.mp4 --out out/grid.png --count 9 --cols 3`
- 亦可用 `--at 0,2.5,5,10` 指定秒數，或用 `--images frame1.png frame2.png` 直接拼圖；離線測試加 `--self-test`。

### Step 5：挑剔導演讀圖打分
讀取 `out/grid.png`，檢查文字截斷、安全區（90% 動態／80% 字幕）、元素重疊、轉場節奏與數據正確性。同一問題連續修兩次失敗即停損回報。
