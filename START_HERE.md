# Smart Classroom OLED Video Player — Start Here

This project uses an Arduino Uno, a 4-pin 128x64 I2C OLED (Robocraze 0.93/0.96 inch), an SD-card module, and three LEDs.

## Important limitation
The Uno cannot decode MP4 files. Convert video on the Windows PC into 128x64 monochrome frames first. The converter writes a binary clip at 1024 bytes per frame. The Uno reads those bytes from the SD card and sends them to the OLED. Audio and colour are not supported.

## 1. Check your OLED
This wiring assumes a 4-pin I2C OLED labelled VCC, GND, SCL, SDA and a 128x64 SSD1315/SSD1306-compatible controller. If your display has more than four pins, do not use this wiring; check its exact pin labels first.
- OLED SDA -> Uno A4
- OLED SCL -> Uno A5
- OLED GND -> Uno GND
- OLED VCC -> the voltage printed on the module (many 4-pin modules accept 3.3–5V; verify yours)

The usual I2C address is 0x3C. Use tools/i2c_scan/i2c_scan.ino to check it; set OLED_ADDR in the sketch to the address printed in Serial Monitor.

## 2. SD module wiring
- SD CS / SS -> D10
- SD MOSI / DI -> D11
- SD MISO / DO -> D12
- SD SCK / CLK -> D13
- SD GND -> Uno GND
- SD VCC -> only the voltage stated on your SD breakout board

**Power warning:** some SD modules include a 3.3V regulator and level shifting and accept 5V on VCC; a bare microSD adapter or 3.3V-only module does not. Never connect a 3.3V-only SD module to Uno 5V or direct 5V SPI signals. Identify the module first; use a proper 3.3V logic-level interface if it is not 5V tolerant.

## 3. Three glowing LEDs
Use one 220-ohm resistor per LED:
- D3 -> 220-ohm resistor -> LED long leg (anode); short leg (cathode) -> GND
- D5 -> 220-ohm resistor -> LED long leg; short leg -> GND
- D6 -> 220-ohm resistor -> LED long leg; short leg -> GND

Do not connect an LED directly between an Arduino pin and GND without a resistor. The firmware fades the LEDs in sequence at startup and then runs a slow breathing wave while the video plays.

## 4. Prepare the PC converter
On Windows, install Python 3 and tick "Add Python to PATH". From the project folder:
1. Double-click SETUP_WINDOWS.bat. It installs the converter dependencies and launches the converter window.
2. In the converter, choose an MP4/MOV/AVI/MKV/WEBM/M4V/GIF file.
3. Choose a free clip number and keep FPS at 12 (the firmware is configured for 12 FPS).
4. Press Convert. Watch the percentage meter and frame count.
5. Insert the SD card into the PC and press Copy to SD. The tool verifies file size and copies to the card root.

You can also drag one supported video onto tools/CONVERT_VIDEO_DRAG_HERE.bat. The command window reports conversion progress. The command-line converter is tools/video_to_frames.py.

## 5. Format and fill the SD card
Use FAT16 or FAT32. A 32GB-or-smaller card is the easiest choice for Windows FAT32 formatting. Formatting erases the card; back up files first.
The card root (the first level, not inside a folder) must contain clip1.bin, clip2.bin, etc. The player supports clip1.bin through clip9.bin, in sequence. If there are no clipN files, it looks for frames.bin.

A 6-second demo clip at 12 FPS has 72 frames and is 73,728 bytes. Each clip must be an exact multiple of 1024 bytes. The repository includes three demo clips at the root.

## 6. Upload the Arduino sketch
1. Install Arduino IDE 2.
2. In Library Manager, install **U8g2** by olikraus.
3. The Arduino SD and Wire libraries are included with the AVR board package.
4. Open video_player.ino in Arduino IDE.
5. Select Tools > Board > Arduino AVR Boards > Arduino Uno.
6. Select the Uno's COM port and click Upload.
7. Open Serial Monitor at 115200 baud to read startup diagnostics.

## 7. Test in this order
1. Upload tools/i2c_scan/i2c_scan.ino. Confirm the OLED address (usually 0x3C).
2. Upload tools/oled_test/oled_test.ino. Confirm the OLED lights and shows a test pattern.
3. Upload tools/sd_card_test/sd_card_test.ino. Confirm the SD card starts and lists clip files.
4. Upload video_player.ino. Confirm it displays clip1, then clip2 and clip3, and loops.
5. Convert a short personal video on the PC, copy it to the SD root, and restart the player.

## 8. Troubleshooting
- Blank OLED: verify 4-pin I2C wiring, VCC/GND, then run the I2C scanner. Try the detected address (0x3C or 0x3D).
- SD card not detected: verify CS=D10, MOSI=D11 and MISO=D12 (do not swap them), common GND, module voltage, and FAT16/FAT32.
- "No video file": put clip1.bin in the SD root; do not put it inside a folder or leave a .txt extension.
- Clip skips/stops: verify each .bin size is a multiple of 1024 bytes and that the card is formatted FAT16/FAT32.
- LEDs do not fade: verify LED polarity and the 220-ohm resistors on D3, D5 and D6.
- Video speed differs: use 12 FPS in the converter to match TARGET_FPS=12 in the sketch.

## Hardware note
I have not tested this on your physical Uno, SD module, or OLED. The exact SD module voltage/level shifting and the exact OLED pin labels must be checked on the modules before power is applied.