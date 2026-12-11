#!/usr/bin/env python3
"""
gen_temp_enemies.py — generates all 128 temp-art enemy/weapon-layer PNGs for
DOOM IDLE's Temp Art Mode (see TEMP_ART_MODE.md).

Flat-color silhouette placeholders: magenta body / cyan weapon-layer, one
black interior contour line (anti-blob mass-break stand-in), one black ID
label, and a small extremity "nub" that shifts 3px between frame 1 and
frame 2 so the idle loop is visible. Not an attempt at quality — see
TEMP_ART_MODE.md G.2. Per-view width varies (front/back full, 3/4 85%,
profile 60%) so 8-view selection is actually testable.
"""

import os
import json
import sys
from PIL import Image, ImageDraw

CANVAS = (256, 256)
FOOT_BASELINE = 240
LABEL_ROW_START = 244
MAGENTA = (255, 0, 255, 255)
CYAN = (0, 255, 255, 255)
BLACK = (0, 0, 0, 255)
TRANSPARENT = (0, 0, 0, 0)

VIEWS = [f"v{str(i).zfill(2)}" for i in range(1, 9)]
VIEW_WIDTH_MULT = {
    "v01": 1.00, "v05": 1.00,                         # front / back
    "v02": 0.85, "v04": 0.85, "v06": 0.85, "v08": 0.85,  # 3/4 views
    "v03": 0.60, "v07": 0.60,                         # profiles
}
FRAMES = ["f1", "f2"]

# set_id: (fill_color, width_fraction, height_fraction)
# width/height fractions encode the relative silhouette sizing from the Art
# Bible's per-enemy display-height/width notes (Farmhand/Envoy narrow,
# Patriarch/Spindle/Maw wide, etc.) — proportional, not pixel-exact; see
# TEMP_ART_MODE.md for why exact reconciliation with the 64x64-cell display
# table is an engine (perspective-scaling) concern, not a temp-art one.
SPRITE_SETS = {
    "FARM_FARMHAND":   (MAGENTA, 0.35, 0.80),
    "FARM_PATRIARCH":  (MAGENTA, 0.75, 1.00),
    "FARM_CULLER":     (MAGENTA, 0.50, 0.88),
    "SHIP_SPINDLE":    (MAGENTA, 0.80, 0.75),
    "SHIP_MAW_BODY":   (MAGENTA, 0.70, 0.88),
    "SHIP_MAW_HAMMER": (CYAN,    0.70, 0.88),
    "SHIP_MAW_MACE":   (CYAN,    0.70, 0.88),
    "SHIP_ENVOY":      (MAGENTA, 0.30, 1.00),
}

# Minimal hand-authored 5x7 bitmap font (reused/extended for the real
# English bitmap font in deliverable D). Only the glyphs temp labels need.
FONT_5X7 = {
    'A': ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    'B': ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    'C': ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    'D': ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    'F': ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    'G': ["01111", "10000", "10000", "10011", "10001", "10001", "01111"],
    'H': ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    'I': ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    'L': ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'N': ["10001", "11001", "10101", "10101", "10011", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'P': ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    'R': ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    'S': ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'U': ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    'V': ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    'W': ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    'X': ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    'Y': ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    '0': ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    '1': ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    '2': ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    '3': ["11111", "00010", "00100", "00010", "00001", "10001", "01110"],
    '4': ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    '5': ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    '6': ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    '7': ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    '8': ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    '_': ["00000", "00000", "00000", "00000", "00000", "00000", "11111"],
    ' ': ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def draw_label(draw, text, x0, y0, scale=1, color=BLACK):
    cx = x0
    for ch in text.upper():
        glyph = FONT_5X7.get(ch, FONT_5X7[' '])
        for ry, row in enumerate(glyph):
            for rx, bit in enumerate(row):
                if bit == '1':
                    px = cx + rx * scale
                    py = y0 + ry * scale
                    draw.rectangle([px, py, px + scale - 1, py + scale - 1], fill=color)
        cx += (5 + 1) * scale


def render_sprite(set_id, view, frame, fill_color, width_frac, height_frac):
    img = Image.new("RGBA", CANVAS, TRANSPARENT)
    draw = ImageDraw.Draw(img)

    w_mult = VIEW_WIDTH_MULT[view]
    body_w = max(20, int(CANVAS[0] * width_frac * w_mult))
    body_h = max(20, int(FOOT_BASELINE * height_frac))
    x_center = CANVAS[0] // 2
    x0, x1 = x_center - body_w // 2, x_center + body_w // 2
    y1 = FOOT_BASELINE
    y0 = max(0, y1 - body_h)

    draw.rounded_rectangle([x0, y0, x1, y1], radius=max(2, min(body_w, body_h) // 6), fill=fill_color)

    contour_y = y0 + int((y1 - y0) * 0.45)
    draw.line([x0 + 2, contour_y, x1 - 2, contour_y], fill=BLACK, width=2)

    nub_w = max(6, body_w // 8)
    nub_h = max(6, body_h // 10)
    delta = 3 if frame == "f2" else 0
    nub_x0 = x_center - nub_w // 2 + delta
    nub_y0 = max(0, y0 - nub_h + 2)
    draw.rectangle([nub_x0, nub_y0, nub_x0 + nub_w, nub_y0 + nub_h], fill=fill_color, outline=BLACK)

    draw_label(draw, f"{set_id}_{view}_{frame}", x0=4, y0=LABEL_ROW_START, scale=1)
    return img


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    manifest_entries = []
    count = 0
    for set_id, (color, wf, hf) in SPRITE_SETS.items():
        for view in VIEWS:
            for frame in FRAMES:
                img = render_sprite(set_id, view, frame, color, wf, hf)
                fname = f"{set_id}_{view}_{frame}.png"
                img.save(os.path.join(out_dir, fname))
                manifest_entries.append({
                    "file": fname, "id": set_id, "view": view, "frame": frame,
                    "category": "enemy_body" if color == MAGENTA else "weapon_layer",
                    "canvas": list(CANVAS), "foot_baseline_row": FOOT_BASELINE,
                    "temp": True,
                })
                count += 1
    manifest_path = os.path.join(out_dir, "manifest_enemies_temp.json")
    with open(manifest_path, "w") as f:
        json.dump({"assets": manifest_entries}, f, indent=2)
    print(f"Generated {count} enemy/weapon-layer PNGs into {out_dir}")
    print(f"Manifest written: {manifest_path}")
    return count, manifest_path


if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "assets/_temp/sprites/enemies"
    main(out_dir)
