"""python -m unittest discover generator/tests"""
import copy
import io
import json
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stdout
from html import unescape
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cloud  # noqa: E402
import fetch  # noqa: E402
import logos  # noqa: E402
import page  # noqa: E402
import readme  # noqa: E402
import render  # noqa: E402
import stats  # noqa: E402
import svg  # noqa: E402
import terrain  # noqa: E402

LIBRARY = logos.load()
RAW = render.read_profile()
DATA = json.loads((render.HERE / "data.json").read_text(encoding="utf-8"))


def built(change=None, data=DATA):
    """The page as it would be after an edit to profile.toml."""
    profile = copy.deepcopy(RAW)
    if change:
        change(profile)
    profile = render.check(profile, LIBRARY)
    return profile, render.build(profile, stats.compute(data, profile), LIBRARY, render.ROOT)


def plain(name, **more):
    return {"name": name, "text": "A short description of the project.", "code": "https://example.com/?a=1&b=2", **more}


class Edits(unittest.TestCase):
    """Whatever a normal edit does, images and README must match, every word must fit, and the sheet must stay whole."""

    def verify(self, profile, files):
        made = {f"assets/{p.name}" for p in files if p.suffix == ".svg"}
        text = files[render.ROOT / "README.md"]
        used = re.findall(r'(?:src|srcset)="([^"]+)"', text)
        self.assertEqual({u for u in used if u.startswith("assets/")}, made)
        self.assertLessEqual(len([u for u in used if not u.startswith("assets/")]), 1, "only the view counter may come from outside")
        heights = {}
        for path, content in files.items():
            if path.suffix == ".svg":
                ET.fromstring(content)
                self.assertLess(len(content.encode()), 250 * 1024, path.name)
                self.assertNotRegex(content, r"<script|<foreignObject|<image|<animate|https?://(?!www\.w3\.org)|url\((?!#|data:font/woff2)")
                self.assertIn('preserveAspectRatio="none"', content.split(">")[0], "without this a thin line shows between strips")
                self.assertIn("prefers-reduced-motion", content)
                heights[path.name] = int(re.search(r'height="(\d+)"', content)[1])
                self.assertEqual(heights[path.name] % 20, 0, f"{path.name}: the grid would not line up")
        self.no_gaps(text, heights)

    def no_gaps(self, text, heights):
        """Nothing but comments between strips, and every row adds up to the full width at one height."""
        block = re.search(r"<div>(.*?)</div>", text, re.S)[1]
        self.assertEqual(re.sub(r"<!--.*?-->|<[^>]+>", "", block, flags=re.S), "")
        share, row = 0.0, set()
        for name, width in re.findall(r'<img src="assets/([^"]+)" width="([\d.]+)%"', block):
            share += float(width)
            row.add(heights[name])
            self.assertLessEqual(share, 100)
            if share > 99.99:
                self.assertEqual(len(row), 1, "strips side by side need the same height")
                share, row = 0.0, set()
        self.assertEqual(share, 0.0, "a row is not full")

    def words_fit(self, profile, data=DATA):
        scatter = cloud.pack((1,) * sum(len(items) for items in LIBRARY.values()))
        for name, canvas in page.draw(profile, stats.compute(data, profile), LIBRARY, "dark", scatter).items():
            for item in canvas.body:
                m = re.match(r'<text x="([-\d.]+)" y="([-\d.]+)" font-family="([\w-]+)" font-size="([\d.]+)" fill="[^"]+"(.*?)>(.*)</text>', item)
                if not m:
                    continue
                spacing = re.search(r'letter-spacing="([-\d.]+)"', m[5])
                w = svg.width(unescape(re.sub(r"<[^>]+>", "", m[6])), m[3], float(m[4]), float(spacing[1]) if spacing else 0)
                left = float(m[1]) - (w if '"end"' in m[5] else w / 2 if '"middle"' in m[5] else 0)
                with self.subTest(image=name, text=m[6]):
                    self.assertGreaterEqual(left, max(canvas.x0, page.LEFT) - 1)
                    self.assertLessEqual(left + w, min(canvas.x0 + canvas.w, page.RIGHT) + 1)
                    self.assertLess(float(m[2]), canvas.h)

    def test_the_page_as_it_is(self):
        profile, files = built()
        self.verify(profile, files)
        self.words_fit(profile)

    def test_adding_and_removing_projects(self):
        for full in range(0, 6):
            for small in (0, 1, 4):
                def change(p):
                    p["projects"] = [plain(f"Project {i}", tools=["python"] * (i * 2)) for i in range(full)] + [plain(f"Small {i}", small=True) for i in range(small)]
                with self.subTest(full=full, small=small):
                    profile, files = built(change)
                    self.verify(profile, files)
                    self.words_fit(profile)

    def test_one_to_five_links(self):
        for count in range(1, 6):
            def change(p):
                p["links"] = [{"label": f"Instagram {i}", "icon": "github" if i % 2 else "instagram", "url": "https://example.com"} for i in range(count)]
            with self.subTest(links=count):
                profile, files = built(change)
                self.verify(profile, files)
                self.words_fit(profile)

    def test_only_what_is_required(self):
        def change(p):
            p["projects"], p["trophies"], p["stack"] = [plain("Just this")], [], {}
        self.verify(*built(change))

    def test_awkward_characters(self):
        def change(p):
            p["projects"][0].update(name='A & B <"x">')
            p["links"][0].update(label="R&D <x>", url='https://example.com/?a=1&b="2"')
        profile, files = built(change)
        self.verify(profile, files)
        self.assertIn('href="https://example.com/?a=1&amp;b=&quot;2&quot;"', files[render.ROOT / "README.md"])

    def test_quiet_and_busy_years(self):
        for label, n in (("quiet", 0), ("busy", 90)):
            data = dict(DATA, weeks=[[[d, n] for d, _ in w] for w in DATA["weeks"]], days={d: n for d in DATA["days"]},
                        followers=n * 600, merged_prs=n * 48, contributions_year=n * 365, views=n * 11111)
            with self.subTest(year=label):
                profile, files = built(data=data)
                self.verify(profile, files)
                self.words_fit(profile, data)

    def test_mistakes_are_explained(self):
        cases = {
            "Did you mean fastapi": lambda p: p["projects"][0].update(tools=["fastap"]),
            "add a link": lambda p: p["projects"][0].pop("code"),
            "Did you mean diagram": lambda p: p["projects"][0].update(icon="diagran"),
            "five is the most": lambda p: p.update(links=[dict(p["links"][0], label=f"L{i}") for i in range(6)]),
            "Did you mean violet": lambda p: p["projects"][0].update(color="violett"),
            "must be unique": lambda p: p["projects"][1].update(name=p["projects"][0]["name"]),
            "'headline' is missing": lambda p: p.pop("headline"),
            "needs own_url": lambda p: p["views"].update(use="own"),
            "whole number": lambda p: p["stack"].update(shuffle="3"),
            "smallest first": lambda p: p["trophies"][0].update(at=[5, 1, 2, 3]),
        }
        for message, change in cases.items():
            with self.subTest(message=message), self.assertRaises(SystemExit) as stop:
                built(change)
            self.assertIn(message, str(stop.exception))


