import json
import pathlib
import shutil
import subprocess

import pytest

GALLERY = pathlib.Path(__file__).resolve().parents[2] / "runs" / "gallery"
VIDEOS = ["belfy_brain.mp4", "belfy_brain.webm"]
STILLS = [f"still_{i}.png" for i in (1, 2, 3)]
FILES = VIDEOS + STILLS

if not shutil.which("ffprobe"):
    pytest.skip("ffprobe is not installed (CI has no FFmpeg)", allow_module_level=True)
if not all((GALLERY / name).exists() for name in FILES):
    pytest.skip("sim/runs/gallery is not made yet (run sim/tools/make_gallery.sh, CI does not)", allow_module_level=True)


def probe(name):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=codec_name,pix_fmt,width,height,avg_frame_rate:format=duration",
         "-of", "json", str(GALLERY / name)],
        capture_output=True, text=True, check=True).stdout
    return json.loads(out)


@pytest.mark.parametrize("name", FILES)
def test_is_1920_by_1080(name):
    stream = probe(name)["streams"][0]
    assert (stream["width"], stream["height"]) == (1920, 1080)


@pytest.mark.parametrize("name", VIDEOS)
def test_video_is_10_to_20_seconds_at_30_fps(name):
    data = probe(name)
    num, den = data["streams"][0]["avg_frame_rate"].split("/")
    assert 10 <= float(data["format"]["duration"]) <= 20
    assert int(num) / int(den) == 30


def test_mp4_is_h264_yuv420p():
    stream = probe("belfy_brain.mp4")["streams"][0]
    assert (stream["codec_name"], stream["pix_fmt"]) == ("h264", "yuv420p")
