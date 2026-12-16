#!/usr/bin/env python3
"""Convert video, GIF, or an image folder to 128x64 SSD1306 frame data."""

import argparse
import glob
import math
import os
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

try:
    cv2 = __import__("cv2")
except ImportError:
    cv2 = None

W, H = 128, 64
FRAME_BYTES = 1024
_RESAMPLING = getattr(Image, "Resampling", Image)
_DITHER = getattr(Image, "Dither", Image)


def progress(done, total):
    """Print a terminal progress bar with a percentage."""
    if not total or total <= 0:
        return
    pct = min(100.0, done * 100.0 / total)
    width = 30
    filled = int(width * pct / 100)
    bar = "#" * filled + "-" * (width - filled)
    print(f"\r[{bar}] {pct:6.2f}%  ({done}/{total} frames)", end="", flush=True)


def fit_2to1(img, stretch):
    img = img.convert("RGB")
    w, h = img.size
    if w <= 0 or h <= 0:
        raise ValueError("Image has invalid dimensions.")
    if stretch:
        return img.resize((W, H), _RESAMPLING.LANCZOS)
    target = W / H
    if w / h > target:
        nw = max(1, int(h * target))
        left = (w - nw) // 2
        img = img.crop((left, 0, left + nw, h))
    else:
        nh = max(1, int(w / target))
        top = (h - nh) // 2
        img = img.crop((0, top, w, top + nh))
    return img.resize((W, H), _RESAMPLING.LANCZOS)


def to_bits(img, args):
    if args.crop_box:
        w, h = img.size
        l, t, r, b = args.crop_box
        if not (0 <= l < r <= 1 and 0 <= t < b <= 1):
            raise ValueError("--crop values must satisfy 0<=left<right<=1 and 0<=top<bottom<=1")
        img = img.crop((int(l*w), int(t*h), int(r*w), int(b*h)))
    gray = fit_2to1(img, args.stretch).convert("L")
    if args.brightness != 1.0:
        gray = gray.point(lambda p: min(255, max(0, int(p * args.brightness))))
    if args.no_dither:
        bw = gray.point(lambda p: 255 if p >= args.threshold else 0).convert("1")
    else:
        bw = gray.convert("1", dither=_DITHER.FLOYDSTEINBERG)
    bits = np.array(bw, dtype=bool)
    return ~bits if args.invert else bits


def pack(bits):
    """Pack 64x128 pixels in SSD1306 page order (1024 bytes per frame)."""
    b = bits.reshape(8, 8, W)
    vals = (b.transpose(0, 2, 1) * (1 << np.arange(8))).sum(axis=2)
    return vals.astype(np.uint8).tobytes()


def video_frames(path, args):
    if cv2 is None:
        raise RuntimeError("OpenCV is missing. Run: py -3 -m pip install opencv-python pillow numpy")
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        cap.release()
        raise RuntimeError(f"Could not open video: {path}")
    fps = cap.get(cv2.CAP_PROP_FPS)
    if not math.isfinite(fps) or fps <= 0:
        cap.release()
        raise RuntimeError("The video reports an invalid frame rate.")
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    start = int(args.start * fps)
    end = min(total, start + int(args.dur * fps)) if args.dur else total
    if total <= 0 or start >= end:
        cap.release()
        raise RuntimeError("No frames found in the selected video/time range.")
    step = max(1, int(round(fps / args.fps)))
    expected = max(1, math.ceil((end - start) / step))

    def generate():
        kept = 0
        try:
            cap.set(cv2.CAP_PROP_POS_FRAMES, start)
            index = start
            while index < end:
                ok, frame = cap.read()
                if not ok:
                    break
                if (index - start) % step == 0:
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    yield Image.fromarray(rgb)
                    kept += 1
                    progress(kept, expected)
                index += 1
        finally:
            cap.release()
    return generate(), expected


def gif_frames(path, args):
    gif = Image.open(path)
    n = getattr(gif, "n_frames", 1)
    step = max(1, int(round(10 / args.fps)))
    expected = max(1, math.ceil(n / step))

    def generate():
        kept = 0
        try:
            for i in range(0, n, step):
                gif.seek(i)
                yield gif.convert("RGB")
                kept += 1
                progress(kept, expected)
        finally:
            gif.close()
    return generate(), expected


