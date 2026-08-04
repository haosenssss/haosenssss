#!/usr/bin/env python3
"""Render the language chart straight from the GitHub API.

Writes assets/languages-light.svg and assets/languages-dark.svg. Committing the
result means the README only ever loads files from this repo, so the chart cannot
break the way a third-party badge service can.

The background is transparent and nothing animates: this should read as a plain
chart set into the page, not as a widget dropped onto it.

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

W, H = 880, 282
RIGHT = W - 4
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"

TOP_LANGUAGES = 8
TOP_REPOS = 6

BAR_X, BAR_W, BAR_H = 150, 540, 6
PCT_X = 792
ROW_Y, ROW_H = 44, 25

ACCENT = "#D97757"
THEMES = {
    "light": {"ink": "#1F1E1D", "muted": "#6C6B68", "hairline": "#DEDCD1"},
    "dark": {"ink": "#E5E3D8", "muted": "#8C8B85", "hairline": "#3D3D3A"},
}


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


def collect() -> dict[str, Any]:
    repos, page = [], 1
    while True:
        batch = api(f"/users/{USER}/repos?per_page=100&page={page}&type=owner")
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    # the profile repo holds this README's own scaffolding, not real work
    own = [r for r in repos if not r["fork"] and r["name"] != USER]

    languages: dict[str, int] = {}
    sized = []
    for repo in own:
        breakdown = api(f"/repos/{USER}/{repo['name']}/languages")
        for lang, byte_count in breakdown.items():
            languages[lang] = languages.get(lang, 0) + byte_count
        if breakdown:
            sized.append({"name": repo["name"], "bytes": sum(breakdown.values())})

    return {
        "languages": dict(sorted(languages.items(), key=lambda kv: -kv[1])),
        "repos": sorted(sized, key=lambda r: -r["bytes"]),
        "repo_count": len(own),
    }


def esc(body: object) -> str:
    return str(body).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def human_bytes(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_048_576:.1f} MB"
    if n >= 1_000:
        return f"{n / 1024:.0f} KB"
    return f"{n} B"


def text(x: float, y: float, body: str, fill: str, size: float = 11,
         weight: int = 400, anchor: str = "start") -> str:
    extra = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return (f'<text x="{x}" y="{y}" font-family="{SANS}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}"{extra}>{body}</text>')


def render(theme_name: str, data: dict[str, Any]) -> str:
    t = THEMES[theme_name]

    total = sum(data["languages"].values()) or 1
    ranked = list(data["languages"].items())[:TOP_LANGUAGES]
    widest = ranked[0][1] if ranked else 1

    rows = []
    for i, (name, byte_count) in enumerate(ranked):
        y = ROW_Y + i * ROW_H
        # bars scale against the largest language rather than the total, so the
        # long tail stays readable instead of collapsing into a sliver
        width = max(BAR_W * byte_count / widest, BAR_H)
        rows += [
            text(0, y, esc(name), t["ink"]),
            f'<rect x="{BAR_X}" y="{y - 8}" width="{width:.1f}" height="{BAR_H}" '
            f'rx="{BAR_H / 2}" fill="{ACCENT}"/>',
            text(PCT_X, y, f"{100 * byte_count / total:.1f}%", t["ink"],
                 weight=600, anchor="end"),
            text(RIGHT, y, human_bytes(byte_count), t["muted"], size=10.5, anchor="end"),
        ]

    # which repositories those bytes live in — one quiet line, not a second column
    picked = data["repos"][:TOP_REPOS]
    # spacing inside a <text> has to come from dx — SVG collapses plain
    # whitespace between tspans, and &#160; is not reliably honoured either
    parts = []
    for i, repo in enumerate(picked):
        parts.append(f'<tspan dx="{0 if i == 0 else 18}" fill="{t["ink"]}">'
                     f'{esc(repo["name"])}</tspan>')
        parts.append(f'<tspan dx="5" fill="{t["muted"]}">'
                     f'{human_bytes(repo["bytes"])}</tspan>')
    largest = "".join(parts)

    footer_y = ROW_Y + len(ranked) * ROW_H + 22

    alt = (f"Language mix across {data['repo_count']} public repositories: "
           + ", ".join(f"{n} {100 * b / total:.0f}%" for n, b in ranked[:5]))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"
     viewBox="0 0 {W} {H}" role="img" aria-label="{esc(alt)}">
  {text(0, 12, "Languages", t["muted"])}
  {text(RIGHT, 12, f"{human_bytes(total)} across {data['repo_count']} public repositories",
        t["muted"], anchor="end")}

  {"".join(rows)}

  <line x1="0" y1="{footer_y - 22}" x2="{W}" y2="{footer_y - 22}"
        stroke="{t['hairline']}" stroke-width="1"/>
  {text(0, footer_y, "Largest", t["muted"])}
  <text x="{BAR_X - 90}" y="{footer_y}" font-family="{SANS}" font-size="11">{largest}</text>
</svg>
"""


def main() -> None:
    if not TOKEN:
        sys.exit("GITHUB_TOKEN is not set")
    data = collect()
    os.makedirs(ROOT, exist_ok=True)
    for theme in THEMES:
        dest = os.path.join(ROOT, f"languages-{theme}.svg")
        with open(dest, "w") as fh:
            fh.write(render(theme, data))
        print(f"wrote {dest}")
    print("languages:", list(data["languages"])[:TOP_LANGUAGES])
    print("repos:", [r["name"] for r in data["repos"][:TOP_REPOS]])


if __name__ == "__main__":
    main()
