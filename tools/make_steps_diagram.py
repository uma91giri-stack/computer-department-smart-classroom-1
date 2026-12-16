r"""
make_steps_diagram.py  -  draws docs/steps.png, the beginner "6 steps" poster.

    python make_steps_diagram.py     ->  ..\docs\steps.png

The three little OLED pictures are not drawings: they are read out of
video_player.ino (MSG_SPLASH / MSG_NO_SD) and clip1.bin, so the poster always
shows exactly what the real hardware shows.
"""

import os
import re

from PIL import Image, ImageColor, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "docs", "steps.png")
INO = os.path.join(HERE, "..", "video_player.ino")
CLIP1 = os.path.join(HERE, "..", "clip1.bin")

W, H = 2100, 1250

FONT = r"C:\Windows\Fonts\arial.ttf"
FONTB = r"C:\Windows\Fonts\arialbd.ttf"
MONO = r"C:\Windows\Fonts\consola.ttf"


def f(size, bold=False):
    return ImageFont.truetype(FONTB if bold else FONT, size)


F_TITLE = f(44, True)
F_SUB = f(23)
F_CARD = f(25, True)
F_BODY = f(20)
F_SMALL = f(18)
F_NUM = f(30, True)
F_CODE = ImageFont.truetype(MONO, 19)

INK = "#111111"
GREY = "#5a6469"
TEAL = "#0d7680"


# ---------------------------------------------------------------- helpers
def text(d, xy, s, font, fill=INK, anchor="la"):
    d.text(xy, s, font=font, fill=fill, anchor=anchor)


def wrap(d, x, y, width, s, font, fill=INK):
    lh = int(font.size * 1.42)
    line = ""
    for word in s.split():
        probe = (line + " " + word).strip()
        if d.textlength(probe, font=font) <= width:
            line = probe
        else:
            text(d, (x, y), line, font, fill)
            y += lh
            line = word
    if line:
        text(d, (x, y), line, font, fill)
        y += lh
    return y


def card(d, box, num, title, lines, tone=TEAL):
    x0, y0, x1, y1 = box
    d.rounded_rectangle(box, radius=14, fill="#f7f9fa", outline="#c8d1d5", width=3)
    d.rounded_rectangle((x0, y0, x1, y0 + 62), radius=14, fill=tone)
    d.rectangle((x0, y0 + 40, x1, y0 + 62), fill=tone)
    d.ellipse((x0 + 14, y0 + 10, x0 + 58, y0 + 54), fill="white", outline=tone, width=3)
    text(d, (x0 + 36, y0 + 32), str(num), F_NUM, tone, anchor="mm")
    text(d, (x0 + 72, y0 + 31), title, F_CARD, "white", anchor="lm")
    y = y0 + 78
    for item in lines:
        if item.startswith("$"):                       # file name / command
            text(d, (x0 + 26, y), item[1:], F_CODE, "#0b4f6c")
            y += 30
        elif item.startswith("!"):                     # small grey note
            y = wrap(d, x0 + 26, y, x1 - x0 - 52, item[1:], F_SMALL, GREY)
        else:                                          # normal bullet
            text(d, (x0 + 22, y), "•", F_BODY, "#c9a227")
            y = wrap(d, x0 + 42, y, x1 - x0 - 66, item, F_BODY)
        y += 6


def arrow(d, p1, p2, colour=TEAL, width=7, head=20):
    d.line([p1, p2], fill=colour, width=width)
    (x1, y1), (x2, y2) = p1, p2
    if abs(x2 - x1) >= abs(y2 - y1):
        s = 1 if x2 > x1 else -1
        d.polygon([(x2, y2), (x2 - s * head, y2 - head * 0.6),
                   (x2 - s * head, y2 + head * 0.6)], fill=colour)
    else:
        s = 1 if y2 > y1 else -1
        d.polygon([(x2, y2), (x2 - head * 0.6, y2 - s * head),
                   (x2 + head * 0.6, y2 - s * head)], fill=colour)


