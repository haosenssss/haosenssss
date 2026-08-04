"""Convert a text string into a single SVG path using fontTools.

Outputs path data with the baseline at y=0, first glyph origin at x=0,
in SVG coordinates (y-down), scaled to a requested cap-height-agnostic size.
"""
import sys
import json
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.misc.transform import Transform


def load(path: str, index: int | None = None,
         axes: dict[str, float] | None = None) -> TTFont:
    """Load a font. `axes` pins variable axes, e.g. {"wght": 500, "opsz": 20}.

    Axis values are clamped to each axis's declared range; axes the font does
    not declare are dropped, so the same axes dict is safe across families.
    """
    kwargs = {}
    if index is not None:
        kwargs["fontNumber"] = index
    font = TTFont(path, **kwargs)
    if axes and "fvar" in font:
        from fontTools.varLib import instancer
        available = {a.axisTag: a for a in font["fvar"].axes}
        pinned = {
            tag: min(max(value, available[tag].minValue), available[tag].maxValue)
            for tag, value in axes.items()
            if tag in available
        }
        if pinned:
            font = instancer.instantiateVariableFont(font, pinned)
    return font


def kern_pairs(font: TTFont) -> dict[tuple[str, str], int]:
    """Legacy 'kern' table pairs, glyph-name keyed. GPOS is ignored."""
    pairs = {}
    if "kern" not in font:
        return pairs
    for table in font["kern"].kernTables:
        pairs.update(table.kernTable)
    return pairs


def text_to_path(font: TTFont, text: str, size: float,
                 tracking: float = 0.0) -> tuple[str, float]:
    upem = font["head"].unitsPerEm
    scale = size / upem
    cmap = font.getBestCmap()
    glyphset = font.getGlyphSet()
    hmtx = font["hmtx"]
    kerns = kern_pairs(font)

    names = []
    for ch in text:
        name = cmap.get(ord(ch))
        if name is None and ch != " ":
            raise SystemExit(f"missing glyph for {ch!r}")
        names.append(name)

    pen = SVGPathPen(glyphset, ntos=lambda v: f"{v:.2f}")
    x = 0.0
    advances = []
    for i, name in enumerate(names):
        if name is not None:
            # y-flip so font up-space becomes SVG down-space
            t = Transform(scale, 0, 0, -scale, x, 0)
            glyphset[name].draw(TransformPen(pen, t))
            adv = hmtx[name][0]
        else:
            adv = upem * 0.28  # fallback space
        if i + 1 < len(names):
            pair = (name, names[i + 1])
            adv += kerns.get(pair, 0)
        advances.append(adv * scale)
        x += adv * scale + tracking

    return pen.getCommands(), x - tracking


if __name__ == "__main__":
    cfg = json.loads(sys.argv[1])
    font = load(cfg["path"], cfg.get("index"), cfg.get("weight"))
    d, width = text_to_path(font, cfg["text"], cfg["size"], cfg.get("tracking", 0.0))
    name = font["name"].getDebugName(4) or "?"
    print(json.dumps({"d": d, "width": round(width, 2), "font": name}))
