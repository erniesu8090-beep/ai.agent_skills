# FFmpeg 母帶響度正規化與 BGM 側鏈閃避指南

本指南整理成片級音訊母帶後製的實戰參數，確保旁白在手機、筆電與會議室音響上音量一致、背景音樂不搶人聲，且尾端不破音。

## 1. 標準母帶目標參數

| 項目 | 建議參數 | 說明 |
|---|---|---|
| 目標響度（Integrated Loudness） | `-16.0 LUFS` | 適合教學影片、簡報解說與社群短片 |
| 真峰值上限（True Peak） | `-1.5 dBTP` | 預留編碼失真餘裕，避免轉 AAC/MP3 後削波 |
| 響度範圍（LRA） | `11` | 維持人聲清晰與適度動態 |
| 取樣率／聲道 | `48000 Hz` / `stereo` | 與主流影片剪輯／渲染管線一致，避免音畫飄移 |
| 輸出編碼 | `aac -b:a 192k`（MP4/M4A）或 `libmp3lame -b:a 192k`（MP3） | 兼顧體積與品質 |

## 2. 雙階段 `loudnorm`（線性響度正規化）

單階段 `loudnorm` 容易在句首或安靜段產生明顯「抽吸感（pumping）」。成片應優先採**雙階段（Two-Pass）線性正規化**：

### Pass 1：量測原始音軌統計值

```text
ffmpeg -hide_banner -nostats -i input.mp3 -vn \
  -af "loudnorm=I=-16.00:TP=-1.50:LRA=11:print_format=json" \
  -f null -
```

從 `stderr` 最後一段含 `"input_i"` 的 JSON 擷取五個必要有限數值（若音軌為純靜音或出現 `-inf`／`nan`，應優雅降級略過 `loudnorm` 並發出警告，不可中斷整體管線）：

- `input_i` → `measured_I`
- `input_tp` → `measured_TP`
- `input_lra` → `measured_LRA`
- `input_thresh` → `measured_thresh`
- `target_offset` → `offset`

### Pass 2：套用線性正規化

```text
loudnorm=I=-16.00:TP=-1.50:LRA=11:measured_I=<input_i>:measured_TP=<input_tp>:measured_LRA=<input_lra>:measured_thresh=<input_thresh>:offset=<target_offset>:linear=true
```

> 建議在 `loudnorm` 前後都明確串上 `aresample=48000,aformat=channel_layouts=stereo`，避免 `loudnorm` 內部升頻（192 kHz）影響後續混音或輸出。

## 3. BGM 側鏈自動閃避（`sidechaincompress`）與 `alimiter` 限幅

當有人聲旁白時自動壓低 BGM，停頓時平滑回升：

### 關鍵參數

| 濾鏡 | 實戰參數 | 效果說明 |
|---|---|---|
| BGM 基準音量 | `volume=-14.0dB`（依曲風微調 `-12`～`-18 dB`） | 先壓低 BGM 底噪，再交給側鏈細修 |
| BGM 安全淡入淡出 | `afade=t=in:st=0:d=1.5`、`afade=t=out:st=<dur-2.5>:d=2.5` | 避免 `afade=d=0` 報錯；總長過短時等比例縮放 |
| 側鏈壓縮 | `sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350` | 人聲出現約 20ms 快速閃避，停頓約 350ms 自然回升 |
| 混音合併 | `amix=inputs=2:duration=first:normalize=0` | 以旁白長度為準，且禁止自動除以 2 拉低音量 |
| 峰值保護 | `alimiter=limit=0.95:attack=5:release=50` | 防止旁白與 BGM 疊加瞬間爆音削波 |

### 完整 `filter_complex` 結構

```text
[0:a]aresample=48000,aformat=channel_layouts=stereo,<loudnorm_pass2>,aresample=48000,aformat=channel_layouts=stereo[vo];
[1:a]atrim=0:<duration_sec>,asetpts=PTS-STARTPTS,volume=-14.0dB,aresample=48000,aformat=channel_layouts=stereo,<afades>[bgm];
[vo]asplit=2[vo_main][vo_sc];
[bgm][vo_sc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[bgm_duck];
[vo_main][bgm_duck]amix=inputs=2:duration=first:normalize=0,aresample=48000,aformat=channel_layouts=stereo,alimiter=limit=0.95:attack=5:release=50[outa]
```

> 若輸入為成片 `.mp4`，搭配 `-map 0:v:0 -map [outa] -c:v copy -movflags +faststart`，僅重編音軌，完全不損耗視訊畫質且極快完成。

## 4. 安全與原子寫入紀律

- **BGM 檔名與路徑檢查**：僅允許 `.mp3`／`.wav`／`.m4a`，拒絕符號連結與路徑穿越，缺檔或損毀時降級略過並記錄警告。
- **原子替換**：先輸出到同目錄 `.tmp` 暫存檔，完成後以 `os.replace()` 替換目標檔；在 Windows 上針對暫時佔用（`WinError 5/32`）做短暫退避重試。
- **防閃窗**：在 Windows 呼叫 `ffmpeg`／`ffprobe` 時加上 `stdin=subprocess.DEVNULL` 與 `creationflags=subprocess.CREATE_NO_WINDOW`。

## 5. AI 背景音樂（Lyria／ACE-Step）呼叫與授權提醒

當專案沒有現成免版稅素材、需要生成客製化 BGM 時，先核對下列條件：

| 方案 | 執行方式 | 硬體 / 額度門檻 | 授權與風險提醒 |
|---|---|---|---|
| **Google Lyria（雲端 API）** | 透過官方音訊生成 API（使用時查最新可用型號，勿寫死代號） | 需外網與 API 金鑰（放 `.env`） | 依 Google 服務條款與計費方案確認商用權限與浮水印規定 |
| **ACE-Step（本機開源）** | 本機 Python／Gradio 推理生成純音樂或伴奏 | 建議具備獨立 GPU 與充足 VRAM（純 CPU 速度極慢，不適合批產） | 使用前核對權重與程式碼授權（通常含商用允許條款，仍以官方 LICENSE 為準） |
| **免版稅 BGM 庫（預設最穩）** | 自有／CC0／已購授權之 `.mp3`／`.wav`／`.m4a` | 零額外硬體與網路需求 | 建議把授權出處與曲名記錄在專案 `BGM_CREDITS.md` |

> 公司業務專案或對外發布影片前，務必保留 BGM 來源與授權截圖／紀錄，避免觸發平台版權聲明。