class Readme(unittest.TestCase):
    def test_own_words_survive_and_a_second_run_changes_nothing(self):
        profile = render.check(copy.deepcopy(RAW), LIBRARY)
        numbers = stats.compute(DATA, profile)
        mine = "# Mine\n\nHello.\n\n<!-- AUTO:page -->\n\nold\n\n<!-- /AUTO:page -->\n\nBye.\n"
        once = readme.refresh(mine, profile, numbers, LIBRARY)
        self.assertTrue(once.startswith("# Mine\n\nHello.\n") and once.endswith("\nBye.\n"))
        self.assertNotIn("\nold\n", once)
        self.assertEqual(once, readme.refresh(once, profile, numbers, LIBRARY))
        block = re.search(r"<!-- AUTO:page -->\n(.*)\n<!-- /AUTO:page -->", once, re.S)[1]
        self.assertIn("\nTop\n", block)
        self.assertIn("\nGitHub\n", block)
        self.assertGreater(block.count("\n"), 8, "each strip should be on its own line")

    def test_view_counter_can_be_switched(self):
        profile = {"github": "me", "views": {"use": "komarev"}}
        self.assertIn("komarev.com", readme.counter(profile)["pixel"])
        profile["views"] = {"use": "own", "own_url": "https://views.example.dev/"}
        self.assertEqual("https://views.example.dev/pixel.svg", readme.counter(profile)["pixel"])
        profile["views"] = {"use": "off"}
        self.assertIsNone(readme.counter(profile)["pixel"])


