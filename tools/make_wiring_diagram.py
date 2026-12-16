r"""
make_wiring_diagram.py  -  draws docs/wiring.png, the beginner wiring picture.

    python make_wiring_diagram.py     ->  ..\docs\wiring.png

Everything comes from the constants below, so if a pin ever changes you change it
here and re-run the script.
"""

import os

from PIL import Image, ImageDraw, ImageFont

W, H = 2100, 1500
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "wiring.png")

FONT = r"C:\Windows\Fonts\arial.ttf"
FONTB = r"C:\Windows\Fonts\arialbd.ttf"


def f(size, bold=False):
    return ImageFont.truetype(FONTB if bold else FONT, size)


F_TITLE = f(46, True)
F_SUB = f(24)
F_BOARD = f(27, True)
F_PIN = f(17, True)
F_SMALL = f(19)
F_TINY = f(17)

UNO_FILL = "#0d7680"
MOD_FILL = "#22262b"
SD_FILL = "#1f4e79"
GOLD = "#d4a72c"
INK = "#111111"

# ---------------------------------------------------------------- geometry
PAD_W, PAD_H = 50, 34
PAD_Y = 505
LABEL_Y = 528
LANE_Y0 = 618
LANE_DY = 38

OLED = (90, 240, 520, 520)
UNO = (680, 200, 1520, 520)
SD = (1660, 240, 2040, 520)

X = {
    "OLED_GND": 150, "OLED_VCC": 245, "OLED_SCL": 340, "OLED_SDA": 435,
    "GND": 740, "5V": 815, "A4": 890, "A5": 960,
    "D10": 1080, "D11": 1150, "D12": 1220, "D13": 1290,
    "D3": 1360, "D5": 1430, "D6": 1500,
    "SD_CS": 1700, "SD_SCK": 1760, "SD_MOSI": 1820, "SD_MISO": 1880,
    "SD_GND": 1940, "SD_VCC": 2000,
}

# (number, from-key, to-key, colour)
CABLES = [
    (1, "5V",  "OLED_VCC", "#d90429"),
    (2, "5V",  "SD_VCC",   "#a4161a"),
    (3, "GND", "OLED_GND", "#111111"),
    (4, "GND", "SD_GND",   "#4a4a4a"),
    (5, "A4",  "OLED_SDA", "#1d4ed8"),
    (6, "A5",  "OLED_SCL", "#d97706"),
    (7, "D10", "SD_CS",    "#17803d"),
    (8, "D11", "SD_MOSI",  "#ea580c"),
    (9, "D12", "SD_MISO",  "#7e22ce"),
    (10, "D13", "SD_SCK",  "#8a4b08"),
]


# ---------------------------------------------------------------- helpers
def text(d, xy, s, font, fill=INK, anchor="la"):
    d.text(xy, s, font=font, fill=fill, anchor=anchor)


def ctext(d, cx, y, s, font, fill=INK):
    d.text((cx, y), s, font=font, fill=fill, anchor="ma")


