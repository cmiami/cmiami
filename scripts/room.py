"""Light the existing 480 × 320 print, keeping all new ink on its pixel grid."""

import numpy as np
from build import AQUA, ROOT
from PIL import Image, ImageDraw

W, H = 480, 320
DARK = "#0b1023"
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16


def rgb(color):
    return tuple(bytes.fromhex(color[1:]))


def gradient(stops, position):
    values, colors = zip(*stops)
    channels = zip(*(rgb(c) for c in colors))
    return np.stack([np.interp(position, values, c) for c in channels], -1).astype(
        "uint8"
    )


def region(*vertices):
    layer = Image.new("1", (W, H))
    ImageDraw.Draw(layer).polygon(vertices, 1)
    return np.asarray(layer)


# Masks follow the gaps in art/hero.png. The outer contour keeps sunset
# light on the back wall out of the figure, cup, desk and monitor.
# fmt: off
FOREGROUND = region(
    (0,130),(85,112),(101,115),(119,117),(120,101),(107,86),(108,69),
    (114,60),(127,55),(140,57),(149,66),(151,77),(149,99),(138,107),
    (139,119),(146,125),(152,115),(164,105),(175,103),(194,103),
    (194,121),(190,126),(175,126),(166,129),(180,143),(193,154),
    (223,165),(229,170),(261,171),(279,160),(290,162),(300,169),
    (340,172),(350,170),(347,156),(357,100),(366,96),(420,96),
    (440,104),(441,157),(419,171),(395,174),(398,179),(451,177),
    (480,170),(480,320),(0,320)
)
PERSON = region(
    (95,33),(155,32),(160,64),(205,97),(199,137),(225,159),
    (250,167),(277,152),(302,158),(300,186),(218,189),(261,211),
    (274,262),(341,273),(349,319),(70,319),(100,217),(72,170),(73,115),(98,109)
)
DESK = region(
    (224,189),(279,186),(306,159),(361,162),(436,170),(437,177),
    (480,179),(480,320),(341,320),(340,260),(254,225)
)
CRT = region(
    (349,92),(433,90),(445,100),(445,161),(417,181),(377,181),(370,170),(338,164)
)
KEYS = region(
    (266,178),(276,178),(279,181),(296,180),(301,160),(344,162),
    (358,169),(376,171),(376,190),(342,207),(265,190)
)
PLANT = region(
    (442,182),(463,181),(480,181),(480,320),(447,320),(452,282),(453,254),
    (457,249),(449,247),(449,238),(428,239),(429,227),(421,211),(420,193)
)
# fmt: on


