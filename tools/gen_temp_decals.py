#!/usr/bin/env python3
"""
gen_temp_decals.py — generates temp-art PNGs for every misc asset tagged
place:decal in assets/manifests/misc_asset_tags.json.

Color-scheme call: G.1 of the temp-art pivot declares yellow for "props and
decals" (one meaning per color, so category is unambiguous at a glance).
G.6's own per-script description instead says decals should render as
"cyan blocks" — but cyan is already G.1's reserved color for weapons, so
following G.6 literally here would make a decal and a weapon-overlay frame
color-identical, defeating the stated point of the 4-color scheme. This
script follows G.1 (yellow) rather than G.6 for that reason; flagged rather
than silently picked. Textures (gen_temp_textures.py) are a case G.1 simply
doesn't cover at all, so no such conflict exists there — G.6's "magenta
with grid" stands as the only instruction for that category.

Decals are partial, non-tiling overlays (master brief section 4.7), so
unlike props they don't fill the whole canvas — a smaller patch centered
in it, with transparent margin, stands in for "a patch applied to a
surface region" rather than a standalone object.
"""
import os
import json
import sys
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_temp_enemies import draw_label, BLACK, TRANSPARENT  # noqa: E402

YELLOW = (255, 255, 0, 255)
CANVAS = (128, 128)


def render_decal(asset_id, tags):
    img = Image.new("RGBA", CANVAS, TRANSPARENT)
    draw = ImageDraw.Draw(img)
    margin = 24
    box = [margin, margin, CANVAS[0] - margin, CANVAS[1] - margin - 12]
    draw.rectangle(box, fill=YELLOW, outline=BLACK, width=2)

    is_stained = "tone:clean" not in tags
    label = asset_id
    if is_stained:
        x0, y0, x1, y1 = box
        draw.line([x0, y0, x1, y1], fill=BLACK, width=3)
        label = f"{asset_id} STAINED"

    draw_label(draw, label, x0=4, y0=CANVAS[1] - 10, scale=1)
    return img


def main(out_dir):
    with open("assets/manifests/misc_asset_tags.json") as f:
        assets = json.load(f)["assets"]
    decals = [a for a in assets if "place:decal" in a["tags"]]

    os.makedirs(out_dir, exist_ok=True)
    manifest_entries = []
    for a in decals:
        img = render_decal(a["id"], a["tags"])
        fname = f"{a['id']}.png"
        img.save(os.path.join(out_dir, fname))
        manifest_entries.append({
            "file": fname, "id": a["id"], "category": "decal",
            "canvas": list(img.size), "tags": a["tags"], "temp": True,
        })
    manifest_path = os.path.join(out_dir, "manifest_decals_temp.json")
    with open(manifest_path, "w") as f:
        json.dump({"assets": manifest_entries}, f, indent=2)
    print(f"Generated {len(decals)} decal PNGs into {out_dir}")
    print(f"Manifest written: {manifest_path}")
    return len(decals), manifest_path


if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "assets/_temp/decals"
    main(out_dir)
