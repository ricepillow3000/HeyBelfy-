# Belfy answers "Hey Belfy" (Dec 22, 2026)

John called "Hey Belfy" near the laptop and the real Belfy chirped back, 5 out of 5 times.

## What works
- The main program, `belfy_pico`, runs on the soldered Pico 2 W. It has the gentle chirp from #198.
- She joins Wi-Fi and her green light stays on.
- The buzzer chirps.
- The first distance sensor works. It read about 1.8 meters across the room.
- The laptop hears a call and tells her to chirp.

## What we saw in the logs
- The laptop heard 13 loud sounds in about a minute. John counted 5 calls, so other sounds set her off too.
- Belfy went into hello mode for 11 of the 13. The other 2 came while she was still saying hello.
- That's expected today. The laptop listens for loud sounds, and it doesn't know the words yet.

## Not connected yet
- The second distance sensor. Its number, `angled_mm`, stays at 9999.
- The flap motors, so nothing wiggles.
- The battery. She runs on the USB cable.

## What's next
1. Connect the second distance sensor.
2. Connect the flap motors and the battery.
3. Teach the laptop the words "Hey Belfy".

## Try it again
1. Load `belfy_pico`. The steps are in the [main guide](../../README.md).
2. Unplug her for 5 seconds, then plug her back in. The distance sensor needs this after every upload.
3. Wait for 3 quick chirps and a steady green light.
4. Open the Serial Monitor at 115200 and copy her address.
5. Run `python belfy_remote.py --ip` with her address after it. Her name, `belfy.local`, works too, but the first try took almost 3 seconds.
6. Press "hello" first. Then say "Hey Belfy" loudly, and wait 5 seconds between calls.
