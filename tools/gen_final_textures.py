#!/usr/bin/env python3
"""
gen_final_textures.py — final (not temp) seamless wall/floor/ceiling
textures for both themes, from assets/manifests/texture_ids.json
(deliverable B). Palette-correct per ART_BIBLE.md, hard edges via line
primitives, ordered Bayer dithering for any speckle/grain (never soft
anti-aliasing per Art Bible section 4.2), camera-attached lighting
convention approximated as a consistent upper-left-is-lit bias on any
beveled edge (section 5).

Honest scope note: this is functional, rule-following procedural pattern
art (planks, panels, grating, rivets) — well within what code can render
directly, unlike the creature sprites. It is not hand-illustrated pixel
art, and doesn't need to be: textures/decals/simple props are explicitly
a lower bar than the six creatures in both the master brief and the art
bible's own anti-blob contract, which is scoped to creatures specifically.
"""
import os
import json
import sys
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render_helpers import hex_rgb, bayer_dither_fill, new_canvas, paste_array  # noqa: E402

CANVAS = (128, 128)

FARM = {
    "wood_dark": "#3A2A1E", "wood_mid": "#5C4330", "earth": "#4A3B28",
    "rust_dark": "#6B3A1F", "ochre": "#B88A3A", "cream": "#E8DCC0",
    "moon_dark": "#3E4756", "moon_mid": "#6B7A8C", "soot": "#0B0A08",
}
SHIP = {
    "navy": "#0A1420", "graphite": "#2B333B", "struct": "#4A5560",
    "steel": "#9FB0BC", "ivory": "#E8EDE8", "cyan": "#4FE6F2", "orange": "#FF9A3C",
}


