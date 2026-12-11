#!/usr/bin/env python3
"""
gen_final_decals.py — final (not temp) decals: mural border, bloody
handprint, deck grate (clean/gooed), wall vent (clean/gooed), warning
placard. Covers the pivot's explicit example list (blood/goo splatter,
warning stripes, wall vents, deck grates, mural borders) via the same 7
decal IDs the cluster catalog's anchors already reference.
"""
import os
import json
import sys
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_helpers import hex_rgb, bayer_dither_fill  # noqa: E402

CANVAS = (128, 128)
FARM = {"ochre": "#B88A3A", "cream": "#E8DCC0", "wood_dark": "#3A2A1E",
        "blood_dark": "#5C1414", "blood_bright": "#8E1F1F", "soot": "#0B0A08"}
SHIP = {"steel": "#9FB0BC", "struct": "#4A5560", "navy": "#0A1420",
        "orange": "#FF9A3C", "goo": "#5FBF4A", "goo_dark": "#2E6B22", "ivory": "#E8EDE8"}


def transparent():
    return Image.new("RGBA", CANVAS, (0, 0, 0, 0))


def mural_decal():
    img = transparent()
    draw = ImageDraw.Draw(img)
    draw.rectangle([8, 8, 120, 120], outline=hex_rgb(FARM["wood_dark"]), width=4)
    draw.rectangle([16, 16, 112, 112], fill=hex_rgb(FARM["cream"]))
    # simple abstract farm icon: a barn-roof triangle + a rabbit-ear pair
    draw.polygon([(64, 28), (36, 60), (92, 60)], fill=hex_rgb(FARM["ochre"]), outline=hex_rgb(FARM["wood_dark"]))
    draw.ellipse([52, 70, 62, 100], fill=hex_rgb(FARM["wood_dark"]))  # ear 1
    draw.ellipse([66, 70, 76, 100], fill=hex_rgb(FARM["wood_dark"]))  # ear 2
    return img


def bloody_handprint_decal():
    img = transparent()
    draw = ImageDraw.Draw(img)
    palm = [(50, 50), (85, 55), (90, 90), (55, 95)]
    draw.polygon(palm, fill=hex_rgb(FARM["blood_dark"]))
    finger_bases = [(52, 50), (62, 42), (74, 40), (86, 46)]
    for i, (fx, fy) in enumerate(finger_bases):
        draw.ellipse([fx - 6, fy - 18, fx + 6, fy + 6], fill=hex_rgb(FARM["blood_bright"]))
    # a few drip speckles, ordered-dithered rather than soft
    arr = bayer_dither_fill((30, 20), FARM["blood_dark"], FARM["blood_bright"], 0.4)
    speck = Image.fromarray(arr, "RGBA")
    mask = Image.new("L", (30, 20), 0)
    ImageDraw.Draw(mask).ellipse([2, 2, 28, 18], fill=160)
    img.paste(speck, (70, 90), mask)
    return img


def deck_grate(gooed):
    img = transparent()
    draw = ImageDraw.Draw(img)
    for x in range(10, 118, 16):
        draw.rectangle([x, 10, x + 8, 118], fill=hex_rgb(SHIP["struct"]), outline=hex_rgb(SHIP["navy"]))
    for y in range(10, 118, 16):
        draw.rectangle([10, y, 118, y + 6], fill=hex_rgb(SHIP["steel"]), outline=hex_rgb(SHIP["navy"]))
    if gooed:
        arr = bayer_dither_fill((50, 40), SHIP["goo_dark"], SHIP["goo"], 0.5)
        goo_img = Image.fromarray(arr, "RGBA")
        mask = Image.new("L", (50, 40), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, 50, 40], fill=180)
        img.paste(goo_img, (45, 55), mask)
    return img


def wall_vent(gooed):
    img = transparent()
    draw = ImageDraw.Draw(img)
    draw.rectangle([14, 14, 114, 114], fill=hex_rgb(SHIP["struct"]), outline=hex_rgb(SHIP["navy"]), width=3)
    for y in range(24, 110, 10):
        draw.rectangle([20, y, 108, y + 5], fill=hex_rgb(SHIP["steel"]))
    if gooed:
        arr = bayer_dither_fill((40, 60), SHIP["goo_dark"], SHIP["goo"], 0.45)
        goo_img = Image.fromarray(arr, "RGBA")
        mask = Image.new("L", (40, 60), 0)
        ImageDraw.Draw(mask).rectangle([0, 0, 40, 60], fill=170)
        img.paste(goo_img, (55, 40), mask)
    return img


def warning_placard_decal():
    img = transparent()
    draw = ImageDraw.Draw(img)
    draw.rectangle([10, 30, 118, 98], fill=hex_rgb(SHIP["ivory"]), outline=hex_rgb(SHIP["navy"]), width=3)
    stripe_w = 10
    for i, x in enumerate(range(10, 118, stripe_w * 2)):
        draw.polygon([(x, 30), (x + stripe_w, 30), (x, 38)], fill=hex_rgb(SHIP["orange"]))
    draw.rectangle([60, 42, 68, 70], fill=hex_rgb(SHIP["orange"]))
    draw.ellipse([60, 78, 68, 86], fill=hex_rgb(SHIP["orange"]))
    return img


BUILDERS = {
    "MURAL_DECAL": mural_decal,
    "BLOODY_HANDPRINT_DECAL": bloody_handprint_decal,
    "DECK_GRATE_CLEAN": lambda: deck_grate(False),
    "DECK_GRATE_GOOED": lambda: deck_grate(True),
    "WALL_VENT_CLEAN": lambda: wall_vent(False),
    "WALL_VENT_GOOED": lambda: wall_vent(True),
    "WARNING_PLACARD_DECAL": warning_placard_decal,
}


def main(out_dir):
    with open("assets/manifests/misc_asset_tags.json") as f:
        assets = json.load(f)["assets"]
    decals = [a for a in assets if "place:decal" in a["tags"]]

    os.makedirs(out_dir, exist_ok=True)
    manifest_entries = []
    missing = []
    for a in decals:
        builder = BUILDERS.get(a["id"])
        if builder is None:
            missing.append(a["id"])
            continue
        img = builder()
        fname = f"{a['id']}.png"
        img.save(os.path.join(out_dir, fname))
        manifest_entries.append({"file": fname, "id": a["id"], "category": "decal",
                                  "canvas": list(CANVAS), "tags": a["tags"], "temp": False})
    manifest_path = os.path.join(out_dir, "manifest_decals_final.json")
    with open(manifest_path, "w") as f:
        json.dump({"assets": manifest_entries}, f, indent=2)
    print(f"Generated {len(manifest_entries)}/{len(decals)} final decal PNGs into {out_dir}")
    if missing:
        print(f"MISSING BUILDERS for: {missing}")
    print(f"Manifest written: {manifest_path}")
    return len(manifest_entries), manifest_path


if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "assets/decals"
    main(out_dir)
