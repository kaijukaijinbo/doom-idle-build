#!/usr/bin/env python3
"""
gen_temp_props.py — generates temp-art PNGs for every non-decal misc asset
(props, wall/ceiling billboards, lights, cryo pods) listed in
assets/manifests/misc_asset_tags.json — the registry built in deliverable B,
which is the authoritative ID source (the cluster catalog's anchors
reference these same IDs, so reading the registry directly is equivalent
to, and simpler than, re-deriving IDs by walking every cluster's anchors).

Single view per prop (no 8-view rotation, no idle frames) — the master
brief's multi-view requirement (section 5) is explicit for enemies only;
wall/ceiling-mounted props are explicitly single-view (section 4.5), and
nothing in the brief asks for rotation views on ordinary floor props either.

Color-scheme note: G.1 of the temp-art pivot declares yellow for "props and
decals", one meaning per color. G.6's per-script description separately
says decals should be "cyan blocks" — that collides with cyan already
being reserved for weapons in G.1, undermining the stated goal of
unambiguous-at-a-glance colors. This script (props) is unaffected either
way; see gen_temp_decals.py for how that specific conflict was resolved.

A STAINED/BROKEN/GOOED/BREACHED variant (tone != tone:clean) gets the same
silhouette plus one black diagonal slash and "STAINED" appended to its
label, per G.1 — not a color change.
"""
import os
import json
import sys
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_temp_enemies import FONT_5X7, draw_label, BLACK, TRANSPARENT  # noqa: E402

YELLOW = (255, 255, 0, 255)
SMALL_CANVAS = (128, 128)
LARGE_CANVAS = (256, 256)

LARGE_BASES = {"DEER_TROPHY", "SHOTGUN_RACK", "CRATE", "PALLET", "MAINTENANCE_BENCH",
               "HOLO_TERMINAL", "REACTOR_CONSOLE", "LUMINAIRE", "CRYO_POD", "CARGO_CRATE"}

SHAPE_BY_BASE = {
    "BARREL": "round", "HAY_BALE": "round", "SACK": "round", "WASTE_BAG": "round",
    "CABLE_REEL": "round",
    "DEER_TROPHY": "wide", "SHOTGUN_RACK": "wide", "WARNING_BEACON": "wide",
    "CRYO_POD": "capsule", "OXYGEN_TANK": "capsule",
    "LANTERN": "light", "LUMINAIRE": "light",
}


def base_of(asset_id):
    # Strip known variant suffixes to find the shape-lookup base name.
    for suffix in ("_CLEAN", "_BLOODIED", "_GOOED", "_WORKING", "_BROKEN",
                   "_FLICKERING_BROKEN", "_INTACT", "_BREACHED_FROM_INSIDE"):
        if asset_id.endswith(suffix):
            return asset_id[: -len(suffix)]
    return asset_id


def canvas_for(base):
    return LARGE_CANVAS if base in LARGE_BASES else SMALL_CANVAS


def draw_shape(draw, kind, box, fill):
    x0, y0, x1, y1 = box
    if kind == "round":
        draw.ellipse(box, fill=fill, outline=BLACK, width=2)
    elif kind == "wide":
        h = (y1 - y0)
        y0b = y0 + h // 4
        draw.rectangle([x0, y0b, x1, y1 - h // 6], fill=fill, outline=BLACK, width=2)
    elif kind == "capsule":
        draw.rounded_rectangle(box, radius=(x1 - x0) // 3, fill=fill, outline=BLACK, width=2)
    elif kind == "light":
        draw.rectangle(box, fill=fill, outline=BLACK, width=2)
        cx, cy = (x0 + x1) // 2, y0 + (y1 - y0) // 3
        r = (x1 - x0) // 6
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=BLACK, width=2)
    else:  # "box" default
        draw.rounded_rectangle(box, radius=6, fill=fill, outline=BLACK, width=2)


def render_prop(asset_id, tags):
    base = base_of(asset_id)
    canvas = canvas_for(base)
    img = Image.new("RGBA", canvas, TRANSPARENT)
    draw = ImageDraw.Draw(img)
    pad = max(8, canvas[0] // 10)
    box = [pad, pad, canvas[0] - pad, canvas[1] - pad - 12]  # leave room for label row
    kind = SHAPE_BY_BASE.get(base, "box")
    draw_shape(draw, kind, box, YELLOW)

    is_stained = "tone:clean" not in tags
    label = asset_id
    if is_stained:
        x0, y0, x1, y1 = box
        draw.line([x0, y0, x1, y1], fill=BLACK, width=3)
        label = f"{asset_id} STAINED"

    draw_label(draw, label, x0=4, y0=canvas[1] - 10, scale=1)
    return img


def main(out_dir):
    with open("assets/manifests/misc_asset_tags.json") as f:
        assets = json.load(f)["assets"]
    props = [a for a in assets if "place:decal" not in a["tags"]]

    os.makedirs(out_dir, exist_ok=True)
    manifest_entries = []
    for a in props:
        img = render_prop(a["id"], a["tags"])
        fname = f"{a['id']}.png"
        img.save(os.path.join(out_dir, fname))
        manifest_entries.append({
            "file": fname, "id": a["id"], "category": "prop",
            "canvas": list(img.size), "tags": a["tags"], "temp": True,
        })
    manifest_path = os.path.join(out_dir, "manifest_props_temp.json")
    with open(manifest_path, "w") as f:
        json.dump({"assets": manifest_entries}, f, indent=2)
    print(f"Generated {len(props)} prop PNGs into {out_dir}")
    print(f"Manifest written: {manifest_path}")
    return len(props), manifest_path


if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "assets/_temp/sprites/props"
    main(out_dir)
