"""Fetch public GitHub data and save it to data.json.

Needs GITHUB_TOKEN in the environment. The response is validated before anything
is written, so a failed run always leaves the last good data.json in place.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import date
from http.client import HTTPException
from pathlib import Path

import logos
import readme
import render

HERE = Path(__file__).resolve().parent
API = "https://api.github.com/graphql"
CALENDAR = "contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }"


class FetchError(RuntimeError):
    """GitHub returned something we should not publish."""


def build_query(login, first_year, last_year):
    years = "\n".join(
        f'y{y}: contributionsCollection(from: "{y}-01-01T00:00:00Z", to: "{y}-12-31T23:59:59Z") {{ {CALENDAR} }}'
        for y in range(first_year, last_year + 1)
    )
    return f"""query {{
      user(login: "{login}") {{
        createdAt
        followers {{ totalCount }}
        recent: contributionsCollection {{ {CALENDAR} }}
        {years}
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {{
          totalCount
          nodes {{ name stargazerCount languages(first: 20) {{ nodes {{ name }} }} }}
        }}
      }}
      mergedPrs: search(query: "author:{login} is:pr is:merged is:public", type: ISSUE) {{ issueCount }}
    }}"""


def post(query, token):
    request = urllib.request.Request(
        API,
        data=json.dumps({"query": query}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-readme-generator"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        raise FetchError(f"GitHub request failed: {error}") from error


def flatten(calendar):
    return {d["date"]: d["contributionCount"] for w in calendar["weeks"] for d in w["contributionDays"]}


def parse(payload, today):
    """Turn the API payload into our data format, or raise FetchError."""
    if payload.get("errors"):
        raise FetchError(f"GitHub returned errors: {payload['errors'][0].get('message')}")
    try:
        user = payload["data"]["user"]
        days = {}
        for key, value in user.items():
            if key[0] == "y" and key[1:].isdigit():
                days.update(flatten(value["contributionCalendar"]))
        days = {d: n for d, n in sorted(days.items()) if user["createdAt"][:10] <= d <= today}
        recent = user["recent"]["contributionCalendar"]
        repos = user["repositories"]
        data = {
            "created_at": user["createdAt"][:10],
            "followers": user["followers"]["totalCount"],
            "merged_prs": payload["data"]["mergedPrs"]["issueCount"],
            "repos_total": repos["totalCount"],
            "repos": sorted(
                (
                    {
                        "name": r["name"],
                        "stars": r["stargazerCount"],
                        "languages": sorted(n["name"] for n in r["languages"]["nodes"]),
                    }
                    for r in repos["nodes"]
                ),
                key=lambda r: r["name"].lower(),
            ),
            "contributions_year": recent["totalContributions"],
            "weeks": [
                [[d["date"], d["contributionCount"]] for d in w["contributionDays"]] for w in recent["weeks"]
            ],
            "days": days,
        }
    except (KeyError, TypeError, AttributeError) as error:
        raise FetchError(f"Unexpected response shape: {error!r}") from error
    if len(data["weeks"]) < 52 or not data["repos"] or not data["days"]:
        raise FetchError("Response is incomplete, keeping the previous data")
    return data


def save(data, path):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")
    temporary.replace(path)


def read_views(url, previous):
    """The view count. If the counter is down, keep the last number: it must never stop the rest from updating."""
    if not url:
        return previous
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "profile-readme-generator"})
        with urllib.request.urlopen(request, timeout=20) as response:
            text = response.read(20000).decode("utf-8", "replace")
        numbers = re.findall(r"(?:^|>)\s*([\d,]+)\s*(?:<|$)", text)
        return int(numbers[-1].replace(",", ""))
    except (OSError, ValueError, IndexError, HTTPException) as error:
        print(f"Profile views are not available right now ({error!r}). Keeping {previous}.")
        return previous


def main():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("Set GITHUB_TOKEN first.")
    profile = render.check(render.read_profile(), logos.load())
    path = HERE / "data.json"
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    today = date.today()
    try:
        # Years before the account existed simply come back as zeros and are trimmed in parse().
        data = parse(post(build_query(profile["github"], 2023, today.year), token), today.isoformat())
    except FetchError as error:
        sys.exit(f"{error}. Nothing was changed.")
    data["views"] = read_views(readme.counter(profile)["count"], old.get("views"))
    save(data, path)
    print(f"Saved: {data['contributions_year']} contributions in the last year, {len(data['repos'])} repos, {data['views']} profile views")


if __name__ == "__main__":
    main()
