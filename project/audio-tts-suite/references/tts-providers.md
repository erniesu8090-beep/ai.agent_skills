# 多引擎 TTS 選型與時間軸契約指南

本指南整合上游開源專案 **`captjt/skill-tts`**（MIT）的管線契約設計，以及實戰 `edge-tts` 防斷線參數，協助在開發期與商用交付期正確選型。

## 1. 多引擎選型矩陣

| 引擎 | 執行位置 | 費用 / 授權 | 建議併發 | 適用情境與注意事項 |
|---|---|---|---|---|
| **系統內建語音** | 本機離線 | 免費、無外部傳輸 | 1 | 快速朗讀通知或無網路測試；中文自然度較有限 |
| **`edge-tts`** | 雲端非官方端點 | 免費、免金鑰 | **1（強制單線）** | **開發原型／個人教學預設**；須開節流與重試防 `1006`，高穩定商用建議改用正式 API |
| **Kokoro（本機）** | 本機離線（如 Kokoro-FastAPI） | 開源免額度 | 1 | 隱私／內網批次配音；中文效果視權重版本而定，部署前確認硬體資源 |
| **Gemini TTS** | 雲端正式 API | 依用量計費 | 2–3 | 高自然度旁白與情緒控制；**高保真模型**用於成片配音、**低延遲模型**用於即時播報 |
| **OpenAI TTS** | 雲端正式 API | 依用量計費 | 2–3 | 多語系穩定度佳、支援口吻指令（instructions）；金鑰一律放 `.env` |
| **ElevenLabs** | 雲端正式 API | 依字數計費 | 2–3 | 擬真聲線與品牌配音首選；商用前確認方案授權與聲音克隆同意書 |

> **補充**：上游 `captjt/skill-tts` 另支援 Cartesia 與 Deepgram，適合極低延遲互動場景。所有雲端 API 金鑰禁止寫死在腳本或技能檔案內，且須在 `.gitignore` 排除 `.env*`（保留 `.env.example`）。

## 2. `edge-tts` 單線節流防 `1006` 實戰參數

非官方 WebSocket 端點在高併發或無間距請求時極易回傳 `WSServerHandshakeError` 或 `1006` 異常斷線，實戰驗證建議鎖定下列參數：

| 參數 | 建議值 | 作用說明 |
|---|---|---|
| `MAX_TTS_CONCURRENCY` | `1` | 強制單線循序合成，避免多條 WebSocket 同時被限流斷線 |
| `TTS_THROTTLE_DELAY_SEC` | `0.25` | 每句成功後休眠 0.25 秒，降低連續請求尖峰 |
| `MAX_TTS_RETRIES` | `4` | 失敗最多重試 4 次 |
| `DEFAULT_RETRY_BASE_DELAY` | `1.5` 秒 | 指數退避（1.5s → 3.0s → 6.0s → 12.0s） |
| `TTS_REQUEST_TIMEOUT` | `120.0` 秒 | 單句逾時上限，避免網路卡死導致整批掛起 |
| `MIN_VALID_AUDIO_DURATION_SEC` | `0.1` 秒 | 合成後以 `ffprobe` 驗證真實時長，攔截空檔或截斷音檔 |

### 雙 WebSocket 端點自動備援

若主端點回傳 `1006` 或連線異常，以執行緒鎖（`threading.Lock`）保護 `WSS_URL` 切換後自動改試備援端點，並記住最近一次成功端點：

1. **Legacy ReadAloud 端點**：`wss://<edge_tts.constants.BASE_URL>/edge/v1?TrustedClientToken=<token>`
2. **Edge Cognitive Services 端點**：`wss://api.msedgeservices.com/tts/cognitiveservices/websocket/v1?Ocp-Apim-Subscription-Key=<token>`

> 注意：切換模組級 `WSS_URL` 前後必須加鎖並在 `finally` 還原，避免跨協程競態覆蓋。

## 3. 單句快取鍵契約

每段語音以 SHA-256 雜湊做快取鍵，避免只改一句就整批重算／重扣費：

- `edge_tts` 相容鍵：`sha256(f"{voice}|{rate}|{pitch}|{text}")`
- 其他引擎擴充鍵：`sha256(f"{provider}|{emotion}|{voice}|{rate}|{pitch}|{text}")`

寫入原則：先寫入同目錄 `.tmp` 暫存檔，通過 `ffprobe` 時長驗證後再以 `os.replace()` 原子覆蓋正式檔與 `.timings.json`。

## 4. 時間軸與 `manifest.json` 輸出契約

借鏡上游 `captjt/skill-tts` 的「分段音檔＋合併音軌＋SRT＋JSON Manifest」四件組：

### 輸入腳本 `script.json` 範例

```json
{
  "provider": "edge_tts",
  "voice": "zh-TW-HsiaoChenNeural",
  "rate": "+0%",
  "pitch": "+0Hz",
  "page_padding": 0.4,
  "pause": 0.3,
  "segments": [
    {"id": "01-intro", "text": "歡迎使用聲音先行工作流。"},
    {"id": "02-core", "text": "先產出旁白與精準秒數，再驅動畫面動畫。", "pause": 0.6},
    {"id": "03-outro", "text": "這樣就能避免字幕與轉場脫節。"}
  ]
}
```

### 輸出 `manifest.json` 契約

```json
{
  "schema_version": "1.0",
  "provider": "edge_tts",
  "sample_rate": 48000,
  "channels": 2,
  "page_padding_sec": 0.4,
  "default_pause_sec": 0.3,
  "total_duration_sec": 12.84,
  "combined_file": "voiceover.mp3",
  "srt_file": "voiceover.srt",
  "segments": [
    {
      "id": "01-intro",
      "file": "01-intro.mp3",
      "text": "歡迎使用聲音先行工作流。",
      "voice": "zh-TW-HsiaoChenNeural",
      "duration_sec": 3.12,
      "start_sec": 0.4,
      "end_sec": 3.52,
      "pause_after_sec": 0.3,
      "cache_key": "<sha256>",
      "cached": false
    }
  ]
}
```

### 時間軸累加規則

- 片頭／換頁前後保留靜音：`page_padding = 0.4` 秒
- 句間預設停頓：`line_pause = 0.3` 秒（可由單段 `pause` 覆寫）
- `end_sec = start_sec + duration_sec`；下一段 `start_sec = prev_end_sec + prev_pause_after_sec`
- 整軌尾端再補 `page_padding` 靜音，確保片尾不突兀切斷
- SRT 字幕邊界嚴格對齊每段 `start_sec` 與 `end_sec`；若需更細緻的句內字幕切分，可依字數比例或 RMS 有聲區間再細切
