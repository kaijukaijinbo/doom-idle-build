#!/usr/bin/env python3
"""
gen_final_glyphs.py — final alien glyph atlas (master brief section 11.4):
26 letters + 10 numerals, original fictional script, cell 12x16, vertical
column layout (read top-to-bottom, columns progress left-to-right). Ships
as glyph_atlas.png + glyph_mapping.csv, plus a rendered test sheet for
AMMO/HEALTH/ARMOR/STATUS so the mapping is checked, not just declared.

Design: every glyph shares one spine (the "vertical flow" the brief asks
for) plus up to three side-strokes at top/mid/bottom, each deterministically
chosen from the glyph's index so the set reads as one coherent invented
script rather than random noise — and is reproducible without a stored
seed. Explicitly not Latin letterforms, not Hanzi-style boxes: every mark
is a stroke off a vertical line, never a closed rectangle.
"""
import os
import csv
import json
import sys
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_temp_enemies import FONT_5X7, draw_label, BLACK  # noqa: E402

CELL_W, CELL_H = 12, 16
COLUMNS = 6
ROWS = 6
CHARS = [chr(ord('A') + i) for i in range(26)] + [str(d) for d in range(10)]
STROKE = (20, 30, 40, 255)      # ink color (dark navy, reused from Art Bible contour)
BG = (233, 237, 232, 255)       # pale parchment-ish ground (Art Bible ivory family)


def draw_glyph(draw, ox, oy, index):
    cx = ox + CELL_W // 2
    top, mid, bot = oy + 2, oy + CELL_H // 2, oy + CELL_H - 2
    draw.line([(cx, oy + 1), (cx, oy + CELL_H - 1)], fill=STROKE, width=1)

    kinds = ["none", "left_curve", "right_curve", "left_dot", "right_dot", "tick"]
    k_top = kinds[index % 6]
    k_mid = kinds[(index // 2) % 6]
    k_bot = kinds[(index // 3) % 6]

    def mark(y, kind):
        if kind == "none":
            return
        if kind == "left_curve":
            draw.line([(cx, y), (cx - 3, y - 2)], fill=STROKE, width=1)
        elif kind == "right_curve":
            draw.line([(cx, y), (cx + 3, y - 2)], fill=STROKE, width=1)
        elif kind == "left_dot":
            draw.point((cx - 3, y), fill=STROKE)
        elif kind == "right_dot":
            draw.point((cx + 3, y), fill=STROKE)
        elif kind == "tick":
            draw.line([(cx - 2, y), (cx + 2, y)], fill=STROKE, width=1)

    mark(top, k_top)
    mark(mid, k_mid)
    mark(bot, k_bot)


def build_atlas():
    atlas = Image.new("RGBA", (COLUMNS * CELL_W, ROWS * CELL_H), BG)
    draw = ImageDraw.Draw(atlas)
    mapping = []
    for i, ch in enumerate(CHARS):
        col = i // ROWS   # vertical column layout: fill a column top-to-bottom first
        row = i % ROWS
        ox, oy = col * CELL_W, row * CELL_H
        draw_glyph(draw, ox, oy, i)
        mapping.append({"char": ch, "glyph_id": i, "col": col, "row": row, "x": ox, "y": oy})
    return atlas, mapping


def render_test_word(word, mapping_by_char, cell_scale=3):
    chars = [c for c in word.upper() if c in mapping_by_char]
    img = Image.new("RGBA", (CELL_W * cell_scale, CELL_H * cell_scale * len(chars)), (20, 20, 20, 255))
    atlas = Image.open("assets/fonts/glyph_atlas.png").convert("RGBA")
    for i, ch in enumerate(chars):
        m = mapping_by_char[ch]
        glyph_crop = atlas.crop((m["x"], m["y"], m["x"] + CELL_W, m["y"] + CELL_H))
        glyph_crop = glyph_crop.resize((CELL_W * cell_scale, CELL_H * cell_scale), Image.NEAREST)
        img.paste(glyph_crop, (0, i * CELL_H * cell_scale))
    return img


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    atlas, mapping = build_atlas()
    atlas_path = os.path.join(out_dir, "glyph_atlas.png")
    atlas.save(atlas_path)

    csv_path = os.path.join(out_dir, "glyph_mapping.csv")
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["char", "glyph_id", "col", "row", "x", "y"])
        w.writeheader()
        w.writerows(mapping)

    mapping_by_char = {m["char"]: m for m in mapping}
    test_words = ["AMMO", "HEALTH", "ARMOR", "STATUS"]
    previews = []
    gap = 6
    word_imgs = [render_test_word(w, mapping_by_char) for w in test_words]
    total_w = sum(im.width for im in word_imgs) + gap * (len(word_imgs) - 1)
    max_h = max(im.height for im in word_imgs)
    sheet = Image.new("RGBA", (total_w, max_h + 16), (20, 20, 20, 255))
    draw = ImageDraw.Draw(sheet)
    x = 0
    for word, im in zip(test_words, word_imgs):
        sheet.paste(im, (x, 0))
        draw_label(draw, word, x0=x, y0=im.height + 2, scale=1, color=(255, 255, 255, 255))
        x += im.width + gap
    test_path = os.path.join(out_dir, "glyph_test_sheet.png")
    sheet.save(test_path)

    print(f"Atlas: {len(mapping)} glyphs, {COLUMNS}x{ROWS} grid, cell {CELL_W}x{CELL_H} -> {atlas_path}")
    print(f"Mapping: {csv_path}")
    print(f"Test sheet (AMMO/HEALTH/ARMOR/STATUS rendered via the mapping): {test_path}")
    return atlas_path, csv_path, test_path


if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "assets/fonts"
    main(out_dir)
