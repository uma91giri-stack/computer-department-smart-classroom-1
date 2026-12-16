#!/usr/bin/env python3
"""
make_test_frames.py  -  builds short demo animations ("video" files) so you can
prove the whole thing works before converting a real video.

    python make_test_frames.py --pattern ball     --out clip1.bin
    python make_test_frames.py --pattern marquee  --out clip2.bin
    python make_test_frames.py --pattern rings    --out clip3.bin

Each file is 1024 bytes per frame. Copy them to the ROOT of the SD card.
The three clips in this folder were made exactly with the commands above.
"""

import argparse

from PIL import Image, ImageDraw, ImageFont
import numpy as np

W, H = 128, 64
BOLD = r"C:\Windows\Fonts\arialbd.ttf"


# --------------------------------------------------------------------------- #
def pack(img):
    bits = np.array(img.convert("1"), dtype=bool)
    b = bits.reshape(8, 8, W)                       # [page][bit][x]
    vals = (b.transpose(0, 2, 1) * (1 << np.arange(8))).sum(axis=2)
    return vals.astype(np.uint8).tobytes()


def unpack(frame):
    a = np.frombuffer(frame, dtype=np.uint8).reshape(8, W)      # [page][x]
    bits = (a[:, :, None] >> np.arange(8)) & 1                  # [page][x][bit]
    return Image.fromarray((bits.transpose(0, 2, 1).reshape(H, W) * 255)
                           .astype(np.uint8)).convert("1")


def progress_bar(d, i, n):
    d.rectangle([0, 0, W - 1, 3], outline=255)
    d.rectangle([1, 1, max(1, int((W - 3) * i / max(1, n - 1))), 2], fill=255)


# --------------------------------------------------------------------------- #
def frame_ball(i, n):
    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)
    progress_bar(d, i, n)

    off = i * 2                                      # scrolling dots
    for gx in range(-1, 9):
        for gy in (12, 24, 36, 48):
            x = (gx * 16 + gy * 3 + off) % (W + 16) - 8
            d.point((x, gy), fill=255)
            d.point((x + 1, gy), fill=255)

    ground, r = 56, 9
    bounce_len = max(6, int(n / 6))
    d.line([(0, ground), (W - 1, ground)], fill=255, width=2)

    t = (i % bounce_len) / bounce_len
    height = 30.0 * 4 * t * (1 - t)
    tri = (i / (n * 0.5)) % 2.0
    tri = tri if tri <= 1 else 2 - tri
    x = int(r + 4 + tri * (W - 2 * r - 8))
    cy = int(ground - r - height)
    sq = max(0.0, 1.0 - height / 6.0)
    rx = int(r * (1 + 0.35 * sq))
    ry = int(r * (1 - 0.45 * sq))
    d.ellipse([x - rx, cy - ry, x + rx, cy + ry], fill=255)
    return img


def frame_marquee(i, n, text="ARDUINO UNO *"):
    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)
    progress_bar(d, i, n)

    font = ImageFont.truetype(BOLD, 30)
    strip = Image.new("L", (int(d.textlength(text, font=font)) + 12, 40), 0)
    ImageDraw.Draw(strip).text((6, 0), text, font=font, fill=255)

    travel = strip.width + W
    off = (i * 5) % travel
    img.paste(strip, (W - off, (H - strip.height) // 2 + 4))
    return img


def frame_rings(i, n):
    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)
    progress_bar(d, i, n)

    cx, cy = W // 2, H // 2 + 2
    d.point((cx, cy), fill=255)
    for k in range(3):
        rad = 6 + ((i * 2 + k * 22) % 44)
        d.ellipse([cx - rad, cy - rad // 2, cx + rad, cy + rad // 2], outline=255)
    for k in range(12):                              # rotating dots
        import math
        a = (i * 0.06) + k * math.pi / 6
        x = cx + int(58 * math.cos(a))
        y = cy + int(28 * math.sin(a))
        d.rectangle([x, y, x + 1, y + 1], fill=255)
    return img


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pattern", choices=["ball", "marquee", "rings"], default="ball")
    ap.add_argument("--fps", type=int, default=12)
    ap.add_argument("--secs", type=float, default=6)
    ap.add_argument("--out", default=None)
    ap.add_argument("--preview", action="store_true")
    args = ap.parse_args()

    n = int(args.fps * args.secs)
    out = args.out or ("clip_%s.bin" % args.pattern)

    frames = []
    for i in range(n):
        if args.pattern == "ball":
            img = frame_ball(i, n)
        elif args.pattern == "marquee":
            img = frame_marquee(i, n)
        else:
            img = frame_rings(i, n)
        frames.append(pack(img))

    with open(out, "wb") as f:
        f.write(b"".join(frames))
    print("%-10s %s: %d frames, %d bytes, %.1f s at %d fps"
          % (args.pattern, out, n, n * 1024, args.secs, args.fps))

    if args.preview:
        sheet = Image.new("1", (4 * (W + 2), 2 * (H + 2)), 0)
        for k in range(8):
            sheet.paste(unpack(frames[k * n // 8]), ((k % 4) * (W + 2), (k // 4) * (H + 2)))
        sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(
            "preview_%s.png" % args.pattern)


if __name__ == "__main__":
    main()
