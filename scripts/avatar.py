#!/usr/bin/env python3
"""Square avatar cut from the hero art, same night ground and gradient ink.

    uv run --with pillow scripts/avatar.py
"""
from pathlib import Path

from PIL import Image

from build import INK, NIGHT, ROOT

BOX = (88, 34, 216, 162)  # head, mug and steam on the 480x320 grid
SCALE = 8
ERASE = (88, 84, 101, 121)  # stray bike handlebar at the crop edge


def rgb(h):
    return tuple(int(h[i : i + 2], 16) for i in (1, 3, 5))


def ink_at(t):
    for (o0, c0), (o1, c1) in zip(INK, INK[1:]):
        if t * 100 <= o1:
            k = (t * 100 - o0) / (o1 - o0)
            return tuple(round(a + (b - a) * k) for a, b in zip(rgb(c0), rgb(c1)))
    return rgb(INK[-1][1])


def main():
    src = Image.open(ROOT / "art" / "hero.png").convert("L")
    src.paste(0, ERASE)
    src = src.crop(BOX)
    w, h = src.size
    out = Image.new("RGB", (w, h), rgb(NIGHT))
    for y in range(h):
        colour = ink_at(y / (h - 1))
        for x in range(w):
            if src.getpixel((x, y)) > 127:
                out.putpixel((x, y), colour)
    dest = ROOT / "art" / "avatar.png"
    out.resize((w * SCALE, h * SCALE), Image.NEAREST).save(dest, optimize=True)
    print(dest)


if __name__ == "__main__":
    main()
