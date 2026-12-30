"""Icons, project drawings and the trophy cup."""
from svg import num

# Icons on a 24 x 24 grid. Add one by drawing its path here; its name then works in profile.toml.
ICONS = {
    "globe": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c2.4 2.6 3.6 5.6 3.6 9s-1.2 6.4-3.6 9c-2.4-2.6-3.6-5.6-3.6-9S9.600 5.600 12 3z",
    "file": "M14 3H7a1.500 1.500 0 0 0-1.500 1.500v15A1.500 1.500 0 0 0 7 21h10a1.500 1.500 0 0 0 1.500-1.500V7.500zM14 3v4.500h4.500M9 12.500h6M9 16.500h6",
    "linkedin": "M7 3h10a4 4 0 0 1 4 4v10a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4V7a4 4 0 0 1 4-4zM7.800 11v5.500M7.800 7.500v.01M12 16.500V11M12 13.600c0-1.700 1-2.700 2.300-2.700s2.200 1 2.200 2.700v2.900",
    "mail": "M5.500 5h13A2.500 2.500 0 0 1 21 7.500v9a2.500 2.500 0 0 1-2.500 2.500h-13A2.500 2.500 0 0 1 3 16.500v-9A2.500 2.500 0 0 1 5.500 5zM3.600 7l8.400 6 8.400-6",
    "instagram": "M8 3h8a5 5 0 0 1 5 5v8a5 5 0 0 1-5 5H8a5 5 0 0 1-5-5V8a5 5 0 0 1 5-5zM12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM17 7v.01",
    "link": "M10 14a4 4 0 0 0 6 .4l3-3A4 4 0 0 0 13.300 5.700l-1.500 1.500M14 10a4 4 0 0 0-6-.4l-3 3a4 4 0 0 0 5.700 5.700l1.500-1.500",
    "eye": "M2 12s3.600-6.500 10-6.500S22 12 22 12s-3.600 6.500-10 6.500S2 12 2 12zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z",
    "users": "M9 4.500a3.500 3.500 0 1 0 0 7 3.500 3.500 0 0 0 0-7zM2.500 20c.2-3.600 2.900-5.600 6.500-5.600s6.300 2 6.500 5.600M16 4.800a3.500 3.500 0 0 1 0 6.500M18 14.900c2.100.8 3.400 2.500 3.500 5.100",
    "star": "M12 3l2.800 5.800 6.200.9-4.500 4.400 1.100 6.300-5.600-3-5.600 3 1.100-6.300L3 9.700l6.200-.9z",
    "repo": "M19 17V3H7.500A2.500 2.500 0 0 0 5 5.500v13A2.500 2.500 0 0 1 7.500 17H19v4H7.500A2.500 2.500 0 0 1 5 18.500M9 7h6",
    "merge": "M6 3.500a2.500 2.500 0 1 0 0 5 2.500 2.500 0 0 0 0-5zM6 15.500a2.500 2.500 0 1 0 0 5 2.500 2.500 0 0 0 0-5zM18 11.500a2.500 2.500 0 1 0 0 5 2.500 2.500 0 0 0 0-5zM6 8.500v7M6 8.500c.5 3.600 4 5.500 9.500 5.500",
    "flame": "M12.500 2.500c.6 4 5.500 5.700 5.500 11.500a6 6 0 0 1-12 0c0-2 .8-3.500 2-4.700.3 1.500 1 2.300 2 2.600-.3-3.700.6-6.900 2.500-9.400z",
    "commit": "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM2 12h6M16 12h6",
    "pin": "M12 21s7-6.200 7-11.500a7 7 0 0 0-14 0C5 14.800 12 21 12 21zM12 7a2.500 2.500 0 1 0 0 5 2.500 2.500 0 0 0 0-5z",
    "user": "M12 4a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM4 21c.3-3.700 3.600-6 8-6s7.700 2.300 8 6",
    "pulse": "M2.500 12H7l3-8 4 16 3-8h4.500",
    "layers": "M12 3l9 4.700-9 4.700-9-4.700zM3.500 12.200l8.500 4.500 8.500-4.500M3.500 16.500L12 21l8.500-4.500",
    "blocks": "M4 4h6.500v6.500H4zM13.500 4H20v6.500h-6.500zM4 13.500h6.500V20H4zM13.500 13.500H20V20h-6.500z",
    "trophy": "M7 4h10v5.500a5 5 0 0 1-10 0zM7 5.500H3.500c0 3 1.200 5 3.800 5.500M17 5.500h3.500c0 3-1.200 5-3.800 5.500M12 14.500V19M8 20h8",
    "search": "M10.500 4a6.500 6.500 0 1 0 0 13 6.500 6.500 0 0 0 0-13zM15.300 15.300L20.500 20.500",
    "film": "M5 4h14a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zM10 8.500v7l5.500-3.500z",
    "cube": "M12 3l8 4.500v9L12 21l-8-4.500v-9zM4.200 7.600L12 12l7.800-4.400M12 12v8.800",
    "code": "M8 7l-5 5 5 5M16 7l5 5-5 5M13.500 5l-3 14",
    "book": "M12 6.500C10 5 7 4.500 3 4.500v14c4 0 7 .5 9 2 2-1.500 5-2 9-2v-14c-4 0-7 .5-9 2zM12 6.500v14",
}
# The metal of each tier: lit side, shaded side, and the ink of the engraving.
METAL = {1: ("#cd8b56", "#a96a39", "#5c3414"), 2: ("#c3ccd8", "#98a4b5", "#465063"),
         3: ("#e9bf4e", "#c2942a", "#694a08"), 4: ("#a9dbe6", "#76b3c2", "#235563")}


