#!/usr/bin/env python3
"""
gen_final_props.py — final (not temp) simple props in CLEAN+STAINED pairs,
per the pivot's explicit list: barrel, crate, pallet (farmer); cable reel,
oxygen tank, hazard drum (alien). 256x256 canvas, camera-attached lighting
(left=lit per Art Bible section 5: key light upper-left/front-left) via
three vertical shade bands rather than a soft gradient, hard edges on
every shape, <=8 colors each (well under the sprite-frame cap).

Stained variant: identical silhouette/pivot/dimensions, a dithered stain
patch added over part of it — per master brief section 6.1, a stained
variant is a recolor/overlay pass, not a new shape.
"""
import os
import json
import sys
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_helpers import hex_rgb, bayer_dither_fill  # noqa: E402

CANVAS = (256, 256)
FARM = {"wood_dark": "#3A2A1E", "wood_mid": "#5C4330", "ochre": "#B88A3A",
        "ochre_light": "#D4AC5C", "rust_dark": "#6B3A1F", "rust_hi": "#9C5A2E",
        "soot": "#0B0A08", "blood_dark": "#5C1414", "blood_bright": "#8E1F1F"}
SHIP = {"steel": "#9FB0BC", "struct": "#4A5560", "graphite": "#2B333B",
        "navy": "#0A1420", "cyan": "#4FE6F2", "orange": "#FF9A3C",
        "goo": "#5FBF4A", "goo_dark": "#2E6B22", "ivory": "#E8EDE8"}

FOOT_BASELINE = 240


def transparent():
    return Image.new("RGBA", CANVAS, (0, 0, 0, 0))


def three_band_fill(draw, box, light, mid, dark, vertical_cylinder=True):
    x0, y0, x1, y1 = box
    w = x1 - x0
    if vertical_cylinder:
        b1 = x0 + w // 3
        b2 = x0 + 2 * w // 3
        draw.rectangle([x0, y0, b1, y1], fill=hex_rgb(light))
        draw.rectangle([b1, y0, b2, y1], fill=hex_rgb(mid))
        draw.rectangle([b2, y0, x1, y1], fill=hex_rgb(dark))
    else:
        h = y1 - y0
        b1 = y0 + h // 3
        draw.rectangle([x0, y0, x1, b1], fill=hex_rgb(light))
        draw.rectangle([x0, b1, x1, y1], fill=hex_rgb(mid))
        draw.rectangle([x0, b1 + (y1 - b1) // 2, x1, y1], fill=hex_rgb(dark))


def stain_overlay(img, box, dark, bright, theme):
    x0, y0, x1, y1 = box
    w, h = (x1 - x0) // 2, (y1 - y0) // 2
    arr = bayer_dither_fill((w, h), dark, bright, 0.5)
    stain = Image.fromarray(arr, "RGBA")
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, w, h], fill=170)
    img.paste(stain, (x0 + w // 2, y1 - h - 10), mask)


def barrel(stained):
    img = transparent()
    draw = ImageDraw.Draw(img)
    box = [80, 60, 176, 240]
    three_band_fill(draw, box, FARM["ochre_light"], FARM["ochre"], FARM["wood_mid"])
    draw.rectangle(box, outline=hex_rgb(FARM["soot"]), width=3)
    for ry in (95, 150, 205):
        draw.rectangle([box[0] - 2, ry, box[2] + 2, ry + 8], fill=hex_rgb(FARM["rust_dark"]), outline=hex_rgb(FARM["soot"]))
    if stained:
        stain_overlay(img, box, FARM["blood_dark"], FARM["blood_bright"], "farmer")
    return img


def crate(stained):
    img = transparent()
    draw = ImageDraw.Draw(img)
    box = [64, 100, 192, 240]
    three_band_fill(draw, box, FARM["ochre_light"], FARM["wood_mid"], FARM["wood_dark"])
    draw.rectangle(box, outline=hex_rgb(FARM["soot"]), width=3)
    draw.line([box[0], box[1], box[2], box[1]], fill=hex_rgb(FARM["soot"]), width=2)
    draw.line([(box[0], box[1]), (box[2], box[3])], fill=hex_rgb(FARM["wood_dark"]), width=2)
    draw.line([(box[2], box[1]), (box[0], box[3])], fill=hex_rgb(FARM["wood_dark"]), width=2)
    if stained:
        stain_overlay(img, box, FARM["blood_dark"], FARM["blood_bright"], "farmer")
    return img


def pallet(stained):
    img = transparent()
    draw = ImageDraw.Draw(img)
    box = [60, 170, 196, 240]
    slat_h = 12
    y = box[1]
    light, mid = FARM["ochre_light"], FARM["ochre"]
    while y < box[3]:
        draw.rectangle([box[0], y, box[2], y + slat_h], fill=hex_rgb(mid), outline=hex_rgb(FARM["soot"]))
        draw.line([(box[0], y), (box[2], y)], fill=hex_rgb(light), width=2)
        y += slat_h + 6
    for lx in (box[0] + 10, (box[0] + box[2]) // 2, box[2] - 10):
        draw.rectangle([lx - 4, box[1], lx + 4, box[3]], fill=hex_rgb(FARM["wood_dark"]))
    if stained:
        stain_overlay(img, box, FARM["blood_dark"], FARM["blood_bright"], "farmer")
    return img


def cable_reel(stained):
    img = transparent()
    draw = ImageDraw.Draw(img)
    cx, cy, r = 128, 160, 80
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=hex_rgb(SHIP["struct"]), outline=hex_rgb(SHIP["navy"]), width=3)
    for rr in range(r - 10, 10, -14):
        draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=hex_rgb(SHIP["graphite"]), width=3)
    draw.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=hex_rgb(SHIP["navy"]))
    box = [cx - r, cy - r, cx + r, cy + r]
    if stained:
        stain_overlay(img, box, SHIP["goo_dark"], SHIP["goo"], "alien")
    return img


