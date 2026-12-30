"""Draws the page: one ink-blue map sheet with a single brass line running from my name to the trophies.

The sheet is cut into strips only where something has to be a link. Every strip is a window onto the same
840-wide sheet and is a multiple of 20 tall, so background, frame and line carry on across each cut.
"""
import random

import art
import cloud
import terrain
from svg import Canvas, calendar_3d, num, rich_lines, short_date, width, wrap

D, M, B = "barlow-600", "plex-400", "plex-600"
W, MID = 840, 420
LEFT, RIGHT = 40, 800

PALETTES = {  # signal is the brass line, calm the sage of the contour lines
    "dark": dict(bg="#0a0e1a", panel="#111829", line="#5b6884", faint="#222b40", ink="#eee9dc", dim="#aeb0b5",
                 signal="#e9ae5c", calm="#8fd6c5", star="#eee9dc", flat="#131b2d", edge="#222b40",
                 ramp=[("#2f5a5c", "#1e3d41", "#264b4e"), ("#5fa396", "#3c6f68", "#4d8a7f"),
                       ("#c99550", "#87622f", "#a87b40"), ("#f6c67c", "#b07c35", "#d39e55")]),
    "light": dict(bg="#f6f2e8", panel="#fffdf8", line="#7d8496", faint="#dfd9ca", ink="#151b2c", dim="#565c6b",
                  signal="#97590c", calm="#2f7a6b", star="#8fb0a6", flat="#ece6d8", edge="#d5cebd",
                  ramp=[("#bfd8cf", "#93b3a9", "#a9c6bc"), ("#6fae9f", "#467f72", "#5a9688"),
                        ("#dba557", "#a4742c", "#c08c40"), ("#b06c14", "#734304", "#91570b")]),
}
COLORS = {  # name: (dark mode, light mode)
    "cyan": ("#7ccbdc", "#1b6f83"), "violet": ("#b9aae8", "#6246a6"), "rose": ("#eb9c9c", "#a83a4b"), "green": ("#92d6a6", "#2b7347"),
    "amber": ("#e9ae5c", "#97590c"), "orange": ("#ec9468", "#ad4a1c"), "blue": ("#93b8ee", "#2b5a9e"),
}
CYCLE = list(COLORS)


def tint(name, p):
    return COLORS[name][p is PALETTES["light"]]


def mix(color, base, share):
    """A flat blend of two colours."""
    a, b = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (color, base))
    return "#" + "".join(f"{round(x * share + y * (1 - share)):02x}" for x, y in zip(a, b))


# ------------------------------------------------------------------ building blocks
def sheet(h, p, x0=0, w=W, first=False, last=False):
    """One strip. The drawing runs 30 past every cut, so an edge can never show. draw() adds the background."""
    s = Canvas(w, h, x0)
    top, bottom = 2 if first else -30, h - 2 if last else h + 30
    s.rect(2, top, W - 4, bottom - top, p["bg"])
    s.behind, s.reach = len(s.body), (top, bottom)
    s.rect(2, top, W - 4, bottom - top, "none", p["line"], 0, 1.2)
    s.taken.clear()
    for y, turn, on in ((top, 18, first), (bottom, -18, last)):
        if on:
            s.path(f"M2 {y + turn}V{y}H20M{W - 20} {y}H{W - 2}V{y + turn}", p["signal"], 3)
    return s


