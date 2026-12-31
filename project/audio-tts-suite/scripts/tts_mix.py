#!/usr/bin/env python3
"""聲音先行（Audio-First）配音、時間軸 Manifest 與 FFmpeg 母帶混音工具。

特色：
- 零第三方相依即可執行 `--self-test` 離線驗證（純 Python 3 標準函式庫）。
- `tts` 子指令：延遲載入 `edge-tts`，採單線節流（防 1006）、雙端點備援與指數退避重試，
  產出分段音檔、合併音軌、SRT 字幕與時長 JSON `manifest.json`。
- `mix` 子指令：呼叫 FFmpeg 執行雙階段 -16 LUFS 線性響度正規化、
  可選 BGM 側鏈閃避（sidechaincompress）與 alimiter 峰值保護。
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import importlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from uuid import uuid4

# Edge-TTS 單線節流與重試常數
MAX_TTS_CONCURRENCY = 1
TTS_THROTTLE_DELAY_SEC = 0.25
MAX_TTS_RETRIES = 4
DEFAULT_RETRY_BASE_DELAY = 1.5
TTS_REQUEST_TIMEOUT = 120.0
MIN_VALID_AUDIO_DURATION_SEC = 0.1
DEFAULT_PAGE_PADDING_SEC = 0.4
DEFAULT_LINE_PAUSE_SEC = 0.3

# FFmpeg 母帶常數
DEFAULT_TARGET_LUFS = -16.0
DEFAULT_TRUE_PEAK_DB = -1.5
DEFAULT_LRA = 11.0
DEFAULT_BGM_VOLUME_DB = -14.0
DEFAULT_BGM_FADE_IN_SEC = 1.5
DEFAULT_BGM_FADE_OUT_SEC = 2.5
DEFAULT_SAMPLE_RATE = 48000
BGM_ALLOWED_EXTS: frozenset[str] = frozenset({".mp3", ".wav", ".m4a"})
VIDEO_EXTS: frozenset[str] = frozenset({".mp4", ".mov", ".mkv", ".webm"})
_WIN_RETRY_ERRORS = (5, 32)
_LOUDNORM_JSON_RE = re.compile(r'\{[^{}]*"input_i"[^{}]*\}', re.DOTALL)
_TTS_WSS_LOCK = threading.Lock()
_TTS_ENDPOINT_LOCK = threading.Lock()
_CURRENT_ENDPOINT_IDX = 0


@dataclass(frozen=True, slots=True)
class SegmentInput:
    """單段旁白輸入設定。"""

    segment_id: str
    text: str
    voice: str
    rate: str
    pitch: str
    pause_after_sec: float


@dataclass(frozen=True, slots=True)
class SegmentManifest:
    """單段旁白時間軸輸出結構。"""

    id: str
    file: str
    text: str
    voice: str
    duration_sec: float
    start_sec: float
    end_sec: float
    pause_after_sec: float
    cache_key: str
    cached: bool


def _subprocess_creationflags() -> int:
    """在 Windows 下隱藏子行程黑框。"""
    if sys.platform == "win32":
        return int(getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return 0


def find_media_tool(name: str) -> Path:
    """偵測本機 ffmpeg 或 ffprobe 執行檔路徑（PATH ＋ 常見 WinGet 目錄）。"""
    found = shutil.which(name)
    if found:
        return Path(found)

    exe_name = f"{name}.exe" if sys.platform == "win32" else name
    candidates: list[Path] = []
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        base = Path(local_app_data)
        candidates.append(base / "Microsoft" / "WinGet" / "Links" / exe_name)
        packages_dir = base / "Microsoft" / "WinGet" / "Packages"
        if packages_dir.is_dir():
            for pkg in sorted(packages_dir.glob("Gyan.FFmpeg*"), reverse=True):
                candidates.extend(sorted(pkg.glob(f"*/bin/{exe_name}"), reverse=True))

    for candidate in candidates:
        if candidate.is_file():
            return candidate

    raise RuntimeError(f"找不到 {name} 執行檔，請確認已安裝 FFmpeg 並加入 PATH。")


def atomic_replace(
    src_tmp: Path,
    dst_path: Path,
    *,
    max_retries: int = 5,
    base_delay: float = 0.05,
) -> None:
    """原子替換檔案，兼容 Windows 短暫鎖檔退避重試。"""
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(1, max(1, max_retries) + 1):
        try:
            os.replace(src_tmp, dst_path)
            return
        except OSError as exc:
            retryable = isinstance(exc, PermissionError) or (
                getattr(exc, "winerror", None) in _WIN_RETRY_ERRORS
            )
            if retryable and attempt < max_retries:
                time.sleep(base_delay * attempt)
                continue
            raise


def probe_media_info(file_path: Path, *, ffprobe_path: Path | None = None) -> tuple[float, bool]:
    """使用 ffprobe 量測媒體時長與是否含有音訊軌，回傳 (duration_sec, has_audio)。"""
    target = Path(file_path)
    if not target.is_file() or target.stat().st_size == 0:
        raise RuntimeError(f"媒體檔案不存在或是空檔：{target.name}")

    probe_exe = str(ffprobe_path or find_media_tool("ffprobe"))
    result = subprocess.run(
        [
            probe_exe,
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=codec_type",
            "-of",
            "json",
            str(target),
        ],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        stdin=subprocess.DEVNULL,
        creationflags=_subprocess_creationflags(),
    )
    if result.returncode != 0:
        detail = (result.stderr or "").strip()[-400:]
        raise RuntimeError(f"ffprobe 讀取失敗（{target.name}）：{detail}")

    payload = json.loads(result.stdout)
    duration = float(payload.get("format", {}).get("duration", 0.0))
    if not math.isfinite(duration) or duration <= 0.0:
        raise RuntimeError(f"媒體時長無效：{target.name}")
    streams = payload.get("streams", [])
    has_audio = any(isinstance(s, dict) and s.get("codec_type") == "audio" for s in streams)
    return duration, has_audio


def compute_cache_key(
    voice: str,
    rate: str,
    pitch: str,
    text: str,
    *,
    provider: str = "edge_tts",
    emotion: str = "neutral",
) -> str:
    """計算單句 TTS SHA-256 快取鍵。"""
    if provider == "edge_tts":
        raw = f"{voice}|{rate}|{pitch}|{text}"
    else:
        raw = f"{provider}|{emotion}|{voice}|{rate}|{pitch}|{text}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def format_srt_timestamp(seconds: float) -> str:
    """將秒數轉為標準 SRT 時間碼（HH:MM:SS,mmm）。"""
    clamped = max(0.0, float(seconds))
    total_ms = round(clamped * 1000.0)
    hours, rem = divmod(total_ms, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1_000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def build_srt_content(segments: list[SegmentManifest]) -> str:
    """依分段時間軸產生 UTF-8 SRT 字幕內容。"""
    blocks: list[str] = []
    for idx, seg in enumerate(segments, start=1):
        start_ts = format_srt_timestamp(seg.start_sec)
        end_ts = format_srt_timestamp(seg.end_sec)
        blocks.append(f"{idx}\n{start_ts} --> {end_ts}\n{seg.text.strip()}\n")
    return "\n".join(blocks)


def compute_timeline(
    items: list[tuple[SegmentInput, float, str, bool]],
    *,
    page_padding_sec: float = DEFAULT_PAGE_PADDING_SEC,
) -> tuple[list[SegmentManifest], float]:
    """依真實音檔時長累加時間軸，回傳 (segments_manifest, total_duration_sec)。"""
    padding = max(0.0, float(page_padding_sec))
    cursor = padding
    manifest_segments: list[SegmentManifest] = []

    for idx, (seg, duration_sec, cache_key, cached) in enumerate(items):
        dur = round(float(duration_sec), 4)
        start_sec = round(cursor, 4)
        end_sec = round(start_sec + dur, 4)
        pause_after = round(max(0.0, float(seg.pause_after_sec)), 4) if idx < len(items) - 1 else 0.0
        manifest_segments.append(
            SegmentManifest(
                id=seg.segment_id,
                file=f"{seg.segment_id}.mp3",
                text=seg.text,
                voice=seg.voice,
                duration_sec=dur,
                start_sec=start_sec,
                end_sec=end_sec,
                pause_after_sec=pause_after,
                cache_key=cache_key,
                cached=cached,
            )
        )
        cursor = end_sec + pause_after

    total_duration = round(cursor + padding, 4) if items else 0.0
    return manifest_segments, total_duration


def parse_loudnorm_stats(stderr_text: str) -> dict[str, str] | None:
    """從 FFmpeg Pass 1 stderr 解析最後一段 loudnorm JSON 量測值；靜音或無效回傳 None。"""
    matches = _LOUDNORM_JSON_RE.findall(stderr_text)
    if not matches:
        return None
    try:
        data = json.loads(matches[-1])
    except json.JSONDecodeError:
        return None
    if not isinstance(data, dict):
        return None

    required = ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")
    stats: dict[str, str] = {}
    for key in required:
        raw_val = data.get(key)
        if raw_val is None:
            return None
        val_str = str(raw_val).strip()
        try:
            num = float(val_str)
        except ValueError:
            return None
        if not math.isfinite(num):
            return None
        stats[key] = val_str
    return stats


def build_loudnorm_pass2_filter(
    stats: dict[str, str],
    *,
    target_lufs: float = DEFAULT_TARGET_LUFS,
    true_peak_db: float = DEFAULT_TRUE_PEAK_DB,
    lra: float = DEFAULT_LRA,
) -> str:
    """組裝雙階段線性 loudnorm 第二階段濾鏡字串。"""
    return (
        f"loudnorm=I={target_lufs:.2f}:TP={true_peak_db:.2f}:LRA={lra:.0f}"
        f":measured_I={stats['input_i']}"
        f":measured_TP={stats['input_tp']}"
        f":measured_LRA={stats['input_lra']}"
        f":measured_thresh={stats['input_thresh']}"
        f":offset={stats['target_offset']}"
        f":linear=true"
    )


def build_bgm_afades(duration_sec: float, fade_in_sec: float, fade_out_sec: float) -> str:
    """建立安全的 BGM 淡入淡出濾鏡字串（避開 afade=d=0 報錯）。"""
    if duration_sec <= 0.05:
        return ""
    fade_in = max(0.0, float(fade_in_sec))
    fade_out = max(0.0, float(fade_out_sec))
    total = fade_in + fade_out
    if total > duration_sec and total > 0.0:
        ratio = duration_sec / total
        fade_in *= ratio
        fade_out *= ratio

    parts: list[str] = []
    if fade_in > 0.01:
        parts.append(f"afade=t=in:st=0:d={fade_in:.3f}")
    if fade_out > 0.01:
        start_out = max(0.0, duration_sec - fade_out)
        parts.append(f"afade=t=out:st={start_out:.3f}:d={fade_out:.3f}")
    return ("," + ",".join(parts)) if parts else ""


def build_mix_filter_complex(
    *,
    duration_sec: float,
    loudnorm_filter: str | None,
    has_bgm: bool,
    bgm_volume_db: float = DEFAULT_BGM_VOLUME_DB,
    ducking: bool = True,
    fade_in_sec: float = DEFAULT_BGM_FADE_IN_SEC,
    fade_out_sec: float = DEFAULT_BGM_FADE_OUT_SEC,
) -> str:
    """組裝母帶正規化、BGM 音量/淡入淡出、sidechaincompress 閃避與 alimiter 濾鏡圖。"""
    sr = DEFAULT_SAMPLE_RATE
    if not has_bgm:
        ln_part = f"{loudnorm_filter}," if loudnorm_filter else ""
        return (
            f"[0:a]aresample={sr},aformat=channel_layouts=stereo,"
            f"{ln_part}"
            f"aresample={sr},aformat=channel_layouts=stereo,"
            f"alimiter=limit=0.95:attack=5:release=50[outa]"
        )

    afades = build_bgm_afades(duration_sec, fade_in_sec, fade_out_sec)
    vo_chain = f"[0:a]aresample={sr},aformat=channel_layouts=stereo"
    if loudnorm_filter:
        vo_chain += f",{loudnorm_filter},aresample={sr},aformat=channel_layouts=stereo"
    vo_chain += "[vo]"

    bgm_trim = f"atrim=0:{duration_sec:.3f}," if duration_sec > 0.0 else ""
    bgm_chain = (
        f"[1:a]{bgm_trim}asetpts=PTS-STARTPTS,"
        f"volume={bgm_volume_db:.1f}dB,"
        f"aresample={sr},aformat=channel_layouts=stereo{afades}[bgm]"
    )

    if ducking:
        mix_chain = (
            "[vo]asplit=2[vo_main][vo_sc];"
            "[bgm][vo_sc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[bgm_duck];"
            "[vo_main][bgm_duck]amix=inputs=2:duration=first:normalize=0,"
            f"aresample={sr},aformat=channel_layouts=stereo,"
            "alimiter=limit=0.95:attack=5:release=50[outa]"
        )
    else:
        mix_chain = (
            "[vo][bgm]amix=inputs=2:duration=first:normalize=0,"
            f"aresample={sr},aformat=channel_layouts=stereo,"
            "alimiter=limit=0.95:attack=5:release=50[outa]"
        )
    return f"{vo_chain};{bgm_chain};{mix_chain}"


def _load_script_segments(input_path: Path) -> tuple[list[SegmentInput], float, float]:
    """讀取 script.json 並驗證分段欄位。"""
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("segments"), list):
        raise TypeError("script.json 格式錯誤：須包含 'segments' 陣列。")

    default_voice = str(payload.get("voice") or "zh-TW-HsiaoChenNeural").strip()
    default_rate = str(payload.get("rate") or "+0%").strip()
    default_pitch = str(payload.get("pitch") or "+0Hz").strip()
    page_padding = float(payload.get("page_padding", DEFAULT_PAGE_PADDING_SEC))
    default_pause = float(payload.get("pause", DEFAULT_LINE_PAUSE_SEC))

    segments: list[SegmentInput] = []
    seen_ids: set[str] = set()
    for idx, raw in enumerate(payload["segments"], start=1):
        if not isinstance(raw, dict):
            raise TypeError(f"第 {idx} 段不是物件格式。")
        seg_id = str(raw.get("id") or f"{idx:02d}").strip()
        if not re.match(r"^[A-Za-z0-9_-]+$", seg_id):
            raise ValueError(f"段落 id 不安全：{seg_id}（僅限英數、底線與連字號）")
        if seg_id in seen_ids:
            raise ValueError(f"段落 id 重複：{seg_id}")
        seen_ids.add(seg_id)

        text = str(raw.get("text") or "").strip()
        if not text:
            raise ValueError(f"段落 {seg_id} 的 text 不可為空。")

        segments.append(
            SegmentInput(
                segment_id=seg_id,
                text=text,
                voice=str(raw.get("voice") or default_voice).strip(),
                rate=str(raw.get("rate") or default_rate).strip(),
                pitch=str(raw.get("pitch") or default_pitch).strip(),
                pause_after_sec=float(raw.get("pause", default_pause)),
            )
        )
    return segments, page_padding, default_pause


def _get_edge_tts_endpoints(edge_constants: Any) -> list[str]:
    """回傳目前偏好的雙 WebSocket 端點順序。"""
    legacy = (
        f"wss://{edge_constants.BASE_URL}/edge/v1"
        f"?TrustedClientToken={edge_constants.TRUSTED_CLIENT_TOKEN}"
    )
    cognitive = (
        "wss://api.msedgeservices.com/tts/cognitiveservices/websocket/v1"
        f"?Ocp-Apim-Subscription-Key={edge_constants.TRUSTED_CLIENT_TOKEN}"
    )
    endpoints = [legacy, cognitive]
    with _TTS_ENDPOINT_LOCK:
        idx = _CURRENT_ENDPOINT_IDX if _CURRENT_ENDPOINT_IDX in (0, 1) else 0
        return [endpoints[idx], endpoints[1 - idx]]


def _mark_endpoint_success(endpoint: str, endpoints_order: list[str]) -> None:
    """記錄最近一次成功的端點，減少後續無效嘗試。"""
    global _CURRENT_ENDPOINT_IDX
    with _TTS_ENDPOINT_LOCK:
        if endpoint == endpoints_order[0]:
            return
        _CURRENT_ENDPOINT_IDX = 1 - _CURRENT_ENDPOINT_IDX


def _save_edge_tts_locked(
    edge_tts_mod: Any,
    text: str,
    voice: str,
    rate: str,
    pitch: str,
    output_path: Path,
    endpoint: str,
) -> None:
    """在執行緒鎖保護下切換 WSS_URL 並執行單句 Edge-TTS 存檔。"""
    comm_mod = edge_tts_mod.communicate
    with _TTS_WSS_LOCK:
        orig_url = getattr(comm_mod, "WSS_URL", None)
        try:
            comm_mod.WSS_URL = endpoint
            comm = edge_tts_mod.Communicate(text, voice, rate=rate, pitch=pitch)
            asyncio.run(asyncio.wait_for(comm.save(str(output_path)), timeout=TTS_REQUEST_TIMEOUT))
        finally:
            if orig_url is not None:
                comm_mod.WSS_URL = orig_url


async def _synthesize_edge_tts_with_retry(
    edge_tts_mod: Any,
    seg: SegmentInput,
    output_mp3: Path,
    ffprobe_exe: Path,
) -> float:
    """採單線節流、雙端點備援與指數退避重試合成單段語音。"""
    tmp_mp3 = output_mp3.with_name(f".{seg.segment_id}_{uuid4().hex[:8]}.mp3.tmp")
    last_error: Exception | None = None
    endpoints = _get_edge_tts_endpoints(edge_tts_mod.constants)

    for attempt in range(MAX_TTS_RETRIES):
        try:
            for ep in endpoints:
                try:
                    tmp_mp3.unlink(missing_ok=True)
                    await asyncio.to_thread(
                        _save_edge_tts_locked,
                        edge_tts_mod,
                        seg.text,
                        seg.voice,
                        seg.rate,
                        seg.pitch,
                        tmp_mp3,
                        ep,
                    )
                    duration, has_audio = probe_media_info(tmp_mp3, ffprobe_path=ffprobe_exe)
                    if not has_audio or duration <= MIN_VALID_AUDIO_DURATION_SEC:
                        raise RuntimeError(f"合成音檔無效或過短（{duration:.3f}s）")
                    atomic_replace(tmp_mp3, output_mp3)
                    _mark_endpoint_success(ep, endpoints)
                    await asyncio.sleep(TTS_THROTTLE_DELAY_SEC)
                    return duration
                except Exception as inner_exc:  # noqa: BLE001 — 重試機制需攔截網路、TTS 與驗證階段的各種異常
                    last_error = inner_exc
                    tmp_mp3.unlink(missing_ok=True)
            if attempt < MAX_TTS_RETRIES - 1:
                await asyncio.sleep(DEFAULT_RETRY_BASE_DELAY * (2**attempt))
        except Exception as exc:  # noqa: BLE001 — 重試機制需攔截外部例外並執行退避
            last_error = exc
            tmp_mp3.unlink(missing_ok=True)
            if attempt < MAX_TTS_RETRIES - 1:
                await asyncio.sleep(DEFAULT_RETRY_BASE_DELAY * (2**attempt))

    raise RuntimeError(
        f"Edge-TTS 合成段落 {seg.segment_id} 失敗（已重試 {MAX_TTS_RETRIES} 次）：{last_error}"
    )


def _concat_segments_with_padding(
    segments: list[SegmentManifest],
    out_dir: Path,
    output_mp3: Path,
    *,
    ffmpeg_exe: Path,
    page_padding_sec: float,
) -> None:
    """透過 FFmpeg 將分段音檔加上前後留白與句間停頓合併為單軌 MP3。"""
    sr = DEFAULT_SAMPLE_RATE
    cmd: list[str] = [str(ffmpeg_exe), "-y"]
    for seg in segments:
        cmd.extend(["-i", str(out_dir / seg.file)])

    filters: list[str] = []
    concat_inputs: list[str] = []

    if page_padding_sec > 0.01:
        filters.append(
            f"anullsrc=channel_layout=stereo:sample_rate={sr},atrim=duration={page_padding_sec:.3f}[pad_s]"
        )
        concat_inputs.append("[pad_s]")

    for idx, seg in enumerate(segments):
        filters.append(f"[{idx}:a]aresample={sr},aformat=channel_layouts=stereo[s_{idx}]")
        concat_inputs.append(f"[s_{idx}]")
        if idx < len(segments) - 1 and seg.pause_after_sec > 0.01:
            filters.append(
                f"anullsrc=channel_layout=stereo:sample_rate={sr},"
                f"atrim=duration={seg.pause_after_sec:.3f}[p_{idx}]"
            )
            concat_inputs.append(f"[p_{idx}]")

    if page_padding_sec > 0.01:
        filters.append(
            f"anullsrc=channel_layout=stereo:sample_rate={sr},atrim=duration={page_padding_sec:.3f}[pad_e]"
        )
        concat_inputs.append("[pad_e]")

    filters.append(f"{''.join(concat_inputs)}concat=n={len(concat_inputs)}:v=0:a=1[outa]")
    tmp_out = output_mp3.with_name(f".combined_{uuid4().hex[:8]}.mp3.tmp")
    cmd.extend(
        [
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[outa]",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "192k",
            "-ar",
            str(sr),
            "-ac",
            "2",
            "-f",
            "mp3",
            str(tmp_out),
        ]
    )
    proc = subprocess.run(
        cmd,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
        stdin=subprocess.DEVNULL,
        creationflags=_subprocess_creationflags(),
    )
    if proc.returncode != 0:
        tmp_out.unlink(missing_ok=True)
        raise RuntimeError(f"FFmpeg 合併音軌失敗：{(proc.stderr or '').strip()[-500:]}")
    atomic_replace(tmp_out, output_mp3)


def cmd_tts(args: argparse.Namespace) -> int:
    """執行 `tts` 子指令：單線節流呼叫 edge-tts 並輸出 MP3＋SRT＋manifest.json。"""
    try:
        edge_tts = importlib.import_module("edge_tts")
    except ImportError:
        print(
            "[ERROR] 缺少套件 edge-tts。請先在專案 .venv 安裝：py -3.13 -m pip install edge-tts",
            file=sys.stderr,
        )
        return 1

    input_path = Path(args.input).resolve()
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    ffprobe_exe = find_media_tool("ffprobe")
    ffmpeg_exe = find_media_tool("ffmpeg")
    segments, page_padding, default_pause = _load_script_segments(input_path)

    if not segments:
        raise ValueError("script.json 內沒有任何可合成的段落。")

    cache_meta_path = out_dir / ".cache_index.json"
    cache_index: dict[str, dict[str, Any]] = {}
    if cache_meta_path.is_file() and not args.force:
        try:
            loaded = json.loads(cache_meta_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                cache_index = loaded
        except (OSError, json.JSONDecodeError):
            cache_index = {}

    async def _run_all() -> list[tuple[SegmentInput, float, str, bool]]:
        results: list[tuple[SegmentInput, float, str, bool]] = []
        for seg in segments:
            seg_file = out_dir / f"{seg.segment_id}.mp3"
            key = compute_cache_key(seg.voice, seg.rate, seg.pitch, seg.text)
            entry = cache_index.get(seg.segment_id)
            if (
                not args.force
                and isinstance(entry, dict)
                and entry.get("cache_key") == key
                and seg_file.is_file()
                and seg_file.stat().st_size > 0
            ):
                dur = float(entry.get("duration_sec", 0.0))
                if math.isfinite(dur) and dur > MIN_VALID_AUDIO_DURATION_SEC:
                    results.append((seg, dur, key, True))
                    continue

            dur = await _synthesize_edge_tts_with_retry(edge_tts, seg, seg_file, ffprobe_exe)
            cache_index[seg.segment_id] = {"cache_key": key, "duration_sec": round(dur, 4)}
            results.append((seg, dur, key, False))
        return results

    synthesized = asyncio.run(_run_all())
    manifest_segments, total_duration = compute_timeline(synthesized, page_padding_sec=page_padding)

    combined_path = out_dir / "voiceover.mp3"
    if not args.no_combine:
        _concat_segments_with_padding(
            manifest_segments,
            out_dir,
            combined_path,
            ffmpeg_exe=ffmpeg_exe,
            page_padding_sec=page_padding,
        )

    srt_path = out_dir / "voiceover.srt"
    srt_path.write_text(build_srt_content(manifest_segments), encoding="utf-8")

    manifest_payload = {
        "schema_version": "1.0",
        "provider": "edge_tts",
        "sample_rate": DEFAULT_SAMPLE_RATE,
        "channels": 2,
        "page_padding_sec": round(page_padding, 4),
        "default_pause_sec": round(default_pause, 4),
        "total_duration_sec": total_duration,
        "combined_file": None if args.no_combine else combined_path.name,
        "srt_file": srt_path.name,
        "segments": [asdict(seg) for seg in manifest_segments],
    }
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    cache_meta_path.write_text(
        json.dumps(cache_index, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"[OK] 已完成 {len(manifest_segments)} 段配音，總長 {total_duration:.2f}s -> {manifest_path}")
    return 0


def _run_loudnorm_pass1(
    input_path: Path,
    *,
    ffmpeg_exe: Path,
    target_lufs: float,
    true_peak_db: float,
    lra: float = DEFAULT_LRA,
) -> tuple[dict[str, str] | None, str | None]:
    """執行 FFmpeg loudnorm Pass 1 量測。"""
    cmd = [
        str(ffmpeg_exe),
        "-hide_banner",
        "-nostats",
        "-i",
        str(input_path),
        "-vn",
        "-af",
        f"loudnorm=I={target_lufs:.2f}:TP={true_peak_db:.2f}:LRA={lra:.0f}:print_format=json",
        "-f",
        "null",
        "-",
    ]
    proc = subprocess.run(
        cmd,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
        stdin=subprocess.DEVNULL,
        creationflags=_subprocess_creationflags(),
    )
    if proc.returncode != 0:
        return None, f"loudnorm Pass 1 失敗：{(proc.stderr or '').strip()[-300:]}"
    stats = parse_loudnorm_stats(proc.stderr or "")
    if stats is None:
        return None, "音軌為純靜音或無法解析 loudnorm 量測值，已降級略過響度正規化。"
    return stats, None


def cmd_mix(args: argparse.Namespace) -> int:
    """執行 `mix` 子指令：FFmpeg 雙階段 -16 LUFS、BGM 側鏈閃避與 alimiter 限幅。"""
    input_path = Path(args.input).resolve()
    output_path = Path(args.out).resolve()
    ffmpeg_exe = find_media_tool("ffmpeg")
    ffprobe_exe = find_media_tool("ffprobe")

    duration_sec, has_audio = probe_media_info(input_path, ffprobe_path=ffprobe_exe)
    if not has_audio:
        raise RuntimeError(f"輸入檔案不含音訊軌：{input_path.name}")

    bgm_path: Path | None = None
    if args.bgm:
        candidate = Path(args.bgm)
        if candidate.is_symlink():
            raise RuntimeError(f"不允許使用符號連結作為 BGM：{candidate}")
        resolved_bgm = candidate.resolve()
        if resolved_bgm.suffix.lower() not in BGM_ALLOWED_EXTS:
            raise RuntimeError("BGM 副檔名僅支援 .mp3 / .wav / .m4a。")
        if not resolved_bgm.is_file():
            raise RuntimeError(f"找不到 BGM 檔案：{resolved_bgm}")
        _, bgm_has_audio = probe_media_info(resolved_bgm, ffprobe_path=ffprobe_exe)
        if not bgm_has_audio:
            raise RuntimeError(f"BGM 檔案不含有效音訊軌：{resolved_bgm.name}")
        bgm_path = resolved_bgm

    loudnorm_filter: str | None = None
    if not args.no_loudnorm:
        stats, warn = _run_loudnorm_pass1(
            input_path,
            ffmpeg_exe=ffmpeg_exe,
            target_lufs=args.target_lufs,
            true_peak_db=args.true_peak,
        )
        if warn:
            print(f"[WARN] {warn}", file=sys.stderr)
        if stats is not None:
            loudnorm_filter = build_loudnorm_pass2_filter(
                stats,
                target_lufs=args.target_lufs,
                true_peak_db=args.true_peak,
            )

    filter_complex = build_mix_filter_complex(
        duration_sec=duration_sec,
        loudnorm_filter=loudnorm_filter,
        has_bgm=bgm_path is not None,
        bgm_volume_db=args.bgm_volume,
        ducking=bool(args.duck),
        fade_in_sec=args.fade_in,
        fade_out_sec=args.fade_out,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    out_ext = output_path.suffix.lower()
    is_video_out = out_ext in VIDEO_EXTS
    tmp_out = output_path.with_name(f".mix_{uuid4().hex[:8]}{output_path.suffix}")

    cmd: list[str] = [str(ffmpeg_exe), "-y", "-i", str(input_path)]
    if bgm_path is not None:
        cmd.extend(["-stream_loop", "-1", "-i", str(bgm_path)])
    cmd.extend(["-filter_complex", filter_complex])

    if is_video_out:
        cmd.extend(
            [
                "-map",
                "0:v:0",
                "-map",
                "[outa]",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                str(DEFAULT_SAMPLE_RATE),
                "-ac",
                "2",
                "-movflags",
                "+faststart",
            ]
        )
    elif out_ext == ".mp3":
        cmd.extend(
            [
                "-map",
                "[outa]",
                "-c:a",
                "libmp3lame",
                "-b:a",
                "192k",
                "-ar",
                str(DEFAULT_SAMPLE_RATE),
                "-ac",
                "2",
            ]
        )
    elif out_ext == ".wav":
        cmd.extend(
            [
                "-map",
                "[outa]",
                "-c:a",
                "pcm_s16le",
                "-ar",
                str(DEFAULT_SAMPLE_RATE),
                "-ac",
                "2",
            ]
        )
    else:
        cmd.extend(
            [
                "-map",
                "[outa]",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-ar",
                str(DEFAULT_SAMPLE_RATE),
                "-ac",
                "2",
            ]
        )
    cmd.append(str(tmp_out))

    proc = subprocess.run(
        cmd,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=300,
        stdin=subprocess.DEVNULL,
        creationflags=_subprocess_creationflags(),
    )
    if proc.returncode != 0:
        tmp_out.unlink(missing_ok=True)
        raise RuntimeError(f"FFmpeg 母帶混音失敗：{(proc.stderr or '').strip()[-600:]}")
    atomic_replace(tmp_out, output_path)
    print(
        f"[OK] 母帶處理完成（loudnorm={loudnorm_filter is not None}, "
        f"bgm={bgm_path is not None}, duck={bool(args.duck)}）-> {output_path}"
    )
    return 0


def run_self_test() -> int:
    """純標準函式庫離線自檢：驗證快取鍵、時間軸、SRT、loudnorm 解析與濾鏡組裝。"""
    # 1. 快取鍵穩定性
    k1 = compute_cache_key("zh-TW-HsiaoChenNeural", "+0%", "+0Hz", "你好世界")
    k2 = compute_cache_key("zh-TW-HsiaoChenNeural", "+0%", "+0Hz", "你好世界")
    k3 = compute_cache_key("zh-TW-HsiaoChenNeural", "+5%", "+0Hz", "你好世界")
    assert k1 == k2 and len(k1) == 64
    assert k1 != k3

    # 2. 時間軸累加與 SRT 輸出
    segs = [
        SegmentInput("01-intro", "第一段旁白。", "zh-TW-HsiaoChenNeural", "+0%", "+0Hz", 0.3),
        SegmentInput("02-body", "第二段旁白。", "zh-TW-HsiaoChenNeural", "+0%", "+0Hz", 0.5),
    ]
    manifest, total = compute_timeline(
        [(segs[0], 2.5, "h1", False), (segs[1], 3.0, "h2", True)],
        page_padding_sec=0.4,
    )
    assert manifest[0].start_sec == 0.4 and manifest[0].end_sec == 2.9
    assert manifest[1].start_sec == 3.2 and manifest[1].end_sec == 6.2
    assert total == 6.6
    srt = build_srt_content(manifest)
    assert "00:00:00,400 --> 00:00:02,900" in srt
    assert "00:00:03,200 --> 00:00:06,200" in srt

    # 3. loudnorm Pass 1 JSON 解析（正常與純靜音 -inf 降級）
    sample_stderr = (
        "noise...\n"
        "{\n"
        '  "input_i" : "-21.35",\n'
        '  "input_tp" : "-3.10",\n'
        '  "input_lra" : "6.20",\n'
        '  "input_thresh" : "-31.50",\n'
        '  "target_offset" : "0.12"\n'
        "}\n"
    )
    stats = parse_loudnorm_stats(sample_stderr)
    assert stats is not None and stats["input_i"] == "-21.35"
    silent_stderr = (
        '{"input_i":"-inf","input_tp":"-inf","input_lra":"0.00",'
        '"input_thresh":"-70.00","target_offset":"inf"}'
    )
    assert parse_loudnorm_stats(silent_stderr) is None

    # 4. 安全淡入淡出與濾鏡圖
    assert build_bgm_afades(0.02, 1.5, 2.5) == ""
    fades = build_bgm_afades(2.0, 1.5, 2.5)
    assert "afade=t=in:st=0:d=0.750" in fades
    assert "afade=t=out:st=0.750:d=1.250" in fades

    ln2 = build_loudnorm_pass2_filter(stats)
    fc_duck = build_mix_filter_complex(
        duration_sec=10.0,
        loudnorm_filter=ln2,
        has_bgm=True,
        ducking=True,
    )
    assert "linear=true" in fc_duck
    assert "sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350" in fc_duck
    assert "alimiter=limit=0.95:attack=5:release=50" in fc_duck

    # 5. script.json 解析
    with tempfile.TemporaryDirectory() as tmp:
        script_file = Path(tmp) / "script.json"
        script_file.write_text(
            json.dumps(
                {
                    "voice": "zh-TW-HsiaoChenNeural",
                    "segments": [{"id": "s1", "text": "測試文字"}],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        loaded_segs, pad, pause = _load_script_segments(script_file)
        assert len(loaded_segs) == 1 and loaded_segs[0].segment_id == "s1"
        assert pad == DEFAULT_PAGE_PADDING_SEC and pause == DEFAULT_LINE_PAUSE_SEC

    print("[OK] audio-tts-suite tts_mix.py self-test 全部通過（無第三方相依）。")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """建立命令列參數解析器。"""
    parser = argparse.ArgumentParser(
        description="聲音先行：Edge-TTS 單線節流配音、SRT/Manifest 時間軸與 FFmpeg -16 LUFS 混音工具。"
    )
    parser.add_argument("--self-test", action="store_true", help="執行純標準庫離線自我測試")
    subparsers = parser.add_subparsers(dest="command")

    p_tts = subparsers.add_parser("tts", help="使用 edge-tts 產出 MP3＋SRT＋manifest.json")
    p_tts.add_argument("--input", required=True, help="分段腳本 JSON 路徑（script.json）")
    p_tts.add_argument("--out", required=True, help="輸出資料夾路徑")
    p_tts.add_argument("--force", action="store_true", help="忽略快取強制重新合成所有段落")
    p_tts.add_argument("--no-combine", action="store_true", help="只產出分段音檔，不合併為單軌")

    p_mix = subparsers.add_parser("mix", help="使用 FFmpeg 執行雙階段 -16 LUFS 與 BGM 側鏈閃避")
    p_mix.add_argument("--input", required=True, help="輸入音檔或影片路徑")
    p_mix.add_argument("--out", required=True, help="輸出音檔或影片路徑")
    p_mix.add_argument("--bgm", default=None, help="選填：本機 BGM 路徑（.mp3/.wav/.m4a）")
    p_mix.add_argument("--duck", action="store_true", help="啟用 BGM 側鏈自動閃避")
    p_mix.add_argument("--bgm-volume", type=float, default=DEFAULT_BGM_VOLUME_DB, help="BGM 音量 dB")
    p_mix.add_argument("--fade-in", type=float, default=DEFAULT_BGM_FADE_IN_SEC, help="BGM 淡入秒數")
    p_mix.add_argument("--fade-out", type=float, default=DEFAULT_BGM_FADE_OUT_SEC, help="BGM 淡出秒數")
    p_mix.add_argument("--target-lufs", type=float, default=DEFAULT_TARGET_LUFS, help="目標響度 LUFS")
    p_mix.add_argument("--true-peak", type=float, default=DEFAULT_TRUE_PEAK_DB, help="真峰值上限 dBTP")
    p_mix.add_argument("--no-loudnorm", action="store_true", help="停用雙階段 loudnorm")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.self_test:
        return run_self_test()
    if args.command == "tts":
        return cmd_tts(args)
    if args.command == "mix":
        return cmd_mix(args)
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
