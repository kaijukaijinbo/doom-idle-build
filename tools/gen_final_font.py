#!/usr/bin/env python3
"""
gen_final_font.py — final English bitmap font (master brief section 11.3):
5x7, no anti-aliasing, shipped as font_english.json with glyph metrics.
Extends the 5x7 table already used for temp-art labels (gen_temp_enemies.py)
with the letters those labels never needed (J, K, Q, Z) plus an apostrophe,
so this is genuinely complete A-Z/0-9 coverage, not just enough for IDs.

Also renders a preview PNG of the HUD label set (HEALTH, AMMO, ARMOR,
STATUS) and the theme-selector labels, as evidence the font is real and
legible, not just a JSON file nobody looked at.
"""
import os
import json
import sys
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_temp_enemies import FONT_5X7 as BASE_FONT, BLACK, TRANSPARENT  # noqa: E402

EXTRA_GLYPHS = {
    'J': ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    'K': ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    'Q': ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    'Z': ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "'": ["01000", "01000", "00000", "00000", "00000", "00000", "00000"],
    '.': ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    ':': ["00000", "01100", "01100", "00000", "01100", "01100", "00000"],
}

GLYPH_W, GLYPH_H, ADVANCE = 5, 7, 6
HUD_LABELS = ["HEALTH", "AMMO", "ARMOR", "STATUS"]
THEME_LABELS = ["FARMER'S CURSE", "STARSHIP XENO"]


def full_font():
    font = dict(BASE_FONT)
    font.update(EXTRA_GLYPHS)
    return font


def render_text(draw, text, x0, y0, scale, font, color=BLACK):
    cx = x0
    for ch in text.upper():
        glyph = font.get(ch, font[' '])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == '1':
                    px, py = cx + rx * scale, y0 + ry * scale
                    draw.rectangle([px, py, px + scale - 1, py + scale - 1], fill=color)
        cx += ADVANCE * scale
    return cx


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    font = full_font()

    font_json = {
        "glyph_width": GLYPH_W, "glyph_height": GLYPH_H, "advance": ADVANCE,
        "baseline": GLYPH_H, "anti_aliased": False,
        "glyphs": {ch: rows for ch, rows in font.items()},
    }
    font_path = os.path.join(out_dir, "font_english.json")
    with open(font_path, "w") as f:
        json.dump(font_json, f, indent=2)

    scale = 3
    lines = HUD_LABELS + THEME_LABELS
    pad = 10
    line_h = GLYPH_H * scale + 8
    width = max(len(l) for l in lines) * ADVANCE * scale + pad * 2
    height = line_h * len(lines) + pad * 2
    preview = Image.new("RGBA", (width, height), (20, 20, 20, 255))
    draw = ImageDraw.Draw(preview)
    y = pad
    for line in lines:
        render_text(draw, line, pad, y, scale, font, color=(255, 255, 255, 255))
        y += line_h
    preview_path = os.path.join(out_dir, "font_english_preview.png")
    preview.save(preview_path)

    print(f"Font: {len(font)} glyphs (A-Z, 0-9, apostrophe, period, colon, space, underscore)")
    print(f"Written: {font_path}")
    print(f"Preview: {preview_path}")
    return font_path, preview_path


if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "assets/fonts"
    main(out_dir)
