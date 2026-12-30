"""Small SVG toolkit. Standard library only."""
import base64
import json
import re
from datetime import date
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
METRICS = json.loads((HERE / "fonts" / "metrics.json").read_text(encoding="utf-8"))
FALLBACK = {"barlow": "Arial Narrow, sans-serif", "plex": "Consolas, monospace"}
MARK = "<!-- drawn by generator/render.py -->"  # only files carrying this are ever replaced or deleted

# Everything looks finished without motion too, for anyone who has turned it off.
MOTION = """
@keyframes flow{to{stroke-dashoffset:-20}}
@keyframes ping{from{transform:scale(1);opacity:.7}to{transform:scale(5);opacity:0}}
@keyframes twinkle{50%{opacity:.25}}
@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}
@keyframes fill{from{stroke-dashoffset:var(--part)}to{stroke-dashoffset:0}}
@keyframes rise{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@keyframes bob{50%{transform:translateY(-4px)}}
.flow{stroke-dasharray:6 14;animation:flow 1.8s linear infinite}
.ping{transform-box:fill-box;transform-origin:center;animation:ping 3.4s ease-out infinite}
.twinkle{animation:twinkle 4s ease-in-out infinite}
.draw{stroke-dasharray:1;animation:draw 1.8s ease-out both}
.fill{animation:fill 1.6s ease-out both}
.rise{animation:rise .9s ease-out both}
.bob{animation:bob 7s ease-in-out infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def num(value):
    """Compact number formatting keeps the files small."""
    return f"{value:.2f}".rstrip("0").rstrip(".") if isinstance(value, float) else str(value)


def short_date(day):
    d = date.fromisoformat(day)
    return f"{d.strftime('%b')} {d.day}"


def width(text, font, size, spacing=0):
    table = METRICS[font]
    return sum(table.get(c, 0.6) for c in text) * size + spacing * len(text)


def wrap(text, font, size, limit):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if line and width(trial, font, size) > limit:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]


def rich_lines(text, font, size, limit):
    """Wrap Markdown with **bold** and [links](...). Returns lines of (words, strong) runs. Link text counts as strong."""
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"**\1**", " ".join(text.split())).replace("****", "")
    letters = [(c, i % 2 == 1) for i, part in enumerate(text.split("**")) for c in part]
    plain, lines, at = "".join(c for c, _ in letters), [], 0
    for line in wrap(plain, font, size, limit):
        runs = []
        for c, strong in letters[at:at + len(line)]:
            if runs and runs[-1][1] == strong:
                runs[-1][0] += c
            else:
                runs.append([c, strong])
        lines.append([(words, strong) for words, strong in runs])
        at += len(line) + 1
    return lines


class Canvas:
    """One image. x0 moves the window, so neighbours can share one set of coordinates."""

    def __init__(self, w, h, x0=0):
        self.w, self.h, self.x0 = w, h, x0
        self.fonts, self.defs, self.body = set(), [], []
        self.taken = []  # boxes that background stars must keep clear of

    def define(self, markup):
        self.defs.append(markup)

    def add(self, markup):
        self.body.append(markup)

    def text(self, x, y, text, font, size, fill, anchor="start", spacing=0):
        self.fonts.add(font)
        attrs = f' text-anchor="{anchor}"' if anchor != "start" else ""
        attrs += f' letter-spacing="{num(spacing)}"' if spacing else ""
        self.add(f'<text x="{num(x)}" y="{num(y)}" font-family="{font}" font-size="{num(size)}" '
                 f'fill="{fill}"{attrs}>{escape(str(text))}</text>')
        wide = width(str(text), font, size, spacing)
        left = x - wide * {"start": 0, "middle": 0.5, "end": 1}[anchor]
        self.taken.append((left, y - size, left + wide, y + size * 0.3))
        return wide

    def rich(self, x, y, runs, font, strong_font, size, fill, strong_fill):
        """One line in which some words stand out."""
        self.fonts |= {font, strong_font}
        words = "".join(f'<tspan font-family="{strong_font}" fill="{strong_fill}">{escape(w)}</tspan>' if strong else escape(w) for w, strong in runs)
        self.add(f'<text x="{num(x)}" y="{num(y)}" font-family="{font}" font-size="{num(size)}" fill="{fill}">{words}</text>')

    def ring(self, x, y, r, share, color, sw):
        """Part of a circle, clockwise from the top."""
        around = 2 * 3.14159265 * r
        self.add(f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r)}" fill="none" stroke="{color}" stroke-width="{num(sw)}" '
                 f'class="fill" style="--part:{num(around * share)}" '
                 f'stroke-dasharray="{num(around * share)} {num(around + 1)}" transform="rotate(-90 {num(x)} {num(y)})"/>')

    def rect(self, x, y, w, h, fill="none", stroke=None, r=0, sw=1, extra=""):
        line = f' stroke="{stroke}" stroke-width="{num(sw)}"' if stroke else ""
        rounded = f' rx="{num(r)}"' if r else ""
        self.taken.append((x, y, x + w, y + h))
        self.add(f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" fill="{fill}"{line}{rounded} {extra}/>')

    def path(self, d, stroke="none", sw=1, fill="none", extra=""):
        self.add(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{num(sw)}" {extra}/>')

    def circle(self, x, y, r, fill="none", stroke=None, sw=1, extra=""):
        line = f' stroke="{stroke}" stroke-width="{num(sw)}"' if stroke else ""
        self.add(f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r)}" fill="{fill}"{line} {extra}/>')

    def logo(self, svg, x, y, size):
        """A colour logo from logos.json."""
        root, body = svg.split(">", 1)
        self.taken.append((x, y, x + size, y + size))
        self.add(f'{root} x="{num(x)}" y="{num(y)}" width="{num(size)}" height="{num(size)}">{body}')

    def render(self, title):
        faces = "".join(
            f"@font-face{{font-family:{name};src:url(data:font/woff2;base64,"
            f"{base64.b64encode((HERE / 'fonts' / f'{name}.woff2').read_bytes()).decode()})}}"
            for name in sorted(self.fonts)
        )
        # A generic fallback keeps text readable if an embedded font is ever blocked.
        body = "\n".join(self.body)
        for name in self.fonts:
            body = body.replace(f'font-family="{name}"', f'font-family="{name}, {FALLBACK[name.split("-")[0]]}"')
        # preserveAspectRatio none: a browser rounds image sizes to whole pixels, and this makes the drawing fill them.
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{num(self.w)}" height="{num(self.h)}" '
            f'viewBox="{num(self.x0)} 0 {num(self.w)} {num(self.h)}" preserveAspectRatio="none" role="img">{MARK}<title>{escape(title)}</title>'
            f"<style>{faces}{MOTION}</style><defs>{''.join(self.defs)}</defs>\n{body}\n</svg>\n"
        )


def level(count):
    return 0 if count == 0 else 1 if count < 4 else 2 if count < 8 else 3 if count < 15 else 4


def calendar_3d(canvas, weeks, x, y, ramp, flat, edge, a=12.6, b=4.7, tall=90):
    """Isometric calendar. ramp holds (top, left, right) colours for levels 1-4."""
    peak = max(n for w in weeks for _, n in w) or 1
    s = 0.86  # leaves a small gap between tiles
    tiles, bars = [], []
    for i, week in enumerate(weeks):
        for day, count in week:
            j = (date.fromisoformat(day).weekday() + 1) % 7
            px, py = x + (i - j) * a, y + (i + j) * b
            top = f"M{num(px)} {num(py)}l{num(a * s)} {num(b * s)} {num(-a * s)} {num(b * s)} {num(-a * s)} {num(-b * s)}z"
            if count == 0:
                tiles.append(top)
                continue
            bars.append((i + j, px, py, max(3.0, tall * count / peak), level(count)))
    canvas.path("".join(tiles), edge, 0.5, flat)
    for _, px, py, h, lv in sorted(bars):
        t, left, right = ramp[lv - 1]
        w, d = a * s, b * s
        canvas.path(f"M{num(px - w)} {num(py + d - h)}l{num(w)} {num(d)}v{num(h)}l{num(-w)} {num(-d)}z", fill=left)
        canvas.path(f"M{num(px + w)} {num(py + d - h)}l{num(-w)} {num(d)}v{num(h)}l{num(w)} {num(-d)}z", fill=right)
        if lv == 4:
            canvas.path(f"M{num(px)} {num(py - h)}l{num(w)} {num(d)} {num(-w)} {num(d)} {num(-w)} {num(-d)}z", fill=right)
        extra = f'class="twinkle" style="animation-delay:-{px % 4:.1f}s"' if lv == 4 else ""  # the busiest days shimmer
        canvas.path(f"M{num(px)} {num(py - h)}l{num(w)} {num(d)} {num(-w)} {num(d)} {num(-w)} {num(-d)}z", fill=t, extra=extra)
