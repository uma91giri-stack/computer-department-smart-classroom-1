#!/usr/bin/env python3
"""
video_to_frames.py  -  turn a real video into "frames.bin" for the Arduino OLED player

SETUP (once)
    pip install opencv-python pillow numpy

USE
    python video_to_frames.py myvideo.mp4                  -> frames.bin
    python video_to_frames.py myvideo.mp4 --fps 12
    python video_to_frames.py myvideo.mp4 --start 5 --dur 10
    python video_to_frames.py animation.gif
    python video_to_frames.py my_png_folder                 (a folder of png/jpg images)
    python video_to_frames.py myvideo.mp4 --preview         -> also writes preview.png

Copy frames.bin to the ROOT of the SD card. Keep the fps you use here equal to
TARGET_FPS in video_player.ino, otherwise the clip plays too fast / too slow.

NOTES
  * 1 frame = 1024 bytes, so 12 fps = 12 kB per second, 1 minute ~ 720 kB.
  * The screen is 1 bit (only black / white), so photos are dithered on purpose.
"""

import argparse
import glob
import os
import sys

import numpy as np
from PIL import Image

try:
    import cv2
except ImportError:
    cv2 = None

W, H = 128, 64


# --------------------------------------------------------------------------- #
def fit_2to1(img, stretch):
    """crop (or squash) an image to the 128x64 (2:1) aspect ratio"""
    img = img.convert("RGB")
    w, h = img.size
    if stretch:
        return img.resize((W, H), Image.LANCZOS)
    target = W / H
    if w / h > target:                        # too wide -> crop left/right
        nw = max(1, int(h * target))
        left = (w - nw) // 2
        img = img.crop((left, 0, left + nw, h))
    else:                                     # too tall -> crop top/bottom
        nh = max(1, int(w / target))
        top = (h - nh) // 2
        img = img.crop((0, top, w, top + nh))
    return img.resize((W, H), Image.LANCZOS)


def to_bits(img, args):
    """PIL image -> (64,128) bool, True = white pixel (lit)"""
    box = getattr(args, "crop_box", None)
    if box:
        w, h = img.size
        img = img.crop((int(box[0] * w), int(box[1] * h),
                        int(box[2] * w), int(box[3] * h)))
    img = fit_2to1(img, args.stretch).convert("L")
    if args.brightness != 1.0:
        img = img.point(lambda p: min(255, int(p * args.brightness)))
    if args.dither:
        bw = img.convert("1", dither=Image.Dither.FLOYDSTEINBERG)
    else:
        bw = img.point(lambda p: 255 if p >= args.threshold else 0).convert("1")
    bits = np.array(bw, dtype=bool)
    return ~bits if args.invert else bits


def pack(bits):
    """(64,128) bool -> 1024 bytes in SSD1306 page order"""
    b = bits.reshape(8, 8, W)                       # [page][bit][x]
    vals = (b.transpose(0, 2, 1) * (1 << np.arange(8))).sum(axis=2)
    return vals.astype(np.uint8).tobytes()


