#!/usr/bin/env python3
"""
validate_assets.py — deterministic asset validator for DOOM IDLE (deliverable A).

Validates, per sprite, against its manifest entry:
  - color count <= 48 (opaque pixels only)
  - canvas size matches its category (256x256 enemy/weapon-layer;
    192x120 weapon overlay)
  - foot baseline exact at row 240 (enemy/weapon-layer only)
  - correct frame count per sprite set (16; the three Maw sets must total 48)
  - angle order v01-v08 all present
  - alpha-clean background (checked at the four canvas corners)
  - manifest entry present, and its "temp" field present

Usage:
    python3 validate_assets.py <asset_dir>     # auto-discovers manifest_*.json in asset_dir
    python3 validate_assets.py --selftest      # runs the required self-test, see below
Exit code: 0 on pass, 1 on any failure.
"""

import os
import sys
import json
import glob
import tempfile
from PIL import Image, ImageDraw

ENEMY_CANVAS = (256, 256)
WEAPON_OVERLAY_CANVAS = (192, 120)
FOOT_BASELINE = 240
LABEL_ROW_START = 244
MAX_COLORS = 48
VIEWS = [f"v{str(i).zfill(2)}" for i in range(1, 9)]
FRAMES = ["f1", "f2"]

ENEMY_SET_SIZE = 16
MAW_GROUP = ["SHIP_MAW_BODY", "SHIP_MAW_HAMMER", "SHIP_MAW_MACE"]
MAW_GROUP_TOTAL = 48


def load_manifests(asset_dir):
    entries = {}
    for mf in glob.glob(os.path.join(asset_dir, "manifest_*.json")):
        with open(mf) as f:
            data = json.load(f)
        for e in data.get("assets", []):
            entries[e["file"]] = e
    return entries


def count_opaque_colors(img):
    rgba = img.convert("RGBA")
    return len({px[:3] for px in rgba.getdata() if px[3] > 0})


def alpha_clean_background(img):
    rgba = img.convert("RGBA")
    w, h = rgba.size
    return all(rgba.getpixel(c)[3] == 0 for c in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)])


def lowest_opaque_row(img, ignore_from_row):
    rgba = img.convert("RGBA")
    w, h = rgba.size
    for y in range(min(ignore_from_row, h) - 1, -1, -1):
        if any(rgba.getpixel((x, y))[3] > 0 for x in range(w)):
            return y
    return -1


def validate_one_file(path, expected_canvas, check_baseline):
    errs = []
    try:
        img = Image.open(path)
    except Exception as e:
        return [f"cannot open: {e}"]
    if tuple(img.size) != tuple(expected_canvas):
        return [f"canvas {img.size} != expected {tuple(expected_canvas)}"]
    if img.mode != "RGBA":
        return [f"mode {img.mode} != RGBA"]
    if not alpha_clean_background(img):
        errs.append("background not alpha-clean at canvas corners")
    n = count_opaque_colors(img)
    if n > MAX_COLORS:
        errs.append(f"{n} colors > max {MAX_COLORS}")
    if check_baseline:
        row = lowest_opaque_row(img, LABEL_ROW_START)
        if row != FOOT_BASELINE:
            errs.append(f"foot baseline at row {row}, expected {FOOT_BASELINE}")
    return errs


def validate_enemy_style_set(asset_dir, set_id, manifest):
    errs = []
    found = 0
    for view in VIEWS:
        for frame in FRAMES:
            fname = f"{set_id}_{view}_{frame}.png"
            fpath = os.path.join(asset_dir, fname)
            if not os.path.exists(fpath):
                errs.append(f"missing file: {fname}")
                continue
            found += 1
            for e in validate_one_file(fpath, ENEMY_CANVAS, check_baseline=True):
                errs.append(f"{fname}: {e}")
            entry = manifest.get(fname)
            if entry is None:
                errs.append(f"{fname}: no manifest entry")
            elif "temp" not in entry:
                errs.append(f"{fname}: manifest missing 'temp' field")
    if found != ENEMY_SET_SIZE:
        errs.append(f"{set_id}: found {found} frames, expected {ENEMY_SET_SIZE}")
    return errs, found


def validate_weapon_overlay_set(asset_dir, weapon_id, manifest):
    errs = []
    found = 0
    for fname, entry in manifest.items():
        if entry.get("id") == weapon_id and entry.get("category") == "weapon_overlay":
            fpath = os.path.join(asset_dir, fname)
            if not os.path.exists(fpath):
                errs.append(f"missing file: {fname}")
                continue
            found += 1
            for e in validate_one_file(fpath, WEAPON_OVERLAY_CANVAS, check_baseline=False):
                errs.append(f"{fname}: {e}")
            if "temp" not in entry:
                errs.append(f"{fname}: manifest missing 'temp' field")
    if found != 3:
        errs.append(f"{weapon_id}: found {found} frames, expected 3")
    return errs