class Drawing(unittest.TestCase):
    def test_bold_words_and_links_survive_wrapping(self):
        lines = svg.rich_lines("I am **very bold**, see [my page](https://x.dev) now.", "plex-600", 10, 90)
        self.assertEqual(" ".join("".join(words for words, _ in line) for line in lines), "I am very bold, see my page now.")
        self.assertEqual("".join(words for line in lines for words, strong in line if strong).replace(" ", ""), "veryboldmypage")

    def test_logos_scatter_without_touching(self):
        for count in (1, 12, 60, 90, 140):
            sizes = tuple(1.35 if i % 7 == 0 else 1 for i in range(count))
            spots, height = cloud.pack(sizes, 3)
            self.assertEqual((spots, height), cloud.pack.__wrapped__(sizes, 3), "the same number must always give the same arrangement")
            self.assertNotEqual(spots, cloud.pack(sizes, 4)[0])
            with self.subTest(logos=count):
                for i, (x, y, s) in enumerate(spots):
                    self.assertTrue(s / 2 - 1 <= x <= cloud.W - s / 2 + 1 and s / 2 - 1 <= y <= height - s / 2 + 1, "a logo leaves its strip")
                    for a, b, t in spots[:i]:
                        self.assertGreater(cloud.apart(x - a, y - b), (s + t) / 2 + 5, "two logos touch, or would while drifting")

    def test_contours_meet_across_a_cut(self):
        """Two strips draw the 60 around a cut twice. Both must draw the same lines there."""
        def near_cut(path, cut):
            found = set()
            for line in path.split("M")[1:]:
                start, rest = line.split("l")
                x, y = map(float, start.split())
                steps = list(map(float, rest.split()))
                for dx, dy in [(0, 0), *zip(steps[::2], steps[1::2])]:
                    x, y = x + dx, y + dy
                    if abs(y - cut) < 15:
                        found.add((round(x), round(y - cut)))
            return found
        above, below = near_cut(terrain.contours(2, 838, 370, 730), 300), near_cut(terrain.contours(2, 838, 670, 900), 0)
        self.assertTrue(above)
        for x, y in above ^ below:
            other = below if (x, y) in above else above
            self.assertTrue(any(abs(x - a) <= 1 and abs(y - b) <= 1 for a, b in other), f"no match at {x}, {y}")

    def test_logo_ids_never_clash(self):
        ids = [i for items in LIBRARY.values() for logo in items.values() for i in re.findall(r"\bid='([^']+)'", logo["svg"])]
        self.assertEqual(len(ids), len(set(ids)))