def pad(d, cx, fill=GOLD):
    box = (cx - PAD_W // 2, PAD_Y - PAD_H // 2, cx + PAD_W // 2, PAD_Y + PAD_H // 2)
    d.rounded_rectangle(box, radius=4, fill=fill, outline="#7a5c00", width=2)
    d.ellipse((cx - 5, PAD_Y - 5, cx + 5, PAD_Y + 5), fill="#3a2b00")


def pin_label(d, cx, label):
    """label on a white tag, drawn last so the cable passes 'behind' it"""
    tw = d.textlength(label, font=F_PIN)
    d.rounded_rectangle((cx - tw / 2 - 4, LABEL_Y - 2, cx + tw / 2 + 4, LABEL_Y + 22),
                        radius=4, fill="white")
    ctext(d, cx, LABEL_Y, label, F_PIN)


def board(d, box, fill, title, subtitle=None, sub_dy=34):
    d.rounded_rectangle(box, radius=18, fill=fill, outline="#0b0b0b", width=3)
    x0, y0, x1, y1 = box
    ctext(d, (x0 + x1) // 2, y0 + 18, title, F_BOARD, "white")
    if subtitle:
        ctext(d, (x0 + x1) // 2, y0 + 18 + sub_dy, subtitle, F_TINY, "#d8e6ea")


def cable(d, x1, x2, lane, colour, number):
    y0 = PAD_Y + PAD_H // 2 + 2
    pts = [(x1, y0), (x1, lane), (x2, lane), (x2, y0)]
    d.line(pts, width=14, fill="white", joint="curve")
    d.line(pts, width=7, fill=colour, joint="curve")
    bx = (x1 + x2) // 2
    d.ellipse((bx - 16, lane - 16, bx + 16, lane + 16), fill="white", outline=colour, width=4)
    text(d, (bx, lane), str(number), F_PIN, colour, anchor="mm")


def zigzag(d, x0, x1, y, amp, colour=INK, width=3):
    n = 6
    step = (x1 - x0) / (n + 1)
    pts = [(x0, y)]
    for i in range(n):
        pts.append((x0 + step * (i + 0.5), y - amp if i % 2 == 0 else y + amp))
    pts.append((x1, y))
    d.line(pts, width=width, fill=colour, joint="curve")


def led(d, x, y):
    d.polygon([(x, y - 16), (x, y + 16), (x + 26, y)], fill=INK)
    d.line([(x + 26, y - 18), (x + 26, y + 18)], fill=INK, width=4)
    for dy in (-27, 13):
        d.line([(x + 8, y + dy), (x + 24, y + dy - 10)], fill="#c9a227", width=3)
        d.polygon([(x + 24, y + dy - 10), (x + 15, y + dy - 9), (x + 21, y + dy - 2)],
                  fill="#c9a227")


# ---------------------------------------------------------------- draw
img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)

text(d, (60, 32), "WIRING DIAGRAM  —  Arduino Uno + 0.93\" OLED + SD module + 3 LEDs", F_TITLE)
text(d, (62, 92),
     "Follow the numbers 1 → 10 in the middle, then the 3 LEDs.  Connect by the LABEL printed on "
     "each board — never by position, module pin order varies.", F_SUB)
text(d, (62, 124), "Red = 5 V   •   black/grey = GND   •   the number in the circle tells you which "
                   "wire you are looking at.", F_SUB)

# ---- boards
board(d, OLED, MOD_FILL, "0.93\" OLED  (SSD1306, I2C)",
      "4 pins, address 0x3C")
d.rounded_rectangle((130, 330, 480, 460), radius=10, fill="#05070a", outline="#6f7a80", width=3)
ctext(d, 305, 355, "128 x 64 pixels", F_TINY, "#7fd1e0")
ctext(d, 305, 388, "1 bit  (black / white)", F_TINY, "#7fd1e0")
ctext(d, 305, 421, "I2C: SDA + SCL", F_TINY, "#7fd1e0")

board(d, UNO, UNO_FILL, "ARDUINO UNO",
      "USB cable on the LEFT  •  analog + power on the LEFT  •  digital on the RIGHT")
d.rounded_rectangle((700, 296, 792, 404), radius=6, fill="#c8ccce", outline="#333", width=2)
ctext(d, 746, 330, "USB", F_PIN, "#222")
ctext(d, 746, 352, "cable", F_TINY, "#222")
ctext(d, 746, 374, "→ PC", F_TINY, "#222")
d.line([(700, 470), (1000, 470)], fill="#8fc3cc", width=3)
ctext(d, 850, 440, "ANALOG / POWER", F_TINY, "#cfe9ee")
d.line([(1040, 470), (1540, 470)], fill="#8fc3cc", width=3)
ctext(d, 1290, 440, "DIGITAL  (PWM ~ = LED pins)", F_TINY, "#cfe9ee")

board(d, SD, SD_FILL, "SD CARD MODULE  (SPI)",
      "has its own 3.3 V regulator  ->  feed it 5 V")
d.rounded_rectangle((1780, 340, 2000, 430), radius=6, fill="#0d2340", outline="#7fb2e5", width=3)
ctext(d, 1890, 358, "microSD", F_TINY, "#bcd9f7")
ctext(d, 1890, 384, "insert card", F_TINY, "#bcd9f7")
ctext(d, 1890, 406, "click in", F_TINY, "#bcd9f7")

# ---- pads
for cx in (X["OLED_GND"], X["OLED_VCC"], X["OLED_SCL"], X["OLED_SDA"]):
    pad(d, cx)
for cx in (X["GND"], X["5V"], X["A4"], X["A5"]):
    pad(d, cx)
for cx in (X["D10"], X["D11"], X["D12"], X["D13"], X["D3"], X["D5"], X["D6"]):
    pad(d, cx)
for cx in (X["SD_CS"], X["SD_SCK"], X["SD_MOSI"], X["SD_MISO"], X["SD_GND"], X["SD_VCC"]):
    pad(d, cx)

# ---- cables (deepest lane first, so the nearest ones look on top)
for num, a, b, colour in sorted(CABLES, key=lambda c: -c[0]):
    cable(d, X[a], X[b], LANE_Y0 + (num - 1) * LANE_DY, colour, num)

# junction dots where two cables leave the same Uno pin
for cx in (X["5V"], X["GND"]):
    d.ellipse((cx - 9, PAD_Y + 15, cx + 9, PAD_Y + 33), fill=GOLD, outline="#5a4300", width=2)

# ---- pad labels on top
for cx, lab in [(X["OLED_GND"], "GND"), (X["OLED_VCC"], "VCC"),
                (X["OLED_SCL"], "SCL"), (X["OLED_SDA"], "SDA"),
                (X["GND"], "GND"), (X["5V"], "5V"), (X["A4"], "A4"), (X["A5"], "A5"),
                (X["D10"], "D10"), (X["D11"], "D11"), (X["D12"], "D12"), (X["D13"], "D13"),
                (X["D3"], "D3~"), (X["D5"], "D5~"), (X["D6"], "D6~"),
                (X["SD_CS"], "CS"), (X["SD_SCK"], "SCK"), (X["SD_MOSI"], "MOSI"),
                (X["SD_MISO"], "MISO"), (X["SD_GND"], "GND"), (X["SD_VCC"], "5V")]:
    pin_label(d, cx, lab)

# =====================================================================
# panel B - 3 LEDs
# =====================================================================
BY = 1000
d.rounded_rectangle((80, BY, 1010, 1460), radius=16, outline="#b9c2c7", width=3)
text(d, (110, BY + 12), "3 LEDs  —  the “slow glow”", f(25, True))
text(d, (110, BY + 46), "220 Ω in series with each LED.  Long leg (+) to the resistor,", F_TINY)
text(d, (110, BY + 68), "short leg (−) straight to GND.", F_TINY)

rows = [("D3", 1128), ("D5", 1216), ("D6", 1304)]
BUS_X = 690
for name, y in rows:
    d.rounded_rectangle((110, y - 22, 200, y + 22), radius=6, fill=GOLD, outline="#7a5c00", width=2)
    text(d, (155, y), name, F_PIN, INK, anchor="mm")
    d.line([(200, y), (275, y)], fill=INK, width=4)
    zigzag(d, 275, 415, y, 14)
    tw = d.textlength("220 Ω", font=F_PIN)
    d.rectangle((345 - tw / 2 - 3, y - 40, 345 + tw / 2 + 3, y - 18), fill="white")
    text(d, (345, y - 38), "220 Ω", F_PIN, INK)
    d.line([(415, y), (470, y)], fill=INK, width=4)
    led(d, 470, y)
    d.line([(496, y), (BUS_X, y)], fill=INK, width=4)
    d.ellipse((BUS_X - 6, y - 6, BUS_X + 6, y + 6), fill=INK)

d.line([(BUS_X, 1128), (BUS_X, 1370)], fill=INK, width=4)
d.line([(BUS_X, 1370), (790, 1370)], fill=INK, width=4)
d.rounded_rectangle((790, 1348, 880, 1392), radius=6, fill="#111111", outline="#000", width=2)
text(d, (835, 1370), "GND", F_PIN, "white", anchor="mm")

text(d, (110, 1400), "The three gold pads on the left go to D3, D5, D6 on the Uno (PWM pins).",
     F_TINY)
text(d, (110, 1424), "All three LEDs share one GND — any Uno GND pin is fine.", F_TINY)

# =====================================================================
# panel C - checklist
# =====================================================================
d.rounded_rectangle((1040, BY, 2030, 1460), radius=16, outline="#b9c2c7", width=3)
text(d, (1070, BY + 12), "CHECK BEFORE YOU POWER ON", f(25, True))
items = [
    "OLED  SDA → A4     SCL → A5      (swapped = black screen)",
    "SD    MOSI → D11   MISO → D12    ← the #1 mistake",
    "SD    CS → D10     SCK → D13",
    "OLED  VCC → 5V     GND → GND",
    "SD    VCC → 5V     GND → GND",
    "LEDs  220 Ω each, long leg to the pin, short leg to GND",
    "Card  FAT32, ≤ 32 GB, clip1.bin … in the ROOT (no folder)",
    "No wire on D0 / D1 (USB) — otherwise uploading fails",
]
y = BY + 52
for i, line in enumerate(items, 1):
    d.ellipse((1070, y + 2, 1096, y + 28), outline="#0d7680", width=3)
    text(d, (1083, y + 15), str(i), F_PIN, "#0d7680", anchor="mm")
    text(d, (1110, y + 3), line, F_TINY)
    y += 34

d.line([(1070, y + 8), (2000, y + 8)], fill="#cfd6da", width=2)
text(d, (1070, y + 18), "IF IT DOES NOT WORK", f(21, True))
text(d, (1070, y + 50), "•  Screen stays black  →  upload tools/i2c_scan.ino, it prints the address",
     F_TINY)
text(d, (1094, y + 72), "(normally 0x3C) — if it says 0x3D set OLED_ADDR = 0x3D", F_TINY, "#666")
text(d, (1070, y + 98), "•  Picture torn or flickers  →  set I2C_HZ = 100000 and shorten the wires",
     F_TINY)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
img.save(OUT)
print("wrote", OUT, img.size)
