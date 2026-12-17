"""Render the profile banner with uv run --with pillow --with numpy scripts/scene.py."""

import math
from dataclasses import dataclass

import numpy as np
from build import AQUA, ASSETS, CORAL, CREAM, GOLD
from PIL import Image, ImageDraw
from room import BAYER, H, W, gradient, room
from terminal import scan

FPS, SECONDS = 50, 10
FRAMES = FPS * SECONDS
OPENING = round(6.46 * FPS)  # spark over the mug, boat between the towers
BUILD, RAISE, LOWER, CONSOLE = 2.4, 4.55, 8.1, 9.3
ORIGIN = (130, 77)


def ease(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def harbor(draw, t):
    # Alternating crests break up the reflection without disturbing the horizon.
    for i in range(15):
        phase = math.tau * (0.3 * t + i * 0.41)
        x = round(305 + (1 + i * 0.32) * math.sin(phase))
        width = round((11 - i * 0.42 if i % 2 == 0 else 3) + 1.6 * math.cos(phase))
        color = ("#ffbf68", "#da7478", "#ffcb7b", "#ed8973")[i % 4]
        draw.line((x - width, 86 + i, x + width, 86 + i), color)
    for i in range(9):
        x = 256 + (i * 23 + int(t * 8)) % 80
        y = 88 + i
        draw.line((x, y, min(x + 2, 336), y), "#e59995")


def monitor(image, t):
    # Use a separate canvas to clip the boat and waves to the CRT.
    screen = image.crop((366, 109, 409, 142))
    draw = ImageDraw.Draw(screen)
    for i in range(3):
        for j in range(4):
            x = j * 11 + round(2 * math.sin(math.tau * (t * 0.5 + i / 3)))
            draw.line((x, 27 + i * 2, x + 6, 27 + i * 2), "#539fae")

    # First keystroke draws the deck, the next two swing its leaves.
    span = ease((t - BUILD) / 0.8)
    angle = 1.12 * (ease((t - RAISE) / 1.1) - ease((t - LOWER) / 1.1))
    deck = tuple(map(int, gradient([(9.4, AQUA), (SECONDS, "#405378")], t)))
    for side in (-1, 1):
        x = 22 + side * 15
        draw.rectangle((x - 1, 17, x + 1, 25), AQUA)
        draw.line((x, 17, x + side * 6, 17), AQUA, 2)
        if span < 1:
            draw.line((x, 17, 22, 17), "#405378", 2)
        tip = (
            x - side * round(15 * span * math.cos(angle)),
            17 - round(15 * span * math.sin(angle)),
        )
        if span > 0:
            draw.line((x, 17, *tip), deck, 2)
        if 0 < span and t < 9.4:
            draw.point((tip[0], tip[1] - 1), CORAL)

    x = round(58 * (t - 4.7) / 4.4) - 7
    draw.polygon([(x - 5, 23), (x, 13), (x, 23)], CREAM)
    draw.polygon([(x + 2, 23), (x + 2, 17), (x + 5, 23)], GOLD)
    draw.line((x - 6, 25, x + 6, 25), CORAL)
    # The console spans the clock wrap, from the closed bridge to the build key.
    scan(screen, (t - CONSOLE) % SECONDS, (BUILD - CONSOLE) % SECONDS)
    image.paste(screen, (366, 109))


def steam(draw, t):
    for i in range(2):
        for j in range(30):
            phase = math.tau * (t * 0.4 - j / 24 + i * 0.4)
            x = round(182 + i * 7 + (1 + j / 9) * math.sin(phase))
            if j < 16 or (j - int(t * 10)) % 4 < 2:
                draw.point((x, 98 - j), "#baa4a8" if j < 14 else "#876b88")


def route(key, lane):
    """Sample three tangent-matched cubics at half-pixel intervals.

    Arc length controls speed, including the turn under the sill. Keeping
    that turn common to all three paths leaves room for the full tail.
    """
    controls = np.array(
        [
            ORIGIN,
            (125 - 5 * lane, 7 + lane * 5),
            (198, 7 + lane * 5),
            (202, 88),
            (204, 125),
            (218, 129 + lane * 3),
            (246, 131 + lane * 3),
            (274, 133 + lane * 3),
            (key[0] - 21, 131),
            key,
        ]
    )
    u = np.linspace(0, 1, 201)[:, None]
    basis = np.hstack(((1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u**3))
    curve = np.vstack(
        (basis @ controls[:4], basis[1:] @ controls[3:7], basis[1:] @ controls[6:])
    )
    distance = np.r_[0, np.cumsum(np.hypot(*np.diff(curve, axis=0).T))]
    s = np.linspace(0, distance[-1], int(distance[-1] * 2))
    line = np.stack([np.interp(s, distance, k) for k in curve.T], 1)
    tangent = np.gradient(line, axis=0)
    normal = (
        np.column_stack((-tangent[:, 1], tangent[:, 0])) / np.hypot(*tangent.T)[:, None]
    )
    return line, normal


def star(draw, x, y, r, color):
    draw.line((x - r, y, x + r, y), color)
    draw.line((x, y - r - 1, x, y + r + 1), color)
    if r >= 3:
        for dx, dy in ((-3, -3), (-3, 3), (3, -3), (3, 3)):
            draw.point((x + dx, y + dy), CORAL)
        draw.polygon([(x - r + 1, y), (x, y - r), (x + r - 1, y), (x, y + r)], color)
        draw.line((x - 1, y, x + 1, y), "#ffffd6")
        draw.line((x, y - 2, x, y + 2), "#ffffd6")
    draw.point((x, y), "#fffff0")


def shine(image, x, y, power):
    # Dither in wall coordinates so the texture stays fixed as light passes.
    radius = 13
    box = (x - radius, y - radius, x + radius + 1, y + radius + 1)
    yy, xx = np.mgrid[-radius : radius + 1, -radius : radius + 1]
    ramp = np.maximum(0, 1 - np.hypot(xx, yy) / radius) ** 2
    fade = np.floor(ramp * power * 6 + BAYER[(y + yy) % 4, (x + xx) % 4])
    patch = np.asarray(image.crop(box)) + fade[:, :, None] * [26, 12, 3]
    image.paste(Image.fromarray(patch.clip(0, 255).astype("uint8")), box)


@dataclass
class Spark:
    hit: float
    duration: float
    key: tuple[int, int]
    lane: int

    def __post_init__(self):
        self.line, self.normal = route(self.key, self.lane)
        self.path = [tuple(p) for p in np.rint(self.line).astype(int)]
        rng = np.random.default_rng(7 + self.lane)
        self.flecks = rng.uniform([0.005, -1, 0, 0], [0.31, 1, 1, 1], (42, 4))

    def trail(self, draw, index):
        n = len(self.path)
        end = index
        for offset, color in (
            (0.046, "#fff6b4"),
            (0.096, GOLD),
            (0.15, "#fe7950"),
            (0.216, "#cf5955"),
            (0.275, "#87465c"),
        ):
            start = index - round(offset * n)
            if max(start, 0) < min(n - 1, end):
                draw.line(self.path[max(0, start) : end + 1], color)
            end = start

        for behind, drift, phase, kind in self.flecks:
            i = index - int(behind * n)
            if not 0 <= i < n:
                continue
            side = (drift + math.sin(phase * math.tau + 8 * index / n) * 0.27) * (
                3 + 38 * behind
            )
            side *= min(1, i / 58, (n - i) / 45)
            shift = self.normal[i] * side
            x, y = np.rint(self.line[i] + shift).astype(int)
            color = ("#ee785a", "#ffbb67", "#fff2bc")[int(kind * 3)]
            if kind > 0.93:
                star(draw, x, y, 1, color)
            elif kind > 0.66:
                x2, y2 = np.rint(self.line[max(0, i - 5)] + shift).astype(int)
                draw.line((x, y, x2, y2), color)
            else:
                draw.point((x, y), color)

    def draw(self, image, t):
        age = (t - self.hit + self.duration + 0.48) % SECONDS - 0.48
        if age >= self.duration + 0.86:
            return
        draw = ImageDraw.Draw(image)
        if age < 0:
            size = ease((age + 0.48) / 0.36)
            if size > 0.1:
                shine(image, *ORIGIN, size)
                star(draw, *ORIGIN, round(4 * size), GOLD)
            return
        u = age / self.duration
        index = int(u * (0.72 + 0.28 * u) * len(self.path))
        self.trail(draw, index)
        if index < len(self.path):
            x, y = self.path[index]
            shine(image, x, y, 0.95)
            star(draw, x, y, 4, GOLD)
        elif age < self.duration + 0.42:
            x, y = self.key
            shine(image, x, y, 1 - ease((age - self.duration) / 0.42))
            if age < self.duration + 0.18:
                draw.polygon(
                    [(x - 2, y - 1), (x + 3, y - 1), (x + 1, y + 1), (x - 4, y + 1)],
                    GOLD,
                )


def frames():
    base = room()
    sparks = [
        Spark(BUILD, 2.72, (315, 169), -1),
        Spark(RAISE, 2.45, (325, 171), 0),
        Spark(LOWER, 3.13, (335, 172), 1),
    ]
    for frame in range(FRAMES):
        image = base.copy()
        t = (frame + OPENING) % FRAMES / FPS
        draw = ImageDraw.Draw(image)
        harbor(draw, t)
        steam(draw, t)
        monitor(image, t)
        for spark in sparks:
            spark.draw(image, t)
        yield image.resize((W * 2, H * 2), Image.Resampling.NEAREST)


if __name__ == "__main__":
    animation = frames()
    first = next(animation)
    first.save(ASSETS / "hero-still.png", optimize=True)
    dest = ASSETS / "hero.webp"
    first.save(
        dest,
        save_all=True,
        append_images=animation,
        duration=1000 // FPS,
        loop=0,
        lossless=True,
        method=3,
        minimize_size=True,
    )
    print(dest, dest.stat().st_size // 1024, "KB")