class Logos(unittest.TestCase):
    def test_one_colour_logo_turns_white_on_the_dark_plate(self):
        out = logos.tile("bun", '<svg viewBox="0 0 24 24"><title>x</title><path d="M1.23456 2z"/></svg>')
        self.assertIn(f"rx='60' fill='{logos.DARK}'", out)
        self.assertIn("<g fill='#fff'><path d='M1.23 2z'/></g>", out)
        self.assertNotIn("title", out)

    def test_stroke_icons_keep_their_look(self):
        out = logos.tile("x", '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 2h3"/></svg>')
        self.assertIn("fill='none' stroke='#fff' stroke-width='2'", out)

    def test_dark_logo_gets_the_light_plate_and_colours_stay(self):
        self.assertIn(logos.LIGHT, logos.tile("x", '<svg viewBox="0 0 9 9"><path fill="#111" d="M0 0h9"/></svg>'))
        colourful = logos.tile("x", '<svg viewBox="0 0 9 9"><path fill="#f00" d="M0 0h9"/><path fill="#000" d="M0 0h2"/></svg>')
        self.assertIn(logos.DARK, colourful)
        self.assertIn("#f00", colourful)

    def test_finished_tile_is_not_framed_twice(self):
        out = logos.tile("x", '<svg width="512" height="512"><rect width="512" height="512" fill="#0af"/><path fill="#fff" d="M0 0h9"/></svg>')
        self.assertNotIn(logos.DARK, out)
        self.assertIn("clip-path", out)

    def test_editor_files(self):
        messy = '''<?xml version="1.0" encoding="utf-8"?><!-- Generator: Adobe Illustrator -->
        <svg version="1.1" id="Layer_1" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" viewBox="0 0 100 50">
        <metadata>junk</metadata><inkscape:thing/><style type="text/css">.st0{fill:#FF8800;} .st1,.st2{fill:url(#g);}</style>
        <defs><linearGradient id="g"><stop offset="0" stop-color="#fff"/></linearGradient><path id="p" d="M0 0h5"/></defs>
        <path class="st0" inkscape:label="a" d="M0 0h5"/><path class="st1 st2" d="M0 0h5"/><use xlink:href="#p"/></svg>'''
        out = logos.tile("my-tool", messy)
        for part in (".lmytoolst0{fill:#FF8800;}", "class='lmytoolst1 lmytoolst2'", "url(#lmytoolg)", "id='lmytoolg'", "href='#lmytoolp'"):
            self.assertIn(part, out)
        self.assertNotRegex(out, "inkscape|metadata|ns0|xmlns")

    def test_unusable_files_are_refused(self):
        for bad in ('<svg viewBox="0 0 1 1"><script/></svg>', '<svg viewBox="0 0 1 1"><image href="x.png"/></svg>', "<html/>", "<svg><g/></svg>", "hello",
                    '<svg viewBox="0 0 1 1"><text>A</text></svg>', '<svg viewBox="0 0 1 1"><use href="http://a.b/c.svg#d"/></svg>'):
            with self.subTest(svg=bad), self.assertRaises(logos.LogoError):
                logos.tile("x", bad)

    def test_dropping_a_file_in_adds_it(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            inbox, file = root / "new-logos", root / "logos.json"
            (inbox / "Backend").mkdir(parents=True)
            file.write_text(logos.FILE.read_text(encoding="utf-8"), encoding="utf-8")
            good = '<svg viewBox="0 0 24 24"><path d="M1 2z"/></svg>'
            (inbox / "Backend" / "Bun.svg").write_text(good, encoding="utf-8")
            (inbox / "my-tool.svg").write_text(good, encoding="utf-8")
            (inbox / "broken.svg").write_text("nope", encoding="utf-8")
            with mock.patch.multiple(logos, FILE=file, INBOX=inbox), redirect_stdout(io.StringIO()):
                before = file.read_text(encoding="utf-8")
                with self.assertRaises(SystemExit) as stop:
                    logos.take_new()
                self.assertIn("broken.svg", str(stop.exception))
                self.assertEqual(file.read_text(encoding="utf-8"), before, "one bad file must not leave a half-done list")
                (inbox / "broken.svg").unlink()
                logos.take_new()
                after = logos.load()
            self.assertEqual(after["Backend"]["bun"]["name"], "Bun")
            self.assertEqual(after["More"]["mytool"]["name"], "My Tool")
            self.assertEqual(list(inbox.rglob("*.svg")), [])

    def test_saving_keeps_the_file_identical(self):
        before = logos.FILE.read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(logos, "FILE", Path(folder) / "logos.json"):
            logos.save(json.loads(before))
            self.assertEqual(logos.FILE.read_text(encoding="utf-8"), before)


class Numbers(unittest.TestCase):
    def test_longest_streak(self):
        for days, expected in (({}, 0), ({"2025-12-31": 1, "2026-01-01": 1}, 2), ({"2026-01-01": 1, "2026-01-03": 1}, 1),
                               ({"2026-01-01": 1, "2026-01-02": 0, "2026-01-03": 2, "2026-01-04": 2}, 2)):
            self.assertEqual(stats.longest_streak(days), expected)

    def test_the_graph_covers_the_last_30_days(self):
        days = stats.compute(DATA, render.check(copy.deepcopy(RAW), LIBRARY))["last_30_days"]
        self.assertEqual((len(days), days[-1][0]), (30, max(DATA["days"])))

    def test_notebooks_count_as_python_once_per_repo(self):
        repos = [{"languages": ["Jupyter Notebook", "Python", "HTML"]}, {"languages": ["Java"]}]
        self.assertEqual(stats.languages(repos), [("Java", 1), ("Python", 1)])

    def test_trophy_boundaries(self):
        rules = [{"label": "X", "icon": "star", "measure": "x", "at": [10, 50, 100, 200]}]
        self.assertEqual(stats.trophies({"x": 9}, rules), [])
        self.assertEqual(stats.trophies({"x": 10}, rules)[0]["tier"], "Bronze")
        top = stats.trophies({"x": 200}, rules)[0]
        self.assertEqual((top["tier"], top["progress"]), ("Platinum", 1.0))


def payload(days_per_week=7, weeks=53, repos=1):
    calendar = {"totalContributions": 5, "weeks": [
        {"contributionDays": [{"date": f"2026-01-0{d + 1}", "contributionCount": 1} for d in range(days_per_week)]}] * weeks}
    repo = {"name": "a", "stargazerCount": 2, "languages": {"nodes": [{"name": "Python"}]}}
    return {"data": {"user": {
        "createdAt": "2023-11-05T00:00:00Z", "followers": {"totalCount": 1}, "recent": {"contributionCalendar": calendar},
        "y2026": {"contributionCalendar": calendar}, "repositories": {"totalCount": repos, "nodes": [repo] * repos},
    }, "mergedPrs": {"issueCount": 3}}}


class Fetching(unittest.TestCase):
    def test_good_response(self):
        data = fetch.parse(payload(), "2026-12-31")
        self.assertEqual((data["merged_prs"], data["contributions_year"]), (3, 5))

    def test_bad_responses_are_rejected(self):
        for response in ({"errors": [{"message": "rate limited"}]}, {"data": {"user": None}}, {}, payload(weeks=3), payload(repos=0)):
            with self.subTest(response=str(response)[:40]), self.assertRaises(fetch.FetchError):
                fetch.parse(response, "2026-12-31")

    def test_view_count(self):
        def answer(body):
            reply = mock.MagicMock()
            reply.__enter__.return_value.read.return_value = body
            return mock.patch.object(fetch.urllib.request, "urlopen", return_value=reply)
        with redirect_stdout(io.StringIO()):
            with answer(b'<svg><text x="1">Profile views</text><text>7,412</text></svg>'):
                self.assertEqual(fetch.read_views("https://x", 1), 7412)
            with answer(b"7413"):
                self.assertEqual(fetch.read_views("https://x", 1), 7413)
            with answer(b"<html>Service gone</html>"):
                self.assertEqual(fetch.read_views("https://x", 7400), 7400)
            with mock.patch.object(fetch.urllib.request, "urlopen", side_effect=fetch.urllib.error.URLError("down")):
                self.assertEqual(fetch.read_views("https://x", 7400), 7400)


if __name__ == "__main__":
    unittest.main()
