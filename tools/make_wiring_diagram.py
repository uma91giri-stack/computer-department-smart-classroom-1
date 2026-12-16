r"""
make_wiring_diagram.py  -  draws docs/wiring.png, the beginner wiring picture.

    python make_wiring_diagram.py     ->  ..\docs\wiring.png

The Arduino Uno is drawn as the real board (top view): teal PCB, USB socket,
barrel jack, reset button, ATmega328P, crystal, regulator, ICSP and the two
header rows with every pin in its true place.  The three little screens are the
real bitmaps out of video_player.ino.

Everything comes from the constants in this file, so if a pin ever changes you
change it here and re-run the script.
"""

import os
import re

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "docs", "wiring.png")
INO = os.path.join(HERE, "..", "video_player.ino")

FONT = r"C:\Windows\Fonts\arial.ttf"
FONTB = r"C:\Windows\Fonts\arialbd.ttf"


def f(size, bold=False):
    return ImageFont.truetype(FONTB if bold else FONT, size)


F_TITLE = f(46, True)
F_SUB = f(23)
F_GROUP = f(20, True)
F_PIN = f(16, True)
F_TINY = f(16)
F_BODY = f(19)
F_BADGE = f(19, True)
F_SILK = f(18, True)
F_SILK_BIG = f(34, True)
F_SILK_TINY = f(13)
F_BOT = f(14, True)

W, H = 2400, 2000

# ---------------------------------------------------------------- palette
INK = "#111111"
GREY = "#5a6469"
PCB = "#00979D"
PCB_EDGE = "#00727a"
PCB_LIGHT = "#11a8ae"
SILK = "#eaf7f7"
SILK_DIM = "#bfe3e4"
GOLD = "#d4a72c"
GOLD_DARK = "#7a5c00"
PLASTIC = "#1b1b1b"
SILVER = "#c9ced1"
SILVER_DARK = "#8d969b"
WHITE = "#ffffff"

C_RED = "#d90429"
C_DARKRED = "#9d0208"
C_BLACK = "#222222"
C_GREY = "#5f6a70"
C_BLUE = "#1d4ed8"
C_AMBER = "#c2740a"
C_GREEN = "#17803d"
C_ORANGE = "#e2570b"
C_PURPLE = "#7e22ce"
C_BROWN = "#8a4b08"

# ---------------------------------------------------------------- geometry
UX0, UY0, UX1, UY1 = 680, 660, 1920, 1590     # Arduino Uno board
PAD = 44                                       # pin pitch
TOP_PAD_Y = UY0 + 27                           # pads of the top header row
BOT_PAD_Y = UY1 - 27                           # pads of the bottom header row

TOP_A = [("SCL", 1030), ("SDA", 1074), ("AREF", 1118), ("GND", 1162),
         ("D13", 1206), ("D12", 1250), ("D11", 1294), ("D10", 1338),
         ("D9", 1382), ("D8", 1426)]
TOP_B = [("D7", 1500), ("D6", 1544), ("D5", 1588), ("D4", 1632),
         ("D3", 1676), ("D2", 1720), ("D1", 1764), ("D0", 1808)]
BOT_PWR = [("IOREF", 740), ("RESET", 790), ("3V3", 840), ("5V", 890),
           ("GND", 940), ("GND", 990), ("VIN", 1040)]
BOT_ANA = [("A0", 1560), ("A1", 1610), ("A2", 1660), ("A3", 1710),
           ("A4", 1760), ("A5", 1810)]

PWM_PINS = {"D3", "D5", "D6", "D9", "D10", "D11"}

# ---------------------------------------------------------------- modules
SD_X0, SD_Y0, SD_X1, SD_Y1 = 1130, 190, 1770, 470
SD_PINS = [("VCC", 1210), ("GND", 1300), ("SCK", 1390), ("MISO", 1480),
           ("MOSI", 1570), ("CS", 1660)]
