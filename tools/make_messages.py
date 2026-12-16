#!/usr/bin/env python3
"""
make_messages.py  --  builds the 3 status pictures that are compiled INTO the sketch
(splash / "no SD card" / "no frames.bin").  You never need to run this: the result is
already pasted into video_player.ino.  It is here so you can change the text if you want.

    python make_messages.py            -> writes messages.txt + preview PNGs
"""

import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 128, 64
BOLD = r"C:\Windows\Fonts\arialbd.ttf"
REG = r"C:\Windows\Fonts\arial.ttf"

HERE = os.path.dirname(os.path.abspath(__file__))


def pack(bits):
    """(64,128) bool  ->  1024 byte SSD1306 page image"""
    b = bits.reshape(8, 8, W)                       # [page][bit][x]
    vals = (b.transpose(0, 2, 1) * (1 << np.arange(8))).sum(axis=2)
    return vals.astype(np.uint8).tobytes()


def make(name, lines, border=True):
    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)

    fonts = []
    for text, size, bold in lines:
        f = ImageFont.truetype(BOLD if bold else REG, size)
        l, t, r, b = d.textbbox((0, 0), text, font=f)
        fonts.append((text, f, r - l, b - t, t))

    gap = 3
    total = sum(f[3] for f in fonts) + gap * (len(fonts) - 1)
    y = (H - total) // 2
    for text, f, tw, th, top in fonts:
        d.text(((W - tw) // 2, y - top), text, font=f, fill=255)
        y += th + gap

    if border:
        d.rectangle([2, 2, W - 3, H - 3], outline=255)

    bits = np.array(img, dtype=np.uint8) >= 128
    img.convert("1").save(os.path.join(HERE, "preview_%s.png" % name))
    return pack(bits)


MESSAGES = [
    ("SPLASH", [("VIDEO PLAYER", 15, True), ("SD card  ->  OLED", 11, False)]),
    ("NO_SD", [("NO SD CARD", 15, True), ("check wiring", 11, False)]),
    ("NO_FILE", [("NO VIDEO FILE", 14, True), ("copy to SD root", 11, False)]),
]

out = []
for name, lines in MESSAGES:
    data = make(name, lines)
    assert len(data) == 1024
    rows = []
    for i in range(0, 1024, 16):
        rows.append("  " + ", ".join("0x%02X" % b for b in data[i:i + 16]) + ",")
    out.append("const uint8_t MSG_%s[1024] PROGMEM = {\n%s\n};\n" % (name, "\n".join(rows)))

txt = "\n".join(out)
with open(os.path.join(HERE, "messages.txt"), "w") as f:
    f.write(txt)

print("wrote %d messages, preview files written" % len(MESSAGES))
