"""Turn raw GitHub data into the numbers the page shows. No network, no drawing."""
from collections import Counter
from datetime import date, timedelta

TIERS = ["Bronze", "Silver", "Gold", "Platinum"]
MEASURES = ["contributions_all_time", "contributions_year", "repos", "stars", "followers", "merged_prs", "longest_streak"]
# Markup, styling and build files are not counted as programming languages.
NOT_PROGRAMMING = {
    "HTML", "CSS", "SCSS", "Markdown", "Batchfile", "Dockerfile", "Makefile", "Procfile", "Mako", "Jinja", "EJS",
}
SAME_AS = {"Jupyter Notebook": "Python"}


def longest_streak(days):
    longest = run = 0
    previous = None
    for day, count in sorted(days.items()):
        this = date.fromisoformat(day)
        run = 0 if count == 0 else run + 1 if previous == this - timedelta(days=1) else 1
        longest = max(longest, run)
        previous = this
    return longest


def languages(repos):
    """Programming languages ranked by how many repos use them."""
    counts = Counter()
    for repo in repos:
        names = {SAME_AS.get(name, name) for name in repo["languages"]}
        counts.update(names - NOT_PROGRAMMING)
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))


def trophies(numbers, rules):
    """Earned trophies only, best tier first."""
    earned = []
    for rule in rules:
        value = numbers[rule["measure"]]
        level = sum(value >= threshold for threshold in rule["at"])
        if level == 0:
            continue
        upcoming = rule["at"][level] if level < len(rule["at"]) else None
        earned.append({
            "label": rule["label"], "icon": rule["icon"], "value": value, "level": level, "tier": TIERS[level - 1],
            "progress": min(1.0, value / upcoming) if upcoming else 1.0,
        })
    return sorted(earned, key=lambda t: (-t["level"], -t["progress"]))


def compute(data, profile):
    numbers = {
        "contributions_year": sum(n for week in data["weeks"] for _, n in week),  # exactly what the 3D graph shows
        "contributions_all_time": sum(data["days"].values()),
        "longest_streak": longest_streak(data["days"]),
        "stars": sum(r["stars"] for r in data["repos"]),
        "repos": data["repos_total"],
        "followers": data["followers"],
        "merged_prs": data["merged_prs"],
        "views": data.get("views"),
        "last_30_days": sorted(data["days"].items())[-30:],
        "weeks": data["weeks"],
        "languages": languages(data["repos"]) or [("None yet", 1)],
    }
    numbers["trophies"] = trophies(numbers, profile["trophies"])
    return numbers