SD_PAD_Y = SD_Y1 - 24             # pads sit just inside the bottom edge

OL_X0, OL_Y0, OL_X1, OL_Y1 = 1330, 1730, 1930, 1975
OL_PINS = [("VCC", 1400), ("GND", 1520), ("SDA", 1620), ("SCL", 1740)]
OL_PAD_Y = OL_Y0 + 46             # pads sit just inside the top edge

# (number, colour, from (x, y), to (x, y), corner list, label)
# Each cable is an orthogonal polyline: a -> corners -> b.
CABLES = [
    (1, C_RED,     (890, BOT_PAD_Y),  (1400, OL_PAD_Y),
     [(890, 1656), (1400, 1656)], "5V  ->  OLED VCC"),
    (2, C_BLACK,   (940, BOT_PAD_Y),  (1520, OL_PAD_Y),
     [(940, 1638), (1520, 1638)], "GND ->  OLED GND"),
    (3, C_BLUE,    (1760, BOT_PAD_Y), (1620, OL_PAD_Y),
     [(1760, 1602), (1620, 1602)], "A4  ->  OLED SDA"),
    (4, C_AMBER,   (1810, BOT_PAD_Y), (1740, OL_PAD_Y),
     [(1810, 1620), (1740, 1620)], "A5  ->  OLED SCL"),
    (5, C_DARKRED, (890, BOT_PAD_Y),  (1210, SD_PAD_Y),
     [(890, 1712), (652, 1712), (652, 486), (1210, 486)], "5V  ->  SD   VCC"),
    (6, C_GREY,    (1162, TOP_PAD_Y), (1300, SD_PAD_Y),
     [(1162, 520), (1300, 520)], "GND ->  SD   GND"),
    (7, C_GREEN,   (1338, TOP_PAD_Y), (1660, SD_PAD_Y),
     [(1338, 600), (1660, 600)], "D10 ->  SD   CS"),
    (8, C_ORANGE,  (1294, TOP_PAD_Y), (1570, SD_PAD_Y),
     [(1294, 580), (1570, 580)], "D11 ->  SD   MOSI"),
    (9, C_PURPLE,  (1250, TOP_PAD_Y), (1480, SD_PAD_Y),
     [(1250, 560), (1480, 560)], "D12 ->  SD   MISO"),
    (10, C_BROWN,  (1206, TOP_PAD_Y), (1390, SD_PAD_Y),
     [(1206, 540), (1390, 540)], "D13 ->  SD   SCK"),
]

# ---------------------------------------------------------------- helpers
def text(d, xy, s, font, fill=INK, anchor="la"):
    d.text(xy, s, font=font, fill=fill, anchor=anchor)


def ctext(d, cx, y, s, font, fill=INK):
    d.text((cx, y), s, font=font, fill=fill, anchor="ma")


def rtext(img, cx, cy, s, font, fill, angle=90):
    tmp = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    box = ImageDraw.Draw(tmp).textbbox((0, 0), s, font=font)
    w, h = int(box[2] - box[0]) + 4, int(box[3] - box[1]) + 4
    tmp = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(tmp).text((2 - box[0], 2 - box[1]), s, font=font, fill=fill)
    tmp = tmp.rotate(angle, expand=True)
    img.paste(tmp, (int(cx - tmp.width / 2), int(cy - tmp.height / 2)), tmp)


PADS = []


def pin_pad(d, cx, cy, w=24, h=24, hole=5, fill=GOLD, edge=GOLD_DARK, record=True):
    if record:
        PADS.append((cx, cy, w, h, hole, fill, edge))
    d.rounded_rectangle((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2),
                        radius=3, fill=fill, outline=edge, width=2)
    d.ellipse((cx - hole, cy - hole, cx + hole, cy + hole), fill="#2a2a2a")


