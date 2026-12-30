"""One-time development tool: trim the fonts.

The results are committed, so the daily run never needs this file or its packages.
    pip install fonttools brotli
    python generator/tools/build_assets.py
"""
import io
import json
import urllib.request
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).parent.parent
CDN = "https://cdn.jsdelivr.net/npm"
FONTS = {
    "barlow-600": ("barlow-condensed", "600-normal"),
    "plex-400": ("ibm-plex-mono", "400-normal"),
    "plex-600": ("ibm-plex-mono", "600-normal"),
}
CHARS = "".join(chr(c) for c in range(32, 127)) + "\u00b7\u2013\u2014\u2019\u00d7\u2026"


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def fonts():
    out = ROOT / "fonts"
    out.mkdir(exist_ok=True)
    metrics = {}
    for name, (family, style) in FONTS.items():
        raw = get(f"{CDN}/@fontsource/{family}/files/{family}-latin-{style}.woff2")
        font = TTFont(io.BytesIO(raw))
        options = subset.Options()
        options.flavor = "woff2"
        options.layout_features = ["kern"]
        options.hinting = False
        options.desubroutinize = True
        trimmer = subset.Subsetter(options)
        trimmer.populate(text=CHARS)
        trimmer.subset(font)
        subset.save_font(font, str(out / f"{name}.woff2"), options)
        units, cmap, advance = font["head"].unitsPerEm, font.getBestCmap(), font["hmtx"]
        metrics[name] = {c: round(advance[cmap[ord(c)]][0] / units, 4) for c in CHARS if ord(c) in cmap}
        licence = out / f"LICENSE-{family}.txt"
        if not licence.exists():
            licence.write_bytes(get(f"{CDN}/@fontsource/{family}/LICENSE"))
        print(name, (out / f"{name}.woff2").stat().st_size)
    (out / "metrics.json").write_text(json.dumps(metrics), encoding="utf-8")


if __name__ == "__main__":
    fonts()