def background(s, p, at):
    """A few faint contour lines and stars. at is how far down the sheet this strip starts."""
    top, bottom = s.reach
    left, right = max(2, s.x0 - 10), min(W - 2, s.x0 + s.w + 10)
    front, s.body = s.body[s.behind:], s.body[:s.behind]
    s.define(f'<clipPath id="in"><rect x="2" y="{top}" width="{W - 4}" height="{bottom - top}"/></clipPath>')
    s.add('<g clip-path="url(#in)">')
    s.path(terrain.contours(left, right, at - 30, at + s.h + 30), p["calm"], 1, extra='stroke-opacity=".13" stroke-linejoin="round"')
    rng = random.Random(26)
    for i in range((at + s.h) // 22 + 1):
        x, y, r = 12 + rng.random() * (W - 24), i * 22 + rng.random() * 20 - at, 0.9 + rng.random() * 0.9
        clear = not any(a - 7 < x < c + 7 and b - 7 < y < d + 7 for a, b, c, d in s.taken)
        if clear and left < x < right and top + 3 < y < bottom - 3:
            s.circle(x, y, r, p["signal"] if i % 4 == 0 else p["star"], extra=f'class="twinkle" style="animation-delay:-{i * 0.9 % 4:.1f}s"')
    s.add("</g>")
    s.body += front


def wire(s, p, y0, y1, x=MID):
    """The brass line, with light running down it."""
    d = f"M{num(x)} {num(min(y0, y1))}V{num(max(y0, y1))}"
    s.path(d, mix(p["signal"], p["bg"], 0.5), 2.4)
    s.path(d, p["signal"], 2.4, extra='class="flow"')


def port(s, p, x, y, color=None):
    s.circle(x, y, 5, color or p["signal"])


def bus(s, p, y0, y1, y2, xs):
    """The line meets a cross bar at y1 that serves several blocks. y0 is on the line's side, y2 on theirs."""
    s.path(f"M{num(min(xs))} {y1}H{num(max(xs))}" + "".join(f"M{num(x)} {y1}V{y2}" for x in xs), p["line"], 2)
    wire(s, p, y0, y1)
    port(s, p, MID, y1)


def panel(s, p, x, y, w, h, line=None, fill=None):
    s.rect(x, y, w, h, fill or p["panel"], line or p["line"], 3, 1.6)


def node(s, p, y, icon, label):
    """A section name, sitting on the line. 44 tall."""
    label = label.upper()
    w = 20 + 24 + 12 + width(label, D, 30, 0.6) + 20
    x = MID - w / 2
    panel(s, p, x, y, w, 44, p["signal"], p["bg"])
    art.icon(s, icon, x + 20, y + 10, 24, p["signal"], 1.8)
    s.text(x + 56, y + 33, label, D, 30, p["ink"], spacing=0.6)


def heading(p, icon, label):
    s = sheet(100, p)
    wire(s, p, -10, 110)
    node(s, p, 28, icon, label)
    return s


# ------------------------------------------------------------------ top
def link_slots(count):
    """Where each link card sits, and the strip of the sheet its image covers."""
    gap = 16
    w = (RIGHT - LEFT - gap * (count - 1)) / count
    cards = [LEFT + i * (w + gap) for i in range(count)]
    edges = [0, *[x - gap / 2 for x in cards[1:]], W]
    return [{"card": x, "card_w": w, "x": a, "w": b - a} for x, a, b in zip(cards, edges, edges[1:])]


def hero(profile, st, p):
    about = [rich_lines(part, B, 18, RIGHT - LEFT - 48) for part in profile["about"].strip().split("\n\n")]
    about_h = 76 + sum(len(part) for part in about) * 27 + 12 * (len(about) - 1)
    h = -(-(490 + about_h + 40) // 20) * 20
    s = sheet(h, p, first=True)

    s.circle(LEFT + 10, 46, 5, stroke=p["signal"], sw=0.6, extra='class="ping"')
    art.icon(s, "pin", LEFT, 38, 20, p["signal"], 1.8)
    s.text(LEFT + 28, 54, profile["location"], M, 17, p["dim"])
    if st["views"]:
        count = f"{st['views']:,}"
        x = RIGHT - width("profile views", M, 17)
        s.text(x, 54, "profile views", M, 17, p["dim"])
        x -= 10 + width(count, B, 17)
        s.text(x, 54, count, B, 17, p["ink"])
        art.icon(s, "eye", x - 30, 37, 22, p["signal"], 1.8)

    name = profile["name"].upper()
    size = min(132, 132 * (RIGHT - LEFT) / width(name, D, 132, 1))
    s.add('<g class="rise">')
    s.text(MID, 196, name, D, size, p["ink"], "middle", 1)
    s.add("</g>")

    # The headline, set into a measuring line as wide as the page.
    size = min(19, 19 * 660 / width(profile["headline"], M, 19))
    half = width(profile["headline"], M, size) / 2 + 14
    for start, end in ((MID - half, LEFT), (MID + half, RIGHT)):
        s.path(f"M{num(start)} 236H{end}M{end} 227V245", p["signal"], 1.6, extra='class="draw" pathLength="1"')
    s.add('<g class="rise" style="animation-delay:.3s">')
    s.text(MID, 242, profile["headline"], M, size, p["ink"], "middle")
    s.add("</g>")

    # Title, the fields it covers, and back together into About.
    title = profile["title"]
    w = width(title, B, 21) + 56
    panel(s, p, MID - w / 2, 284, w, 54, p["signal"])
    s.text(MID, 318, title, B, 21, p["ink"], "middle")
    texts = [width(f, B, 17) for f in profile["fields"]]
    gap = 12
    pad = (RIGHT - LEFT - sum(texts) - gap * (len(texts) - 1)) / len(texts)
    x, mids = LEFT, []
    for w in texts:
        mids.append(x + (w + pad) / 2)
        x += w + pad + gap
    bus(s, p, 338, 361, 384, mids)
    bus(s, p, 490, 459, 428, mids)
    for field, w, cx in zip(profile["fields"], texts, mids):
        panel(s, p, cx - (w + pad) / 2, 384, w + pad, 44)
        s.text(cx, 412, field, B, 17, p["ink"], "middle")

    y, bottom = 490, 490 + about_h
    bus(s, p, bottom, h - 16, h + 10, [q["card"] + q["card_w"] / 2 for q in link_slots(len(profile["links"]))])
    wire(s, p, bottom, h + 10)
    panel(s, p, LEFT, y, RIGHT - LEFT, about_h)
    port(s, p, MID, y)
    port(s, p, MID, bottom)
    art.icon(s, "user", LEFT + 24, y + 19, 24, p["signal"], 1.8)
    s.text(LEFT + 58, y + 41, "ABOUT", D, 30, p["ink"], spacing=0.6)
    line = y + 80
    for part in about:
        for runs in part:
            s.rich(LEFT + 24, line, runs, M, B, 18, p["dim"], p["ink"])
            line += 27
        line += 12
    return s


def link(item, slot, p, logos):
    s = sheet(80, p, slot["x"], slot["w"])
    x, w = slot["card"], slot["card_w"]
    wire(s, p, -10, 90)
    s.path(f"M{num(x + w / 2)} -10V6", p["line"], 2)
    panel(s, p, x, 6, w, 56, p["signal"])
    if item["icon"] in art.ICONS:
        art.icon(s, item["icon"], x + 16, 23, 22, p["signal"], 1.8)
    else:
        s.logo(logos[item["icon"]], x + 15, 22, 24)
    size = min(17, 17 * (w - 82) / width(item["label"], B, 17))
    s.text(x + 46, 40, item["label"], B, size, p["ink"])
    art.arrow(s, x + w - 26, 39, p["dim"])
    return s


# ------------------------------------------------------------------ projects
def rows(projects):
    """Full projects one to a row, then small ones two to a row."""
    small = [q for q in projects if q["small"]]
    return [[q] for q in projects if not q["small"]] + [small[i:i + 2] for i in range(0, len(small), 2)]


def project(item, index, p, names, logos):
    """Cards alternate sides but always sit across the line, with a drawing of the project beside them."""
    text = wrap(item["text"], M, 17, 502)[:4]
    end = 124 + (len(text) - 1) * 24
    raw = end + (62 if item["tools"] else 26)
    tall = -(-(raw - 10) // 20) * 20 + 10
    s = sheet(tall + 70, p)
    color, y, w = tint(item["color"], p), 40, 550
    on_left = index % 2 == 0
    x = LEFT if on_left else RIGHT - w
    wire(s, p, -10, tall + 80)
    panel(s, p, x, y, w, tall, color, mix(color, p["panel"], 0.09))
    port(s, p, MID, y, color)
    port(s, p, MID, y + tall, color)
    s.text(x + 24, y + 36, item["kind"], M, 17, color)
    art.arrow(s, x + w - 35, y + 36, color)
    s.text(x + w - 46, y + 36, "Live demo" if item.get("live") else "Code", B, 17, p["ink"], "end")
    name = item["name"].upper()
    s.text(x + 23, y + 92, name, D, min(56, 56 * 500 / width(name, D, 56, 0.6)), p["ink"], spacing=0.6)
    for i, line in enumerate(text):
        s.text(x + 24, y + 124 + i * 24, line, M, 17, p["dim"])
    named = sum(40 + width(names[i], B, 15) + 18 for i in item["tools"]) - 18 <= 502
    at = x + 24
    for logo in item["tools"]:
        s.logo(logos[logo], at, y + end + 16, 32)
        at += 40 + (s.text(at + 40, y + end + 37, names[logo], B, 15, p["ink"]) + 18 if named else 0)
    s.path(f"M{x + w if on_left else x} {num(y + tall / 2)}h{26 if on_left else -26}", color, 2)
    s.taken.append((624 if on_left else 42, y + tall / 2 - 65, 798 if on_left else 216, y + tall / 2 + 65))
    art.picture(s, item["icon"], 624 if on_left else 42, y + tall / 2 - 65, p["line"], color, p["panel"])
    return s


def small_project(item, position, p):
    """Half a strip: a compact card, joined to the line that runs down the middle."""
    s = sheet(140, p, MID * position, MID)
    color, w = tint(item["color"], p), 352
    x = LEFT if position == 0 else RIGHT - w
    inner = x + w if position == 0 else x
    wire(s, p, -10, 150)
    s.path(f"M{MID} 70H{inner}", color, 2)
    panel(s, p, x, 14, w, 112, color, mix(color, p["panel"], 0.09))
    port(s, p, inner, 70, color)
    art.icon(s, item["icon"], x + 20, 32, 24, color, 1.8)
    name = item["name"].upper()
    s.text(x + 56, 54, name, D, min(30, 30 * 246 / width(name, D, 30, 0.5)), p["ink"], spacing=0.5)
    art.arrow(s, x + w - 32, 50, color)
    for i, line in enumerate(wrap(item["text"], M, 16, w - 40)[:2]):
        s.text(x + 20, 84 + i * 23, line, M, 16, p["dim"])
    return s


def filler(p):
    """Keeps the sheet whole when there is an odd number of small projects."""
    s = sheet(140, p, MID, MID)
    wire(s, p, -10, 150)
    return s


# ------------------------------------------------------------------ tech stack
def stack(p, logos, scatter):
    """Logos strewn straight onto the sheet, each drifting a little."""
    spots, tall = scatter
    s = sheet(-(-(96 + tall + 14) // 20) * 20, p)
    wire(s, p, -10, 28)
    node(s, p, 28, "layers", "Tech stack")
    for k in range(6):
        s.add(f'<g class="bob" style="animation-delay:-{k * 1.17:.2f}s">')
        for (x, y, size), logo in list(zip(spots, logos))[k::6]:
            s.logo(logo, MID - cloud.W / 2 + x - size / 2, 96 + y - size / 2, size)
        s.add("</g>")
    return s


# ------------------------------------------------------------------ GitHub
def github(st, p):
    s = sheet(1400 if st["trophies"] else 1080, p, last=True)
    wire(s, p, 28, 1080 if st["trophies"] else 660)
    node(s, p, 28, "pulse", "GitHub")
    panel(s, p, LEFT, 100, RIGHT - LEFT, 504)
    port(s, p, MID, 100)
    port(s, p, MID, 604)
    graph(s, st["last_30_days"], p, 60, 120, 540, 330)
    s.text(616, 136, "All time", B, 17, p["ink"])
    totals = [("pulse", st["contributions_all_time"], "contributions"), ("star", st["stars"], "stars"),
              ("merge", st["merged_prs"], "merged PRs"), ("users", st["followers"], "followers")]
    for i, (icon, value, label) in enumerate(totals):
        y = 150 + i * 109
        s.rect(616, y, 164, 100, p["bg"], p["line"], 3, 1.4)
        s.text(630, y + 53, f"{value:,}", D, 44, p["ink"])
        s.text(630, y + 79, label, M, 16, p["dim"])
        art.icon(s, icon, 744, y + 14, 24, p["signal"], 1.8)
    s.text(60, 482, "Top languages", B, 17, p["ink"])
    most = st["languages"][0][1]
    for i, (name, count) in enumerate(st["languages"][:6]):
        x, y = 60 + (i % 2) * 280, 498 + (i // 2) * 32
        s.text(x, y + 15, name, M, 16, p["dim"])
        s.rect(x + 112, y + 3, 146, 14, p["bg"], p["line"], 0, 1)
        s.rect(x + 112, y + 3, 146 * count / most, 14, p["signal"] if i == 0 else mix(p["calm"], p["bg"], 0.6))

    panel(s, p, LEFT, 640, RIGHT - LEFT, 404, fill=p["bg"])
    port(s, p, MID, 640)
    calendar_3d(s, st["weeks"], 144, 752, p["ramp"], p["flat"], p["edge"], a=11.7, b=4.6)
    s.text(776, 722, f"{st['contributions_year']:,}", D, 76, p["signal"], "end")
    s.text(776, 750, "contributions in the past year", M, 17, p["dim"], "end")
    if st["trophies"]:
        port(s, p, MID, 1044)
        node(s, p, 1072, "trophy", "Trophies")
        trophies(s, st["trophies"], p, 1116)
    return s


def graph(s, days, p, x, y, w, h):
    """Contributions per day as a stepped line."""
    s.rect(x, y, w, h, p["bg"], p["line"], 3, 1.4)
    s.text(x + 20, y + 32, "Last 30 days", B, 17, p["ink"])
    s.text(x + w - 20, y + 32, f"{sum(n for _, n in days):,} contributions", M, 17, p["dim"], "end")
    peak = max(n for _, n in days)
    by = next(k for k in (2, 5, 10, 20, 25, 50, 100, 200, 500, 1000, 5000) if k * 4 >= peak)
    top = max(by, -(-peak // by) * by)
    left, base, tall = x + 30 + width(f"{top}", M, 15), y + h - 38, h - 98
    wide = x + w - 20 - left
    for v in range(0, top + 1, by):
        at = base - tall * v / top
        s.path(f"M{num(left)} {num(at)}h{num(wide)}", p["line"], 1, extra='stroke-opacity=".35"')
        s.text(left - 10, at + 5, f"{v}", M, 15, p["dim"], "end")
    step = wide / len(days)
    d = f"M{num(left)} {num(base - tall * days[0][1] / top)}"
    for i, (_, n) in enumerate(days):
        d += f"V{num(base - tall * n / top)}H{num(left + (i + 1) * step)}"
    s.path(f"{d}V{num(base)}H{num(left)}z", fill=p["signal"], extra='fill-opacity=".14"')
    s.path(d, p["signal"], 2.4, extra='class="draw" pathLength="1" stroke-linejoin="round"')
    end = (left + wide, base - tall * days[-1][1] / top)
    s.circle(*end, 4, stroke=p["signal"], sw=0.8, extra='class="ping"')
    s.circle(*end, 4, p["signal"])
    for i in range(0, len(days), 7):
        label = short_date(days[i][0])
        if left + i * step + width(label, M, 15) <= x + w - 8:
            s.text(left + i * step, base + 24, label, M, 15, p["dim"])


def trophies(s, items, p, y):
    """A cup inside each ring. The ring fills up on the way to the next tier."""
    pitch = (RIGHT - LEFT) / len(items)
    xs = [LEFT + pitch * (i + 0.5) for i in range(len(items))]
    bus(s, p, y, y + 24, y + 48, xs)
    size = min(15, *(15 * (pitch - 8) / width(t["label"], B, 15) for t in items))
    for x, t in zip(xs, items):
        cy, metal = y + 96, art.METAL[t["level"]]
        s.circle(x, cy, 48, p["panel"], p["faint"], 6)
        s.ring(x, cy, 48, t["progress"], metal[0] if p is PALETTES["dark"] else metal[1], 6)
        art.cup(s, x - 28, cy - 27, t["level"], t["icon"], 56 / 72)
        s.text(x, y + 186, f"{t['value']:,}", D, 40, p["ink"], "middle")
        s.text(x, y + 212, t["label"], B, size, p["ink"], "middle")
        s.text(x, y + 236, t["tier"], M, 16, p["dim"], "middle")


# ------------------------------------------------------------------ everything
def draw(profile, st, library, mode, scatter):
    """Every image for one mode, as {file name: canvas}."""
    p = PALETTES[mode]
    svgs = {i: logo["svg"] for items in library.values() for i, logo in items.items()}
    names = {i: logo["name"] for items in library.values() for i, logo in items.items()}
    links = profile["links"]
    strips = [[("top", hero(profile, st, p))],
              [(f"link-{q['slug']}", link(q, slot, p, svgs)) for q, slot in zip(links, link_slots(len(links)))]]
    if profile["projects"]:
        strips.append([("projects", heading(p, "blocks", "Projects"))])
    for index, row in enumerate(rows(profile["projects"])):
        strips.append([(f"project-{q['slug']}", small_project(q, position, p) if q["small"] else project(q, index, p, names, svgs))
                       for position, q in enumerate(row)])
        if row[0]["small"] and len(row) == 1:
            strips[-1].append(("filler", filler(p)))
    strips += [[("stack", stack(p, list(svgs.values()), scatter))], [("github", github(st, p))]]
    out, at = {}, 0
    for row in strips:
        for name, canvas in row:
            background(canvas, p, at)
            out[name] = canvas
        at += row[0][1].h
    return out
