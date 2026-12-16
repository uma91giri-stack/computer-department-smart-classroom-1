#!/usr/bin/env python3
"""Convert video, GIF, or image folders to 128x64 SSD1306 .bin frame data."""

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
    import cv2
except ImportError:
    cv2 = None

W, H = 128, 64
FRAME_BYTES = 1024
RESAMPLE = getattr(Image, "Resampling", Image)
DITHER = getattr(Image, "Dither", Image)


class Progress:
    def __init__(self, total):
        self.total = max(1, total)
        self.tty = sys.stdout.isatty()
        self.last = -1
        print(f"Converting {self.total} expected frames...", flush=True)
        self.update(0, True)

    def update(self, done, force=False):
        pct = min(100, int(done * 100 / self.total))
        if pct == self.last and not force:
            return
        self.last = pct
        width = 28
        fill = int(width * pct / 100)
        line = f"[{'#' * fill}{'-' * (width-fill)}] {pct:3d}%  {done}/{self.total} frames"
        if self.tty:
            sys.stdout.write("\r" + line + ("\n" if pct == 100 else ""))
        else:
            # Carriage-return progress is often hidden in IDE/output panes.
            print(line)
        sys.stdout.flush()


def convert_image(image, args):
    image = image.convert("RGB")
    if args.crop_box:
        w, h = image.size
        l, t, r, b = args.crop_box
        image = image.crop((int(l*w), int(t*h), int(r*w), int(b*h)))
    w, h = image.size
    if args.stretch:
        image = image.resize((W, H), RESAMPLE.LANCZOS)
    else:
        if w / h > 2:
            nw = max(1, int(h * 2))
            left = (w - nw) // 2
            image = image.crop((left, 0, left + nw, h))
        else:
            nh = max(1, int(w / 2))
            top = (h - nh) // 2
            image = image.crop((0, top, w, top + nh))
        image = image.resize((W, H), RESAMPLE.LANCZOS)
    gray = image.convert("L")
    if args.brightness != 1:
        gray = gray.point(lambda p: min(255, max(0, int(p * args.brightness))))
    if args.no_dither:
        bw = gray.point(lambda p: 255 if p >= args.threshold else 0).convert("1")
    else:
        bw = gray.convert("1", dither=DITHER.FLOYDSTEINBERG)
    bits = np.array(bw, dtype=bool)
    if args.invert:
        bits = ~bits
    pages = bits.reshape(8, 8, W)
    packed = (pages.transpose(0, 2, 1) * (1 << np.arange(8))).sum(axis=2)
    return packed.astype(np.uint8).tobytes(), bits


def video_source(path, args):
    if cv2 is None:
        raise RuntimeError("OpenCV is missing. Run: py -3 -m pip install opencv-python pillow numpy")
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        cap.release()
        raise RuntimeError(f"Could not open video: {path}. Try exporting it as MP4 (H.264).")
    fps = float(cap.get(cv2.CAP_PROP_FPS))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if not math.isfinite(fps) or fps <= 0 or total <= 0:
        cap.release()
        raise RuntimeError("Video decoder returned an invalid frame rate or frame count.")
    start = int(args.start * fps)
    end = min(total, start + int(args.dur * fps)) if args.dur else total
    if start >= end:
        cap.release()
        raise RuntimeError("Selected time range contains no video frames.")
    step = max(1, int(round(fps / args.fps)))
    expected = max(1, math.ceil((end - start) / step))

    def frames():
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
                index += 1
        finally:
            cap.release()
    return frames(), expected


def gif_source(path):
    gif = Image.open(path)
    count = getattr(gif, "n_frames", 1)

    def frames():
        try:
            for index in range(count):
                gif.seek(index)
                yield gif.convert("RGB")
        finally:
            gif.close()
    return frames(), count


def folder_source(path):
    paths = []
    for pattern in ("*.png", "*.jpg", "*.jpeg", "*.bmp", "*.webp"):
        paths.extend(glob.glob(os.path.join(str(path), pattern)))
    paths.sort(key=str.lower)
    if not paths:
        raise RuntimeError(f"No PNG/JPG/BMP/WEBP files found in: {path}")

    def frames():
        for filename in paths:
            with Image.open(filename) as img:
                yield img.convert("RGB")
    return frames(), len(paths)