def run(asset_dir):
    manifest = load_manifests(asset_dir)
    results = {}

    enemy_set_ids = sorted({e["id"] for e in manifest.values() if e.get("category") in ("enemy_body", "weapon_layer")})
    totals = {}
    for set_id in enemy_set_ids:
        errs, found = validate_enemy_style_set(asset_dir, set_id, manifest)
        totals[set_id] = found
        if errs:
            results[set_id] = errs

    if all(s in totals for s in MAW_GROUP):
        maw_total = sum(totals[s] for s in MAW_GROUP)
        if maw_total != MAW_GROUP_TOTAL:
            results.setdefault("SHIP_MAW_GROUP", []).append(
                f"Maw group totals {maw_total} frames, expected {MAW_GROUP_TOTAL}")

    weapon_ids = sorted({e["id"] for e in manifest.values() if e.get("category") == "weapon_overlay"})
    for wid in weapon_ids:
        errs = validate_weapon_overlay_set(asset_dir, wid, manifest)
        if errs:
            results[wid] = errs

    return results


# ---------------------------------------------------------------------------
# SELFTEST — feeds deliberately broken sprites, asserts each is rejected.
# Required by deliverable A: wrong size, wrong baseline, >48 colors, missing
# frame must each be caught; a clean set must pass with zero errors.
# ---------------------------------------------------------------------------

def _make_test_set(tmpdir, set_id, breaks):
    manifest_entries = []
    for view in VIEWS:
        for frame in FRAMES:
            fname = f"{set_id}_{view}_{frame}.png"
            if "missing_frame" in breaks and view == "v08" and frame == "f2":
                continue
            size = ENEMY_CANVAS
            if "wrong_size" in breaks and view == "v01":
                size = (200, 200)
            img = Image.new("RGBA", size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            baseline = FOOT_BASELINE
            if "wrong_baseline" in breaks and view == "v02":
                baseline = 200
            draw.rectangle([40, baseline - 100, 216, baseline], fill=(255, 0, 255, 255))
            if "too_many_colors" in breaks and view == "v03":
                for c in range(60):
                    img.putpixel((40 + c, baseline - 50), (c, c, c, 255))
            img.save(os.path.join(tmpdir, fname))
            manifest_entries.append({
                "file": fname, "id": set_id, "view": view, "frame": frame,
                "category": "enemy_body", "temp": True,
            })
    with open(os.path.join(tmpdir, f"manifest_{set_id}_temp.json"), "w") as f:
        json.dump({"assets": manifest_entries}, f)


def selftest():
    cases = [
        ("wrong_size", {"wrong_size"}),
        ("wrong_baseline", {"wrong_baseline"}),
        ("too_many_colors", {"too_many_colors"}),
        ("missing_frame", {"missing_frame"}),
    ]
    all_pass = True
    for name, breaks in cases:
        with tempfile.TemporaryDirectory() as tmpdir:
            _make_test_set(tmpdir, "SELFTEST_SET", breaks)
            errors = run(tmpdir)
            caught = bool(errors.get("SELFTEST_SET"))
            print(f"[selftest] {name}: {'PASS (caught)' if caught else 'FAIL (not caught)'}"
                  + (f" -> {errors.get('SELFTEST_SET')}" if caught else ""))
            all_pass = all_pass and caught

    with tempfile.TemporaryDirectory() as tmpdir:
        _make_test_set(tmpdir, "SELFTEST_SET", breaks=set())
        errors = run(tmpdir)
        clean_ok = not errors.get("SELFTEST_SET")
        print(f"[selftest] clean_set_passes: {'PASS' if clean_ok else 'FAIL'}")
        all_pass = all_pass and clean_ok

    return all_pass


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--selftest":
        ok = selftest()
        print("SELFTEST " + ("PASSED" if ok else "FAILED"))
        sys.exit(0 if ok else 1)

    asset_dir = sys.argv[1] if len(sys.argv) > 1 else "assets/_temp/sprites/enemies"
    errors = run(asset_dir)
    if errors:
        print(f"VALIDATION FAILED — {len(errors)} set(s) with errors:")
        for set_id, errs in errors.items():
            print(f"  {set_id}:")
            for e in errs:
                print(f"    - {e}")
        sys.exit(1)
    else:
        print(f"VALIDATION PASSED — all sprite sets in {asset_dir} are valid.")
        sys.exit(0)