# ---------------------------------------------------------------- real screens
def progmem_bitmap(name):
    """pull a 1024-byte PROGMEM bitmap out of the sketch"""
    src = open(INO, encoding="utf-8").read()
    m = re.search(name + r"\[\d+\]\s*PROGMEM\s*=\s*\{(.*?)\};", src, re.S)
    if not m:
        raise SystemExit("bitmap %s not found in %s" % (name, INO))
    data = bytes(int(v, 0) for v in re.findall(r"0x[0-9a-fA-F]{2}", m.group(1)))
    return data[:1024]


def frame_bitmap(path, index=0):
    with open(path, "rb") as fh:
        fh.seek(index * 1024)
        return fh.read(1024)


def oled_image(data, scale=2, colour="#cfe9f2"):
    """128x64 page layout -> viewable image"""
    on = ImageColor.getrgb(colour)
    im = Image.new("RGB", (128, 64), "#05070a")
    px = im.load()
    for i, byte in enumerate(data):
        page, x = divmod(i, 128)
        for bit in range(8):
            if byte & (1 << bit):
                y = page * 8 + bit
                px[x, y] = on
    return im.resize((128 * scale, 64 * scale), Image.NEAREST)


# ---------------------------------------------------------------- canvas
img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)

text(d, (60, 30), "HOW TO BUILD IT  —  6 steps, from empty desk to a playing picture", F_TITLE)
text(d, (62, 88), "Do them in order.  1-2 happen on the PC, 3-4 need the Uno plugged in, 5-6 are "
                  "the memory card.", F_SUB)
text(d, (62, 118), "The wiring comes first — it is on the other sheet, docs/wiring.png.",
     F_SUB, GREY)

# ---- 3 x 2 grid of cards
CW, CH, DX, DY = 620, 290, 50, 36
GX, GY = 60, 158

boxes = [(GX + c * (CW + DX), GY + r * (CH + DY),
          GX + c * (CW + DX) + CW, GY + r * (CH + DY) + CH)
         for r in range(2) for c in range(3)]

card(d, boxes[0], 1, "INSTALL ARDUINO IDE",
     ["One free program that writes the code into the Uno.",
      "arduino.cc  ->  Software  ->  Downloads",
      "!Take the Windows / Mac / Linux installer, run it, accept every question "
      "it asks (drivers included)."])

card(d, boxes[1], 2, "OPEN THE SKETCH",
     ["$video_player.ino      (the file in this folder)",
      "In the IDE:  File  ->  Open...  and pick that file.",
      "!A window full of code appears. You do not have to understand it, and you "
      "do not have to change anything."])

card(d, boxes[2], 3, "PLUG IN + PICK THE BOARD",
     ["USB cable from the Uno into the PC.",
      "Tools  ->  Board  ->  Arduino AVR Boards  ->  Arduino Uno",
      "Tools  ->  Port  ->  the port that just appeared (COM3, COM4 ...)",
      "!No port in the list? The cable is charge-only or the driver is missing."],
     tone="#1f4e79")

card(d, boxes[3], 4, "CLICK UPLOAD",
     ["The round arrow button  ->  in the top-left corner.",
      "Wait for the green  \"Done uploading.\"  message.",
      "!While it writes, the small LED on the Uno blinks fast. That is normal."],
     tone="#1f4e79")

card(d, boxes[4], 5, "FILL THE SD CARD",
     ["Format it:  FAT32,  32 GB or smaller.",
      "Copy the .bin files into the ROOT of the card — not into a folder.",
      "$E:\\clip1.bin   clip2.bin   clip3.bin",
      "Lazy way: run  tools\\copy_to_sd.py  and type the card letter."],
     tone="#8a5b00")

card(d, boxes[5], 6, "POWER ON AND WATCH",
     ["Push the card into the SD module until it clicks.",
      "Plug in the USB cable (or a 5 V phone charger).",
      "Splash -> the clips play one after another, forever.",
      "The 3 LEDs slowly brighten and fade in a wave."],
     tone="#17803d")

# ---- arrows, snake order 1 -> 2 -> 3 -> 6 -> 5 -> 4
arrow(d, (boxes[0][2] + 5, 303), (boxes[1][0] - 7, 303))
arrow(d, (boxes[1][2] + 5, 303), (boxes[2][0] - 7, 303))
arrow(d, (1540, boxes[2][3] + 5), (1540, boxes[5][1] - 7))
arrow(d, (boxes[5][0] - 5, 631), (boxes[4][2] + 7, 631))
arrow(d, (boxes[4][0] - 5, 631), (boxes[3][2] + 7, 631))

