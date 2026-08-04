# Maintenance notes

This is the GitHub **profile repository** — its `README.md` renders on
<https://github.com/haosenssss>, above the pinned repositories.

## Regenerating the artwork

`assets/hero-*.svg` and `assets/rule-*.svg` are generated, not hand-edited.
The generator lives outside this repo (`build.py` + `glyphpath.py`); it bakes the
display type into vector paths with `fontTools` so the artwork renders identically
no matter which fonts a visitor has installed.

If you edit an SVG by hand, edit it here and stop using the generator — otherwise
the next run silently overwrites your changes.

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

## Known weak spot: the stats cards

The two cards under "GitHub" come from the public `github-readme-stats.vercel.app`
instance, which is chronically overloaded — it was returning 503 on every request
while this README was being written. When it is down the cards fall back to their
alt text rather than a broken-image icon, but they will not render.

To make them as reliable as the rest of the page, replace them with a scheduled
job that renders the SVG into this repo, so the README only ever loads local files:

1. Create a classic PAT with no scopes (public data is enough) and save it as the
   repo secret `METRICS_TOKEN`.
2. Add a workflow on a daily `schedule` using `lowlighter/metrics`, passing the
   palette above via its `config_*` colour options and committing to `assets/`.
3. Point the README at `assets/metrics.svg` and drop the vercel URLs.
