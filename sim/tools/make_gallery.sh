#!/usr/bin/env bash
# Makes the gallery video and photos of Belfy in sim/runs/gallery (needs Godot, set in sim/godot/.godot-path, and ffmpeg on PATH).
set -euo pipefail

SIM="$(cd "$(dirname "$0")/.." && pwd)"
GODOT="$(cat "$SIM/godot/.godot-path")"
OUT="$SIM/runs/gallery"
FPS=30

rm -rf "$OUT/frames"
mkdir -p "$OUT/frames"
FRAMES="$(cd "$OUT/frames" && pwd -W 2>/dev/null || pwd)" # Godot on Windows wants a C:/ path

# movie mode takes its size from the project settings, so 1920x1080 goes in a temporary override.cfg
trap 'rm -f "$SIM/godot/override.cfg"' EXIT
printf '[display]\nwindow/size/viewport_width=1920\nwindow/size/viewport_height=1080\n' > "$SIM/godot/override.cfg"

LOG="$("$GODOT" --path "$SIM/godot" --write-movie "$FRAMES/f.png" --fixed-fps $FPS --disable-vsync -- --demo=gallery < /dev/null)"
echo "$LOG" | grep -E "still_|movie seconds"

ffmpeg -v error -y -framerate $FPS -i "$OUT/frames/f%08d.png" -c:v libx264 -crf 20 -pix_fmt yuv420p -movflags +faststart "$OUT/belfy_brain.mp4"
ffmpeg -v error -y -framerate $FPS -i "$OUT/frames/f%08d.png" -c:v libvpx-vp9 -crf 32 -b:v 0 -pix_fmt yuv420p "$OUT/belfy_brain.webm"

for n in 1 2 3; do # the demo says when the nice moments are, in seconds
  seconds="$(echo "$LOG" | sed -n "s/^still_$n //p")"
  frame="$(awk -v s="$seconds" -v f=$FPS 'BEGIN { printf "%d", s * f }')"
  ffmpeg -v error -y -i "$(printf '%s/frames/f%08d.png' "$OUT" "$frame")" -frames:v 1 "$OUT/still_$n.png"
done

rm -rf "$OUT/frames"
ls -l "$OUT"