def oxygen_tank(stained):
    img = transparent()
    draw = ImageDraw.Draw(img)
    box = [96, 50, 160, 232]
    three_band_fill(draw, box, SHIP["ivory"], SHIP["steel"], SHIP["struct"])
    draw.rounded_rectangle(box, radius=18, outline=hex_rgb(SHIP["navy"]), width=3)
    draw.rectangle([112, 30, 144, 55], fill=hex_rgb(SHIP["graphite"]), outline=hex_rgb(SHIP["navy"]))
    draw.ellipse([118, 70, 138, 90], outline=hex_rgb(SHIP["cyan"]), width=3)
    if stained:
        stain_overlay(img, box, SHIP["goo_dark"], SHIP["goo"], "alien")
    return img


def hazard_drum(stained):
    img = transparent()
    draw = ImageDraw.Draw(img)
    box = [76, 70, 180, 240]
    three_band_fill(draw, box, SHIP["steel"], SHIP["struct"], SHIP["graphite"])
    draw.rectangle(box, outline=hex_rgb(SHIP["navy"]), width=3)
    stripe_y = box[1] + (box[3] - box[1]) // 2 - 16
    draw.rectangle([box[0], stripe_y, box[2], stripe_y + 32], fill=hex_rgb(SHIP["orange"]))
    for x in range(box[0], box[2], 20):
        draw.polygon([(x, stripe_y), (x + 10, stripe_y), (x, stripe_y + 32)], fill=hex_rgb(SHIP["navy"]))
    if stained:
        stain_overlay(img, box, SHIP["goo_dark"], SHIP["goo"], "alien")
    return img


BUILDERS = {
    "BARREL": barrel, "CRATE": crate, "PALLET": pallet,
    "CABLE_REEL": cable_reel, "OXYGEN_TANK": oxygen_tank, "HAZARD_DRUM": hazard_drum,
}
THEME_OF = {"BARREL": "farmer", "CRATE": "farmer", "PALLET": "farmer",
            "CABLE_REEL": "alien", "OXYGEN_TANK": "alien", "HAZARD_DRUM": "alien"}
STAIN_SUFFIX = {"farmer": "BLOODIED", "alien": "GOOED"}


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    manifest_entries = []
    count = 0
    for base, builder in BUILDERS.items():
        theme = THEME_OF[base]
        for stained, suffix in ((False, "CLEAN"), (True, STAIN_SUFFIX[theme])):
            img = builder(stained)
            asset_id = f"{base}_{suffix}"
            fname = f"{asset_id}.png"
            img.save(os.path.join(out_dir, fname))
            manifest_entries.append({
                "file": fname, "id": asset_id, "category": "prop", "theme": theme,
                "canvas": list(CANVAS), "stained": stained, "temp": False,
            })
            count += 1
    manifest_path = os.path.join(out_dir, "manifest_props_final.json")
    with open(manifest_path, "w") as f:
        json.dump({"assets": manifest_entries}, f, indent=2)
    print(f"Generated {count} final prop PNGs (6 props x CLEAN+STAINED) into {out_dir}")
    print(f"Manifest written: {manifest_path}")
    return count, manifest_path


if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "assets/sprites/props"
    main(out_dir)