# --------------------------------------------------------------------------- #
def video_info(path, args):
    """returns (frame generator, how many frames we expect) or exits"""
    if cv2 is None:
        sys.exit("opencv is not installed -> run:  pip install opencv-python")
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        sys.exit("could not open video: %s" % path)

    src_fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    step = max(1, int(round(src_fps / args.fps)))       # take every Nth source frame
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
    start_i = int(args.start * src_fps)
    end_i = start_i + int(args.dur * src_fps) if args.dur else (total or None)

    def gen():
        cap.set(cv2.CAP_PROP_POS_FRAMES, start_i)
        i = start_i
        while True:
            ok, bgr = cap.read()
            if not ok or (end_i is not None and i >= end_i):
                break
            if (i - start_i) % step == 0:
                yield Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
            i += 1
        cap.release()

    span = (end_i - start_i) if end_i else (total - start_i)
    n = max(1, -(-span // step))                # ceil, only used to space the preview
    return gen(), n


def gif_info(path, args):
    gif = Image.open(path)
    dur = gif.info.get("duration", 100) or 100
    step = max(1, int(round((1000.0 / dur) / args.fps)))
    n_frames = getattr(gif, "n_frames", 1)

    def gen():
        for i in range(n_frames):
            gif.seek(i)
            if i % step == 0:
                yield gif.convert("RGB")

    return gen(), max(1, n_frames // step)


def folder_info(path, args):
    files = sorted(sum([glob.glob(os.path.join(path, e))
                        for e in ("*.png", "*.jpg", "*.jpeg", "*.bmp")], []))
    if not files:
        sys.exit("no images found in %s" % path)

    def gen():
        for f in files:
            yield Image.open(f)

    return gen(), len(files)


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="video -> frames.bin for the OLED player")
    ap.add_argument("input", help="video file, .gif, or folder of images")
    ap.add_argument("-o", "--out", default="frames.bin")
    ap.add_argument("--fps", type=float, default=12, help="frames kept per second (default 12)")
    ap.add_argument("--start", type=float, default=0, help="start time in seconds")
    ap.add_argument("--dur", type=float, default=0, help="seconds to take (0 = all)")
    ap.add_argument("--threshold", type=int, default=110, help="black/white cut with --no-dither")
    ap.add_argument("--no-dither", action="store_true", help="hard black/white (text, logos)")
    ap.add_argument("--stretch", action="store_true", help="squash to 2:1 instead of cropping")
    ap.add_argument("--crop", default="",
                    help="zoom into a part of the picture: L,T,R,B as 0..1, e.g. 0,0,0.7,1")
    ap.add_argument("--invert", action="store_true", help="swap black and white")
    ap.add_argument("--brightness", type=float, default=1.15, help="pre-brighten, default 1.15")
    ap.add_argument("--preview", action="store_true", help="write preview.png")
    args = ap.parse_args()

    args.dither = not args.no_dither

    args.crop_box = None
    if args.crop:
        try:
            box = [float(v) for v in args.crop.replace(" ", "").split(",")]
            if len(box) != 4:
                raise ValueError
            args.crop_box = box
        except ValueError:
            ap.error("--crop wants four numbers 0..1: left,top,right,bottom  (e.g. 0,0,0.7,1)")

    ext = os.path.splitext(args.input)[1].lower()
    if os.path.isdir(args.input):
        src, expect = folder_info(args.input, args)
    elif ext == ".gif":
        src, expect = gif_info(args.input, args)
    else:
        src, expect = video_info(args.input, args)

    if args.dur:
        expect = min(expect, int(args.dur * args.fps) + 1)

    picks = {int(round(k * (expect - 1) / 7.0)): k for k in range(8)} if args.preview else {}
    grabbed = {}

    n = 0
    with open(args.out, "wb") as out:
        for img in src:
            bits = to_bits(img, args)
            out.write(pack(bits))
            if n in picks:
                grabbed[picks[n]] = bits
            n += 1
    if hasattr(src, "close"):
        src.close()

    size = os.path.getsize(args.out)
    print("\n%s : %d frames, %.1f kB, %.1f s at %.0f fps"
          % (args.out, size // 1024, size / 1024.0, (size / 1024.0) / args.fps, args.fps))

    if args.preview and grabbed:
        prev = Image.new("1", (4 * (W + 4), 2 * (H + 4)), 0)
        for k in range(8):
            if k not in grabbed:
                continue
            tile = Image.fromarray((grabbed[k] * 255).astype(np.uint8)).convert("1")
            prev.paste(tile, ((k % 4) * (W + 4) + 2, (k // 4) * (H + 4) + 2))
        prev.resize((prev.width * 2, prev.height * 2), Image.NEAREST).save("preview.png")
        print("preview.png written (8 frames from the whole clip)")


if __name__ == "__main__":
    main()
