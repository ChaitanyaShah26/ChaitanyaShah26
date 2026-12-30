"""Writes the parts of README.md that sit between AUTO markers, and the whole of TROPHIES.md."""
import re
from html import escape

from page import W, link_slots, rows
from stats import TIERS

AUTO = re.compile(r"(<!-- AUTO:([\w-]+) -->\n)(.*?)(<!-- /AUTO:\2 -->)", re.S)


def image(name, alt, share="100%"):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/{name}-dark.svg">'
            f'<img src="assets/{name}-light.svg" width="{share}" align="top" alt="{escape(alt)}"></picture>')


def linked(url, name, alt, share="100%"):
    return f'<a href="{escape(url)}">{image(name, alt, share)}</a>'


def page(profile, stats, library):
    """All strips in one block. Each strip is on its own line, with a short label above it.

    GitHub would show a line break between two strips as a gap, so the label and the break sit inside a comment.
    """
    about = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", " ".join(profile["about"].replace("**", "").split()))
    parts = [("Top", image("top", f"{profile['name']}, {profile['title']}, {profile['location']}. {profile['headline']}. {about}"))]
    slots = link_slots(len(profile["links"]))
    parts += [(q["label"], linked(q["url"], f"link-{q['slug']}", q["label"], f"{int(slot['w'] / W * 1e6) / 1e4:g}%"))
              for q, slot in zip(profile["links"], slots)]
    if profile["projects"]:
        parts.append(("Projects", image("projects", "Projects")))
    for row in rows(profile["projects"]):
        parts += [(q["name"], linked(q.get("live") or q["code"], f"project-{q['slug']}", f"{q['name']}: {q['text']}", "50%" if q["small"] else "100%"))
                  for q in row]
        if row[0]["small"] and len(row) == 1:
            parts.append(("Empty half of the last project row", image("filler", "", "50%")))
    names = ", ".join(logo["name"] for items in library.values() for logo in items.values())
    top = ", ".join(name for name, _ in stats["languages"][:6])
    won = ", ".join(f"{t['label']} {t['tier']}" for t in stats["trophies"])
    parts.append(("Tech stack", image("stack", f"Tech stack: {names}")))
    parts.append(("GitHub", image("github", f"All time: {stats['contributions_all_time']:,} contributions, {stats['stars']:,} stars, "
                                            f"{stats['merged_prs']:,} merged pull requests, {stats['followers']:,} followers. "
                                            f"Past year: {stats['contributions_year']:,} contributions. "
                                            f"Top languages: {top}." + (f" Trophies: {won}." if won else ""))))
    if pixel := counter(profile)["pixel"]:  # invisible: it counts the visit, the number itself is drawn at the top
        parts.append(("Profile views counter", f'<img src="{escape(pixel)}" width="1" height="1" alt="">'))
    lines = ["<div><!--"]
    for label, markup in parts:
        lines += [label, f"-->{markup}<!--"]
    return "\n".join([*lines, "--></div>"])


def counter(profile):
    """The addresses of the view counter chosen in profile.toml."""
    use, own = profile["views"]["use"], profile["views"].get("own_url", "").rstrip("/")
    if use == "komarev":
        base = f"https://komarev.com/ghpvc/?username={profile['github']}"
        return {"pixel": f"{base}&style=pixel", "count": f"{base}&style=flat"}
    if use == "own":
        return {"pixel": f"{own}/pixel.svg", "count": f"{own}/count"}
    return {"pixel": None, "count": None}


BLOCKS = {"page": page}


def refresh(text, profile, stats, library):
    """Rewrite only what sits between <!-- AUTO:name --> and <!-- /AUTO:name -->."""
    def fill(match):
        start, name, _, end = match.groups()
        if name not in BLOCKS:
            raise SystemExit(f"README.md has an unknown AUTO block '{name}'. Choose from: {', '.join(BLOCKS)}.")
        return f"{start}\n{BLOCKS[name](profile, stats, library)}\n\n{end}"
    return AUTO.sub(fill, text)


def tiers(profile, stats):
    """TROPHIES.md: what each tier takes, and where things stand."""
    now = {t["label"]: t for t in stats["trophies"]}
    lines = ["# Trophy tiers", "", "Written by `generator/render.py` from the trophies in `profile.toml`. Edit them there.", "",
             "| Trophy | " + " | ".join(TIERS) + " | Now | Tier |", "| --- |" + " --: |" * (len(TIERS) + 1) + " --- |"]
    for rule in profile["trophies"]:
        t = now.get(rule["label"])
        lines.append(f"| {rule['label']} ({rule['unit']}) | " + " | ".join(f"{n:,}" for n in rule["at"])
                     + f" | {stats[rule['measure']]:,} | {t['tier'] if t else 'Not yet'} |")
    return "\n".join(lines) + "\n"
