import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SITE = Path(__file__).resolve().parents[1] / "site"
FRAME_MS = 200
FACE = (120, 115, 58)
INKS = np.array([(255, 255, 255), (190, 200, 225), (110, 135, 195), (0, 50, 145), (0, 25, 95), (0, 0, 0), (130, 130, 130), (255, 170, 30), (255, 208, 80), (92, 135, 140), (175, 198, 200), (185, 5, 10), (225, 130, 130)], float)


def cut_out(frame):
    rgb = np.array(frame.convert("RGB")).astype(float)
    low = rgb.min(2)
    paper = Image.new("L", (frame.width + 2, frame.height + 2), 255)
    paper.paste(Image.fromarray(np.where(low > 225, 255, 0).astype(np.uint8)), (1, 1))
    ImageDraw.floodfill(paper, (0, 0), 128)
    y, x = np.mgrid[: frame.height, : frame.width]
    past_face = np.hypot(x - FACE[0], y - FACE[1]) > FACE[2]
    outside = (np.array(paper)[1:-1, 1:-1] == 128) | ((low > 225) & past_face)
    near = np.array(Image.fromarray(outside.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(5))) > 0
    solid = np.array(Image.fromarray(low.astype(np.uint8)).filter(ImageFilter.MinFilter(5))).astype(float)
    alpha = np.where(near, np.clip((255 - low) / np.maximum(255 - solid, 1), 0, 1), 1.0)
    alpha[outside] = 0
    alpha = np.round(alpha * 5) / 5
    ink = (rgb - 255 * (1 - alpha[..., None])) / np.maximum(alpha[..., None], 0.05)
    flat = INKS[((ink[:, :, None] - INKS) ** 2).sum(3).argmin(2)]
    flat[alpha == 0] = 0
    return Image.fromarray(np.dstack([flat, alpha * 255]).astype(np.uint8), "RGBA")


def main(folder):
    frames = [cut_out(Image.open(f)) for f in sorted(Path(folder).glob("*.png"))[::2]]
    frames[0].save(SITE / "gif/alarm-moves.webp", save_all=True, append_images=frames[1:], duration=FRAME_MS, loop=0, lossless=True, quality=60, method=4)


if __name__ == "__main__":
    main(sys.argv[1])
