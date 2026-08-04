"""Generate the profile README hero + rule SVGs, light and dark.

Display type is baked to vector paths so the artwork renders identically
regardless of what fonts the viewer has. GitHub renders README SVGs inside
<img>, which runs CSS/SMIL animation but blocks scripts and webfonts.
"""
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glyphpath import load, text_to_path

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "assets")
PROOFS = os.path.join(REPO, ".proofs")  # gitignored; for eyeballing changes

SERIF = "/System/Library/Fonts/NewYork.ttf"
SANS = "/System/Library/Fonts/SFNS.ttf"
MONO = "/System/Library/Fonts/SFNSMono.ttf"

THEMES = {
    "light": {
        "paper": "#F0EEE6",
        "ink": "#1F1E1D",
        "muted": "#6C6B68",
        "accent": "#D97757",
        "hairline": "#DEDCD1",
        # the field needs more contrast than a plain hairline to read as a pattern
        "wave": "#C9C5B4",
        # heavier ink on paper needs no compensation; dark does
        "wordmark_weight": 420,
        "wave_opacity": 0.95,
        "glow_opacity": 0.13,
    },
    "dark": {
        "paper": "#1F1E1D",
        "ink": "#E5E3D8",
        "muted": "#8C8B85",
        "accent": "#D97757",
        "hairline": "#3D3D3A",
        "wave": "#55534C",
        # light-on-dark optically thins strokes — compensate with more weight
        "wordmark_weight": 500,
        "wave_opacity": 1.0,
        "glow_opacity": 0.18,
    },
}

W, H = 880, 280
MARGIN = 64

WORDMARK = "Haosen Shi"
HANDLE = "haosenssss"
TAGLINE = "AGENT SYSTEMS · POST-TRAINING · MULTIMODAL REASONING"

# Resonance field: two overlapping circle families whose interference pattern
# reads as two signals coming into alignment. The sources sit close enough that
# the whole vesica lands inside the canvas.
FIELD = {"ax": 620, "bx": 732, "cy": 139, "rings": 7, "step": 20}


def path_of(font_path: str, text: str, size: float, weight: float,
            tracking: float = 0.0, index: int | None = None) -> tuple[str, float]:
    font = load(font_path, index, {"wght": weight, "opsz": size})
    return text_to_path(font, text, size, tracking)


def resonance(t: dict) -> str:
    """Two circle families + the terracotta node where they meet.

    A radial mask centred on the node keeps the interference legible where it
    matters and dissolves the pattern into the paper at the edges.
    """
    ax, bx, cy = FIELD["ax"], FIELD["bx"], FIELD["cy"]
    step, rings = FIELD["step"], FIELD["rings"]
    out = ['<g clip-path="url(#frame)">', '<g mask="url(#fieldMask)">']

    for cx, cls in ((ax, "waveA"), (bx, "waveB")):
        out.append(f'<g class="{cls}">')
        for i in range(1, rings + 1):
            r = i * step
            # inner rings carry the pattern, outer ones thin out
            op = round(0.9 - 0.5 * (i - 1) / rings, 3)
            out.append(
                f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
                f'stroke="{t["wave"]}" stroke-width="0.9" opacity="{op}"/>'
            )
        out.append("</g>")
    out.append("</g>")

    # the meeting point of the two families
    mx = (ax + bx) / 2
    out.append(
        f'<circle class="halo" cx="{mx}" cy="{cy}" r="4" fill="none" '
        f'stroke="{t["accent"]}" stroke-width="1.2"/>'
    )
    out.append(f'<circle class="node" cx="{mx}" cy="{cy}" r="3.4" fill="{t["accent"]}"/>')
    out.append("</g>")
    return "\n".join(out)