def folder_frames(path):
    files = []
    for pattern in ("*.png", "*.jpg", "*.jpeg", "*.bmp", "*.webp"):
        files.extend(glob.glob(os.path.join(str(path), pattern)))
    files = sorted(files, key=str.lower)
    if not files:
        raise RuntimeError(f"No PNG/JPG/BMP/WEBP images found in folder: {path}")

    def generate():
        for i, filename in enumerate(files, 1):
            with Image.open(filename) as im:
                yield im.convert("RGB")
            progress(i, len(files))
    return generate(), len(files)


def main():
    parser = argparse.ArgumentParser(description="Convert media to 128x64 OLED .bin frames.")
    parser.add_argument("input", help="video file, GIF, or image folder")
    parser.add_argument("-o", "--out", default="frames.bin", help="output .bin path")
    parser.add_argument("--fps", type=float, default=12)
    parser.add_argument("--start", type=float, default=0)
    parser.add_argument("--dur", type=float, default=0)
    parser.add_argument("--threshold", type=int, default=110)
    parser.add_argument("--no-dither", action="store_true")
    parser.add_argument("--stretch", action="store_true")
    parser.add_argument("--crop", default="", help="left,top,right,bottom values from 0 to 1")
    parser.add_argument("--invert", action="store_true")
    parser.add_argument("--brightness", type=float, default=1.15)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()

    if args.fps <= 0 or args.fps > 60:
        parser.error("--fps must be greater than 0 and no more than 60")
    if args.start < 0 or args.dur < 0:
        parser.error("--start and --dur cannot be negative")
    if not 0 <= args.threshold <= 255:
        parser.error("--threshold must be between 0 and 255")
    if not math.isfinite(args.brightness) or args.brightness <= 0:
        parser.error("--brightness must be a positive number")

    args.crop_box = None
    if args.crop:
        try:
            values = [float(v.strip()) for v in args.crop.split(",")]
            if len(values) != 4 or not all(math.isfinite(v) for v in values):
                raise ValueError
            args.crop_box = values
            l, t, r, b = values
            if not (0 <= l < r <= 1 and 0 <= t < b <= 1):
                raise ValueError
        except ValueError:
            parser.error("--crop needs valid left,top,right,bottom values in the 0..1 range")

    source = Path(args.input).expanduser()
    if not source.exists():
        raise RuntimeError(f"Input does not exist: {source}")
    output = Path(args.out).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    if source.is_dir():
        frames, expected = folder_frames(source)
    elif source.suffix.lower() == ".gif":
        frames, expected = gif_frames(source, args)
    else:
        frames, expected = video_frames(source, args)

    preview_tiles = []
    count = 0
    temp_name = None
    try:
        with tempfile.NamedTemporaryFile("wb", delete=False, dir=str(output.parent),
                                         prefix=output.name + ".", suffix=".tmp") as temp:
            temp_name = temp.name
            for img in frames:
                bits = to_bits(img, args)
                temp.write(pack(bits))
                if args.preview and (count == 0 or count % max(1, expected // 8) == 0) and len(preview_tiles) < 8:
                    preview_tiles.append(bits.copy())
                count += 1
            temp.flush()
            os.fsync(temp.fileno())

        print()
        if count == 0:
            raise RuntimeError("No frames were converted. Check the input video and selected time range.")
        if count * FRAME_BYTES != os.path.getsize(temp_name):
            raise RuntimeError("Output verification failed: unexpected frame data size.")
        os.replace(temp_name, output)
        temp_name = None

        if args.preview and preview_tiles:
            preview = Image.new("1", (4 * (W + 4), 2 * (H + 4)), 0)
            for i, bits in enumerate(preview_tiles):
                tile = Image.fromarray((bits * 255).astype(np.uint8)).convert("1")
                preview.paste(tile, ((i % 4) * (W + 4) + 2, (i // 4) * (H + 4) + 2))
            preview.resize((preview.width * 2, preview.height * 2),
                           _RESAMPLING.NEAREST).save(output.parent / "preview.png")

        size = output.stat().st_size
        print(f"SUCCESS: {output}")
        print(f"{count} frames | {size:,} bytes | {size / 1024:.1f} KiB | {count / args.fps:.1f} seconds at {args.fps:g} fps")
        if args.preview:
            print(f"Preview: {output.parent / 'preview.png'}")
        return 0
    finally:
        if temp_name and os.path.exists(temp_name):
            os.remove(temp_name)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nCancelled by user.", file=sys.stderr)
        raise SystemExit(130)
    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
