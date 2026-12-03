#!/usr/bin/env python3
"""Builds the project cards for the profile README.

    python3 scripts/build.py

The hero is rendered separately by scripts/scene.py.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

STOPS = [(0, "#1A2B4A"), (25, "#476285"), (50, "#B2B4AF"), (75, "#CCA371"), (100, "#A9733F")]
# Lifted versions of the same stops, used for ink on a dark ground.
INK = [(0, "#7F9CC4"), (30, "#C9D3DC"), (55, "#EFE6D2"), (80, "#F1CB90"), (100, "#D9995A")]
NIGHT = "#0F1A2E"
CREAM = "#F6E7C8"
DARK_TEXT = "#141C2B"

MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
SANS = "'Helvetica Neue', Helvetica, Arial, 'Liberation Sans', sans-serif"



def gradient(id_, stops, x2=0, y2=1):
    rows = "".join(f'<stop offset="{o}%" stop-color="{c}"/>' for o, c in stops)
    return f'<linearGradient id="{id_}" x1="0" y1="0" x2="{x2}" y2="{y2}">{rows}</linearGradient>'


def grain(id_, freq=0.3, seed=7):
    """Mezzotint: fractal noise thresholded into hard light flecks."""
    return (
        f'<filter id="{id_}" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">'
        f'<feTurbulence type="fractalNoise" baseFrequency="{freq}" numOctaves="1" seed="{seed}"/>'
        '<feColorMatrix values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  22 0 0 0 -13.4" result="flecks"/>'
        '<feComposite in="SourceGraphic" in2="flecks" operator="in"/>'
        "</filter>"
    )


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;")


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


if __name__ == "__main__":
    main()
