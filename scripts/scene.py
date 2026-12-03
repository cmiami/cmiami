#!/usr/bin/env python3
"""Renders the profile hero: a still 1-bit room with one current running through it.

    uv run --with pillow --with numpy --with scipy scripts/scene.py

A stream comes in from the left, over the head. Heat off the crown and
steam off the coffee rise on their own and are drawn into it. It drops
through the gap beside the window, under the sill, and pours into the
keyboard, each dot diving for a key. What went in comes out on the screen:
the chart draws itself, holds, then lifts off as dots and starts again.
Everything else is still, apart from the sea in the window.

Every dot's path repeats exactly once per loop, so the animation is seamless.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent

W, H = 480, 320  # the pixel grid; one cell is one dot
SCALE = 2
FRAMES, FPS = 144, 24

INK = [(0, "#7F9CC4"), (30, "#C9D3DC"), (55, "#EFE6D2"), (80, "#F1CB90"), (100, "#D9995A")]
NIGHT, GRAIN, CREAM = "#0F1A2E", "#132038", "#F6E7C8"
BIO = ["product", "security champion", "former chef", "small business owner", "customer + data obsessed"]

HEAD = (130, 73, 21)  # centre x, centre y, radius
MUG = (176, 61, 198, 100)  # the drawn steam, lifted out and replaced
SEA = (252, 86, 336, 99)
# the chart on the monitor: where its line runs, and the screen it sits in
CHART = [(365, 140), (370, 135), (378, 131.5), (381, 133.5), (390, 123.5), (395, 128), (409, 113)]
SCREEN = (368, 108, 411, 142)
LETTERING = [(6, 6, 56, 27), (6, 258, 100, 316)]  # grid boxes the wind parts around

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16


def rgb(h):
    return tuple(int(h[i : i + 2], 16) for i in (1, 3, 5))


def ink_rows():
    """The gradient, one colour per grid row."""
    rows = []
    for y in range(H):
        t = 100 * y / (H - 1)
        for (o0, c0), (o1, c1) in zip(INK, INK[1:]):
            if t <= o1:
                k = (t - o0) / (o1 - o0)
                rows.append([round(a + (b - a) * k) for a, b in zip(rgb(c0), rgb(c1))])
                break
    return np.array(rows, dtype=np.uint8)


def load():
    art = Image.open(ROOT / "art" / "hero.png").convert("L")
    art.paste(0, MUG)
    ink = np.array(art) > 127
    # lift the chart off the screen; it is redrawn every loop
    x0, y0, x1, y1 = SCREEN
    line = np.argwhere(ink[y0:y1, x0:x1])[:, ::-1] + (x0, y0)
    ink[y0:y1, x0:x1] = False
    art = Image.fromarray((ink * 255).astype(np.uint8))
    # the foreground as filled shapes: dither closed up, plus a hair of margin
    shape = art.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.MinFilter(5))
    for box in LETTERING:
        shape.paste(255, box)
    return ink, np.array(shape) > 127, line


# The stream's course, on the grid: in from the left, over the crown, down
# through the gap between head and window, under the sill, onto the keyboard.
COURSE = [(-30, 50), (70, 38), (128, 33), (172, 54), (205, 92), (250, 126), (296, 142), (322, 168)]
KEYS = ((292, 163), (372, 172), (272, 178))  # keyboard top: back-left, back-right, front-left


def course():
    """The centre line as evenly spaced points with tangents and normals."""
    pts = np.array(COURSE, dtype=float)
    seg = np.hypot(*np.diff(pts, axis=0).T)
    at = np.concatenate([[0], np.cumsum(seg)])
    s = np.arange(0, at[-1], 1.0)
    line = np.stack([np.interp(s, at, pts[:, 0]), np.interp(s, at, pts[:, 1])], 1)
    line = ndimage.gaussian_filter1d(line, 14, axis=0, mode="nearest")  # round the corners
    tan = np.gradient(line, axis=0)
    tan /= np.hypot(*tan.T)[:, None]
    return line, tan, np.stack([-tan[:, 1], tan[:, 0]], 1)


def fly(pos, speed, lift, lane, key, rng):
    """Integrates every dot's whole path up front: (dots, age, xy), plus a
    mask of where it is still on screen.

    A dot starts by rising on its own warmth, wavering. As that fades the
    stream takes it: it is pulled into its lane, turned along the course and
    sped up. Near the end it breaks for its own key and is gone when it
    lands. Dots carry momentum, so none of this happens at once."""
    line, tan, nrm = course()
    n = len(pos)
    path = np.zeros((n, FRAMES, 2), dtype=np.float32)
    alive = np.zeros((n, FRAMES), dtype=bool)
    vel = np.zeros((n, 2))
    ok = np.ones(n, dtype=bool)
    phase = rng.random(n) * math.tau
    # nearest point on the course, only ever moving downstream from here
    at = np.argmin(((pos[:, None, :] - line[None, ::4, :]) ** 2).sum(2), 1) * 4
    for age in range(FRAMES):
        window = np.clip(at[:, None] + np.arange(0, 48), 0, len(line) - 1)
        at = window[np.arange(n), np.argmin(((pos[:, None, :] - line[window]) ** 2).sum(2), 1)]
        progress = at / len(line)
        off = ((pos - line[at]) * nrm[at]).sum(1)
        # lanes braid, and the stream gathers as it nears the keys
        want_off = lane * (1.9 - 1.1 * progress) + 2.5 * np.sin(phase + at / 22)
        along = tan[at] * (0.75 + 0.9 * progress)[:, None]
        across = nrm[at] * np.clip((want_off - off) * 0.12, -0.8, 0.8)[:, None]
        to_key = key - pos
        reach = np.hypot(*to_key.T)
        dive = np.clip((progress - 0.8) / 0.12, 0, 1)[:, None]
        along = along * (1 - dive) + to_key / (reach[:, None] + 1e-6) * 1.7 * dive
        across = across * (1 - dive)
        join = (1 - np.exp(-age / lift))[:, None]
        rise = np.stack([0.45 * np.sin(phase + age / 3.0), np.full(n, -0.75)], 1)
        want = ((along + across) * join + rise * (1 - join)) * speed[:, None]
        vel += (want - vel) * 0.17
        ok &= (pos[:, 0] > -8) & (pos[:, 0] < W) & (pos[:, 1] >= 0) & (pos[:, 1] < H) & (reach > 3)
        path[:, age] = pos
        alive[:, age] = ok
        pos = pos + vel
    return path, alive


SUB = 4  # samples per frame of travel, so a fast dot draws a line, not a row of beads


def plot(buf, path, alive, born, frame, trail, mask=None):
    """Adds each dot and its trail to an intensity buffer for one frame. The
    trail is the dot's own recent path, so it bends where the dot bent and is
    longest where the dot was fastest."""
    n, steps = path.shape[:2]
    idx = np.arange(n)
    age = (frame - born) % FRAMES
    life = alive.sum(1)
    for k in range(trail * SUB):
        back = k / SUB
        a = np.floor(age - back).astype(int)
        t = (age - back) - a
        good = (a >= 0) & (a < steps - 1)
        a = np.clip(a, 0, steps - 2)
        good &= alive[idx, a] & alive[idx, a + 1]
        p = path[idx, a] * (1 - t[:, None]) + path[idx, a + 1] * t[:, None]
        good &= p[:, 0] >= 0
        x, y = p[good, 0].astype(int), p[good, 1].astype(int)
        # fade in at birth and down the trail; a dot lands at full strength
        edge = np.minimum(a[good] / 4, (life[good] - a[good]) / 2).clip(0, 1)
        w = edge * min(1.0, 1.5 * (1 - back / trail))
        if mask is not None:
            keep = mask[y, x]
            x, y, w = x[keep], y[keep], w[keep]
        np.maximum.at(buf, (y, x), w)


def chart(line, rng, drawn=0.46, held=0.68, gone=0.97):
    """The chart on the screen. It draws itself from the origin with an eased
    stroke, holds, then every dot of it lifts off, wavering like the steam,
    and the screen is briefly empty before the loop comes round."""
    pts = np.array(CHART)
    at = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
    s = np.arange(0, at[-1], 0.5)
    course = np.stack([np.interp(s, at, pts[:, 0]), np.interp(s, at, pts[:, 1])], 1)
    # how far along the stroke each dot of the drawing is
    along = np.argmin(((line[:, None, :] - course[None]) ** 2).sum(2), 1) / len(course)
    leave = held + (gone - held - 0.12) * rng.random(len(line))
    phase = rng.random(len(line)) * math.tau
    x0, y0, x1, y1 = SCREEN

    def draw(buf, frame):
        t = frame / FRAMES
        if t < held:
            u = min(t / drawn, 1)
            reach = u * u * (3 - 2 * u)
            on = line[along <= reach]
            buf[on[:, 1], on[:, 0]] = 1
            return
        age = (t - leave) * FRAMES
        still = line[age < 0]
        buf[still[:, 1], still[:, 0]] = 1
        up = (age >= 0) & (age < 16)
        x = line[up, 0] + 1.6 * np.sin(phase[up] + age[up] / 2.4)
        y = line[up, 1] - 0.5 * age[up] - 0.035 * age[up] ** 2
        w = 1 - age[up] / 16
        ok = (x >= x0 - 3) & (x < x1) & (y >= y0 - 2)
        np.maximum.at(buf, (y[ok].astype(int), x[ok].astype(int)), w[ok])

    return draw


def lettering():
    font_path = "/System/Library/Fonts/Menlo.ttc"
    im = Image.new("1", (W * SCALE, H * SCALE), 0)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    d.text((22, 16), "cmiami", fill=1, font=ImageFont.truetype(font_path, 22, index=1))
    small = ImageFont.truetype(font_path, 13, index=0)
    for i, line in enumerate(BIO):
        d.text((22, H * SCALE - 30 - (len(BIO) - 1 - i) * 19), line, fill=1, font=small)
    return np.array(im, dtype=bool)


def main():
    rng = np.random.default_rng(7)
    ink, solid, line = load()
    draw_chart = chart(line, rng)
    space = ~solid
    cx, cy, r = HEAD

    (ax, ay), (bx, by), (dx, dy) = KEYS

    def keys(n):
        """A key for each dot to land on."""
        u, v = rng.random(n), rng.random(n)
        return np.stack([ax + u * (bx - ax) + v * (dx - ax), ay + u * (by - ay) + v * (dy - ay)], 1)

    def source(seeds, speed, lift):
        n = len(seeds)
        path = fly(seeds, rng.uniform(*speed, n), np.full(n, lift), rng.normal(0, 3.2, n), keys(n), rng)
        return (*path, rng.integers(0, FRAMES, n))

    # what is already in the air, coming in from the left
    n = 150
    inflow = source(np.stack([np.full(n, -6.0), rng.normal(50, 5, n)], 1), (3.0, 4.4), 1.0)

    # the head: dots leave the crown
    n = 260
    a = rng.uniform(math.pi + 0.35, math.tau - 0.35, n)
    head = source(np.stack([cx + (r + 1) * np.cos(a), cy + (r + 1) * np.sin(a)], 1), (3.0, 4.6), 9.0)

    # the coffee: steam hangs over the mug before the stream takes it
    n = 200
    steam = source(np.stack([rng.uniform(178, 192, n), rng.uniform(96, 100, n)], 1), (2.6, 4.2), 24.0)

    rows = ink_rows()
    grain = (ndimage.gaussian_filter(rng.random((H, W)), 0.6) > 0.585) & space
    text = lettering()
    sea = np.zeros((H, W), dtype=bool)
    sea[SEA[1] : SEA[3], SEA[0] : SEA[2]] = True
    swell = [(rng.integers(1, 4), rng.integers(0, 24), rng.integers(3, 9)) for _ in range(H)]
    thresh = np.tile(BAYER, (H // 4, W // 4)) * 0.8 + 0.1

    frames = []
    for f in range(FRAMES):
        buf = np.zeros((H, W), dtype=np.float32)
        for dots in (inflow, head, steam):
            plot(buf, *dots, f, trail=5, mask=space)
        draw_chart(buf, f)
        lit = buf > thresh  # trails thin out into dither instead of fading

        out = np.empty((H, W, 3), dtype=np.uint8)
        out[:] = rgb(NIGHT)
        out[grain] = rgb(GRAIN)
        on = lit | ink
        # the sea: dark dashes run along each row, a whole number of times per loop
        for y in range(SEA[1], SEA[3]):
            turns, shift, dash = swell[y]
            x = np.arange(SEA[0], SEA[2])
            on[y, x[((x + shift - f * turns * 24 // FRAMES * 1) % 24 < dash) & ((y + f * turns * 24 // FRAMES) % 2 == 0)]] &= False
        out[on] = np.broadcast_to(rows[:, None, :], (H, W, 3))[on]

        big = out.repeat(SCALE, 0).repeat(SCALE, 1)
        big[text] = rgb(CREAM)
        frames.append(Image.fromarray(big))

    dest = ROOT / "assets" / "hero.webp"
    frames[0].save(dest, save_all=True, append_images=frames[1:], duration=round(1000 / FPS), loop=0, lossless=True, method=4)
    print(dest, dest.stat().st_size // 1024, "KB")
    if "--frames" in sys.argv:
        out_dir = Path(sys.argv[sys.argv.index("--frames") + 1])
        for i in (0, 30, 60, 90, 104, 112, 120, 135):
            frames[i].save(out_dir / f"scene-{i:03d}.png")


if __name__ == "__main__":
    main()
