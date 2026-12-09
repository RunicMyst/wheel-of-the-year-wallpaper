#!/usr/bin/env python3
"""Maintainer tool: draw the icons -> assets/icons/.

The app's own icon is the full moon from the wheel itself, not a drawing of one:
the same picture moon_light = "real" lights to make every phase.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "icons"
import sys
# default matches [panel] accent = "oxblood"; pass another colour as an argument
ACCENT = sys.argv[1] if len(sys.argv) > 1 else "#9c4a4a"
GOLD = tuple(int(ACCENT[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
DARK = (26, 22, 30, 255)


def gear(size=512, teeth=8):
    s = size * 4  # draw big, shrink down: gives smooth edges
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c, r_out, r_in, r_hub = s / 2, s * 0.46, s * 0.34, s * 0.14
    for i in range(teeth):  # teeth as rounded spokes around the rim
        a = 2 * math.pi * i / teeth
        w = s * 0.085
        pts = []
        for sign in (1, -1):
            for radius in (r_in * 0.9, r_out):
                pts.append((c + radius * math.cos(a) - sign * w * math.sin(a),
                            c + radius * math.sin(a) + sign * w * math.cos(a)))
        d.polygon([pts[0], pts[1], pts[3], pts[2]], fill=GOLD)
    d.ellipse([c - r_in, c - r_in, c + r_in, c + r_in], fill=GOLD)
    d.ellipse([c - r_hub, c - r_hub, c + r_hub, c + r_hub], fill=DARK)   # centre hole
    ring = s * 0.045
    d.ellipse([c - r_in + ring, c - r_in + ring, c + r_in - ring, c + r_in - ring], outline=DARK, width=int(s * 0.012))
    return im.resize((size, size), Image.LANCZOS)


def refresh(size=512):
    """A circular arrow, for the "update now" launcher."""
    s = size * 4
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c, r, w = s / 2, s * 0.32, s * 0.10
    d.arc([c - r, c - r, c + r, c + r], start=-30, end=250, fill=GOLD, width=int(w))
    a = math.radians(-30)                       # where the arc ends
    px, py = c + r * math.cos(a), c + r * math.sin(a)
    tx, ty = -math.sin(a), math.cos(a)          # along the arc
    nx, ny = math.cos(a), math.sin(a)           # out from the centre
    L, W = s * 0.15, s * 0.11
    d.polygon([(px + tx * L, py + ty * L),
               (px - nx * W, py - ny * W),
               (px + nx * W, py + ny * W)], fill=GOLD)
    return im.resize((size, size), Image.LANCZOS)


def moon(size=512):
    """The app icon: the wheel's own full-moon picture, squared up and centred.

    Drawn on nothing rather than on a disc of colour, so it sits on a light panel or a dark one
    without a ring around it. A small margin keeps the rim off the edge, where desktop panels
    like to crop.
    """
    src = Image.open(ROOT / "assets" / "moons" / "FullMoon.png").convert("RGBA")
    box = src.getchannel("A").getbbox() or (0, 0, *src.size)
    src = src.crop(box)
    s = size * 4                       # draw big, shrink down: gives a smooth rim
    side = int(s * 0.92)               # the margin
    w, h = src.size
    scale = side / max(w, h)
    src = src.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.LANCZOS)
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    im.alpha_composite(src, ((s - src.width) // 2, (s - src.height) // 2))
    return im.resize((size, size), Image.LANCZOS)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    for name, im in (("settings", gear(512)), ("update", refresh(512)), ("moon", moon(512))):
        im.save(OUT / f"{name}.png")
        im.save(OUT / f"{name}.ico", sizes=sizes)
        print("wrote", (OUT / f"{name}.png").name, "and", f"{name}.ico")


if __name__ == "__main__":
    main()
