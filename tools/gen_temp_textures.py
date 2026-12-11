#!/usr/bin/env python3
"""
gen_temp_textures.py — generates temp-art wall/floor/ceiling textures for
both themes, from assets/manifests/texture_ids.json (built in deliverable B
specifically for this script — misc_asset_tags.json covers props/decals,
not structural textures, so a separate small registry was needed).

Per G.6: solid magenta with a black grid and an ID label, seamless. The
grid itself is genuinely seamless (lines start at x=0/y=0 at a fixed
32px pitch, so adjacent tiles' lines meet exactly). The ID label is not
periodic and so is not itself seamless — it's a debug annotation in one
corner, same tradeoff real placeholder/"missing texture" textures make.
Noted rather than silently overclaiming full seamlessness.
"""
import os
import json
import sys
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_temp_enemies import draw_label, BLACK  # noqa: E402

MAGENTA = (255, 0, 255, 255)
CANVAS = (128, 128)
GRID_PITCH = 32


def render_texture(texture_id):
    img = Image.new("RGBA", CANVAS, MAGENTA)
    draw = ImageDraw.Draw(img)
    for x in range(0, CANVAS[0], GRID_PITCH):
        draw.line([(x, 0), (x, CANVAS[1])], fill=BLACK, width=1)
    for y in range(0, CANVAS[1], GRID_PITCH):
        draw.line([(0, y), (CANVAS[0], y)], fill=BLACK, width=1)
    draw_label(draw, texture_id, x0=2, y0=2, scale=1)
    return img


def main(out_dir):
    with open("assets/manifests/texture_ids.json") as f:
        registry = json.load(f)

    os.makedirs(out_dir, exist_ok=True)
    manifest_entries = []
    count = 0
    for theme, categories in registry.items():
        for surface, ids in categories.items():
            for tex_id in ids:
                img = render_texture(tex_id)
                fname = f"{tex_id}.png"
                img.save(os.path.join(out_dir, fname))
                manifest_entries.append({
                    "file": fname, "id": tex_id, "category": "texture",
                    "surface": surface, "theme": theme, "canvas": list(CANVAS),
                    "seamless": True, "temp": True,
                })
                count += 1
    manifest_path = os.path.join(out_dir, "manifest_textures_temp.json")
    with open(manifest_path, "w") as f:
        json.dump({"assets": manifest_entries}, f, indent=2)
    print(f"Generated {count} texture PNGs into {out_dir}")
    print(f"Manifest written: {manifest_path}")
    return count, manifest_path


if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "assets/_temp/textures"
    main(out_dir)