def header(d, pins, pad_y, label_y, pwm=False, font=None):
    """black pin strip + gold pads + white silkscreen labels"""
    x0, x1 = pins[0][1] - 26, pins[-1][1] + 26
    d.rounded_rectangle((x0, pad_y - 21, x1, pad_y + 21), radius=7, fill=PLASTIC)
    for name, x in pins:
        pin_pad(d, x, pad_y)
        ctext(d, x, label_y, name, font or F_PIN, SILK)
        if pwm and name in PWM_PINS:
            ctext(d, x, label_y - 20, "~", F_TINY, "#ffe9a8")


def badge(d, cx, cy, n, colour, r=15, font=None):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=colour, outline=WHITE, width=3)
    d.text((cx, cy), str(n), font=font or F_BADGE, fill=WHITE, anchor="mm")


def cable(d, pts, colour, number):
    """orthogonal jumper with a white halo, end labels and a middle number"""
    d.line(pts, width=17, fill=WHITE, joint="curve")
    d.line(pts, width=8, fill=colour, joint="curve")
    # small numbered tag near each end, so a wire can be traced from either side
    def tag(p, q):
        dx = q[0] - p[0]
        dy = q[1] - p[1]
        L = max(abs(dx), abs(dy)) or 1
        off = min(38, L / 2)
        return (p[0] + dx / L * off, p[1] + dy / L * off)

    for a, b in ((pts[0], pts[1]), (pts[-1], pts[-2])):
        px, py = tag(a, b)
        d.ellipse((px - 12, py - 12, px + 12, py + 12), fill=colour, outline=WHITE, width=2)
        d.text((px, py), str(number), font=F_SILK_TINY, fill=WHITE, anchor="mm")

    # number badge in the middle of the longest straight piece
    best, seg = -1, (pts[0], pts[1])
    for a, b in zip(pts, pts[1:]):
        L = abs(b[0] - a[0]) + abs(b[1] - a[1])
        if L > best:
            best, seg = L, (a, b)
    cx = (seg[0][0] + seg[1][0]) / 2
    cy = (seg[0][1] + seg[1][1]) / 2
    badge(d, cx, cy, number, colour)


def zigzag(d, x0, x1, y, amp, colour=INK, width=3):
    n = 6
    step = (x1 - x0) / (n + 1)
    pts = [(x0, y)]
    for i in range(n):
        pts.append((x0 + step * (i + 0.5), y - amp if i % 2 == 0 else y + amp))
    pts.append((x1, y))
    d.line(pts, width=width, fill=colour, joint="curve")


def led(d, x, y, colour="#e8c33a"):
    d.polygon([(x, y - 17), (x, y + 17), (x + 28, y)], fill=colour, outline=INK)
    d.line([(x + 28, y - 19), (x + 28, y + 19)], fill=INK, width=4)
    for dy in (-28, 14):
        d.line([(x + 10, y + dy), (x + 26, y + dy - 11)], fill=GOLD, width=3)
        d.polygon([(x + 26, y + dy - 11), (x + 16, y + dy - 10), (x + 22, y + dy - 2)],
                  fill=GOLD)


