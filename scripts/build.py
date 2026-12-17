"""Draw project icons with uv run --with pillow scripts/build.py."""

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

INK = [
    (0, "#7F9CC4"),
    (30, "#C9D3DC"),
    (55, "#EFE6D2"),
    (80, "#F1CB90"),
    (100, "#D9995A"),
]
NIGHT = "#0F1A2E"
CREAM = "#F6E7C8"
GOLD, CORAL, AQUA, BLUE = "#ffbe65", "#ff8168", "#74dfdc", "#859fc5"


def brickellstatus(d):
    d.ellipse((13, 6, 23, 16), GOLD)
    d.rectangle((12, 13, 24, 16), NIGHT)
    for side in (-1, 1):
        x = 18 + 11 * side
        d.rectangle((x - 1, 19, x + 1, 24), AQUA)
        d.line((x, 19, x - 6 * side, 11), CREAM, 2)
        d.line((x, 19, x + 4 * side, 19), AQUA, 2)
    d.polygon([(14, 22), (18, 15), (18, 22)], CREAM)
    d.line((14, 24, 22, 24), CORAL)
    for i in range(3):
        d.line((5 + i * 9, 27, 11 + i * 9, 27), BLUE)


def oxtun(d):
    d.ellipse((4, 4, 31, 31), "#a6d0ff")
    d.ellipse((13, 6, 30, 23), "#2f74e4")
    d.ellipse((19, 10, 29, 20), NIGHT)
    d.ellipse((22, 13, 26, 17), GOLD)


def qwen4_forge(d):
    for pin in (11, 15, 19, 23):
        d.rectangle((pin, 4, pin + 1, 31), BLUE)
        d.rectangle((4, pin, 31, pin + 1), BLUE)
    d.rectangle((7, 7, 28, 28), NIGHT, outline=AQUA, width=2)
    d.polygon(
        [
            (12, 21),
            (13, 16),
            (15, 18),
            (18, 10),
            (21, 17),
            (23, 15),
            (24, 21),
            (21, 25),
            (15, 25),
        ],
        CORAL,
    )
    d.polygon([(15, 23), (18, 16), (21, 23), (19, 25), (17, 25)], GOLD)
    d.rectangle((17, 22, 19, 24), CREAM)


def pelopower(d):
    d.ellipse((5, 5, 30, 30), outline=CORAL, width=2)
    d.ellipse((9, 9, 26, 26), outline=BLUE)
    d.polygon([(20, 7), (11, 19), (17, 19), (15, 28), (25, 15), (19, 15)], GOLD)


def mercs(d):
    d.polygon(
        [
            (4, 25),
            (7, 13),
            (11, 10),
            (24, 10),
            (28, 13),
            (31, 25),
            (28, 27),
            (23, 22),
            (12, 22),
            (7, 27),
        ],
        CREAM,
    )
    d.rectangle((9, 15, 15, 17), NIGHT)
    d.rectangle((11, 13, 13, 19), NIGHT)
    d.rectangle((22, 16, 24, 18), CORAL)
    d.rectangle((25, 13, 27, 15), BLUE)
    d.line((16, 12, 20, 12), GOLD)


def librepods(d):
    for x, y, side in ((11, 8, 1), (24, 13, -1)):
        d.ellipse((x - 5, y, x + 5, y + 9), CREAM)
        d.rectangle((x - 1, y + 6, x + 1, y + 16), CREAM)
        d.line((x - 1, y + 16, x + 1, y + 16), AQUA)
        d.line((x + 3 * side, y + 3, x + 3 * side, y + 6), NIGHT, 2)


def goose(d):
    d.arc((6, 6, 29, 29), 25, 155, BLUE, 2)
    d.arc((6, 6, 29, 29), 205, 335, BLUE, 2)
    d.line(
        [(3, 18), (11, 18), (14, 13), (18, 24), (21, 10), (24, 18), (32, 18)], AQUA, 2
    )
    d.rectangle((30, 17, 32, 19), CORAL)


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    for icon in (
        brickellstatus,
        oxtun,
        qwen4_forge,
        pelopower,
        mercs,
        librepods,
        goose,
    ):
        image = Image.new("RGB", (36, 36), NIGHT)
        icon(ImageDraw.Draw(image))
        slug = icon.__name__.replace("_", "-")
        image.resize((108, 108), Image.Resampling.NEAREST).save(ASSETS / f"{slug}.png")
