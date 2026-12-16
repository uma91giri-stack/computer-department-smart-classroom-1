/* ============================================================
   I2C scanner  --  Arduino Uno
   Tells you the I2C address of your OLED (usually 0x3C).

   Wire:  OLED VCC->5V  GND->GND  SDA->A4  SCL->A5
   Open the Serial Monitor at 115200 baud.
   ============================================================ */

#include <Wire.h>

void setup() {
  Serial.begin(115200);
  Wire.begin();
  Serial.println(F("I2C scanner started"));
}

void loop() {
  uint8_t found = 0;
  Serial.println(F("scanning 1..126 ..."));
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) {
      Serial.print(F("  found device at 0x"));
      if (a < 16) Serial.print('0');
      Serial.println(a, HEX);
      found++;
    }
  }
  if (found == 0) Serial.println(F("  nothing found -> check SDA/SCL and power"));
  else            Serial.println(F("  set OLED_ADDR in the sketch to the address above"));
  delay(3000);
}
