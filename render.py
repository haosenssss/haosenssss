#!/usr/bin/env python3
"""Draws the terminal of the profile page: a tmux window with a portrait on the left and a shell on the right.

Writes assets/term.svg, term-phone.svg for narrow screens, and -still versions of both for people who turned
animation off. Run: python3 render.py (needs Pillow, only for the portrait).
"""
import base64
import random
import re
import textwrap
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

HERE = Path(__file__).resolve().parent
PROMPT = "cloudy@github:~$"
PUBLIC_KEY = (HERE / "cloudy.pub").read_text().splitlines()[-1]

SESSION = [
    ("whoami", ["cloudy"]),
    ("whatis cloudy", ["cloudy (1) - someone who builds AI agents and AI applications"]),
    (
        "nmap cloudy",
        [
            "PORT    STATE     SERVICE",
            "22/tcp  open      ideas",
            "25/tcp  filtered  small-talk",
            "80/tcp  closed    meetings",
        ],
    ),
    ("tail -1 cloudy.pub | cut -c-48  # click to whisper", [PUBLIC_KEY[:48]]),
    ("which taste", ["/usr/bin/less"]),
    ("sleep {0..24}h", ["bash: sleep: command not found"]),
    ("rm -rf slop", []),
]
CW, LH = 9, 21  # one character cell; JetBrains Mono at 15px is exactly 9px wide
PW, PH = 2.6, 4.35  # one character of the portrait
FACE = (100, 74)  # portrait size in its own characters
BLACK, WHITE, GRAY, DIM = "#141413", "#faf9f5", "#b0aea5", "#85837b"
RAMP = " .,:;-=+*oxk#%@"
TONES = (("d", ".,:;"), ("g", "-=+*o"), ("w", "xk#%@"))


def font(weight: int, name: str) -> str:
    data = base64.b64encode((HERE / "fonts" / f"{name}.woff2").read_bytes()).decode()
    return f"@font-face{{font-family:J;font-weight:{weight};src:url(data:font/woff2;base64,{data})}}"


STYLE = f"""{font(400, "Regular")}{font(700, "Bold")}
text{{font:15px J,Menlo,Consolas,'DejaVu Sans Mono',monospace;fill:{GRAY}}}
.w{{fill:{WHITE}}}.d{{fill:{DIM}}}.b{{fill:{WHITE};font-weight:700}}.k{{fill:{BLACK};font-weight:700}}
.p text{{font-size:4.3px}}
.on{{animation:on .01s both}}.cur{{fill:{WHITE};opacity:0}}
.end{{opacity:1;animation:on .01s both,blink 1.1s steps(1) infinite}}
@keyframes on{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes hold{{0%,99%{{opacity:1}}100%{{opacity:0}}}}
@keyframes blink{{50%{{fill-opacity:0}}}}"""
STILL = "\n*{animation:none!important}"


def cells(x: float, y: float, text: str, step: float, css: str, at: float | None = None) -> str:
    """Every run of characters gets its own x and width, so it stays on the grid in any monospace font."""
    out = []
    for run in re.finditer(r"\S+", text):
        word = run.group().replace("&", "&amp;").replace("<", "&lt;")
        fit = f' textLength="{len(run.group()) * step:g}"' if len(run.group()) > 1 else ""
        when = f' on" style="animation-delay:{at:.2f}s"' if at is not None else '"'
        out.append(f'<text x="{x + run.start() * step:g}" y="{y:g}"{fit} class="{css}{when}>{word}</text>')
    return "".join(out)


def portrait(x: float, y: float) -> str:
    cols, rows = FACE
    image = ImageOps.grayscale(Image.open(HERE / "portrait.jpg")).crop((22, 4, 340, 398))
    image = image.filter(ImageFilter.UnsharpMask(5, 110, 1)).resize((cols, rows), Image.LANCZOS)
    image = ImageOps.autocontrast(image, cutoff=(12, 1.5))
    lines, rng, at, burst = [], random.Random(7), 0.2, 0
    for r in range(rows):
        if burst == 0:  # rows arrive in uneven bursts, like output over a slow line
            burst, at = rng.choice((1, 2, 5, 9)), at + rng.choice((0.04, 0.08, 0.18))
        burst -= 1
        levels = [(image.getpixel((c, r)) / 255) ** 0.85 for c in range(cols)]
        row = "".join(RAMP[min(len(RAMP) - 1, int(level * len(RAMP)))] for level in levels)
        drawn = "".join(
            cells(x, y + (r + 0.8) * PH, "".join(c if c in chars else " " for c in row), PW, css) for css, chars in TONES
        )
        lines.append(f'<g class="on" style="animation-delay:{at:.2f}s">{drawn}</g>')
    return f'<g class="p">{"".join(lines)}</g>'