def icon(s, name, x, y, size, color, sw=1.5):
    s.add(f'<path transform="translate({num(x)} {num(y)}) scale({num(size / 24)})" d="{ICONS[name]}" fill="none" '
          f'stroke="{color}" stroke-width="{num(sw * 24 / size)}" stroke-linecap="round" stroke-linejoin="round"/>')


def arrow(s, x, y, color):
    """Small arrow pointing up and right: this block is a link. 11 wide."""
    s.path(f"M{num(x)} {num(y)}l11-11m-10 0h10v10", color, 2)


PICTURES = ("diagram", "agents", "document", "chart")


def picture(s, name, x, y, line, accent, fill):
    """The drawing beside a project, 174 x 130. A project can use one of PICTURES or any icon."""
    s.add(f'<g transform="translate({num(x)} {num(y)}) scale(1.45)" stroke-linecap="round" stroke-linejoin="round">')
    if name == "diagram":
        s.path("M62 22H84", line, 2)
        s.path("M36 22H62V68H84", line, 2)
        s.path("M36 22H62V68H84", accent, 2.4, extra='class="flow"')
        s.rect(2, 8, 34, 28, fill, line, 3, 2)
        s.rect(84, 8, 34, 28, fill, line, 3, 2)
        s.rect(84, 54, 34, 28, fill, accent, 3, 2)
    elif name == "agents":
        spots = [(60, 8), (100, 24), (100, 66), (60, 82), (20, 66), (20, 24)]
        s.path("".join(f"M60 45L{a} {b}" for a, b in spots), line, 2)
        for i, (a, b) in enumerate(spots):
            s.circle(a, b, 8, fill, line, 2)
            s.circle(a, b, 3, accent, extra=f'class="twinkle" style="animation-delay:-{i * 0.7:.1f}s"')
        s.circle(60, 45, 14, fill, accent, 2)
        s.circle(60, 45, 5, accent)
    elif name == "document":
        s.rect(40, 2, 66, 84, fill, line, 3, 2)
        s.rect(26, 8, 66, 80, fill, line, 3, 2)
        for i in range(3):
            s.path(f"M56 {28 + i * 20}H80", line, 2)
            s.path(f"M36 {28 + i * 20}l4 4 7-8", accent, 2, extra=f'class="twinkle" style="animation-delay:{i * 0.6:.1f}s"')
    elif name == "chart":
        s.path("M8 4V82H116", line, 2)
        for a, top, bottom in ((26, 48, 70), (46, 36, 62), (66, 42, 60), (86, 20, 48)):
            s.path(f"M{a} {top - 8}V{bottom + 6}", line, 2)
            s.rect(a - 5, top, 10, bottom - top, fill, line, 1, 2)
        s.path("M18 66L46 44 66 50 108 12", accent, 2.5, extra='class="draw" pathLength="1"')
        s.circle(108, 12, 3, stroke=accent, sw=1, extra='class="ping"')
        s.circle(108, 12, 3, accent)
    else:
        s.rect(20, 5, 80, 80, fill, line, 3, 2)
        icon(s, name, 38, 23, 44, accent, 2)
    s.add("</g>")


def cup(s, x, y, level, emblem, scale=1):
    """A trophy cup, 72 wide and 72 tall: flat metal, one lit side, with what it was earned for engraved on it."""
    lit, shade, ink = METAL[level]
    s.add(f'<g transform="translate({num(x)} {num(y)}) scale({num(scale)})">')
    s.path("M18 11H6c0 13 5 20 15 22M54 11h12c0 13-5 20-15 22", shade, 4, extra='stroke-linecap="round"')
    s.path("M32 44h8v12h-8z", fill=shade)
    s.path("M16 4h40v22c0 13-8 21-20 21S16 39 16 26z", fill=lit)
    s.path("M36 4h20v22c0 13-8 21-20 21z", fill=shade, extra='fill-opacity=".55"')
    s.rect(24, 54, 24, 6, lit, r=2)
    s.rect(18, 60, 36, 10, shade, r=2)
    icon(s, emblem, 25, 13, 22, ink, 1.7)
    s.add("</g>")