def main():
    parser = argparse.ArgumentParser(description="Convert media into 128x64 OLED binary frames.")
    parser.add_argument("input", help="video, GIF, or folder of images")
    parser.add_argument("-o", "--out", default="frames.bin")
    parser.add_argument("--fps", type=float, default=12)
    parser.add_argument("--start", type=float, default=0)
    parser.add_argument("--dur", type=float, default=0)
    parser.add_argument("--threshold", type=int, default=110)
    parser.add_argument("--no-dither", action="store_true")
    parser.add_argument("--stretch", action="store_true")
    parser.add_argument("--crop", default="", help="left,top,right,bottom from 0 to 1")
    parser.add_argument("--invert", action="store_true")
    parser.add_argument("--brightness", type=float, default=1.15)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()

    if not math.isfinite(args.fps) or not 0 < args.fps <= 60:
        parser.error("--fps must be > 0 and <= 60")
    if not math.isfinite(args.start) or not math.isfinite(args.dur) or args.start < 0 or args.dur < 0:
        parser.error("--start and --dur must be non-negative numbers")
    if not 0 <= args.threshold <= 255:
        parser.error("--threshold must be between 0 and 255")
    if not math.isfinite(args.brightness) or args.brightness <= 0:
        parser.error("--brightness must be a positive number")
    args.crop_box = None
    if args.crop:
        try:
            box = [float(v.strip()) for v in args.crop.split(",")]
            if len(box) != 4 or not all(math.isfinite(v) for v in box):
                raise ValueError
            l, t, r, b = box
            if not (0 <= l < r <= 1 and 0 <= t < b <= 1):
                raise ValueError
            args.crop_box = box
        except ValueError:
            parser.error("--crop needs left,top,right,bottom values with 0<=left<right<=1")

    source = Path(args.input).expanduser()
    if not source.exists():
        raise RuntimeError(f"Input does not exist: {source}")
    output = Path(args.out).expanduser().resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    print(f"Input : {source.resolve()}", flush=True)
    print(f"Output: {output}", flush=True)

    if source.is_dir():
        frame_iter, expected = folder_source(source)
    elif source.suffix.lower() == ".gif":
        frame_iter, expected = gif_source(source)
    else:
        frame_iter, expected = video_source(source, args)

    bar = Progress(expected)
    preview_frames = []
    count = 0
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile("wb", delete=False, dir=str(output.parent),
                                         prefix=output.name + ".", suffix=".tmp") as temp:
            temp_path = temp.name
            for frame in frame_iter:
                data, bits = convert_image(frame, args)
                temp.write(data)
                if args.preview and (count == 0 or count % max(1, expected // 8) == 0) and len(preview_frames) < 8:
                    preview_frames.append(bits.copy())
                count += 1
                bar.update(count)
            temp.flush()
            os.fsync(temp.fileno())

        if count == 0:
            raise RuntimeError("No frames were converted.")
        actual_bytes = os.path.getsize(temp_path)
        if actual_bytes != count * FRAME_BYTES:
            raise RuntimeError(f"Output size check failed: {actual_bytes} bytes for {count} frames.")
        os.replace(temp_path, output)
        temp_path = None

        preview_path = None
        if args.preview and preview_frames:
            preview = Image.new("1", (4*(W+4), 2*(H+4)), 0)
            for i, bits in enumerate(preview_frames):
                tile = Image.fromarray((bits * 255).astype(np.uint8)).convert("1")
                preview.paste(tile, ((i % 4)*(W+4)+2, (i // 4)*(H+4)+2))
            preview_path = output.parent / "preview.png"
            preview.resize((preview.width*2, preview.height*2), RESAMPLE.NEAREST).save(preview_path)

        print("\nCONVERSION COMPLETED", flush=True)
        print(f"{count} frames | {actual_bytes:,} bytes | {actual_bytes/1024:.1f} KiB | {count/args.fps:.1f} seconds at {args.fps:g} fps")
        print(f"BIN file: {output}")
        if preview_path:
            print(f"Preview: {preview_path}")
        return 0
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nCancelled by user.", file=sys.stderr)
        raise SystemExit(130)
    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
