"""Tech logos. Turns any plain SVG into a tile that matches the others, and keeps the list in logos.json.

The easy way: put the SVG in generator/new-logos/ and run generator/render.py (or just push it).

    python generator/logos.py list                              every logo, by group
    python generator/logos.py add bun.svg                       add your own SVG
    python generator/logos.py add bun.svg --name "Bun" --group "Backend" --plate light
    python generator/logos.py find bun                          look for a ready-made logo online (optional)
    python generator/logos.py get bun                           add one of those
"""
import argparse
import difflib
import json
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILE = HERE / "logos.json"
INBOX = HERE / "new-logos"
SVG = "http://www.w3.org/2000/svg"
XLINK = "{http://www.w3.org/1999/xlink}href"
DARK, LIGHT = "#242938", "#f4f2ed"  # the plate behind a logo
DEFAULT_GROUP = "More"
# Only used by find and get. Both projects are MIT licensed, see generator/licenses.
SOURCES = {
    "LelouchFR/skill-icons": ("assets/{}-dark.svg", "assets/{}.svg"),
    "syvixor/skills-icons": ("icons/{}.svg",),
}


class LogoError(Exception):
    """Something about this logo needs fixing by hand."""


# ------------------------------------------------------------------ the list
def load():
    try:
        return json.loads(FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        sys.exit(f"logos.json is not valid JSON: {error.msg} on line {error.lineno}. "
                 "Usually a comma is missing between two logos, or left over after the last one.")


def save(groups):
    """One logo per line, so the file stays easy to scan and edit."""
    blocks = []
    for group, items in groups.items():
        rows = ",\n".join(f"    {json.dumps(i)}: {json.dumps(logo, ensure_ascii=False)}" for i, logo in items.items())
        blocks.append(f"  {json.dumps(group, ensure_ascii=False)}: {{\n{rows}\n  }}")
    FILE.write_text("{\n" + ",\n\n".join(blocks) + "\n}\n", encoding="utf-8", newline="\n")


def names_from(stem):
    """'Bun' or 'my-tool' (a file name) to an id and a label."""
    label = re.sub(r"[-_]+", " ", stem).strip()
    label = label if label != label.lower() else label.title()
    logo_id = re.sub(r"[^a-z0-9]", "", stem.lower())
    if not logo_id:
        raise LogoError("The file name needs at least one English letter or digit, for example bun.svg.")
    return logo_id, label


# ------------------------------------------------------------------ styling
def brightness(color):
    """0 for black up to 1 for white or any strong colour. None when it is not a plain colour."""
    named = {"black": "000", "white": "fff", "red": "f00", "blue": "00f", "green": "080", "gray": "888", "grey": "888"}
    color = named.get(color.strip().lower(), color.strip().lower())
    if match := re.fullmatch(r"rgb\((\d+)[ ,]+(\d+)[ ,]+(\d+)\)", color):
        r, g, b = (int(v) for v in match.groups())
    elif match := re.fullmatch(r"#?([0-9a-f]{3}|[0-9a-f]{6})", color):
        code = match[1] if len(match[1]) == 6 else "".join(c * 2 for c in match[1])
        r, g, b = (int(code[i:i + 2], 16) for i in (0, 2, 4))
    else:
        return None
    return max(r, g, b) / 255


def clean(text):
    """Parse an SVG, drop editor leftovers and refuse anything GitHub would not show."""
    text = text.lstrip("\ufeff").strip()
    if "<svg" in text and "xmlns=" not in text:
        text = text.replace("<svg", f'<svg xmlns="{SVG}"', 1)
    try:
        root = ET.fromstring(text)
    except ET.ParseError as error:
        raise LogoError(f"That file is not a valid SVG ({error}).") from error
    if root.tag != f"{{{SVG}}}svg":
        raise LogoError("That file is not an SVG.")
    for parent in list(root.iter()):
        for child in list(parent):
            local = str(child.tag).removeprefix(f"{{{SVG}}}")
            if not isinstance(child.tag, str) or "}" in local or local in ("title", "desc", "metadata"):
                if child.tail and child.tail.strip():
                    raise LogoError("The SVG has loose text in it.")
                parent.remove(child)
            elif local in ("script", "foreignObject", "image"):
                raise LogoError(f"The SVG contains a {local}, which GitHub will not show. Export it as a plain vector.")
            elif local == "text":
                raise LogoError("The SVG contains live text, which needs its font. Convert the text to outlines and export it again.")
    for node in root.iter():
        if XLINK in node.attrib:
            node.set("href", node.attrib.pop(XLINK))
        for key in list(node.attrib):
            if key.startswith("{") or key.lower().startswith("on") or key in ("aria-labelledby", "role", "data-name", "version"):
                del node.attrib[key]
        if not node.get("href", "#").startswith("#") or re.search(r"url\(\s*['\"]?(?!['\"]?#)", " ".join(node.attrib.values()) + (node.text or "")):
            raise LogoError("The SVG points to an outside file. Export it as a self-contained SVG.")
    return root


def view_box(root):
    if box := root.get("viewBox"):
        values = [float(v) for v in re.split(r"[ ,]+", box.strip())]
        if len(values) == 4 and values[2] > 0 and values[3] > 0:
            return values
    size = [re.match(r"[\d.]+", root.get(side, "")) for side in ("width", "height")]
    if all(size) and all(float(m[0]) > 0 for m in size):
        return [0.0, 0.0, float(size[0][0]), float(size[1][0])]
    raise LogoError("The SVG has no viewBox, so it cannot be scaled. Open it in Figma or Inkscape and export it again.")


def scoped(markup, tag):
    """Give ids and class names their own prefix, so many logos can share one image."""
    markup = re.sub(r'\bid="([^"]+)"', rf'id="{tag}\1"', markup)
    markup = re.sub(r"url\(\s*(?:['\"]|&quot;)?#([^)'\"&]+)(?:['\"]|&quot;)?\s*\)", rf"url(#{tag}\1)", markup)
    markup = re.sub(r'href="#([^"]+)"', rf'href="#{tag}\1"', markup)
    if "<style" in markup:
        def rename_rules(match):
            return match[1] + re.sub(r"([.#])([A-Za-z_][\w-]*)(?=[^{}]*\{)", rf"\1{tag}\2", match[2]) + match[3]
        markup = re.sub(r"(<style[^>]*>)(.*?)(</style>)", rename_rules, markup, flags=re.S)
        markup = re.sub(r'class="([^"]+)"', lambda m: 'class="' + " ".join(tag + c for c in m[1].split()) + '"', markup)
    return markup


def tile(logo_id, text, plate="auto"):
    """Any SVG to a 256 x 256 tile: rounded plate, logo centred, colours kept. A one-colour logo becomes white."""
    root = clean(text)
    x, y, w, h = view_box(root)
    looks = {k: root.get(k) for k in ("fill", "stroke", "stroke-width", "stroke-linecap", "stroke-linejoin", "stroke-miterlimit",
                                      "fill-rule", "clip-rule", "color", "style") if root.get(k)}
    inner = "".join(ET.tostring(child, encoding="unicode") for child in root)
    inner = re.sub(r'\s+xmlns(?::\w+)?="[^"]*"', "", inner)
    inner = re.sub(r"<(/?)\w+:", r"<\1", inner).replace(" />", "/>")  # ElementTree writes <ns0:path />
    digits = 2 if max(w, h) <= 100 else 1
    inner = re.sub(rf"(\.\d{{{digits}}})\d+", r"\1", re.sub(r">\s+<", "><", inner)).strip()

    everything = inner + " " + " ".join(f'{k}="{v}"' for k, v in looks.items())
    used = re.findall(r'(?:fill|stroke|stop-color|color)\s*[=:]\s*"?\s*([^";}<>]+)', everything)
    levels = [b for b in map(brightness, used) if b is not None]
    first = root[0] if len(root) else None
    full = first is not None and first.tag.endswith("rect") and first.get("fill", "") not in ("none", "") and all(
        first.get(side) in ("100%", f"{value:g}") for side, value in (("width", w), ("height", h)))
    if plate == "auto":
        plate = "none" if full else "light" if levels and max(levels) < 0.35 else "dark"
    color = "#111" if plate == "light" else "#fff"
    inner = inner.replace("currentColor", color)
    looks = {k: v.replace("currentColor", color) for k, v in looks.items()}
    if not levels and "fill" not in looks:
        looks["fill"] = color  # no colours at all, as in most one-colour logo sets
    attributes = "".join(f' {k}="{v}"' for k, v in looks.items())

    size = 256 if plate == "none" else 160
    at = (256 - size) // 2
    tag = "l" + re.sub(r"\W", "", logo_id)
    box = " ".join(f"{v:g}" for v in (x, y, w, h))
    art = f'<svg x="{at}" y="{at}" width="{size}" height="{size}" viewBox="{box}"><g{attributes}>{scoped(inner, tag)}</g></svg>'
    if plate == "none":
        body = f'<clipPath id="{tag}tile"><rect width="256" height="256" rx="60"/></clipPath><g clip-path="url(#{tag}tile)">{art}</g>'
    else:
        body = f'<rect width="256" height="256" rx="60" fill="{DARK if plate == "dark" else LIGHT}"/>{art}'
    # Single quotes avoid a backslash before every quote in the JSON file.
    done = f'<svg viewBox="0 0 256 256">{body}</svg>'.replace("'", "&apos;").replace('"', "'")
    ET.fromstring(done)  # never save something broken
    return done


# ------------------------------------------------------------------ adding
def put(groups, logo_id, label, group, svg):
    """Adding an id that exists replaces its drawing and keeps its place, unless a group is given."""
    for items in groups.values():
        if logo_id in items and group in (None, *[g for g, i in groups.items() if i is items]):
            items[logo_id] = {"name": label, "svg": svg}
            return
        items.pop(logo_id, None)
    name = next((g for g in groups if g.lower() == (group or DEFAULT_GROUP).lower()), group or DEFAULT_GROUP)
    groups.setdefault(name, {})[logo_id] = {"name": label, "svg": svg}


def take_new():
    """Add every SVG waiting in new-logos/, then remove it from there. Subfolders are group names."""
    waiting = sorted(INBOX.rglob("*.svg")) if INBOX.exists() else []
    if not waiting:
        return
    groups, done, problems = load(), [], []
    for path in waiting:
        try:
            logo_id, label = names_from(path.stem)
            group = path.parent.name if path.parent != INBOX else None
            put(groups, logo_id, label, group, tile(logo_id, path.read_text(encoding="utf-8")))
            done.append(path)
            print(f"New logo: {label} (id: {logo_id})")
        except (LogoError, UnicodeDecodeError) as error:
            problems.append(f"{path.name}: {error}")
    if problems:
        sys.exit("These logos could not be added, so nothing was changed:\n  " + "\n  ".join(problems))
    save(groups)
    for path in done:
        path.unlink()


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "profile-readme-generator"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read().decode("utf-8")


def find(word):
    names = set()
    for repo, patterns in SOURCES.items():
        folder = patterns[0].split("/")[0]
        for item in json.loads(fetch(f"https://api.github.com/repos/{repo}/git/trees/main?recursive=1"))["tree"]:
            if match := re.fullmatch(rf"{folder}/(.+?)(?:-dark|-light|-auto)?\.svg", item["path"]):
                names.add(match[1])
    return sorted({n for n in names if word in n.lower()} | set(difflib.get_close_matches(word, names, 5)))


def download(logo_id):
    for repo, patterns in SOURCES.items():
        for pattern in patterns:
            try:
                return fetch(f"https://raw.githubusercontent.com/{repo}/main/{pattern.format(logo_id)}")
            except urllib.error.HTTPError as error:
                if error.code != 404:
                    raise
    close = find(logo_id.lower())
    raise LogoError(f"No logo called '{logo_id}' online. " + (f"Did you mean: {', '.join(close)}?" if close else "Use add with your own SVG."))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    commands.add_parser("find").add_argument("word")
    for command, what in (("add", "file"), ("get", "id")):
        sub = commands.add_parser(command)
        sub.add_argument(what)
        sub.add_argument("--name", help="label, if the file name is not good enough")
        sub.add_argument("--group", help="which group in logos.json to put it in")
        sub.add_argument("--plate", choices=["auto", "dark", "light", "none"], default="auto" if command == "add" else "none",
                         help="the background behind the logo; none when it already has its own")
    args = parser.parse_args()
    try:
        if args.command == "list":
            for group, items in load().items():
                print(f"{group}: " + ", ".join(f"{logo['name']} ({i})" for i, logo in items.items()))
        elif args.command == "find":
            print("\n".join(find(args.word.lower())) or "Nothing found. Use add with your own SVG.")
        else:
            path = Path(args.file) if args.command == "add" else None
            if path and not path.exists():
                raise LogoError(f"There is no file called {path}.")
            logo_id, label = names_from(path.stem if path else args.id)
            groups = load()
            svg = tile(logo_id, path.read_text(encoding="utf-8") if path else download(args.id), args.plate)
            put(groups, logo_id, args.name or label, args.group, svg)
            save(groups)
            print(f"Added {args.name or label} (id: {logo_id}, {len(svg) / 1024:.1f} KB). Now run: python generator/render.py")
            if len(svg) > 15000:
                print("That is large for a logo. A simpler version of the SVG would keep the page fast.")
    except LogoError as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