def room():
    art = Image.open(ROOT / "art/hero.png").convert("L")
    art.paste(0, (176, 61, 198, 100))  # steam
    art.paste(0, (361, 110, 411, 147))  # CRT
    ink = np.array(art) > 127
    y, x = np.indices(ink.shape)
    dither = BAYER[y % 4, x % 4] - 0.5

    def lamp(cx, cy, rx, ry):
        return np.maximum(0, 1 - np.hypot((x - cx) / rx, (y - cy) / ry)) ** 1.4

    def halftone(light):
        return np.round(light * 12 + dither) / 12

    sunset = lamp(286, 65, 206, 197)
    screen = lamp(370, 144, 150, 129)
    head = lamp(131, 67, 92, 91)
    shade = gradient(
        [
            (0, DARK),
            (0.18, "#171d37"),
            (0.37, "#312540"),
            (0.62, "#64324c"),
            (0.84, "#a65459"),
        ],
        halftone(0.76 * sunset + 0.12 * screen + 0.47 * head),
    )
    shade[FOREGROUND] = rgb(DARK)
    reflected = (
        0.65 * lamp(130, 70, 42, 42)
        + 0.40 * lamp(184, 137, 157, 142)
        + 0.25 * lamp(262, 178, 62, 33)
    )
    subject = PERSON & FOREGROUND
    shade[subject] = gradient(
        [(0, DARK), (0.34, "#1a1930"), (0.8, "#54263b"), (1, "#782d3b")],
        halftone(reflected)[subject],
    )
    shade[CRT & FOREGROUND] = rgb("#101e32")

    # Keep the side objects in blue shadow. Warm edges lead from the
    # figure's head and cup to the wrist, giving way to cooler screen light.
    tone = gradient(
        [
            (0, "#354569"),
            (0.16, "#606a96"),
            (0.34, "#a38eac"),
            (0.65, "#ffc692"),
            (1, "#fff0c1"),
        ],
        sunset + 0.22 * screen + 0.065,
    )
    light = (
        0.10
        + 0.75 * lamp(158, 81, 109, 141)
        + 0.59 * lamp(215, 142, 150, 142)
        + 0.24 * lamp(104, 173, 90, 164)
        + 0.51 * lamp(320, 170, 99, 90)
    )
    tone[PERSON] = gradient(
        [
            (0, "#293867"),
            (0.14, "#596396"),
            (0.29, "#967799"),
            (0.43, "#d5827d"),
            (0.62, "#ffb070"),
            (0.84, "#fff2c9"),
        ],
        light[PERSON],
    )
    spill = (
        0.50 * lamp(364, 157, 108, 85)
        + 0.50 * lamp(266, 172, 220, 100)
        + 0.25 * lamp(443, 152, 87, 80)
    )
    tone[DESK] = gradient(
        [
            (0, "#354566"),
            (0.10, "#744b72"),
            (0.24, "#b36472"),
            (0.44, "#f79576"),
            (0.60, "#ffc994"),
            (0.80, "#fff2c7"),
        ],
        spill[DESK],
    )
    tone[CRT] = gradient(
        [
            (0, "#3a4f7d"),
            (0.21, "#677da0"),
            (0.47, "#9ecdc9"),
            (0.73, "#eed4ac"),
            (1, "#fff0be"),
        ],
        (lamp(351, 106, 146, 135) + 0.27 * sunset)[CRT],
    )
    tone[KEYS] = gradient(
        [(162, "#e0ece2"), (187, "#9ecaca"), (205, "#6189a4")], y[KEYS]
    )
    tone[PLANT] = gradient(
        [(175, "#96c7c2"), (198, "#608ca1"), (240, "#585886"), (320, "#394163")],
        y[PLANT],
    )

    pane = (x >= 224) & (x <= 336) & (y >= 11) & (y <= 100)
    shade[pane] = rgb("#13142d")
    bands = 4 * np.floor(y / 4 + dither + 0.5)
    tone[pane] = gradient(
        [
            (11, "#424c91"),
            (42, "#b25b93"),
            (67, "#f4746c"),
            (85, "#ffbd63"),
            (88, "#d7758b"),
            (92, "#79558c"),
            (100, "#3b447b"),
        ],
        np.where(y > 85, y, bands)[pane],
    )
    ink[66:85, 286:325] = True  # cover the original outline of the sun
    shade[ink] = tone[ink]
    sun = ((x - 305) ** 2 + (y - 85) ** 2 <= 17**2) & (y < 85)
    shade[sun] = rgb("#fff2aa")
    image = Image.fromarray(shade)
    draw = ImageDraw.Draw(image)
    skyline(draw)
    draw.line((365, 156, 367, 156), AQUA)
    return image


def skyline(draw):
    buildings = [
        (254, 4, 5),
        (260, 5, 8),
        (264, 4, 14),
        (269, 3, 6),
        (274, 5, 9),
        (280, 4, 5),
        (285, 3, 3),
        (322, 3, 4),
        (326, 5, 13),
        (332, 4, 8),
    ]
    for x, width, height in buildings:
        roof = 84 - height
        draw.rectangle((x, roof, x + width, 84), "#784363")
        edge = x + width if x < 305 else x
        draw.line((edge, roof, edge, 84), "#b85964")
        for h in range(4, height, 4):
            draw.point((x + 1, 84 - h), "#ffae7a")
    draw.line((266, 67, 266, 70), "#784363")
    draw.line((328, 69, 328, 71), "#784363")
    draw.line((291, 78, 319, 78), "#ffd78a")
    draw.line((289, 82, 321, 82), "#ffbb68")
