#!/usr/bin/env python3
"""
cluster_model.py — shared catalog loader for assemble.py / validate_assembly.py.
Loads maps/clusters/*.json + assets/manifests/*.json into plain Python
structures. No class hierarchy needed for a catalog this size — dicts/lists
are enough and keep assemble.py/validate_assembly.py easy to read.
"""
import json
import os
import glob

CLUSTERS_DIR = "maps/clusters"
MANIFESTS_DIR = "assets/manifests"

OPPOSITE = {"NORTH": "SOUTH", "SOUTH": "NORTH", "EAST": "WEST", "WEST": "EAST"}
DIR_OFFSET = {"NORTH": (0, 1), "SOUTH": (0, -1), "EAST": (1, 0), "WEST": (-1, 0)}
STAIR_MAX_DELTA = 40
CELL = 384
TARGET_ROOM_COUNT = 16


def load_catalog():
    """Returns (families_by_name, start_clusters, seal_clusters, budgets,
    enemy_min_width, misc_assets_by_id, tag_vocabulary)."""
    families = {}
    starts = {}
    for path in glob.glob(os.path.join(CLUSTERS_DIR, "*.json")):
        name = os.path.basename(path)[:-5]
        if name in ("room_archetype_budgets", "seal_clusters", "enemy_min_width"):
            continue
        with open(path) as f:
            data = json.load(f)
        if data.get("is_start"):
            starts[data["theme"]] = data
        else:
            families[data["family"]] = data

    with open(os.path.join(CLUSTERS_DIR, "seal_clusters.json")) as f:
        seals = json.load(f)["seals"]
    with open(os.path.join(CLUSTERS_DIR, "room_archetype_budgets.json")) as f:
        budgets = json.load(f)
    with open(os.path.join(CLUSTERS_DIR, "enemy_min_width.json")) as f:
        enemy_min_width = json.load(f)
    with open(os.path.join(MANIFESTS_DIR, "misc_asset_tags.json")) as f:
        misc_assets = {a["id"]: a for a in json.load(f)["assets"]}
    with open(os.path.join(MANIFESTS_DIR, "tag_vocabulary.json")) as f:
        tag_vocab = json.load(f)

    return families, starts, seals, budgets, enemy_min_width, misc_assets, tag_vocab


def all_variants(families):
    """Flat list of (family_name, theme, room_width_class, variant_dict, rarity)."""
    out = []
    for fam in families.values():
        for v in fam["variants"]:
            out.append((fam["family"], fam["theme"], fam["room_width_class"], v, fam["rarity"]))
    return out


def port_compatible(from_port_dir, to_variant_ports):
    """Does to_variant have an OPEN port facing back toward the connecting side?"""
    needed = OPPOSITE[from_port_dir]
    return needed in to_variant_ports


def floors_compatible(port_a, port_b):
    fa, fb = port_a["floor"], port_b["floor"]
    if fa == fb:
        return True
    delta = abs(fa - fb)
    return delta <= STAIR_MAX_DELTA and (port_a.get("stair_ok") or port_b.get("stair_ok"))