def keystrokes(command: str, t: float, rng: random.Random) -> list[float]:
    """When each character shows up: uneven clumps, a pause before every word, long words pasted in one go."""
    times = []
    for word in re.findall(r"\S+\s*", command):
        t += rng.uniform(0.04, 0.18)
        while word:
            size = len(word) if len(word) > 12 else rng.choice((1, 2, 2, 3))
            times += [t] * len(word[:size])
            word, t = word[size:], t + rng.choice((0.04, 0.06, 0.09, 0.15))
    return times


def shell(x: float, y: float, columns: int) -> tuple[str, float]:
    """Types the session from (x, y) down. Returns the drawing and the height of its rows."""
    out, t, row, rng = [], 1.8, 0, random.Random(7)

    def cursor(col: int, line: int, css: str, style: str) -> None:
        out.append(
            f'<rect x="{x + col * CW}" y="{y + line * LH}" width="{CW}" height="{LH - 2}" class="{css}" style="{style}"/>'
        )

    first = len(PROMPT) + 1
    for command, output in SESSION:
        out.append(cells(x, y + row * LH + 15, PROMPT, CW, "d", t))
        times = keystrokes(command, t + 0.4, rng)  # a moment to read the last answer
        enter = times[-1] + rng.uniform(0.12, 0.28)
        for i, (start, end) in enumerate(zip([t, *times], [*times, enter])):
            if end > start:
                line, col = divmod(first + i, columns)
                cursor(col, row + line, "cur", f"animation:hold {end - start:.2f}s {start:.2f}s")
        for i, (char, at) in enumerate(zip(command, times)):
            line, col = divmod(first + i, columns)
            out.append(cells(x + col * CW, y + (row + line) * LH + 15, char, CW, "b", at))
        t, row = enter, row + 1 + (first + len(command) - 1) // columns
        if output:  # the command runs: the cursor waits at the start of the next line
            wait = rng.uniform(0.15, 0.3)
            cursor(0, row, "cur", f"animation:hold {wait:.2f}s {t:.2f}s")
            t += wait
        for text in output:
            for line in textwrap.wrap(text, columns):
                out.append(cells(x, y + row * LH + 15, line, CW, "g", t))
                row += 1
    out.append(cells(x, y + row * LH + 15, PROMPT, CW, "d", t))
    cursor(first, row, "cur end", f"animation-delay:{t:.2f}s")
    return "".join(out), (row + 1) * LH


def draw(phone: bool, still: bool) -> str:
    face_w, face_h = FACE[0] * PW, FACE[1] * PH
    if phone:
        width, split = 470, round(face_h) + 16
        session, session_h = shell(10, split + 9, 50)
        bar = round(split + session_h + 20)
        face = portrait((width - face_w) / 2, 8)
        rule = f'<path d="M0 {split}H{width}" stroke="{DIM}"/>'
    else:
        width, split = 918, round(face_w) + 28
        session, session_h = shell(split + 12, 10, 67)
        bar = round(max(session_h, face_h) + 20)
        face = portrait(14, (bar - face_h) / 2)
        rule = f'<path d="M{split} 0V{bar}" stroke="{DIM}"/>'
    clock = '"github" 03:00'
    status = cells(4, bar + 16, "[main] 0:cloudy*", CW, "k") + cells(width - 4 - len(clock) * CW, bar + 16, clock, CW, "k")
    height = bar + 22
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">'
        f"<style>{STYLE}{STILL if still else ''}</style>"
        f'<rect width="{width}" height="{height}" fill="{BLACK}"/>{rule}{face}{session}'
        f'<rect y="{bar}" width="{width}" height="22" fill="{GRAY}"/>{status}</svg>\n'
    )


if __name__ == "__main__":
    (HERE / "assets").mkdir(exist_ok=True)
    for phone in (False, True):
        for still in (False, True):
            name = "term" + "-phone" * phone + "-still" * still + ".svg"
            (HERE / "assets" / name).write_text(draw(phone, still), encoding="utf-8")
