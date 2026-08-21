#!/usr/bin/env python3
"""Render caption PNG overlays (this ffmpeg has no text filter)."""
import json, sys, textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

FONT = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"

def render(lines, out_dir: Path, size=(1920, 1080)):
    out_dir.mkdir(parents=True, exist_ok=True)
    W, H = size
    font = ImageFont.truetype(FONT, int(H * 0.05))
    files = []
    for i, text in enumerate(lines, 1):
        im = Image.new("RGBA", size, (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        wrapped = textwrap.wrap(text, width=48)[:2]
        bar_h = int(H * 0.075) * (len(wrapped) + 1)
        d.rectangle([0, H - bar_h, W, H], fill=(0, 0, 0, 185))
        y = H - bar_h + int(H * 0.02)
        for line in wrapped:
            w = d.textlength(line, font=font)
            d.text(((W - w) / 2, y), line, font=font, fill="white"); y += int(H * 0.065)
        p = out_dir / f"cap_{i:02d}.png"; im.save(p); files.append(p)
    return files

if __name__ == "__main__":
    plan = json.load(open(sys.argv[1]))
    for p in render([b["narration"] for b in plan["beats"]], Path(sys.argv[2])):
        print(p)
