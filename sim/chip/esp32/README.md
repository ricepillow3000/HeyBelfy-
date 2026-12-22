# Belfy's brain on the ESP32-CAM: the 2 minute check

The brain in `belfy_timing/` is a 2,048-step v2 test brain (same shape as the real one). To make the sketch again from any brain zip, from `sim/chip`: `python esp32/make_sketch.py brain.zip`.

UNVERIFIED on the chip until John runs it, because this PC has no compiler for the chip. The PC already ran the same check code (`belfy_check.c`) on 8 real looks: float and int8 both pass there.

The sketch makes the brain look at 8 real looks, compares its move and 5 scores with the PC's answers, says PASS or FAIL for each, then times 1,000 passes of float and of int8.

Steps for John:

1. Click the ESP32-CAM onto the ESP32-CAM-MB USB board.
2. Plug the USB board into your PC with a USB cable that carries data.
3. Open the Arduino IDE.
4. Click File, then Open, and pick `sim/chip/esp32/belfy_timing/belfy_timing.ino`.
5. Click Tools, then Board, then esp32, and pick "AI Thinker ESP32-CAM".
6. Click Tools, then Port, and pick the new COM port.
7. Click the Upload arrow and wait for "Done uploading".
8. Click Tools, then Serial Monitor.
9. Set the speed box at the top right to 115200 baud.
10. Press the RST button on the board.
11. Wait about 10 seconds for the lines to show up.
12. Take a photo or screenshot of the whole Serial Monitor, or copy the text, and send it back.

A good run shows 16 lines that say PASS (8 float, 8 int8), then "float: ... microseconds per pass", "int8: ... microseconds per pass", the CPU speed (240 MHz) and free memory, and the last line says ALL PASS. If it ends with "N FAILED", send it back anyway.

If the upload fails: hold the IO0 button on the USB board, tap RST, let go of IO0, and click Upload again. If no port shows up, install the CH340 driver.
