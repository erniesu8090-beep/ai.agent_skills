#!/usr/bin/env python3
"""Frame Grid（抽幀拼圖）聯絡表產生器。

將 MP4 影片（等距或指定秒數抽幀）或多張 PNG 關鍵幀，拼接成單張帶時間碼的網格圖片，
供 LLM 一次讀圖進行影片品質與排版自檢。

特色：
- 支援 `--video <file.mp4>`（透過 ffprobe/ffmpeg 抽幀）或 `--images <img1> <img2> ...` 直接拼圖。
- 優先以 Pillow 繪製清晰時間碼標籤；若無 Pillow 且為影片輸入，自動退回 ffmpeg tile 濾鏡。
- `--self-test` 為零依賴離線自我測試，無須安裝 FFmpeg 或 Pillow 即可驗證核心邏輯。
"""

from __future__ import annotations

import argparse
import importlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def parse_timestamps(raw: str) -> list[float]:
    """解析逗號分隔的秒數清單（例如 '0, 2.5, 5'）。"""
    values: list[float] = []
    for part in raw.split(","):
        token = part.strip()
        if not token:
            continue
        sec = float(token)
        if sec < 0:
            raise ValueError(f"時間戳不可為負數：{token}")
        values.append(sec)
    if not values:
        raise ValueError("未提供任何有效時間戳。")
    return values


def compute_even_timestamps(duration: float, count: int) -> list[float]:
    """在影片長度內計算均勻分布的抽幀時間點（避開最後一瞬間黑幀）。"""
    if count <= 0:
        raise ValueError("抽幀數量 count 必須大於 0。")
    if duration <= 0:
        raise ValueError("影片長度 duration 必須大於 0。")
    if count == 1:
        return [round(duration * 0.5, 3)]
    end_safe = max(0.0, duration - min(0.1, duration * 0.05))
    step = end_safe / (count - 1)
    return [round(step * i, 3) for i in range(count)]


def compute_grid_shape(total_items: int, cols: int) -> tuple[int, int]:
    """回傳 (cols, rows) 網格尺寸。"""
    if total_items <= 0:
        raise ValueError("至少需要 1 張圖片才能拼接網格。")
    if cols <= 0:
        raise ValueError("欄數 cols 必須大於 0。")
    actual_cols = min(cols, total_items)
    rows = math.ceil(total_items / actual_cols)
    return actual_cols, rows