# ---------------------------------------------------------------- the Uno
def uno(img, d):
    d.rounded_rectangle((UX0 + 9, UY0 + 12, UX1 + 9, UY1 + 12), radius=26, fill="#dae0e2")
    d.rounded_rectangle((UX0, UY0, UX1, UY1), radius=24, fill=PCB, outline=PCB_EDGE, width=3)
    d.rounded_rectangle((UX0 + 7, UY0 + 7, UX1 - 7, UY1 - 7), radius=19,
                        outline=PCB_LIGHT, width=2)

    # mounting holes (top corners - the bottom ones sit under the headers anyway)
    for hx, hy in ((UX0 + 40, UY0 + 40), (UX1 - 40, UY0 + 40)):
        d.ellipse((hx - 16, hy - 16, hx + 16, hy + 16), fill=PCB_EDGE,
                  outline=SILVER_DARK, width=2)
        d.ellipse((hx - 11, hy - 11, hx + 11, hy + 11), fill="#eef1f2", outline=SILVER_DARK, width=2)

    # ---- USB socket (top left)
    ux, uy = UX0 + 26, UY0 + 78
    d.rounded_rectangle((ux, uy, ux + 116, uy + 150), radius=6, fill=SILVER,
                        outline=SILVER_DARK, width=3)
    d.rectangle((ux + 14, uy + 16, ux + 102, uy + 134), fill="#8f979c")
    d.rounded_rectangle((ux + 22, uy + 24, ux + 94, uy + 126), radius=4, fill="#3a3f43")
    rtext(img, ux + 58, uy + 75, "USB to the PC", F_SILK_TINY, WHITE)

    # ---- barrel jack (bottom left)
    jx, jy = UX0 + 26, UY1 - 232
    d.rounded_rectangle((jx, jy, jx + 150, jy + 150), radius=8, fill=PLASTIC, outline="#000", width=2)
    d.ellipse((jx + 18, jy + 40, jx + 118, jy + 140), fill="#2c2c2c", outline="#000", width=2)
    d.ellipse((jx + 48, jy + 70, jx + 88, jy + 110), fill="#111111")

    # ---- reset button
    rx, ry = UX0 + 168, UY0 + 96
    d.rounded_rectangle((rx, ry, rx + 62, ry + 62), radius=5, fill=SILVER, outline=SILVER_DARK, width=2)
    d.ellipse((rx + 12, ry + 12, rx + 50, ry + 50), fill="#b8bec2", outline="#7e868b", width=2)
    ctext(d, rx + 31, ry + 74, "RESET", F_SILK_TINY, SILK)

    # ---- ATmega328P (DIP-28, long axis vertical)
    cx0, cy0, cx1, cy1 = 1530, 900, 1660, 1290
    d.rounded_rectangle((cx0 + 6, cy0 + 8, cx1 + 6, cy1 + 8), radius=8, fill="#0b2b2d")
    d.rounded_rectangle((cx0, cy0, cx1, cy1), radius=8, fill="#22252a", outline="#0a0a0a", width=3)
    d.pieslice((cx0 + 34, cy0 - 15, cx0 + 96, cy0 + 47), 0, 180, fill=PCB, outline=PCB)
    for i in range(14):
        py = cy0 + 16 + i * 27
        d.rectangle((cx0 - 13, py, cx0 + 2, py + 9), fill=SILVER, outline=SILVER_DARK)
        d.rectangle((cx1 - 2, py, cx1 + 13, py + 9), fill=SILVER, outline=SILVER_DARK)
    rtext(img, (cx0 + cx1) // 2, (cy0 + cy1) // 2, "ATmega328P", F_SILK, "#d9dde0")
    ctext(d, (cx0 + cx1) // 2, cy1 + 12, "the brain", F_SILK_TINY, SILK)

    # ---- crystal + its two capacitors
    d.ellipse((1372, 1318, 1470, 1372), fill=SILVER, outline=SILVER_DARK, width=3)
    ctext(d, 1421, 1340, "16 MHz", F_SILK_TINY, "#333333")
    for x in (1330, 1482):
        d.rounded_rectangle((x, 1305, x + 34, 1372), radius=3, fill="#2b6f8a",
                            outline="#123c4d", width=2)
        ctext(d, x + 17, 1376, "22pF", F_SILK_TINY, SILK)

    # ---- voltage regulator + electrolytic capacitor (next to the power header)
    d.rounded_rectangle((980, 1320, 1042, 1418), radius=4, fill="#22252a", outline="#0a0a0a", width=2)
    d.rectangle((986, 1320, 1036, 1338), fill=SILVER, outline=SILVER_DARK)
    ctext(d, 1011, 1424, "5V regulator", F_SILK_TINY, SILK)
    d.ellipse((1072, 1326, 1148, 1402), fill="#2f3a44", outline="#141b21", width=3)
    d.arc((1084, 1338, 1136, 1390), 300, 240, fill=SILVER, width=5)
    ctext(d, 1110, 1408, "100uF", F_SILK_TINY, SILK)

    # ---- two ICSP headers (2 x 3)
    for ox, oy in ((1730, 1040), (1576, 770)):
        d.rounded_rectangle((ox - 8, oy - 8, ox + 68, oy + 52), radius=5, fill=PLASTIC)
        for r in range(2):
            for c in range(3):
                pin_pad(d, ox + c * 30, oy + r * 30, 20, 20, 4)
        ctext(d, ox + 30, oy + 60, "ICSP", F_SILK_TINY, SILK)

    # ---- ON / L / TX / RX leds
    for i, name in enumerate(("ON", "L", "TX", "RX")):
        lx = UX0 + 190 + i * 62
        d.rounded_rectangle((lx, UY0 + 236, lx + 30, UY0 + 266), radius=3,
                            fill="#e8c33a" if name in ("ON", "L") else "#c9ced1",
                            outline="#8b6b00", width=2)
        ctext(d, lx + 15, UY0 + 270, name, F_SILK_TINY, SILK)

    # ---- big silkscreen logo
    text(d, (UX0 + 64, 1150), "ARDUINO", F_SILK_BIG, SILK)
    text(d, (UX0 + 70, 1196), "UNO", f(26, True), SILK)
    text(d, (UX0 + 66, 1232), "R3  ·  ATmega328P  ·  16 MHz  ·  5 V", F_SILK_TINY, SILK_DIM)

    # ---- the two header rows
    header(d, TOP_A, TOP_PAD_Y, TOP_PAD_Y + 52, pwm=True)
    header(d, TOP_B, TOP_PAD_Y, TOP_PAD_Y + 52, pwm=True)
    header(d, BOT_PWR, BOT_PAD_Y, BOT_PAD_Y - 56, font=F_BOT)
    header(d, BOT_ANA, BOT_PAD_Y, BOT_PAD_Y - 56, font=F_BOT)

    ctext(d, 1228, 790, "DIGITAL  (  ~  = PWM, can fade an LED  )", F_GROUP, SILK)
    ctext(d, 930, 1452, "POWER", F_GROUP, SILK)
    ctext(d, 1690, 1470, "ANALOG IN", F_GROUP, SILK)
    ctext(d, 780, UY1 - 258, "9-12 V DC", F_SILK_TINY, SILK)


def module_card(d, box, title, sub=None, tone=PLASTIC):
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0 + 7, y0 + 9, x1 + 7, y1 + 9), radius=12, fill="#dae0e2")
    d.rounded_rectangle(box, radius=12, fill=tone, outline="#0b0b0b", width=3)
    ctext(d, (x0 + x1) // 2, y0 + 12, title, F_GROUP, WHITE)
    if sub:
        ctext(d, (x0 + x1) // 2, y0 + 38, sub, F_TINY, "#cfd6d8")


# ---------------------------------------------------------------- SD module
def sd_module(d):
    module_card(d, (SD_X0, SD_Y0, SD_X1, SD_Y1), "SD CARD MODULE   (SPI)",
                "on-board 3.3 V regulator  ->  feed it 5 V")
    # microSD socket
    d.rounded_rectangle((1170, 250, 1410, 390), radius=6, fill=SILVER,
                        outline=SILVER_DARK, width=3)
    d.rounded_rectangle((1186, 266, 1394, 374), radius=4, fill="#3d444a")
    d.rounded_rectangle((1200, 286, 1380, 330), radius=3, fill="#0d2340",
                        outline="#7fb2e5", width=2)
    ctext(d, 1290, 298, "microSD card", F_SILK_TINY, "#bcd9f7")
    ctext(d, 1290, 344, "click it in", F_SILK_TINY, "#9fb0bd")
    # level shifter + regulator chips
    d.rounded_rectangle((1450, 262, 1530, 330), radius=4, fill="#22252a", outline="#000", width=2)
    ctext(d, 1490, 336, "level shifter", F_SILK_TINY, "#cfd6d8")
    d.rounded_rectangle((1580, 262, 1640, 330), radius=4, fill="#22252a", outline="#000", width=2)
    ctext(d, 1610, 336, "3.3 V", F_SILK_TINY, "#cfd6d8")
    # pin strip on the bottom edge
    d.rounded_rectangle((SD_PINS[0][1] - 26, SD_PAD_Y - 46, SD_PINS[-1][1] + 26, SD_PAD_Y + 22),
                        radius=7, fill=PLASTIC)


# ---------------------------------------------------------------- OLED module
def progmem_bitmap(name):
    try:
        src = open(INO, encoding="utf-8").read()
        m = re.search(name + r"\[\d+\]\s*PROGMEM\s*=\s*\{(.*?)\};", src, re.S)
        data = bytes(int(v, 0) for v in re.findall(r"0x[0-9a-fA-F]{2}", m.group(1)))
        return data[:1024] or None
    except Exception:
        return None


def oled_module(img, d):
    module_card(d, (OL_X0, OL_Y0, OL_X1, OL_Y1), "", tone="#1b1f24")
    d.rounded_rectangle((OL_X0 + 4, OL_Y0 + 4, OL_X1 - 4, OL_Y1 - 4), radius=9,
                        outline="#3a4147", width=2)
    # pin strip on the top edge
    d.rounded_rectangle((OL_PINS[0][1] - 26, OL_PAD_Y - 32, OL_PINS[-1][1] + 26, OL_PAD_Y + 30),
                        radius=7, fill=PLASTIC)

    # glass with the real splash screen
    gx0, gy0, gx1, gy1 = 1494, 1820, 1766, 1956
    d.rounded_rectangle((gx0 - 8, gy0 - 8, gx1 + 8, gy1 + 8), radius=6, fill="#0a0d10",
                        outline="#4a5257", width=2)
    d.rectangle((gx0, gy0, gx1, gy1), fill="#05070a")

    data = progmem_bitmap("MSG_SPLASH")
    if data:
        im = Image.new("RGB", (128, 64), (5, 7, 10))
        px = im.load()
        on = (207, 233, 242)
        for i, byte in enumerate(data):
            page, x = divmod(i, 128)
            for bit in range(8):
                if byte & (1 << bit):
                    px[x, page * 8 + bit] = on
        img.paste(im.resize((gx1 - gx0, gy1 - gy0), Image.NEAREST), (gx0, gy0))

    rtext(img, OL_X0 + 30, (gy0 + gy1) // 2, '0.93" OLED · SSD1306', F_SILK_TINY, "#9aa4aa")
    rtext(img, OL_X1 - 30, (gy0 + gy1) // 2, "I2C · address 0x3C", F_SILK_TINY, "#9aa4aa")


def draw_pin_labels(d):
    """module pin names - drawn last so no wire can hide them"""
    for name, x in SD_PINS:
        ctext(d, x, SD_PAD_Y - 40, name, F_PIN, WHITE)
    for name, x in OL_PINS:
        ctext(d, x, OL_PAD_Y + 16, name, F_PIN, WHITE)


# ---------------------------------------------------------------- panels
def wrap(d, x, y, width, s, font, fill=INK, lh=None):
    lh = lh or int(font.size * 1.45)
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


def check_panel(d):
    x0, y0, x1, y1 = 60, 660, 620, 1560
    d.rounded_rectangle((x0, y0, x1, y1), radius=14, outline="#b9c2c7", width=3)
    text(d, (x0 + 24, y0 + 16), "CHECK BEFORE YOU POWER ON", f(22, True))
    items = [
        "OLED  SDA->A4   SCL->A5      (swapped = black screen)",
        "SD    MOSI -> D11    MISO -> D12      <- the #1 mistake",
        "SD    CS -> D10      SCK -> D13",
        "OLED  VCC -> 5V      GND -> GND",
        "SD    VCC -> 5V      GND -> GND",
        "LEDs  220 ohm each, long leg to the pin, short leg to GND",
        "Card  FAT32, 32 GB or less, clip1.bin ... in the ROOT",
        "Nothing on D0 / D1 - uploading fails",
    ]
    y = y0 + 60
    for i, line in enumerate(items, 1):
        d.ellipse((x0 + 24, y + 2, x0 + 52, y + 30), outline="#0d7680", width=3)
        text(d, (x0 + 38, y + 16), str(i), F_PIN, "#0d7680", anchor="mm")
        y = wrap(d, x0 + 64, y + 5, x1 - x0 - 88, line, F_TINY) + 12

    d.line([(x0 + 24, y + 6), (x1 - 24, y + 6)], fill="#cfd6da", width=2)
    text(d, (x0 + 24, y + 16), "IF IT DOES NOT WORK", f(20, True))
    tips = [
        ("black screen", "run i2c_scan, it prints the address (0x3C)"),
        ("torn / flickers", "set I2C_HZ = 100000, shorten the wires"),
        ("NO SD CARD", "check CS, MOSI, MISO - is the card FAT32 ?"),
        ("one LED dead", "turn that LED around, check the resistor"),
    ]
    y += 44
    for head, tail in tips:
        text(d, (x0 + 26, y), head + ":", F_TINY, INK)
        y = wrap(d, x0 + 26, y + 21, x1 - x0 - 52, "> " + tail, F_TINY, GREY, lh=20) + 6

    # ---- what each pin is actually for
    y += 8
    d.line([(x0 + 24, y), (x1 - 24, y)], fill="#cfd6da", width=2)
    text(d, (x0 + 24, y + 14), "WHAT EACH PIN IS FOR", f(20, True))
    pins = [
        ("5V / GND", "power for the screen and the card"),
        ("A4 / A5", "the 2 I2C wires that drive the screen"),
        ("D10", "SD chip select - it wakes the card up"),
        ("D11", "SPI data going out to the card (MOSI)"),
        ("D12", "SPI data coming back (MISO)"),
        ("D13", "SPI clock, the heartbeat of that bus"),
        ("D3 D5 D6", "the 3 LEDs - PWM is what makes them fade"),
    ]
    y += 44
    for name, what in pins:
        text(d, (x0 + 26, y), name, F_TINY, "#0d7680")
        y = wrap(d, x0 + 132, y, x1 - x0 - 158, what, F_TINY, GREY, lh=20) + 5


def wire_panel(d):
    x0, y0, x1, y1 = 1970, 660, 2350, 1560
    d.rounded_rectangle((x0, y0, x1, y1), radius=14, outline="#b9c2c7", width=3)
    text(d, (x0 + 22, y0 + 16), "THE 10 WIRES", f(22, True))
    y = y0 + 58
    for num, colour, _a, _b, _c, label in CABLES:
        badge(d, x0 + 40, y + 11, num, colour, r=14, font=F_PIN)
        d.line([(x0 + 62, y + 11), (x0 + 122, y + 11)], fill=colour, width=7)
        text(d, (x0 + 132, y + 2), label, F_TINY, INK)
        y += 44
    y += 12
    d.line([(x0 + 22, y), (x1 - 22, y)], fill="#cfd6da", width=2)
    y = wrap(d, x0 + 22, y + 14, x1 - x0 - 44,
             "The colour is only there to make the picture readable - any jumper "
             "wire works, just keep track of which one is which.", F_TINY, GREY)
    y = wrap(d, x0 + 22, y + 10, x1 - x0 - 44,
             "The two 5 V wires and the two GND wires come from the SAME pin: "
             "a 5 V pin happily feeds the OLED and the SD module at once.", F_TINY, GREY)

    y += 8
    d.line([(x0 + 22, y), (x1 - 22, y)], fill="#cfd6da", width=2)
    text(d, (x0 + 22, y + 14), "HOW TO PLUG THEM IN", f(20, True))
    y += 42
    for line in (
        "Socket end -> onto the Uno header pin.",
        "Pin end -> into the module header.",
        "Wire it all up with the USB cable pulled out.",
        "Long wires next to the screen = torn picture.",
        "Never use D0 or D1 - they are the USB link.",
    ):
        text(d, (x0 + 26, y), "-", F_TINY, "#0d7680")
        y = wrap(d, x0 + 40, y, x1 - x0 - 66, line, F_TINY, GREY, lh=20) + 7


def led_panel(d):
    x0, y0, x1, y1 = 60, 1730, 1300, 1975
    d.rounded_rectangle((x0, y0, x1, y1), radius=14, outline="#b9c2c7", width=3)
    text(d, (x0 + 26, y0 + 12), '3 LEDs  -  the "slow glow"', f(21, True))

    rows = [("D3", 1800), ("D5", 1856), ("D6", 1912)]
    bus_x = 980
    for name, y in rows:
        d.rounded_rectangle((90, y - 19, 180, y + 19), radius=6, fill=GOLD,
                            outline=GOLD_DARK, width=2)
        text(d, (135, y), name, F_PIN, INK, anchor="mm")
        d.line([(180, y), (250, y)], fill=INK, width=4)
        zigzag(d, 250, 390, y, 13)
        tw = d.textlength("220 ohm", font=F_PIN)
        d.rectangle((320 - tw / 2 - 4, y - 40, 320 + tw / 2 + 4, y - 18), fill="white")
        text(d, (320, y - 38), "220 ohm", F_PIN, INK)
        d.line([(390, y), (432, y)], fill=INK, width=4)
        led(d, 432, y)
        d.line([(460, y), (bus_x, y)], fill=INK, width=4)
        d.ellipse((bus_x - 6, y - 6, bus_x + 6, y + 6), fill=INK)

    d.line([(bus_x, 1800), (bus_x, 1912)], fill=INK, width=4)
    d.line([(bus_x, 1912), (1012, 1912)], fill=INK, width=4)
    d.rounded_rectangle((1012, 1892, 1112, 1932), radius=6, fill=INK)
    text(d, (1062, 1912), "GND", F_PIN, WHITE, anchor="mm")

    wrap(d, 1150, 1760, 140,
         "long leg (+) to the resistor, short leg (-) to GND", F_TINY, GREY, lh=22)
    wrap(d, 1150, 1870, 140, "all three share one GND", F_TINY, GREY, lh=22)
    text(d, (x0 + 26, 1950),
         "These three pads go to D3, D5, D6 on the Uno - the pins marked ~ (PWM).",
         F_TINY, GREY)


# ---------------------------------------------------------------- drawing
img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)

text(d, (58, 24), 'WIRING DIAGRAM  -  Arduino Uno  +  0.93" OLED  +  SD module  +  3 LEDs',
     F_TITLE)
text(d, (60, 84),
     "The Uno is drawn from above exactly like the real board: same pins, same places.  "
     "Follow the numbers 1 -> 10.", F_SUB)
text(d, (60, 114),
     "Connect by the NAME printed next to the pin - never by counting positions, because "
     "module pin order differs between shops.", F_SUB, GREY)

uno(img, d)
sd_module(d)
oled_module(img, d)

for num, colour, a, b, corners, _label in CABLES:
    cable(d, [a] + corners + [b], colour, num)

# the wire ends must sit in the holes, so the pads go on top of the cables
for spec in list(PADS):
    pin_pad(d, *spec, record=False)
draw_pin_labels(d)

check_panel(d)
wire_panel(d)
led_panel(d)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
img.save(OUT)
print("wrote", OUT, img.size)


