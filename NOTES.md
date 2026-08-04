# Maintenance notes

This is the GitHub **profile repository** — its `README.md` renders on
<https://github.com/haosenssss>, above the pinned repositories.

## Regenerating the artwork

`assets/hero-*.svg` and `assets/rule-*.svg` are generated, not hand-edited:

```sh
python3 tools/build.py     # needs fontTools; rsvg-convert is optional
```

`tools/glyphpath.py` bakes the display type into vector paths with `fontTools`, so
the artwork renders identically no matter which fonts a visitor has installed. The
run is deterministic — regenerating without changing `tools/build.py` produces
byte-identical files.

**macOS only.** It reads New York, SF Pro and SF Mono from `/System/Library/Fonts`.
That is also why the hero cannot be rebuilt in CI, and why only the stats card has
a workflow.

With `rsvg-convert` installed it also writes PNG proofs to `.proofs/` (gitignored)
so layout changes can be eyeballed.

If you ever edit an SVG by hand, stop using the generator for that file — the next
run silently overwrites it.

## What GitHub allows in a README SVG

GitHub renders README images inside `<img>`. In that context the browser runs the
SVG as a picture, not a document:

| | |
|---|---|
| CSS `@keyframes` animation | works |
| SMIL `<animate>` / `<animateTransform>` | works |
| gradients, masks, filters, `clip-path` | works |
| JavaScript | blocked |
| webfonts, external images | blocked — hence the baked paths |

Verified in a real browser: over 2.6s, 7% of the hero's pixels change.

## Cache busting

Image URLs carry a `?v=N` query. GitHub proxies images through camo and caches
them hard — **after changing an SVG, bump `v` in every URL in `README.md`**, or the
old artwork can stick around for days.

## Palette

| Token | Light | Dark |
|---|---|---|
| paper | `#F0EEE6` | `#1F1E1D` |
| ink | `#1F1E1D` | `#E5E3D8` |
| muted | `#6C6B68` | `#8C8B85` |
| accent | `#D97757` | `#D97757` |
| accent deep | `#BD5D3A` | `#BD5D3A` |
| hairline | `#DEDCD1` | `#3D3D3A` |
| wave | `#C9C5B4` | `#55534C` |

The wordmark is rendered at weight 420 on light and 500 on dark: light-on-dark
optically thins strokes, so the dark version needs more weight to match.

## Badges

All badges follow one shape, so adding one is copy-paste:

```
https://img.shields.io/badge/<Label>-D97757?style=flat-square&logo=<slug>&logoColor=F0EEE6
```

Category labels use `BD5D3A` instead. Spaces in `<Label>` must be `%20`, and a
literal `-` must be doubled to `--`.

`<slug>` comes from <https://simple-icons.org>. **An unknown slug fails silently** —
shields.io still returns 200, just with no icon. gRPC, SQL and CLIP have no
simple-icons entry, so those badges intentionally carry no logo. Do not substitute
a similar-looking icon (`trpc` is a different project).

## The stats card

`assets/stats-{light,dark}.svg` is rendered by `tools/render_stats.py` straight
from the GitHub API, and `.github/workflows/stats.yml` refreshes it daily and
commits the result. The README therefore loads only files from this repo — there
is no third-party badge service in the path that can go down.

(The usual choice here, `github-readme-stats.vercel.app`, was returning 503 on
every request while this was being built. That is why the card is self-hosted.)

The workflow uses the built-in `GITHUB_TOKEN`, so there is no PAT to create or
rotate. It reads public data only: private repositories are excluded from every
number on the card.

To run it by hand:

```sh
GITHUB_TOKEN="$(gh auth token)" python3 tools/render_stats.py
```

**"STARS EARNED" is stars your repositories received** — not the count in the
`Stars` tab of your profile nav, which is how many repositories *you* have starred.
The two numbers are unrelated and will not match.

Unlike the hero, this card sets live `<text>` rather than baked paths, because the
workflow runs on Linux and cannot reach the macOS fonts the hero is built from.
That is fine for a data card; keep it to the system sans stack already in the file.
