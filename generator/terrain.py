"""The contour lines behind the page, like those on a map.

They come from one formula over the whole sheet, so each strip can draw its own part and still meet its neighbours.
"""
from functools import lru_cache
from math import floor, sin

CELL = 10
STEP = 1.4  # height between two lines. Smaller means more lines


def height(x, y):
    return (sin(x / 175 + 1.3 * sin(y / 330)) + sin(y / 240 + 1.2 * sin(x / 270) + 0.7)
            + 0.7 * sin((x + y) / 205 + 2) + 0.35 * sin((x - 1.4 * y) / 120))


@lru_cache(maxsize=None)
def contours(left, right, top, bottom):
    """SVG path data for the lines inside a window, in sheet coordinates shifted so that top is y = -30."""
    columns = range(floor(left / CELL), floor(right / CELL) + 2)
    rows = range(floor(top / CELL), floor(bottom / CELL) + 2)
    z = {(i, j): height(i * CELL, j * CELL) / STEP for i in columns for j in rows}
    points, links = {}, {}
    for i in columns[:-1]:
        for j in rows[:-1]:
            corners = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            values = [z[c] for c in corners]
            for level in range(floor(min(values)) + 1, floor(max(values)) + 1):
                hits = []
                for k in range(4):
                    a, b = sorted((corners[k], corners[(k + 1) % 4]))
                    if (z[a] < level) != (z[b] < level):
                        t = (level - z[a]) / (z[b] - z[a])
                        key = (a, b, level)
                        points[key] = ((a[0] + (b[0] - a[0]) * t) * CELL, (a[1] + (b[1] - a[1]) * t) * CELL - top - 30)
                        hits.append(key)
                for a, b in zip(hits[::2], hits[1::2]):
                    links.setdefault(a, []).append(b)
                    links.setdefault(b, []).append(a)
    done, path = set(), []
    # Open lines first, from an end; what is left are closed loops.
    for start in sorted(links, key=lambda key: (len(links[key]), key)):
        if start in done:
            continue
        line, at = [], start
        while at is not None:
            done.add(at)
            line.append(points[at])
            at = next((n for n in links[at] if n not in done), None)
        if len(links[start]) == 2:
            line.append(line[0])
        x, y = (round(v, 1) for v in line[0])
        path.append(f"M{x:g} {y:g}l")
        for px, py in line[1:]:
            dx, dy = round(px - x, 1), round(py - y, 1)
            path.append(f"{dx:g} {dy:g} ")
            x, y = x + dx, y + dy
    return "".join(path)