def format_timecode(seconds: float) -> str:
    """將秒數轉為 MM:SS.s 格式標籤。"""
    mins = int(seconds // 60)
    rem = seconds - mins * 60
    return f"{mins:02d}:{rem:04.1f}"


def _probe_duration(video_path: Path) -> float:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise RuntimeError("找不到 ffprobe。請先安裝 FFmpeg 並加入系統 PATH。")
    proc = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(video_path),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe 讀取失敗：{proc.stderr.strip()}")
    return float(proc.stdout.strip())


def _extract_frames_ffmpeg(
    video_path: Path,
    timestamps: list[float],
    tmp_dir: Path,
) -> list[tuple[Path, str]]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("找不到 ffmpeg。請先安裝 FFmpeg 並加入系統 PATH。")
    extracted: list[tuple[Path, str]] = []
    for idx, ts in enumerate(timestamps):
        out_img = tmp_dir / f"frame_{idx:03d}.png"
        proc = subprocess.run(
            [
                ffmpeg,
                "-y",
                "-ss",
                f"{ts:.3f}",
                "-i",
                str(video_path),
                "-frames:v",
                "1",
                str(out_img),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        if proc.returncode != 0 or not out_img.exists():
            raise RuntimeError(f"ffmpeg 抽幀失敗（t={ts:.2f}s）：{proc.stderr.strip()[:240]}")
        extracted.append((out_img, f"#{idx + 1}  {format_timecode(ts)}"))
    return extracted


def _stitch_with_pillow(
    items: list[tuple[Path, str]],
    out_path: Path,
    cols: int,
    thumb_width: int,
) -> tuple[int, int]:
    pil_image = importlib.import_module("PIL.Image")
    pil_draw = importlib.import_module("PIL.ImageDraw")
    Image = pil_image
    ImageDraw = pil_draw

    actual_cols, rows = compute_grid_shape(len(items), cols)
    resized_tiles: list[tuple[Any, str]] = []
    tile_h = 0

    for img_path, label in items:
        with Image.open(img_path) as im:
            rgb = im.convert("RGB")
            ratio = thumb_width / rgb.width
            h = max(1, round(rgb.height * ratio))
            tile = rgb.resize((thumb_width, h), Image.Resampling.LANCZOS)
            tile_h = max(tile_h, h)
            resized_tiles.append((tile, label))

    gap = 8
    label_bar = 28
    canvas_w = actual_cols * thumb_width + (actual_cols + 1) * gap
    canvas_h = rows * (tile_h + label_bar) + (rows + 1) * gap
    canvas = Image.new("RGB", (canvas_w, canvas_h), (24, 24, 28))
    draw = ImageDraw.Draw(canvas)

    for idx, (tile, label) in enumerate(resized_tiles):
        r = idx // actual_cols
        c = idx % actual_cols
        x = gap + c * (thumb_width + gap)
        y = gap + r * (tile_h + label_bar + gap)
        draw.rectangle([x, y, x + thumb_width, y + label_bar], fill=(40, 42, 48))
        draw.text((x + 8, y + 7), label, fill=(240, 242, 245))
        canvas.paste(tile, (x, y + label_bar))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG")
    return canvas_w, canvas_h


def _stitch_with_ffmpeg_tile(
    items: list[tuple[Path, str]],
    out_path: Path,
    cols: int,
    thumb_width: int,
) -> tuple[int, int]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("缺少 Pillow 與 ffmpeg，無法拼接圖片。")
    actual_cols, rows = compute_grid_shape(len(items), cols)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as seq_dir:
        seq_path = Path(seq_dir)
        for idx, (src, _) in enumerate(items):
            shutil.copy2(src, seq_path / f"t_{idx:03d}.png")
        vf = f"scale={thumb_width}:-1,tile={actual_cols}x{rows}:margin=8:padding=8:color=0x18181c"
        proc = subprocess.run(
            [
                ffmpeg,
                "-y",
                "-i",
                str(seq_path / "t_%03d.png"),
                "-vf",
                vf,
                "-frames:v",
                "1",
                str(out_path),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        if proc.returncode != 0 or not out_path.exists():
            raise RuntimeError(f"ffmpeg tile 拼圖失敗：{proc.stderr.strip()[:240]}")
    return actual_cols * thumb_width, rows * int(thumb_width * 9 / 16)


def _pillow_available() -> bool:
    try:
        importlib.import_module("PIL")
        return True
    except ImportError:
        return False


def run_self_test() -> int:
    """離線自我測試：驗證時間碼解析、均勻抽幀與網格計算。"""
    assert parse_timestamps("0, 2.5, 5.0") == [0.0, 2.5, 5.0]
    assert compute_even_timestamps(10.0, 3) == [0.0, 4.95, 9.9]
    assert compute_even_timestamps(10.0, 1) == [5.0]
    assert compute_grid_shape(9, 3) == (3, 3)
    assert compute_grid_shape(5, 3) == (3, 2)
    assert compute_grid_shape(2, 4) == (2, 1)
    assert format_timecode(65.4) == "01:05.4"
    try:
        parse_timestamps("-1")
    except ValueError:
        pass
    else:
        raise AssertionError("負數時間戳應拋出 ValueError")

    print("[SELF-TEST OK] make_frame_grid.py 時間戳與網格邏輯驗證通過。")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="將 MP4 影片或多張圖片拼接為帶時間碼的 Frame Grid 聯絡表 PNG。"
    )
    src = parser.add_mutually_exclusive_group()
    src.add_argument("--video", type=Path, help="輸入 MP4/影片檔案路徑")
    src.add_argument("--images", nargs="+", type=Path, help="直接輸入多張 PNG/JPG 圖片路徑")
    parser.add_argument("--out", type=Path, help="輸出 Frame Grid PNG 路徑")
    parser.add_argument("--count", type=int, default=9, help="影片等距抽幀數量（預設 9）")
    parser.add_argument("--at", type=str, default=None, help="指定抽幀秒數，逗號分隔（如 0,2.5,5）")
    parser.add_argument("--cols", type=int, default=3, help="網格欄數（預設 3）")
    parser.add_argument("--thumb-width", type=int, default=640, help="單格縮圖寬度 px（預設 640）")
    parser.add_argument("--json", action="store_true", help="以 JSON 格式輸出結果")
    parser.add_argument("--self-test", action="store_true", help="執行離線自我測試（免 FFmpeg/Pillow）")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.self_test:
        return run_self_test()

    if not args.out or (not args.video and not args.images):
        parser.error("請指定 --out，並擇一提供 --video 或 --images（離線驗證請加 --self-test）。")

    try:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            if args.video:
                if not args.video.exists():
                    raise FileNotFoundError(f"找不到影片檔：{args.video}")
                duration = _probe_duration(args.video)
                timestamps = (
                    parse_timestamps(args.at)
                    if args.at
                    else compute_even_timestamps(duration, args.count)
                )
                items = _extract_frames_ffmpeg(args.video, timestamps, tmp_dir)
                source_desc = f"video:{args.video} ({len(items)} frames)"
            else:
                items = []
                for idx, img in enumerate(args.images):
                    if not img.exists():
                        raise FileNotFoundError(f"找不到圖片檔：{img}")
                    items.append((img, f"#{idx + 1}  {img.name}"))
                source_desc = f"images:{len(items)} files"

            use_pillow = _pillow_available()
            if use_pillow:
                w, h = _stitch_with_pillow(items, args.out, args.cols, args.thumb_width)
                engine = "pillow"
            else:
                w, h = _stitch_with_ffmpeg_tile(items, args.out, args.cols, args.thumb_width)
                engine = "ffmpeg-tile"

        result: dict[str, Any] = {
            "ok": True,
            "source": source_desc,
            "output": str(args.out.resolve()),
            "engine": engine,
            "frames": len(items),
            "cols": min(args.cols, len(items)),
            "approx_size": [w, h],
        }
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print(f"[OK] 已輸出 Frame Grid：{result['output']}")
            print(f"     來源：{source_desc} | 拼圖引擎：{engine} | 格數：{len(items)}")
        return 0
    except (FileNotFoundError, ValueError, RuntimeError, OSError) as exc:
        if args.json:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        else:
            print(f"[ERROR] {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
