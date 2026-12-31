# Remotion 指南（React 公式算幀 — 含商用授權紅線）

> 整合來源：`remotion-dev/skills`（亦獲 OpenAI 官方外掛目錄收錄）。以 React 元件與公式精準計算每一幀，特別適合數據原理教學與批次資料套版。

> [!WARNING]
> **授權紅線（使用前必看）**：
> - **技術上不會鎖帳號**：本機安裝執行不需登入、不跳付費牆。
> - **法律條款分流**：依 Remotion 官方 Company License，**個人、開源專案、非營利組織、或 ≤ 3 人團隊可完全免費使用**。
> - **4 人以上營利公司商用**（含公司內部／對外業務影片）依法須購買付費企業授權。若為公司業務專案，**請預設改用完全 Apache-2.0 免費商用的 HyperFrames**（見 `references/hyperframes-guide.md`）。

## 目錄

- [1. 核心工作流](#1-核心工作流)
- [2. 關鍵 CLI 指令速查](#2-關鍵-cli-指令速查)
- [3. 必守紅線與常見地雷](#3-必守紅線與常見地雷)

---

## 1. 核心工作流

1. **保護使用者手動修改**：嚴禁覆蓋使用者已在檔案中手動微調的參數或場景內容。
2. **先列出與預覽**：透過 `npx remotion compositions` 確認可用的 Composition ID，開發期用 Studio 即時預覽（支援 WebMCP 與 timeline markers）。
3. **明確要求才渲染**：僅在使用者明確要求匯出成品檔案時才執行 `render`；若只是想靜態分享可互動預覽，改用 `bundle` 輸出 `build/`。
4. **抽幀自檢**：用 `--frames=0,30,90` 輸出關鍵影格，搭配 `scripts/make_frame_grid.py --images ...` 拼成九宮格目視檢查後，再跑整片渲染。

---

## 2. 關鍵 CLI 指令速查

| 目的 | 指令 |
|---|---|
| 啟動 Studio 預覽 | `npx remotion studio [--no-open]` |
| 列出所有 Composition | `npx remotion compositions` |
| 正式渲染 MP4 | `npx remotion render [composition-id] out/video.mp4` |
| 帶入外部資料渲染 | `npx remotion render [composition-id] out/video.mp4 --props=./data.json` |
| 測試渲染（免計費） | `npx remotion render [composition-id] out/test.mp4 --is-production=false` |
| 授權金鑰／免費授權 | `--license-key=KEY` 或 `--license-key=free-license` |
| 輸出單一靜幀 | `npx remotion still [composition-id] out/still.png --frame=30` |
| 批次抽取關鍵幀 | `npx remotion render [composition-id] out/frames --frames=0,30,90 --image-format=png` |
| 打包靜態 Studio | `npx remotion bundle` |

---

## 3. 必守紅線與常見地雷

- **`render` 必傳 `[composition-id]`**：不可省略，否則在非互動式終端機（Agent 執行環境）會直接失敗或卡住。
- **使用內建瀏覽器**：讓 Remotion 自動管理內建瀏覽器，**勿自行硬塞 `--browser-executable` 或改動 `chromeMode`**，以免編碼器或字體渲染行為異常。
- **`--frames` 檔名補零規則**：輸出的 `element-[frame].[ext]` 會依最大幀號自動補零（例如 `04`、`30` 或 `005`、`120`），後續程式讀取時請用 glob／排序，**不要靠猜測硬拼檔名**。
- **數據分離**：套版變數統一經由 `--props=./data.json` 傳入，方便跨批次重複渲染而不必改寫 React 元件。
