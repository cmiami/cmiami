#!/usr/bin/env python3
"""Builds the profile README assets.

    uv run --with pillow scripts/build.py art/hero.png

Everything is drawn from the Tottori dunes swatch: five stops, mezzotint
grain. The art is reduced to a true 1-bit pixel grid and its ink is tinted
by the gradient.
"""
import base64
import io
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

STOPS = [(0, "#1A2B4A"), (25, "#476285"), (50, "#B2B4AF"), (75, "#CCA371"), (100, "#A9733F")]
# Lifted versions of the same stops, used for ink on the dark art panel.
INK = [(0, "#7F9CC4"), (30, "#C9D3DC"), (55, "#EFE6D2"), (80, "#F1CB90"), (100, "#D9995A")]
NIGHT = "#0F1A2E"
CREAM = "#F6E7C8"
DARK_TEXT = "#141C2B"

MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
SANS = "'Helvetica Neue', Helvetica, Arial, 'Liberation Sans', sans-serif"

BIO = ["product", "security champion", "former chef", "small business owner", "customer + data obsessed"]


def gradient(id_, stops, x2=0, y2=1):
    rows = "".join(f'<stop offset="{o}%" stop-color="{c}"/>' for o, c in stops)
    return f'<linearGradient id="{id_}" x1="0" y1="0" x2="{x2}" y2="{y2}">{rows}</linearGradient>'


def grain(id_, freq=0.3, seed=7, animate=False):
    """Mezzotint: fractal noise thresholded into hard light flecks."""
    anim = (
        '<animate attributeName="seed" values="7;19;3;11" dur="2.4s" calcMode="discrete" repeatCount="indefinite"/>'
        if animate
        else ""
    )
    return (
        f'<filter id="{id_}" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">'
        f'<feTurbulence type="fractalNoise" baseFrequency="{freq}" numOctaves="1" seed="{seed}">{anim}</feTurbulence>'
        '<feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  22 0 0 0 -13.4" result="flecks"/>'
        '<feComposite in="SourceGraphic" in2="flecks" operator="in"/>'
        "</filter>"
    )


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;")


def art_data_uri(src, grid=(480, 320)):
    from PIL import Image

    im = Image.open(src).convert("L")
    # centre-crop to the grid's aspect, then drop onto the pixel grid
    w, h = im.size
    target = grid[0] / grid[1]
    if w / h > target:
        nw = int(h * target)
        im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = int(w / target)
        im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    im = im.resize(grid, Image.BOX).point(lambda v: 255 if v > 118 else 0)
    # white ink becomes an alpha mask; the SVG paints the gradient through it
    out = Image.new("LA", grid, (255, 0))
    out.putalpha(im)
    buf = io.BytesIO()
    out.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def hero(src):
    W, H, SW = 1200, 640, 240  # canvas, swatch strip width
    PW = W - SW
    bh = H / 5
    blocks = []
    for i, ((pct, colour), label) in enumerate(zip(STOPS, BIO)):
        fg = CREAM if i in (0, 1, 4) else DARK_TEXT
        y = i * bh
        blocks.append(
            f'<rect x="0" y="{y}" width="{SW}" height="{bh}" fill="{colour}"/>'
            f'<g font-family="{MONO}" fill="{fg}">'
            # one animation from t=0, so the label is simply visible wherever SMIL does not run
            f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;{(0.25 + i * 0.18) / (0.75 + i * 0.18):.3f};1" dur="{0.75 + i * 0.18:.2f}s" fill="freeze"/>'
            f'<text x="22" y="{y + 34}" font-size="13" opacity="0.6">{colour}</text>'
            f'<text x="22" y="{y + 56}" font-size="14" font-weight="700">{esc(label)}</text>'
            "</g>"
        )
    uri = art_data_uri(src)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" role="img" aria-label="cmiami. Product, security champion, former chef, small business owner, customer and data obsessed.">
