"""Redraw the profile from profile.toml, logos.json and data.json. Works offline, needs only Python 3.11 or newer.

    python generator/render.py
"""
import difflib
import json
import re
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import art  # noqa: E402
import cloud  # noqa: E402
import logos  # noqa: E402
import page  # noqa: E402
import readme  # noqa: E402
import stats  # noqa: E402
import svg  # noqa: E402


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def check(profile, library):
    """Fill in what is optional, and explain any mistake in plain words."""
    known = {i for items in library.values() for i in items}
    problems = []

    def one_of(value, options, where):
        if value not in options:
            close = difflib.get_close_matches(str(value), [str(o) for o in options], 3, 0.5)
            problems.append(f"{where}: '{value}' is not known." + (f" Did you mean {' or '.join(close)}?" if close else ""))

    for key in ("github", "name", "location", "title", "headline", "fields", "about", "links", "views"):
        if not profile.get(key):
            problems.append(f"'{key}' is missing or empty.")
    if problems:
        sys.exit("profile.toml needs a fix:\n  " + "\n  ".join(problems))
    profile.setdefault("projects", [])
    profile.setdefault("trophies", [])
    for kind, name_key, needed in (("links", "label", ("label", "icon", "url")), ("projects", "name", ("name", "text")),
                                   ("trophies", "label", ("label", "measure", "unit", "icon", "at"))):
        seen = set()
        for i, item in enumerate(profile[kind]):
            where = f"{kind}: {item.get(name_key, f'number {i + 1}')}"
            missing = [key for key in needed if not item.get(key)]
            if missing:
                problems.append(f"{where}: add {', '.join(missing)}.")
                continue
            item["slug"] = slug(item[name_key])
            if not item["slug"] or item["slug"] in seen:
                problems.append(f"{where}: the name must be unique and contain an English letter or digit.")
            seen.add(item["slug"])
            if kind == "projects":
                item.setdefault("kind", "")
                item.setdefault("tools", [])
                item.setdefault("color", page.CYCLE[i % len(page.CYCLE)])
                one_of(item["color"], page.COLORS, where)
                for logo in item["tools"]:
                    one_of(logo, known, f"{where}, tools")
                if not item.get("live") and not item.get("code"):
                    problems.append(f"{where}: add a link, live or code.")
                item.setdefault("small", False)
                item.setdefault("icon", "code")
                one_of(item["icon"], [*art.ICONS, *([] if item["small"] else art.PICTURES)], f"{where}, icon")
                continue
            one_of(item["icon"], [*art.ICONS, *known] if kind == "links" else art.ICONS, f"{where}, icon")
            if kind == "trophies":
                one_of(item["measure"], stats.MEASURES, f"{where}, measure")
                if len(item["at"]) != len(stats.TIERS) or item["at"] != sorted(item["at"]):
                    problems.append(f"{where}: 'at' needs {len(stats.TIERS)} numbers, smallest first.")
    for logo in profile.get("stack", {}).get("large", []):
        one_of(logo, known, "stack, large")
    if type(profile.get("stack", {}).get("shuffle", 1)) is not int:
        problems.append("stack: shuffle must be a whole number, without quotes.")
    one_of(profile["views"].get("use"), ["komarev", "own", "off"], "views, use")
    if profile["views"].get("use") == "own" and not profile["views"].get("own_url", "").startswith("https://"):
        problems.append("views: 'own' needs own_url, the https address of your counter.")
    if len(profile["links"]) > 5:
        problems.append("links: five is the most that fits in one row.")
    if problems:
        sys.exit("profile.toml needs a fix:\n  " + "\n  ".join(problems))
    return profile


def read_profile():
    try:
        return tomllib.loads((ROOT / "profile.toml").read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        sys.exit(f"profile.toml has a typing mistake: {error}. Usually a quote mark or bracket is missing.")


def load():
    library = logos.load()
    profile = check(read_profile(), library)
    data = json.loads((HERE / "data.json").read_text(encoding="utf-8"))
    numbers = stats.compute(data, profile)
    if profile["views"]["use"] == "off":
        numbers["views"] = None
    return profile, numbers, library


def build(profile, numbers, library, root):
    """Everything is made in memory first, so a mistake can never leave a half-finished page."""
    large = set(profile.get("stack", {}).get("large", []))
    scatter = cloud.pack(tuple(1.35 if i in large else 1 for items in library.values() for i in items), profile.get("stack", {}).get("shuffle", 1))
    files = {}
    images = {f"{name}-{mode}": canvas for mode in ("dark", "light") for name, canvas in page.draw(profile, numbers, library, mode, scatter).items()}
    for name, canvas in images.items():
        files[root / "assets" / f"{name}.svg"] = canvas.render(f"{profile['name']}: {name.replace('-', ' ')}")
    text = (root / "README.md").read_text(encoding="utf-8")
    files[root / "README.md"] = readme.refresh(text, profile, numbers, library)
    files[root / "TROPHIES.md"] = readme.tiers(profile, numbers)
    return files


def write(files, root):
    (root / "assets").mkdir(exist_ok=True)
    for old in (root / "assets").glob("*.svg"):
        if old not in files and svg.MARK in old.read_text(encoding="utf-8"):
            old.unlink()  # an image this generator made earlier and no longer needs
    for path, content in files.items():
        path.write_text(content, encoding="utf-8", newline="\n")


def main():
    logos.take_new()
    files = build(*load(), ROOT)
    write(files, ROOT)
    sizes = [len(content.encode()) for path, content in files.items() if path.suffix == ".svg"]
    print(f"Done: {len(sizes)} images, largest {max(sizes) / 1024:.0f} KB, total {sum(sizes) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
