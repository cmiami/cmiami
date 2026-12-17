"""A terminal drawn directly on the 43 × 33 pixel CRT."""

from build import AQUA, CORAL, CREAM, GOLD
from PIL import Image, ImageDraw

# Each digit is a three-bit row, top to bottom. Narrow spaces leave room
# for a cursor at the end of the command.
# fmt: off
GLYPHS = {
    ">": "42124", ".": "00002", ":": "02020", "(": "24442", ")": "21112",
    "0": "75557", "1": "26227", "3": "71717", "4": "55711", "7": "71122",
    "8": "75757", "a": "00357", "b": "44656", "d": "11353", "e": "00763",
    "f": "34744", "i": "20222", "k": "44565", "l": "44443", "n": "00655",
    "o": "00757", "p": "06564", "r": "00644", "t": "02723", "u": "00557",
    "w": "05557", "x": "00525",
}
# fmt: on

COMMAND = "ox run br"
# Slightly irregular touch typing, with a pause before Enter.
KEYSTROKES = (0.39, 0.50, 0.59, 0.72, 0.81, 0.88, 1.00, 1.11, 1.20)
# Time, output, color, print duration, layer download duration.
OUTPUT = (
    (1.40, "pull br...", CREAM, 0.16, 0),
    (1.63, "7fe1", AQUA, 0.07, 0.24),
    (1.88, "b43e", AQUA, 0.07, 0.24),
    (2.13, " br.init()", CREAM, 0.16, 0),
    (2.42, " br.draw()", AQUA, 0.16, 0),
    (2.69, "ok :8080", GOLD, 0.15, 0),
)


def write(draw, x, y, text, color):
    for char in text:
        if char == " ":
            x += 2
            continue
        for row, bits in enumerate(GLYPHS[char]):
            for col, bit in enumerate((4, 2, 1)):
                if int(bits) & bit:
                    draw.point((x + col, y + row), color)
        x += 4
    return x


def console(screen, age):
    """Type the prompt, stream layer progress, then scroll into the app log."""
    draw = ImageDraw.Draw(screen)
    scroll = sum(min(1, max(0, (age - start) / 0.12)) for start, *_ in OUTPUT[4:])
    top = -round(6 * scroll)
    count = sum(age >= t for t in KEYSTROKES)
    write(draw, 1, top, ">", CORAL)
    end = write(draw, 7, top, COMMAND[:count], AQUA)
    if age < 0.21 or KEYSTROKES[0] <= age < 1.35:
        draw.rectangle((end, top, end + 2, top + 4), GOLD)
    for row, (start, text, color, duration, download) in enumerate(OUTPUT, 1):
        elapsed = age - start
        if elapsed < 0:
            break
        y = top + 6 * row
        count = 1 + int(elapsed / duration * len(text))
        write(draw, 1, y, text[:count], color)
        if download and elapsed >= duration:
            width = min(19, round(19 * (elapsed - duration) / download))
            draw.rectangle((20, y + 1, 39, y + 3), "#2b5164")
            draw.rectangle((20, y + 1, 20 + width, y + 3), "#59b0af")
            draw.point((20 + width, y + 2), CREAM)


def scan(screen, age, until):
    """Reveal the console and then the bridge with a downward CRT scan."""
    wipe = 0.18
    if age >= until + wipe:
        return
    width, height = screen.size
    # Clip to five full rows, keeping the bezel clear during each scroll.
    terminal = Image.new("RGB", screen.size, screen.getpixel((0, 0)))
    viewport = terminal.crop((0, 2, width, height - 2))
    console(viewport, age)
    terminal.paste(viewport, (0, 2))
    first = round(height * max(0, age - until) / wipe)
    last = round(height * min(1, age / wipe))
    screen.paste(terminal.crop((0, first, width, last)), (0, first))
    if age < wipe or age >= until:
        y = last if age < wipe else first
        ImageDraw.Draw(screen).line((0, y, width - 1, y), "#438790")