# =====================================================================
# bottom left - the SD card
# =====================================================================
BY = 816
PX0, PX1 = 60, 1010
d.rounded_rectangle((PX0, BY, PX1, H - 40), radius=14, outline="#c8d1d5", width=3)
text(d, (86, BY + 12), "WHAT GOES ON THE SD CARD", f(23, True))
text(d, (86, BY + 44), "Plain FAT32 card, 8.3 file names, no folders:", F_SMALL, GREY)

TREE_X = 118
y = BY + 78
root_y = y
text(d, (TREE_X, y), "SD card root", F_CARD, "#0b4f6c")
text(d, (TREE_X + 168, y + 4), "( E:\\  on a Windows PC )", F_SMALL, GREY)
y += 38

kids = [("clip1.bin", "bouncing ball demo"),
        ("clip2.bin", "scrolling text demo"),
        ("clip3.bin", "pulsing rings demo"),
        ("clip4.bin", "your own video (optional)")]
first_y, last_y = y + 9, y + 9 + (len(kids) - 1) * 34
spine = TREE_X + 14
d.line([(TREE_X + 6, root_y + 10), (spine, root_y + 10)], fill="#a9b4b9", width=2)
d.line([(spine, root_y + 10), (spine, last_y)], fill="#a9b4b9", width=2)
for i, (name, note) in enumerate(kids):
    cy = y + i * 34 + 9
    d.line([(spine, cy), (spine + 26, cy)], fill="#a9b4b9", width=2)
    text(d, (spine + 36, cy - 10), name, F_CODE, "#0b4f6c")
    text(d, (spine + 210, cy - 9), note, F_SMALL, GREY)

y = last_y + 34
text(d, (86, y), "Each file is 1024 bytes per picture.  clip1 -> clip2 -> clip3 -> back to clip1, forever.",
     F_SMALL, GREY)
text(d, (86, y + 26), "A missing number is simply skipped.  No clips at all -> NO VIDEO FILE.",
     F_SMALL, GREY)
text(d, (86, y + 52), "The three demo files are already in this folder: just copy them across.",
     F_SMALL, GREY)

# =====================================================================
# bottom right - what the screen shows (real bitmaps from the sketch)
# =====================================================================
QX0, QX1 = 1040, 2040
d.rounded_rectangle((QX0, BY, QX1, H - 40), radius=14, outline="#c8d1d5", width=3)
text(d, (QX0 + 26, BY + 12), "WHAT THE OLED SHOWS", f(23, True))
text(d, (QX0 + 26, BY + 44), "128 x 64 pixels, black and white, about 12 pictures per second.",
     F_SMALL, GREY)

shots = [
    (progmem_bitmap("MSG_SPLASH"), "1. SPLASH", "shows for ~1 second"),
    (frame_bitmap(CLIP1, 20), "2. THEN THE CLIPS", "loop until you unplug"),
    (progmem_bitmap("MSG_NO_SD"), "3. IF THE CARD IS MISSING", "check CS / MOSI / MISO"),
]
for i, (data, label, sub) in enumerate(shots):
    sx = QX0 + 26 + i * 330
    im = oled_image(data, scale=2)
    img.paste(im, (sx, BY + 78))
    d.rectangle((sx - 1, BY + 77, sx + 256, BY + 206), outline="#8b969b", width=2)
    text(d, (sx, BY + 216), label, F_SMALL, INK)
    text(d, (sx, BY + 240), sub, F_SMALL, GREY)

text(d, (QX0 + 26, BY + 288), "Screen completely dark?  That is wiring, not the card: check SDA->A4, "
                              "SCL->A5, VCC->5V, GND->GND,", F_SMALL, GREY)
text(d, (QX0 + 26, BY + 312), "then run  tools\\i2c_scan\\i2c_scan.ino  — it prints the address "
                              "(normally 0x3C).", F_SMALL, GREY)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
img.save(OUT)
print("wrote", OUT, img.size)