def build(theme_name: str) -> str:
    t = THEMES[theme_name]

    word_d, word_w = path_of(SERIF, WORDMARK, 62, t["wordmark_weight"])
    handle_d, _ = path_of(MONO, HANDLE, 11.5, 500, tracking=1.5)
    tag_d, _ = path_of(SANS, TAGLINE, 10.5, 560, tracking=2.3)

    mx = (FIELD["ax"] + FIELD["bx"]) / 2

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"
     viewBox="0 0 {W} {H}" role="img" aria-label="{WORDMARK} — {TAGLINE}">
  <defs>
    <clipPath id="frame"><rect width="{W}" height="{H}" rx="14"/></clipPath>

    <radialGradient id="glow" cx="50%" cy="50%" r="50%">
      <stop offset="0%"   stop-color="{t['accent']}" stop-opacity="{t['glow_opacity']}"/>
      <stop offset="55%"  stop-color="{t['accent']}" stop-opacity="{round(t['glow_opacity'] * 0.35, 4)}"/>
      <stop offset="100%" stop-color="{t['accent']}" stop-opacity="0"/>
    </radialGradient>

    <!-- keeps the interference sharp at the meeting point, dissolved at the rim -->
    <radialGradient id="fieldFade" gradientUnits="userSpaceOnUse"
                    cx="{mx}" cy="{FIELD['cy']}" r="196">
      <stop offset="0%"   stop-color="#fff" stop-opacity="1"/>
      <stop offset="34%"  stop-color="#fff" stop-opacity="0.92"/>
      <stop offset="72%"  stop-color="#fff" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#fff" stop-opacity="0"/>
    </radialGradient>
    <mask id="fieldMask">
      <rect width="{W}" height="{H}" fill="url(#fieldFade)"/>
    </mask>

    <!-- terracotta highlight that travels across the wordmark -->
    <linearGradient id="sheen" gradientUnits="userSpaceOnUse"
                    x1="-260" y1="0" x2="-60" y2="0">
      <stop offset="0%"   stop-color="{t['accent']}" stop-opacity="0"/>
      <stop offset="50%"  stop-color="{t['accent']}" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="{t['accent']}" stop-opacity="0"/>
      <animateTransform attributeName="gradientTransform" type="translate"
                        values="0 0; 0 0; 1180 0; 1180 0" keyTimes="0; 0.18; 0.62; 1"
                        dur="9s" repeatCount="indefinite"
                        calcMode="spline"
                        keySplines="0 0 1 1; 0.44 0 0.2 1; 0 0 1 1"/>
    </linearGradient>

    <style>
      .waveA {{ transform-origin: {FIELD['ax']}px {FIELD['cy']}px;
                animation: breatheA 13s ease-in-out infinite; }}
      .waveB {{ transform-origin: {FIELD['bx']}px {FIELD['cy']}px;
                animation: breatheB 17s ease-in-out infinite; }}
      @keyframes breatheA {{
        0%, 100% {{ transform: scale(1);     opacity: {t['wave_opacity']}; }}
        50%      {{ transform: scale(1.105); opacity: {round(t['wave_opacity'] * 0.6, 3)}; }}
      }}
      @keyframes breatheB {{
        0%, 100% {{ transform: scale(1.075); opacity: {round(t['wave_opacity'] * 0.68, 3)}; }}
        50%      {{ transform: scale(0.96);  opacity: {t['wave_opacity']}; }}
      }}
      .node {{ animation: pulse 4.5s ease-in-out infinite; }}
      @keyframes pulse {{
        0%, 100% {{ opacity: 1; }}
        50%      {{ opacity: 0.4; }}
      }}
      .halo {{ transform-origin: {mx}px {FIELD['cy']}px;
               animation: ripple 4.5s cubic-bezier(.2,.6,.35,1) infinite; }}
      @keyframes ripple {{
        0%   {{ transform: scale(1);  opacity: 0.55; }}
        75%  {{ transform: scale(13); opacity: 0; }}
        100% {{ transform: scale(13); opacity: 0; }}
      }}
      .accentRule {{ animation: draw 6s cubic-bezier(.44,0,.2,1) infinite; }}
      @keyframes draw {{
        0%, 8%   {{ transform: scaleX(0.62); }}
        46%, 62% {{ transform: scaleX(1); }}
        100%     {{ transform: scaleX(0.62); }}
      }}
    </style>
  </defs>

  <rect width="{W}" height="{H}" rx="14" fill="{t['paper']}"/>
  <ellipse cx="{mx}" cy="{FIELD['cy']}" rx="215" ry="175" fill="url(#glow)"/>

{resonance(t)}

  <g transform="translate({MARGIN}, 86)">
    <path d="{handle_d}" fill="{t['muted']}"/>
  </g>

  <g transform="translate({MARGIN}, 158)">
    <path d="{word_d}" fill="{t['ink']}"/>
    <path d="{word_d}" fill="url(#sheen)"/>
  </g>

  <rect class="accentRule" x="{MARGIN}" y="182" width="44" height="1.6"
        fill="{t['accent']}" transform-origin="{MARGIN}px 182px"/>

  <g transform="translate({MARGIN}, 214)">
    <path d="{tag_d}" fill="{t['accent']}"/>
  </g>

  <rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="14"
        fill="none" stroke="{t['hairline']}" stroke-width="1"/>
</svg>
"""


def build_rule(theme_name: str) -> str:
    t = THEMES[theme_name]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="24"
     viewBox="0 0 {W} 24" role="img" aria-label="">
  <defs>
    <style>
      .trav {{ animation: travel 11s cubic-bezier(.45,0,.55,1) infinite; }}
      @keyframes travel {{
        0%, 100% {{ transform: translateX(0px); }}
        50%      {{ transform: translateX({W - 2 * MARGIN}px); }}
      }}
    </style>
    <linearGradient id="fade" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%"   stop-color="{t['hairline']}" stop-opacity="0"/>
      <stop offset="18%"  stop-color="{t['hairline']}" stop-opacity="1"/>
      <stop offset="82%"  stop-color="{t['hairline']}" stop-opacity="1"/>
      <stop offset="100%" stop-color="{t['hairline']}" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect x="{MARGIN}" y="11.5" width="{W - 2 * MARGIN}" height="1" fill="url(#fade)"/>
  <circle class="trav" cx="{MARGIN}" cy="12" r="2.6" fill="{t['accent']}"/>
</svg>
"""


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name in THEMES:
        for kind, svg in (("hero", build(name)), ("rule", build_rule(name))):
            dest = os.path.join(OUT, f"{kind}-{name}.svg")
            with open(dest, "w") as fh:
                fh.write(svg)
            print(f"wrote {dest} ({os.path.getsize(dest)} bytes)")

    # rasterise proofs so layout changes can actually be looked at
    if shutil.which("rsvg-convert"):
        os.makedirs(PROOFS, exist_ok=True)
        for name in THEMES:
            subprocess.run(
                ["rsvg-convert", "-z", "2", "-o", f"{PROOFS}/hero-{name}.png",
                 os.path.join(OUT, f"hero-{name}.svg")], check=True)
        print(f"rasterised proofs into {PROOFS}")
    else:
        print("rsvg-convert not found — skipped proofs")
