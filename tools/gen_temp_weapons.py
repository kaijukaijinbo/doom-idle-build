#!/usr/bin/env python3
"""
gen_temp_weapons.py — generates the 6 temp first-person weapon-overlay PNGs
(FARM_RABBIT_FIREARM x3, SHIP_XENO_CARBINE x3) for DOOM IDLE's Temp Art Mode.
192x120 canvas, cyan silhouette, labeled. No foot-baseline convention here —
weapon overlays anchor at screen (64,80), not a world foot line.
"""

import os
import json
import sys
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_temp_enemies import FONT_5X7, draw_label, BLACK, TRANSPARENT, CYAN  # noqa: E402

CANVAS = (192, 120)
FRAMES = ["idle", "swayA", "swayB"]
WEAPONS = ["FARM_RABBIT_FIREARM", "SHIP_XENO_CARBINE"]
ANCHOR_SCREEN = [64, 80]


def render_weapon(weapon_id, frame):
    img = Image.new("RGBA", CANVAS, TRANSPARENT)
    draw = ImageDraw.Draw(img)
    sway = {"idle": 0, "swayA": 2, "swayB": -2}[frame]
    barrel_y = 40 + sway
    draw.rectangle([40, barrel_y, 170, barrel_y + 14], fill=CYAN, outline=BLACK)
    draw.rectangle([70, barrel_y + 14, 110, 100 + sway], fill=CYAN, outline=BLACK)
    draw_label(draw, f"{weapon_id}_{frame}", x0=4, y0=CANVAS[1] - 10, scale=1)
    return img


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    manifest_entries = []
    count = 0
    for weapon_id in WEAPONS:
        for frame in FRAMES:
            img = render_weapon(weapon_id, frame)
            fname = f"{weapon_id}_f{frame}.png"
            img.save(os.path.join(out_dir, fname))
            manifest_entries.append({
                "file": fname, "id": weapon_id, "frame": frame,
                "category": "weapon_overlay", "canvas": list(CANVAS),
                "anchor_screen": ANCHOR_SCREEN, "temp": True,
            })
            count += 1
    manifest_path = os.path.join(out_dir, "manifest_weapons_temp.json")
    with open(manifest_path, "w") as f:
        json.dump({"assets": manifest_entries}, f, indent=2)
    print(f"Generated {count} weapon-overlay PNGs into {out_dir}")
    print(f"Manifest written: {manifest_path}")
    return count, manifest_path


if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "assets/_temp/sprites/weapons"
    main(out_dir)
