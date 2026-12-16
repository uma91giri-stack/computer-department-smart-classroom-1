# SD-card "video" player — Arduino Uno + 0.93" OLED + SD module + 3 LEDs

A tiny flip-book video player: it reads black & white frames from `clip1.bin`,
`clip2.bin`, … on the SD card and shows them on a 128×64 OLED at 12 frames per
second, while three LEDs slowly "breathe" in a wave.

```
   ┌──────────────────────┐
   │  ▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄   │  128 x 64 pixels, black / white only
   │  ██  one frame   ██  │
   └──────────────────────┘
```

![The six build steps - install, open, upload, fill the SD card, power on](docs/steps.png)

**Contents**
1. [What it can and cannot do](#1-what-it-can-and-cannot-do)
2. [Parts](#2-parts)
3. [Wiring](#3-wiring)
4. [Software setup](#4-software-setup)
5. [The SD card: format + put the files in the ROOT](#5-the-sd-card-format--put-the-files-in-the-root)
6. [First run — what you should see](#6-first-run--what-you-should-see)
7. [Make your own videos](#7-make-your-own-videos)
8. [Settings](#8-settings)
9. [Troubleshooting](#9-troubleshooting)
10. [FAQ](#10-faq)
11. [Files in this folder](#11-files-in-this-folder)
12. [How it works](#12-how-it-works)
13. [One-page checklist](#13-one-page-checklist)

---

## 1. What it can and cannot do

| It does | It does not |
|---|---|
| play short black & white clips at ~12–20 fps | play an `.mp4` / `.avi` directly |
| loop several clips one after the other | play sound |
| slow "breathing" LED effects | show colour |
| survive a 2 kB RAM / 16 MHz CPU | decode real video |

An Uno cannot decode video: that needs roughly a thousand times more memory and
CPU. So the **PC converts the video into single pictures** (1 picture = 128×64
pixels = 1024 bytes) and the Uno just copies picture after picture to the
screen. That is how every "Arduino video" project works.

One picture = 1024 bytes → 12 fps = 12 kB per second → **1 minute ≈ 720 kB**.
A 32 GB card holds more than 700 hours.

---

## 2. Parts

| Part | Notes |
|---|---|
| Arduino Uno | any clone is fine |
| 0.93" / 0.96" OLED, 4 pins | SSD1306, I²C, 128×64, address `0x3C` |
| SD card module | the 6-pin SPI type, with 3.3 V regulator |
| microSD / SD card | **FAT32**, 32 GB or smaller |
| 3 × LED + 3 × 220 Ω resistor | any colour |
| breadboard + jumper wires | |

---

## 3. Wiring

![Wiring diagram - Arduino Uno, OLED, SD module and 3 LEDs](docs/wiring.png)

**That picture is the whole job - follow the numbers.** Wire everything with the
USB cable unplugged.

### 3.1 The 10 wires (same numbers as the picture)

| # | Colour | From (Arduino Uno) | To | What it is |
|---|---|---|---|---|
| 1 | red | **5V** | OLED **VCC** | power for the screen |
| 2 | dark red | **5V** | SD module **VCC / 5V** | power for the card |
| 3 | black | **GND** | OLED **GND** | ground |
| 4 | grey | **GND** | SD module **GND** | ground |
| 5 | blue | **A4** | OLED **SDA** | I2C data |
| 6 | amber | **A5** | OLED **SCL** | I2C clock |
| 7 | green | **D10** | SD **CS** | chip select |
| 8 | orange | **D11** | SD **MOSI** (DI / CMD) | data to the card |
| 9 | purple | **D12** | SD **MISO** (DO / DAT0) | data from the card |
| 10 | brown | **D13** | SD **SCK** (CLK) | SPI clock |

The colours are only there to make the picture readable - any colour wire works,
just keep track of which one is which.

### 3.2 The 3 LEDs (bottom left of the picture)

| LED | Arduino pin | Wiring |
|---|---|---|
| LED 1 | **D3** | D3 -> 220 ohm -> long leg, short leg -> GND |
| LED 2 | **D5** | D5 -> 220 ohm -> long leg, short leg -> GND |
| LED 3 | **D6** | D6 -> 220 ohm -> long leg, short leg -> GND |

* Long leg = **anode (+)**, short leg = **cathode (-)**. Backwards = it simply
  never lights, nothing breaks.
* All three cathodes can share **one** GND pin.
* The LEDs are decoration: the player works with none connected.

### 3.3 Where those pins are on the real board

* Hold the Uno with the **USB socket on your left**: `A0...A5`, `GND`, `5V` are
  on the **left** side, `D0...D13` are on the **right** side.
* `D3`, `D5`, `D6` are the pins marked with `~` (PWM).
* There are two `GND` pins next to the power header - both are ground, use either.

### 3.4 The mistakes everybody makes

| Mistake | What you see |
|---|---|
| SDA and SCL swapped | screen stays black |
| **MOSI (D11) and MISO (D12) swapped** | `NO SD CARD` - the most common one |
| CS not on **D10** | `NO SD CARD` |
| SD module powered from 3.3 V while it has a regulator | card not detected, unstable |
| OLED VCC on 3.3 V | dim or black screen |
| LED legs reversed | that LED never lights |
| anything connected to D0 / D1 | uploading fails |
| GND not shared between the boards | random pixels, garbage |

### 3.5 Notes

* Feed the SD module from **5V** (it has its own 3.3 V regulator). If your module
  only has a `3.3V` pad, use the Uno's 3.3 V pin and keep the wires short.
* **Never** use D0/D1 (USB serial), A4/A5 (OLED), D10-D13 (SD) for anything else.
* Module pin order differs between shops: **read the names printed on the
  module**, do not count from one end.
* If the picture tears or flickers, shorten the wires and set `I2C_HZ = 100000`.

### 3.6 How to read the picture

* The Uno is drawn the way the real board looks from above: USB socket and
  power jack on the left, the two digital header strips along the **top** edge,
  `POWER` and `ANALOG IN` along the **bottom** edge, the ATmega328P chip, the
  16 MHz crystal and both ICSP headers where they really are.
* Every wire carries a number. The same number appears three times: in a small
  circle right at each end (so you can trace a single wire without following it
  across the page), and in the **THE 10 WIRES** list on the right.
* Pins marked `~` are the PWM pins - they are the only ones that can fade an LED.
* The bottom left box shows the 3 LEDs with their 220 ohm resistors; the text in
  that box (`D3`, `D5`, `D6`) is the same pin name printed on the board.

---

## 4. Software setup

1. **Install the Arduino IDE 2.x** (it is already installed on this PC).
2. **Install the SD library** — it is *not* included by default:
   * left sidebar → **Libraries** (book icon) → search `SD`
   * install **“SD” by Arduino, SparkFun** (1.3.0)
   * *(already installed on this PC)*
3. Double-click `D:\class\video_player\video_player.ino`
   (the folder name must stay `video_player` — the IDE needs it).
4. Plug the Uno in with a **data** USB cable (some cables only charge).
5. Two drop-downs at the top of the IDE:
   * **Board** → `Arduino Uno`
   * **Port** → the COM port that appeared (e.g. `COM3`)
6. Click **Upload** (the → arrow). Wait for **“Done uploading.”**

Optional but useful: **Tools → Serial Monitor**, speed **115200**. It prints
`playing 3 clip(s), 72 frames` or the reason it failed.

---

## 5. The SD card: format + put the files in the ROOT

This is the part almost everybody gets wrong, so here it is very slowly.

### 5.1 What "root" means

The root is the **first level** of the card — what you see the moment you open
the card, with nothing above it. **No folders.**

```
   RIGHT                                    WRONG
   E:\                                      E:\videos\clip1.bin
   ├── clip1.bin                            E:\MyStuff\clips\clip2.bin
   ├── clip2.bin                            E:\clip1.bin.txt   (renamed by Windows)
   └── clip3.bin
```

In File Explorer the address bar must show just the drive, e.g. `E:\`, and the
`.bin` files must be listed right there.

### 5.2 Format the card to FAT32

The Uno can only read **FAT16 / FAT32**. exFAT and NTFS do **not** work.

* Cards up to 32 GB: right-click the drive in **This PC** → **Format** →
  File system **FAT32** → **Start**.
* Cards of 64 GB and more: Windows refuses FAT32. Use the free
  **SD Card Formatter** from sdcard.org (choose “Overwrite format”, FAT32),
  or simply use a 32 GB or smaller card.

> Formatting erases the card. Copy anything you want to keep first.

### 5.3 Copy the three demo clips (Explorer, 4 steps)

1. Open `D:\class\video_player\` in one window.
2. Select `clip1.bin`, `clip2.bin`, `clip3.bin` → **Ctrl + C**.
3. Open **This PC** → double-click your card (e.g. `E:`).
4. Click in the empty white area of the card window → **Ctrl + V**.

That's it — the files are now in the root. (If you drop them onto a folder
icon, they went *into* that folder → wrong, drag them back out.)

### 5.4 Or let the script do it

```
cd D:\class\video_player\tools
python copy_to_sd.py
```

It shows your drives, you type the letter of the card (`E`), and it:

* checks that the card really is **FAT32/FAT16** and refuses otherwise,
* copies every `*.bin` from the player folder to the root,
* verifies every file size,
* prints the new contents of the card root.

You can also give the drive directly: `python copy_to_sd.py E:`

### 5.5 Check it worked

* In Explorer the address bar shows `E:\`, and you see `clip1.bin clip2.bin
  clip3.bin` with sizes of ~72 kB.
* Or open **Command Prompt** and type `dir E:\` — the three files must be listed
  with no `<DIR>` in front of them.
* If names look like `clip1.bin.txt`, turn on **View → File name extensions**
  and rename to `clip1.bin`.

### 5.6 Remove the card safely

Right-click the card → **Eject**, then pull it out. Then push it into the SD
module until it clicks.

> File names must be short (`clip1.bin` … `clip9.bin`, or a single
> `frames.bin`). Do not use spaces, accents or very long names.

---

## 6. First run — what you should see

Power the Uno over USB (not a 9 V battery).

1. **0–2 s:** screen shows `VIDEO PLAYER / SD card -> OLED`, and the three LEDs
   fade up **one after the other** — this is the slow glow.
2. **Then:** ball clip → scrolling text → pulsing rings → back to the ball.
   While playing, one lamp after another slowly brightens and dims
   (2.6 s per breath). Every clip change makes all three LEDs flash briefly.
3. If something is wrong the screen shows `NO SD CARD` or `NO VIDEO FILE` and all
   three LEDs blink together → see [Troubleshooting](#9-troubleshooting).

---

## 7. Make your own videos

Two steps: **convert on the PC**, then **copy the `.bin` to the card**.

### 7.1 One-time PC setup

```
pip install opencv-python pillow numpy
```

*(Python + these three packages are already installed on this PC.)*

If `pip` is not found: install Python from python.org and tick
**“Add python.exe to PATH”**.

### 7.2 Convert

Open a terminal (PowerShell) in the tools folder:

```
cd D:\class\video_player\tools
```

Then, depending on what you have:

| You have | Command |
|---|---|
| an `.mp4` / `.mov` / `.avi` | `python video_to_frames.py myvideo.mp4 -o clip1.bin` |
| only one video, no playlist | `python video_to_frames.py myvideo.mp4` → `frames.bin` (loops forever) |
| a GIF | `python video_to_frames.py funny.gif -o clip2.bin` |
| a folder of PNG/JPG pictures | `python video_to_frames.py my_folder -o clip3.bin` |
| want to see the result first | add `--preview` → writes `preview.png` |

Copy the produced `.bin` to the card root as `clip1.bin`, `clip2.bin`, …
(`clip9.bin` is the maximum). They play in order and then start again at
`clip1.bin`.

### 7.3 Useful options

| Option | What it does |
|---|---|
| `--fps 12` | frames per second to keep — **must equal `TARGET_FPS` in the sketch** |
| `--start 5` | start 5 s into the video |
| `--dur 10` | keep only 10 s |
| `--no-dither` | hard black/white instead of dots — best for logos, text, cartoons |
| `--threshold 110` | brightness cut for `--no-dither` (0–255, lower = brighter) |
| `--brightness 1.4` | brighten a dark video before converting |
| `--stretch` | squash to 2:1 instead of cropping the sides |
| `--crop 0,0,0.7,1` | zoom into part of the picture — left, top, right, bottom as 0…1 |
| `--invert` | swap black and white (white background clips) |
| `--preview` | write `preview.png` with 8 frames so you can check |
| `-o name.bin` | output file name |

**Default is “crop”**: the converter cuts the sides of a 16:9 video so the
picture is not distorted. Use `--stretch` if something important is at the edge
of the frame.

### 7.4 Full example — a 12-second clip from your phone

1. Record 12 s of video on your phone, send it to the PC as `birthday.mp4`
   (put it in `D:\class\video_player\tools`).
2. `cd D:\class\video_player\tools`
3. `python video_to_frames.py birthday.mp4 -o clip4.bin --preview`
   The output says something like
   `clip4.bin : 144 frames, 144.0 kB, 12.0 s at 12 fps` and it writes `preview.png`.
4. Open `preview.png`. Too dark? → add `--brightness 1.4`. Too “dotty”?
   → try `--no-dither`. Ugly crop? → `--stretch` or `--start/--dur`.
   Something small at the side of the picture? → `--crop 0,0,0.7,1`
   (keeps the left 70 % and blows it up to the full screen).
5. Copy `clip4.bin` to the card root (`copy_to_sd.py` does it for you).
6. Card back in the module → your clip plays after `clip3.bin`.

### 7.5 What makes a good clip?

* **5–15 seconds.** Long clips take long to convert and the loop becomes boring.
* **High contrast, big subjects, little camera shake.** A talking face at 128
  pixels looks like noise; cartoons, silhouettes, text, logos, close-ups and
  simple 3D renders look great.
* The screen is 1 bit: photos become “newspaper dots” (that is the dithering —
  it is supposed to look like that).
* Converted video is silent and 128×64, so yes: it looks like a tiny old TV.

### 7.6 Rebuild the demo clips

```
cd D:\class\video_player\tools
python make_test_frames.py --pattern ball    --out ..\clip1.bin
python make_test_frames.py --pattern marquee --out ..\clip2.bin
python make_test_frames.py --pattern rings   --out ..\clip3.bin
```

---

## 8. Settings

Top of `video_player.ino`:

| Setting | Default | Meaning |
|---|---|---|
| `TARGET_FPS` | 12 | playback speed. Keep equal to the `--fps` you converted with |
| `LED_PERIOD` | 2600 | ms for one full breath (bigger = slower glow) |
| `OLED_ADDR` | 0x3C | `0x3D` on a few modules |
| `I2C_HZ` | 400000 | set to `100000` if the picture is unstable |
| `LED_PIN[3]` | 3, 5, 6 | must be PWM pins |
| `SD_CS` | 10 | chip select of the SD module |

After changing anything, upload again.

---

## 9. Troubleshooting

| Symptom | Cause and fix |
|---|---|
| **Nothing at all on the screen** | Upload `tools\i2c_scan\i2c_scan.ino` and open Serial Monitor at 115200. It prints the address: normally `0x3C`. Nothing found → SDA/SCL swapped, or no 5 V/GND. If it prints `0x3D`, set `OLED_ADDR = 0x3D`. |
| **Screen black, scanner sees 0x3C** | The sketch did not upload (check “Done uploading”), or the display needs `OLED_ADDR = 0x3D`. |
| **`NO SD CARD`** | CS must be **D10**; **MOSI/MISO swapped is the #1 mistake**; card must be FAT32 and ≤ 32 GB; push it fully into the module; try another card. |
| **`NO VIDEO FILE`** | No `clip1.bin` … `clip9.bin` and no `frames.bin` in the **root**; or Windows named it `clip1.bin.txt`; or the file is smaller than 1 kB. |
| **Plays too fast / too slow** | `--fps` used in the converter ≠ `TARGET_FPS` in the sketch. |
| **Torn picture, random pixels, flickering** | I²C too fast for your wires → `I2C_HZ = 100000`. Keep wires short (< 15 cm). |
| **Picture upside down / mirrored** | In `oledInit()` swap `0xA1`↔`0xA0` and/or `0xC8`↔`0xC0`. |
| **Only the top half, or two copies of the picture** | Your panel is 128×**32**: change `0xA8, 0x3F`→`0xA8, 0x1F` and `OLED_PAGES = 8`→`4` in the sketch (the frame size follows automatically), then convert clips from a 128×32 picture. |
| **Upload fails / no port** | Close the Serial Monitor, pick the right COM port, use a data cable; clone boards need the **CH340** driver. |
| **Random resets / flicker on power-up** | Power from USB, not a 9 V battery; shorten wires; a big electrolytic (100 µF) across 5 V/GND helps. |
| **Stops in the middle and blinks the LEDs** | The card was removed / read error — the sketch goes back to `NO SD CARD` and keeps retrying every 3 s. |

Serial Monitor (115200) tells you exactly what happened:
`SD begin failed`, `no clip1.bin / frames.bin found`, `playing 3 clip(s), 72 frames`,
`read error - card removed?`.

---

## 10. FAQ

**Can it play real `.mp4` files?**
No. Not this board, not with any library. The firmware would need tens of MB of
RAM. Conversion on the PC is the only way.

**Why is the picture black and white?**
The 0.93" SSD1306 panel has no colour — each pixel is on or off. Colour needs a
TFT (ST7735/ST7789), which is a different project.

**How long can one clip be?**
Any length (the file limit of FAT32 is 4 GB ≈ 1100 hours). Practically keep
10–30 s so the loop stays interesting.

**Can I have more than 9 clips?**
The sketch looks for `clip1.bin` … `clip9.bin`. For more, merge clips into one
longer file, or rename your files and change the small loop in `startPlayback()`.

**Can I add sound?**
No. Add a DFPlayer Mini module if you want audio.

**Uploading is slow / fails**
The SD and OLED do not interfere with uploading. Only D0/D1 (used by USB) do —
never connect anything there.

**Why does the video look "dotty"?**
That is Floyd–Steinberg dithering: with only black and white, shades are faked
with dot patterns. Use `--no-dither` for crisp text/logos.

---

## 11. Files in this folder

```
video_player\
  video_player.ino            the sketch you upload
  clip1.bin clip2.bin clip3.bin   demo clips -> copy to the SD card root
  README.md                   this manual
  LICENSE                     MIT
  docs\
    wiring.png                the wiring diagram (same as section 3)
    steps.png                 the 6-step poster (same as the top of this file)
  tools\
    copy_to_sd.py             copies the .bin files to the card root (checks FAT32)
    CONVERT_VIDEO_DRAG_HERE.bat   drag a video onto it -> clipN.bin
    video_to_frames.py        mp4 / gif / image folder  ->  clipN.bin
    make_test_frames.py       rebuilds the 3 demo clips
    make_messages.py          rebuilds the splash / error pictures
    inject_messages.py        pastes those pictures into the sketch
    make_wiring_diagram.py    redraws docs/wiring.png
    make_steps_diagram.py     redraws docs/steps.png
    i2c_scan\i2c_scan.ino     finds the OLED address if the screen stays black
```

---

## 12. How it works

* The OLED is a 1 kB screen with its own memory organised in **8 pages** of 128
  columns; each byte holds 8 vertical pixels (bit 0 = top row of the page).
* The sketch sets the controller's address window to the whole screen once, then
  streams the picture straight from the SD card in 16-byte I²C packets. The
  picture is never stored in the Uno's RAM — that is the trick that makes it
  possible with 2 kB.
* Frame timing uses `millis()` and subtracts the drawing time, so the clip keeps
  its real speed. The 3 LEDs are animated by the same non-blocking timer, which
  is why the glow never stutters or slows the video.
* The generated `.bin` files are exactly that page format, so the sketch can
  copy them byte-for-byte to the display.

---

## 13. One-page checklist

- [ ] 3 LEDs + 220 Ω on D3, D5, D6 (+ GND)
- [ ] OLED: VCC→5V, GND→GND, SDA→A4, SCL→A5
- [ ] SD: VCC→5V, GND→GND, CS→D10, MOSI→D11, MISO→D12, SCK→D13
- [ ] SD library installed (“SD by Arduino, SparkFun”)
- [ ] sketch opens, Board = Arduino Uno, Port = COMx, Upload → “Done uploading”
- [ ] card formatted **FAT32** (≤ 32 GB)
- [ ] `clip1.bin` … `clip3.bin` in the **root** (no folder!)
- [ ] card inserted, USB plugged in
- [ ] screen: splash → clips, LEDs breathing
- [ ] my own video: `python video_to_frames.py myvideo.mp4 -o clip4.bin` → copy to root
