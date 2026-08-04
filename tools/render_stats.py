#!/usr/bin/env python3
"""Render the profile stats card straight from the GitHub API.

Writes assets/stats-light.svg and assets/stats-dark.svg. Committing the result
means the README only ever loads files from this repo, so the card cannot break
the way a third-party badge service can.

Needs GITHUB_TOKEN in the environment. Inside Actions the built-in token is
enough — public data only, no PAT to create or rotate.
"""
import json
import os
import sys
import urllib.request
from typing import Any

USER = os.environ.get("STATS_USER", "haosenssss")
TOKEN = os.environ.get("GITHUB_TOKEN")
ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")

W, H = 880, 180
PAD = 48
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"

THEMES = {
    "light": {
        "paper": "#F0EEE6", "ink": "#1F1E1D", "muted": "#6C6B68",
        "hairline": "#DEDCD1", "track": "#DEDCD1",
    },
    "dark": {
        "paper": "#1F1E1D", "ink": "#E5E3D8", "muted": "#8C8B85",
        "hairline": "#3D3D3A", "track": "#3D3D3A",
    },
}

# a monochromatic terracotta ramp, trailing off into neutral for the long tail
RAMP = ["#D97757", "#C4674A", "#AB573C", "#8E4832", "#7A6A5E", "#9C9A92"]


def api(path: str) -> Any:
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
            "User-Agent": f"{USER}-profile-stats",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def graphql(query: str, variables: dict[str, Any]) -> dict[str, Any]:
    body = json.dumps({"query": query, "variables": variables}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": f"{USER}-profile-stats",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if "errors" in payload:
        raise RuntimeError(payload["errors"])
    return payload["data"]


def collect() -> dict[str, Any]:
    user = api(f"/users/{USER}")

    repos, page = [], 1
    while True:
        batch = api(f"/users/{USER}/repos?per_page=100&page={page}&type=owner")
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    own = [r for r in repos if not r["fork"]]

    languages = {}
    for repo in own:
        for lang, byte_count in api(f"/repos/{USER}/{repo['name']}/languages").items():
            languages[lang] = languages.get(lang, 0) + byte_count

    contributions = graphql(
        """query($login: String!) {
             user(login: $login) {
               contributionsCollection {
                 contributionCalendar { totalContributions }
               }
             }
           }""",
        {"login": USER},
    )["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]

    return {
        "stars": sum(r["stargazersCount"] if "stargazersCount" in r else r["stargazers_count"] for r in own),
        "contributions": contributions,
        "repos": len(own),
        "followers": user["followers"],
        "languages": dict(sorted(languages.items(), key=lambda kv: -kv[1])),
    }


def esc(text: object) -> str:
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def stat_block(t: dict[str, str], x: int, y: int, value: int, label: str) -> str:
    return f"""  <text x="{x}" y="{y}" font-family="{SANS}" font-size="34" font-weight="600"
        letter-spacing="-0.6" fill="{t['ink']}">{esc(value)}</text>
  <text x="{x}" y="{y + 20}" font-family="{SANS}" font-size="9.5" font-weight="600"
        letter-spacing="1.7" fill="{t['muted']}">{esc(label)}</text>"""


def render(theme_name: str, data: dict[str, Any]) -> str:
    t = THEMES[theme_name]

    total = sum(data["languages"].values()) or 1
    top = list(data["languages"].items())[:5]
    shown = sum(v for _, v in top)
    segments = [(name, value / total) for name, value in top]
    if total - shown > 0:
        segments.append(("Other", (total - shown) / total))

    bar_x, bar_y, bar_w, bar_h = 492, 82, 340, 9
    bar, cursor = [], 0.0
    for i, (_, share) in enumerate(segments):
        seg_w = share * bar_w
        # 1px gaps keep the segments legible without a stroke
        bar.append(
            f'<rect x="{bar_x + cursor:.2f}" y="{bar_y}" width="{max(seg_w - 1, 1):.2f}" '
            f'height="{bar_h}" rx="{bar_h / 2}" fill="{RAMP[i % len(RAMP)]}"/>'
        )
        cursor += seg_w

    legend = []
    for i, (name, share) in enumerate(segments):
        col, row = i % 3, i // 3
        lx = bar_x + col * 116
        ly = 122 + row * 21
        legend.append(
            f'<circle cx="{lx + 3.5}" cy="{ly - 3.5}" r="3.5" fill="{RAMP[i % len(RAMP)]}"/>'
            f'<text x="{lx + 13}" y="{ly}" font-family="{SANS}" font-size="10.5" '
            f'fill="{t["muted"]}">{esc(name)} '
            f'<tspan fill="{t["ink"]}" font-weight="600">{share * 100:.0f}%</tspan></text>'
        )

    stats = "\n".join([
        stat_block(t, PAD, 78, data["stars"], "STARS EARNED"),
        stat_block(t, PAD + 190, 78, data["contributions"], "CONTRIBUTIONS"),
        stat_block(t, PAD, 148, data["repos"], "REPOSITORIES"),
        stat_block(t, PAD + 190, 148, data["followers"], "FOLLOWERS"),
    ])

    alt = (f"{data['stars']} stars, {data['contributions']} contributions in the last year, "
           f"{data['repos']} repositories, {data['followers']} followers")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"
     viewBox="0 0 {W} {H}" role="img" aria-label="{esc(alt)}">
  <rect width="{W}" height="{H}" rx="14" fill="{t['paper']}"/>
  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="14"
        fill="none" stroke="{t['hairline']}" stroke-width="1"/>

{stats}

  <line x1="452" y1="44" x2="452" y2="136" stroke="{t['hairline']}" stroke-width="1"/>

  <text x="492" y="62" font-family="{SANS}" font-size="9.5" font-weight="600"
        letter-spacing="1.7" fill="{t['muted']}">LANGUAGES</text>
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="{bar_h / 2}"
        fill="{t['track']}"/>
  {"".join(bar)}
  {"".join(legend)}
</svg>
"""


def main() -> None:
    if not TOKEN:
        sys.exit("GITHUB_TOKEN is not set")
    data = collect()
    os.makedirs(ROOT, exist_ok=True)
    for theme in THEMES:
        dest = os.path.join(ROOT, f"stats-{theme}.svg")
        with open(dest, "w") as fh:
            fh.write(render(theme, data))
        print(f"wrote {dest}")
    print(json.dumps({k: v for k, v in data.items() if k != "languages"}))
    print("languages:", list(data["languages"])[:6])


if __name__ == "__main__":
    main()