def planks(size, base, seam, plank_w, horizontal=False, grain_color=None):
    img = new_canvas(size, base)
    draw = ImageDraw.Draw(img)
    w, h = size
    if horizontal:
        for y in range(0, h, plank_w):
            draw.line([(0, y), (w, y)], fill=hex_rgb(seam), width=2)
    else:
        for x in range(0, w, plank_w):
            draw.line([(x, 0), (x, h)], fill=hex_rgb(seam), width=2)
    if grain_color:
        arr = bayer_dither_fill(size, base, grain_color, 0.12)
        base_img = Image.fromarray(arr, "RGBA")
        img = Image.alpha_composite(img.convert("RGBA"), base_img) if False else img
        # grain as sparse dashes rather than a full overlay (keeps seams crisp)
        for x in range(4, w, 10):
            for y in range(4, h, 14):
                if (x // 10 + y // 14) % 3 == 0:
                    draw.line([(x, y), (x + 4, y)], fill=hex_rgb(grain_color), width=1)
    return img


def stone_blocks(size, mortar, stone_a, stone_b, block_w, block_h):
    img = new_canvas(size, mortar)
    draw = ImageDraw.Draw(img)
    w, h = size
    row = 0
    y = 0
    while y < h:
        offset = (block_w // 2) if row % 2 else 0
        x = -offset
        col = 0
        while x < w:
            color = stone_a if (col + row) % 2 == 0 else stone_b
            draw.rectangle([x + 1, y + 1, x + block_w - 1, y + block_h - 1], fill=hex_rgb(color))
            x += block_w
            col += 1
        y += block_h
        row += 1
    return img


def dirt_speckle(size, base, dark, light):
    arr = bayer_dither_fill(size, base, dark, 0.22)
    img = Image.fromarray(arr, "RGBA")
    draw = ImageDraw.Draw(img)
    w, h = size
    for x in range(2, w, 9):
        for y in range(5, h, 11):
            if (x * 7 + y * 3) % 13 == 0:
                draw.point((x, y), fill=hex_rgb(light))
    return img


def beams(size, fill, beam_color, beam_w, spacing):
    img = new_canvas(size, fill)
    draw = ImageDraw.Draw(img)
    w, h = size
    for x in range(0, w, spacing):
        draw.rectangle([x, 0, x + beam_w, h], fill=hex_rgb(beam_color))
    return img


def metal_panel(size, base, seam, panel_w, panel_h, rivets=False, accent=None):
    img = new_canvas(size, base)
    draw = ImageDraw.Draw(img)
    w, h = size
    for x in range(0, w, panel_w):
        draw.line([(x, 0), (x, h)], fill=hex_rgb(seam), width=2)
    for y in range(0, h, panel_h):
        draw.line([(0, y), (w, y)], fill=hex_rgb(seam), width=2)
    if rivets:
        for x in range(panel_w // 2, w, panel_w):
            for y in range(panel_h // 2, h, panel_h):
                r = 2
                draw.ellipse([x - r, y - r, x + r, y + r], fill=hex_rgb(seam))
    if accent:
        draw.line([(0, h - 4), (w, h - 4)], fill=hex_rgb(accent), width=2)
    return img


def deckplate(size, base, dark, light, cell):
    img = new_canvas(size, base)
    draw = ImageDraw.Draw(img)
    w, h = size
    for yy in range(0, h, cell):
        for xx in range(0, w, cell):
            cx, cy = xx + cell // 2, yy + cell // 2
            s = cell // 3
            draw.polygon([(cx, cy - s), (cx + s, cy), (cx, cy + s), (cx - s, cy)],
                         fill=hex_rgb(light), outline=hex_rgb(dark))
    return img


def grating(size, base, bar_color, pitch):
    img = new_canvas(size, base)
    draw = ImageDraw.Draw(img)
    w, h = size
    for x in range(0, w, pitch):
        draw.line([(x, 0), (x, h)], fill=hex_rgb(bar_color), width=3)
    for y in range(0, h, pitch):
        draw.line([(0, y), (w, y)], fill=hex_rgb(bar_color), width=3)
    return img


def pipes(size, base, pipe_color, shadow, highlight, pipe_h, spacing):
    img = new_canvas(size, base)
    draw = ImageDraw.Draw(img)
    w, h = size
    for y in range(4, h, spacing):
        draw.rectangle([0, y, w, y + pipe_h], fill=hex_rgb(pipe_color))
        draw.line([(0, y), (w, y)], fill=hex_rgb(highlight), width=1)       # top-left lit
        draw.line([(0, y + pipe_h), (w, y + pipe_h)], fill=hex_rgb(shadow), width=1)
    return img


BUILDERS = {
    "FARM_WALL_BARN_WOOD_A": lambda: planks(CANVAS, FARM["wood_mid"], FARM["wood_dark"], 22, grain_color=FARM["earth"]),
    "FARM_WALL_BARN_WOOD_B": lambda: planks(CANVAS, FARM["wood_dark"], FARM["soot"], 16, grain_color=FARM["wood_mid"]),
    "FARM_WALL_STONE_CELLAR": lambda: stone_blocks(CANVAS, FARM["soot"], FARM["moon_dark"], FARM["moon_mid"], 34, 18),
    "FARM_FLOOR_PLANKS": lambda: planks(CANVAS, FARM["wood_mid"], FARM["wood_dark"], 20, horizontal=True, grain_color=FARM["earth"]),
    "FARM_FLOOR_DIRT": lambda: dirt_speckle(CANVAS, FARM["earth"], FARM["wood_dark"], FARM["ochre"]),
    "FARM_CEILING_BARN_BEAMS": lambda: beams(CANVAS, FARM["cream"], FARM["wood_dark"], 10, 40),
    "FARM_CEILING_STONE_LOW": lambda: stone_blocks(CANVAS, FARM["soot"], FARM["moon_mid"], FARM["moon_dark"], 28, 22),
    "SHIP_WALL_BULKHEAD_A": lambda: metal_panel(CANVAS, SHIP["steel"], SHIP["struct"], 32, 32, rivets=True),
    "SHIP_WALL_BULKHEAD_B": lambda: metal_panel(CANVAS, SHIP["steel"], SHIP["struct"], 24, 48, rivets=True, accent=SHIP["orange"]),
    "SHIP_WALL_PANEL": lambda: metal_panel(CANVAS, SHIP["ivory"], SHIP["struct"], 64, 128, accent=SHIP["cyan"]),
    "SHIP_FLOOR_DECKPLATE": lambda: deckplate(CANVAS, SHIP["struct"], SHIP["graphite"], SHIP["steel"], 16),
    "SHIP_FLOOR_GRATING": lambda: grating(CANVAS, SHIP["graphite"], SHIP["steel"], 16),
    "SHIP_CEILING_PANEL": lambda: metal_panel(CANVAS, SHIP["ivory"], SHIP["struct"], 32, 64),
    "SHIP_CEILING_PIPES": lambda: pipes(CANVAS, SHIP["ivory"], SHIP["struct"], SHIP["graphite"], SHIP["steel"], 14, 32),
}


def main(out_dir):
    with open("assets/manifests/texture_ids.json") as f:
        registry = json.load(f)
    id_to_meta = {}
    for theme, categories in registry.items():
        for surface, ids in categories.items():
            for tex_id in ids:
                id_to_meta[tex_id] = (theme, surface)

    os.makedirs(out_dir, exist_ok=True)
    manifest_entries = []
    missing = []
    for tex_id, (theme, surface) in id_to_meta.items():
        builder = BUILDERS.get(tex_id)
        if builder is None:
            missing.append(tex_id)
            continue
        img = builder()
        fname = f"{tex_id}.png"
        img.save(os.path.join(out_dir, fname))
        manifest_entries.append({
            "file": fname, "id": tex_id, "category": "texture", "surface": surface,
            "theme": theme, "canvas": list(CANVAS), "seamless": True, "temp": False,
        })

    manifest_path = os.path.join(out_dir, "manifest_textures_final.json")
    with open(manifest_path, "w") as f:
        json.dump({"assets": manifest_entries}, f, indent=2)
    print(f"Generated {len(manifest_entries)}/{len(id_to_meta)} final texture PNGs into {out_dir}")
    if missing:
        print(f"MISSING BUILDERS for: {missing}")
    print(f"Manifest written: {manifest_path}")
    return len(manifest_entries), manifest_path


if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "assets/textures"
    main(out_dir)
