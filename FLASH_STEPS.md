# Flash karne ke steps (ESP32-S3 N16R8)

File: `esp32-intent-n16r8-merged.bin` - poori image hai, offset **0x0**
par flash hogi. Board par pehle se jo hai wo mit jayega.

## Option A: esptool (PC par Python ho to)

```
pip install esptool
esptool.py --chip esp32s3 --port COMx write_flash 0x0 esp32-intent-n16r8-merged.bin
```

- Windows par port `COM3` jaisa hoga, Linux par `/dev/ttyACM0`,
  Mac par `/dev/cu.usbmodem...`. Device Manager / `ls /dev/tty*` se dekho.
- Flash na ho to BOOT button dabaye rakho, RESET dabao, BOOT chhodo,
  phir command chalao.

## Option B: ESP Flash Tool (Windows GUI)

1. Espressif ki site se "Flash Download Tool" lo.
2. ChipType: ESP32-S3, WorkMode: Develop.
3. File select karo, address box mein `0x0` likho, checkbox on karo.
4. COM port chuno, baud 921600, START dabao.

## Option C: Browser se (install kuch nahi)

Chrome/Edge mein https://espressif.github.io/esptool-js/ kholo,
Connect karo, file add karke address `0x0` do, Program dabao.
(USB serial browser se sirf desktop Chrome/Edge par chalta hai.)

## Konsa USB port?

ESP32-S3 N16R8 boardon par aam tor par do USB port hote hain:
**USB** (native USB-OTG, GPIO19/20) aur **UART** (CP2102/CH340 chip
wala). Is firmware mein `ARDUINO_USB_CDC_ON_BOOT=1` laga hai, yani
Serial **native USB walay port** se aayega, board COM/ttyACM ban kar
nazar aayega. Flash bhi usi port se ho sakta hai (BOOT dabaye rakho,
RESET dabao, BOOT chhodo, phir flash karo).

Agar tumhara board sirf UART port se connect hota hai aur Serial
khamosh hai, to `firmware/platformio.ini` mein se
`-DARDUINO_USB_CDC_ON_BOOT=1` aur `-DARDUINO_USB_MODE=1` wali lines
hata kar dobara build karo, phir Serial UART port se aayega.

## Flash ke baad

1. Serial monitor 115200 baud par kholo (Arduino IDE, PuTTY, ya
   `pio device monitor -b 115200`).
2. RESET dabao. "Intent matcher ready" aur log ki line aani chahiye.
3. `demo` likh kar Enter dabao, output mujhe bhej do - usi se board
   ki asal inference speed (inference_us) aur free heap pata chalega.
4. Apne jumle type karo, ek line mein ek command:
   `light on karo na`, `ac 24 par kar do`, `pankha band mat karo`.
5. `log` likhne se board par save har jumla aur natija dikhega.
   `log clear` se log saaf ho jayega.

## LED wiring (pehla test)

Har pin se LED ka lamba pair (anode), LED ke chhote pair se 220 ohm
resistor, resistor ka dusra sira GND. Pins: light GPIO 4, fan GPIO 5,
AC GPIO 6, tala GPIO 7, alarm GPIO 8.

**Tala wala pin sirf LED hai. Asli lock mat jodo.** Unlock command par
pehle confirm maanga jayega: 10 second ke andar `confirm` type karna
hoga, warna kuch nahi hoga.

220V ki wiring electrician ka kaam hai. GPIO kabhi mains se mat jodo.
