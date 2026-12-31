---
name: audio-tts-suite
description: "聲音先行（Audio-First）配音、時間軸契約與成片母帶混音全功能套件；支援多引擎 TTS 選型（edge-tts 單線節流防 1006、Kokoro 本機、Gemini TTS、OpenAI、ElevenLabs）、SRT 字幕與時長 JSON manifest 輸出，以及 FFmpeg 雙階段 -16 LUFS 響度正規化、側鏈 BGM 閃避與 alimiter 限幅。當需要為簡報、教學影片、產品短片製作旁白配音、對齊口白時間軸或進行成片混音母帶處理時使用。"
license: Apache-2.0
---

# Audio TTS Suite（聲音先行：配音、時間軸與混音套件）

以「**聲音當時鐘（Audio as Master Clock）**」為核心原則：先產出穩定可快取的旁白音軌與精準時長 JSON `manifest.json`，再交由下游影片引擎（HyperFrames、Remotion、Manim 或 FFmpeg）依真實秒數排程畫面，最後透過雙階段 `-16 LUFS` 與側鏈閃避完成母帶混音。

> **授權、額度與硬體門檻紅線**：
> - **免付費／預設開發首選**：`edge-tts`（免費無金鑰，但須遵守單線節流與重試紀律，且屬非官方端點、高穩定商用建議改用正式 API）、本機 **Kokoro**（離線免額度，適合個人／內網）、作業系統內建語音（純離線）。
> - **正式商用／高品質付費引擎**：**Gemini TTS**、**OpenAI TTS**、**ElevenLabs**（使用前須確認 API 額度、金鑰放 `.env` 且不入版控，並遵守各家商用條款）。
> - **BGM 生成與授權**：使用 **Lyria** 或本機開源 **ACE-Step** 前須確認授權範圍與硬體門檻（本機擴散音樂模型通常需要具備足夠 VRAM 的 GPU）；若僅求零風險交付，優先採用已確認免版稅（CC0／自有授權）之本機 `.mp3`／`.wav`／`.m4a`。
> - **模型選型原則**：一律依「能力等級」（例如：高保真多語系、低延遲即時）向官方文件查詢最新可用型號，禁止在腳本或設定寫死特定世代模型代號。

## 路線路由表

依任務需求按需載入對應指南，切勿一次全讀：

| 路線 | 適用情境 | 核心指南 / 工具 | 參考來源 |
|---|---|---|---|
| **1. 多引擎 TTS 與時間軸契約** | 比較 `edge-tts`／Kokoro／Gemini／OpenAI／ElevenLabs、設定單線節流防 `1006`、設計快取鍵與 `manifest.json` 時長契約 | `references/tts-providers.md` | 上游 `captjt/skill-tts`（MIT）＋實戰提煉 |
| **2. 母帶正規化與 BGM 混音** | FFmpeg 雙階段 `-16 LUFS` `loudnorm`、`sidechaincompress` 閃避、`alimiter` 限幅、安全淡入淡出、Lyria／`ACE-Step` 授權提醒 | `references/audio-mastering-and-bgm.md` | 實戰母帶流程提煉 |
| **3. 整合 CLI 腳本** | 離線自測、呼叫 `edge-tts` 產出 MP3＋SRT＋`manifest.json`、呼叫 FFmpeg 執行 `-16 LUFS` 與 BGM 閃避混音 | `scripts/tts_mix.py` | 本庫封裝（純標準庫可跑 `--self-test`） |

## 黃金工作流（5 步閉環）

### Step 1：先確認聲音規格與引擎分流
明確確認：語言與口吻、單人或雙人對談、目標引擎（免費開發用 `edge-tts`／離線用 Kokoro／商用正式用付費 API）、目標輸出格式（`mp3` 或 `wav`、`48 kHz` 立體聲）。

### Step 2：準備分段腳本 JSON
將旁白依頁面或分鏡拆成獨立 `segments`，每段附唯一 `id` 與 `text`（可選 `voice`、`pause`、`rate`、`pitch`），以便單句修改時僅重算該段快取，不重花整支影片的額度與時間。

### Step 3：執行 TTS 合成並產出時長契約
使用內附腳本產生單段與合併音軌、`voiceover.srt` 及 `manifest.json`（含精準 `start`／`end`／`duration` 秒數）：

- Windows：`python scripts/tts_mix.py tts --input script.json --out out/voiceover`
- Linux／macOS：`python3 scripts/tts_mix.py tts --input script.json --out out/voiceover`

> 預設強制單線併發（`concurrency = 1`）、句間節流 `0.25s`、雙 WebSocket 端點備援與指數退避重試（最多 4 次），防止 `edge-tts` 觸發 `1006` 斷線。

### Step 4：執行母帶正規化與 BGM 側鏈閃避
將旁白（或已合軌影片）進行雙階段 `-16 LUFS` 正規化，並可選掛載循環 BGM 與自動閃避：

- Windows：`python scripts/tts_mix.py mix --input out/voiceover/voiceover.mp3 --out out/master.mp3 --bgm assets/bgm.mp3 --duck`
- Linux／macOS：`python3 scripts/tts_mix.py mix --input out/voiceover/voiceover.mp3 --out out/master.mp3 --bgm assets/bgm.mp3 --duck`

### Step 5：離線自檢與下游交接
開發或修改腳本後，先執行無相依離線自檢確認時間軸、SRT、`loudnorm` 解析與濾鏡組裝正確：

- Windows：`python scripts/tts_mix.py --self-test`
- Linux／macOS：`python3 scripts/tts_mix.py --self-test`

將 `out/voiceover/manifest.json` 交給影片渲染工具（例如 `code2video-suite`），確保所有轉場與字幕都對齊真實音檔時長，避免估算秒數造成影音脫節。
