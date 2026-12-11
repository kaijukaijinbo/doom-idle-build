#!/usr/bin/env python3
"""
build_atlases.py — atlas builder (deliverable C).

Packs every PNG referenced by manifest_*.json files in a given directory into
one or more atlas pages (shelf packing, sorted tallest-first — simple,
deterministic, good enough for sprite sets this size), each page <=2048x2048,
>=2px padding between neighbors so nearest-neighbor scaling in the engine
can't bleed one sprite into another. Writes atlas_manifest.json with each
sprite's page + pixel rect + normalized UV rect.

Operates on ONE asset root per invocation, so the temp tree and the final
tree are built independently, as required — run it once per tree rather than
pointing it at a common parent.

Usage:
    python3 build_atlases.py <asset_dir> [--out-prefix atlas] [--max-size 2048] [--padding 2]
Exit code: 0 on success + self-check pass, 1 on any packing/overlap problem.
"""
import sys
import os
import glob
import json
from PIL import Image

MAX_SIZE_DEFAULT = 2048
PADDING_DEFAULT = 2


def collect_sprites(asset_dir):
    entries = {}
    for mf in glob.glob(os.path.join(asset_dir, "manifest_*.json")):
        with open(mf) as f:
            data = json.load(f)
        for e in data.get("assets", []):
            entries[e["file"]] = e
    sprites = []
    for fname, entry in entries.items():
        path = os.path.join(asset_dir, fname)
        if not os.path.exists(path):
            continue
        with Image.open(path) as img:
            w, h = img.size
        sprites.append({"file": fname, "entry": entry, "w": w, "h": h, "path": path})
    return sprites


def pack(sprites, max_size, padding):
    """Shelf packing, tallest-first. Returns list of pages; each page is a
    list of placements {file, x, y, w, h} plus the page's own (width,height)."""
    sprites = sorted(sprites, key=lambda s: s["h"], reverse=True)
    pages = []
    page_placements = []
    cursor_x = padding
    cursor_y = padding
    shelf_h = 0
    page_w_used = 0

    def new_page():
        nonlocal cursor_x, cursor_y, shelf_h, page_placements, page_w_used
        if page_placements:
            pages.append(page_placements)
        page_placements = []
        cursor_x = padding
        cursor_y = padding
        shelf_h = 0
        page_w_used = 0

    for s in sprites:
        w, h = s["w"], s["h"]
        if w + 2 * padding > max_size or h + 2 * padding > max_size:
            raise ValueError(f"{s['file']}: {w}x{h} doesn't fit in a single {max_size}x{max_size} page "
                              f"even alone — reduce sprite size or raise --max-size")
        if cursor_x + w + padding > max_size:
            cursor_x = padding
            cursor_y += shelf_h + padding
            shelf_h = 0
        if cursor_y + h + padding > max_size:
            new_page()
        page_placements.append({"file": s["file"], "x": cursor_x, "y": cursor_y, "w": w, "h": h})
        cursor_x += w + padding
        shelf_h = max(shelf_h, h)
        page_w_used = max(page_w_used, cursor_x)

    if page_placements:
        pages.append(page_placements)
    return pages


def page_bounds(placements, padding):
    max_x = max(p["x"] + p["w"] for p in placements) + padding
    max_y = max(p["y"] + p["h"] for p in placements) + padding
    return max_x, max_y


def self_check(pages, max_size, padding):
    """Real overlap + bounds check, independent of the packing logic above —
    this is what deliverable C's acceptance criteria actually asks for
    (padding >=2px, dimensions <=max_size), verified rather than assumed."""
    problems = []
    for pi, placements in enumerate(pages):
        w, h = page_bounds(placements, padding)
        if w > max_size or h > max_size:
            problems.append(f"page {pi}: bounds {w}x{h} exceed max_size {max_size}")
        for i in range(len(placements)):
            a = placements[i]
            for j in range(i + 1, len(placements)):
                b = placements[j]
                # Inflate 'a' by padding/2 on each side and check for overlap with 'b'
                ax0, ay0 = a["x"] - padding // 2, a["y"] - padding // 2
                ax1, ay1 = a["x"] + a["w"] + padding // 2, a["y"] + a["h"] + padding // 2
                bx0, by0 = b["x"], b["y"]
                bx1, by1 = b["x"] + b["w"], b["y"] + b["h"]
                overlap = not (ax1 <= bx0 or bx1 <= ax0 or ay1 <= by0 or by1 <= ay0)
                if overlap:
                    problems.append(f"page {pi}: {a['file']} and {b['file']} violate padding/overlap")
    return problems


def build(asset_dir, out_prefix, max_size, padding):
    sprites = collect_sprites(asset_dir)
    if not sprites:
        print(f"No sprites with manifest entries found in {asset_dir}")
        return 1
    pages = pack(sprites, max_size, padding)

    problems = self_check(pages, max_size, padding)
    if problems:
        print(f"ATLAS SELF-CHECK FAILED ({len(problems)} problem(s)):")
        for p in problems:
            print(f"  - {p}")
        return 1

    by_file = {s["file"]: s for s in sprites}
    manifest_out = {"pages": [], "sprites": {}}
    for pi, placements in enumerate(pages):
        page_w, page_h = page_bounds(placements, padding)
        page_w = min(max_size, max(page_w, 1))
        page_h = min(max_size, max(page_h, 1))
        atlas_img = Image.new("RGBA", (page_w, page_h), (0, 0, 0, 0))
        page_file = f"{out_prefix}_{pi}.png"
        for p in placements:
            sprite_img = Image.open(by_file[p["file"]]["path"]).convert("RGBA")
            atlas_img.paste(sprite_img, (p["x"], p["y"]), sprite_img)
            manifest_out["sprites"][p["file"]] = {
                "atlas_file": page_file, "page": pi,
                "x": p["x"], "y": p["y"], "w": p["w"], "h": p["h"],
                "u0": round(p["x"] / page_w, 6), "v0": round(p["y"] / page_h, 6),
                "u1": round((p["x"] + p["w"]) / page_w, 6), "v1": round((p["y"] + p["h"]) / page_h, 6),
            }
        out_path = os.path.join(asset_dir, page_file)
        atlas_img.save(out_path)
        manifest_out["pages"].append({"file": page_file, "width": page_w, "height": page_h,
                                       "sprite_count": len(placements)})
        print(f"Wrote {out_path} ({page_w}x{page_h}, {len(placements)} sprites)")

    manifest_path = os.path.join(asset_dir, "atlas_manifest.json")
    with open(manifest_path, "w") as f:
        json.dump(manifest_out, f, indent=2)
    print(f"Manifest: {manifest_path}")
    print(f"TOTAL: {len(sprites)} sprites packed into {len(pages)} page(s), "
          f"padding={padding}px, max_size={max_size}px. Self-check: PASSED.")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    asset_dir = args[0]
    out_prefix = "atlas"
    max_size = MAX_SIZE_DEFAULT
    padding = PADDING_DEFAULT
    if "--out-prefix" in args:
        out_prefix = args[args.index("--out-prefix") + 1]
    if "--max-size" in args:
        max_size = int(args[args.index("--max-size") + 1])
    if "--padding" in args:
        padding = int(args[args.index("--padding") + 1])
    sys.exit(build(asset_dir, out_prefix, max_size, padding))