<defs>
{gradient("ink", INK)}
{grain("mezzo", 0.32, animate=True)}
<mask id="art" maskUnits="userSpaceOnUse" x="{SW}" y="0" width="{PW}" height="{H}">
<image x="{SW}" y="0" width="{PW}" height="{H}" href="{uri}" xlink:href="{uri}" style="image-rendering:pixelated" preserveAspectRatio="xMidYMid slice"/>
</mask>
<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0.05"/><stop offset="1" stop-color="#fff" stop-opacity="0.16"/></linearGradient>
<clipPath id="frame"><rect width="{W}" height="{H}" rx="14"/></clipPath>
</defs>
<g clip-path="url(#frame)">
<rect width="{W}" height="{H}" fill="{NIGHT}"/>
<rect x="{SW}" width="{PW}" height="{H}" fill="url(#fade)" filter="url(#mezzo)" opacity="0.55"/>
<rect x="{SW}" width="{PW}" height="{H}" fill="url(#ink)" mask="url(#art)"/>
{"".join(blocks)}
<g font-family="{MONO}" fill="{CREAM}">
<text x="{SW + 28}" y="44" font-size="20" font-weight="700">cmiami<tspan opacity="0.45" font-weight="400">/README</tspan></text>
</g>
</g>
</svg>
"""


def card(index, name, line1, line2, tag, colour, light_bg=False):
    W, H = 600, 240
    fg = DARK_TEXT if light_bg else CREAM
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(name)}: {esc(line1)} {esc(line2)}">
<defs>{grain("mezzo", 0.2, seed=index * 5 + 2)}<clipPath id="frame"><rect width="{W}" height="{H}" rx="12"/></clipPath>
<linearGradient id="dens" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0.06"/><stop offset="1" stop-color="#fff" stop-opacity="0.3"/></linearGradient></defs>
<g clip-path="url(#frame)">
<rect width="{W}" height="{H}" fill="{colour}"/>
<rect width="{W}" height="{H}" fill="url(#dens)" filter="url(#mezzo)"/>
<g font-family="{MONO}" fill="{fg}">
<text x="28" y="44" font-size="17" font-weight="700">{index:02d}<tspan opacity="0.5" font-weight="400">/05</tspan></text>
<rect x="{W - 28 - len(tag) * 9.4 - 30}" y="21" width="{len(tag) * 9.4 + 30}" height="34" rx="17" fill="none" stroke="{fg}" stroke-opacity="0.55"/>
<text x="{W - 28 - (len(tag) * 9.4 + 30) / 2}" y="43" font-size="15" text-anchor="middle">{esc(tag)}</text>
<text x="28" y="186" font-size="16" opacity="0.88">{esc(line1)}</text>
<text x="28" y="210" font-size="16" opacity="0.88">{esc(line2)}</text>
</g>
<text x="26" y="142" font-family="{SANS}" font-size="50" font-weight="500" letter-spacing="-1.5" fill="{fg}">{esc(name)}</text>
</g>
</svg>
"""


def rule():
    W, H = 1200, 56
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="gradient: tottori dunes, effect: mezzotint, grain: 4 px">
<defs>{gradient("g", STOPS, x2=1, y2=0)}{grain("mezzo", 0.3, seed=4)}<clipPath id="frame"><rect width="{W}" height="{H}" rx="12"/></clipPath></defs>
<g clip-path="url(#frame)">
<rect width="{W}" height="{H}" fill="url(#g)"/>
<rect width="{W}" height="{H}" fill="#fff" opacity="0.2" filter="url(#mezzo)"/>
<g font-family="{MONO}" font-size="15">
<text x="24" y="34" fill="{CREAM}">--gradient-tottori-dunes</text>
<text x="{W - 24}" y="34" fill="{DARK_TEXT}" text-anchor="end">effect mezzotint · grain 4 px</text>
</g>
</g>
</svg>
"""


CARDS = [
    ("brickellstatus", "BrickellStatus", "Advance warning for the Brickell Avenue", "Bridge, on e-paper.", "rust", STOPS[0][1], False),
    ("pelopower", "pelopower", "Peloton power and cadence into Garmin.", "One Bluetooth pairing.", "java", STOPS[1][1], False),
    ("mercs", "mercs-playtest", "Playtest builds for Mercs.", "WebGL.", "game", STOPS[2][1], True),
    ("librepods", "librepods", "AirPods, off the leash.", "Fork.", "kotlin", STOPS[3][1], True),
    ("goose", "goose", "Self-hosted WHOOP biometrics.", "Fork.", "rust", STOPS[4][1], False),
]


def main():
    ASSETS.mkdir(exist_ok=True)
    for i, (slug, name, l1, l2, tag, colour, light) in enumerate(CARDS, 1):
        (ASSETS / f"card-{slug}.svg").write_text(card(i, name, l1, l2, tag, colour, light))
    (ASSETS / "rule.svg").write_text(rule())
    if len(sys.argv) > 1:
        out = ASSETS / (sys.argv[2] if len(sys.argv) > 2 else "hero.svg")
        out.write_text(hero(sys.argv[1]))
        print(out, out.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
