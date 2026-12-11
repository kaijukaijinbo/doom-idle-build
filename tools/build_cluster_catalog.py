#!/usr/bin/env python3
"""
build_cluster_catalog.py — generates DOOM IDLE's cluster catalog (deliverable B's
data layer): tag_vocabulary.json, misc_asset_tags.json, room_archetype_budgets.json,
seal_clusters.json, and one JSON file per cluster family under maps/clusters/.

Why generated rather than hand-typed: ~36 near-identical JSON files with a shared
port/anchor schema are much less error-prone built from one parameter table than
copy-pasted by hand. assemble.py and validate_assembly.py consume this output; they
don't care how it was produced, only that it's valid.

Design decisions made here that extend the master brief's literal text (documented,
not silent):
  - All rooms share one canonical 384x384 local-unit grid cell for CONNECTIVITY
    (ports at fixed edge midpoints: NORTH=(192,384) SOUTH=(192,0) EAST=(384,192)
    WEST=(0,192)) — this keeps port-matching exact. A separate `room_width_class`
    field carries the GAMEPLAY-scale width used for enemy min_room_width gating,
    decoupling "rooms connect cleanly" from "rooms have varied gameplay scale."
  - Stairs: a port carries `stair_ok`; two connected ports at different floor
    heights are valid only if at least one side is stair_ok and the delta is
    <= STAIR_MAX_DELTA.
  - Doors: a port may carry a `door` object (closed/open, activation_radius,
    hold_open_ticks).
  - Seals don't get their own room footprint (no ports/route of their own to
    seal) — they're a visual ID applied directly to the unmatched port of the
    EXISTING room, per seal_clusters.json.
  - Anchors carry a fixed `pos` in the room's local 384x384 space, placed in the
    four corners (away from the route spine, which runs near the center) so the
    no-overlap checks in validate_assembly.py are real, not vacuous.
"""
import json
import os

OUT_CLUSTERS = "maps/clusters"
OUT_MANIFESTS = "assets/manifests"
STAIR_MAX_DELTA = 40
CELL = 384

PORT_POS = {"NORTH": [192, 384], "SOUTH": [192, 0], "EAST": [384, 192], "WEST": [0, 192]}
ANCHOR_POS = {"LIGHT_01": [40, 40], "WALL_01": [40, 344], "FLOOR_PROP_01": [344, 40],
              "ENEMY_01": [344, 344], "UTILITY_01": [364, 132], "DECAL_01": [40, 192]}

# ---------------------------------------------------------------------------
# 1. Tag vocabulary (master brief §6.3 — closed list)
# ---------------------------------------------------------------------------
TAG_VOCABULARY = {
    "theme": ["theme:farmer", "theme:alien"],
    "tone": ["tone:clean", "tone:distressed", "tone:grim", "tone:horror"],
    "content": ["content:goo", "content:blood", "content:dead_body", "content:organic",
                "content:industrial", "content:farm", "content:trophy"],
    "placement": ["place:wall", "place:floor", "place:ceiling", "place:decal", "place:billboard"],
    "functional": ["func:light", "func:cover", "func:blocking", "func:interactive"],
}

# ---------------------------------------------------------------------------
# 2. Room archetype budgets (master brief §6.5)
# ---------------------------------------------------------------------------
ROOM_ARCHETYPE_BUDGETS = {
    "clean_command":  {"goo": 0, "blood": 0, "dead_body": 0},
    "operational":    {"goo": 1, "blood": 0, "dead_body": 0},
    "distressed":     {"goo": 2, "blood": 1, "dead_body": 1},
    "overrun":        {"goo": 3, "blood": 2, "dead_body": 2},
    "working_farm":   {"goo": 0, "blood": 1, "dead_body": 0},
    "disturbed_farm": {"goo": 0, "blood": 2, "dead_body": 1},
    "massacre_site":  {"goo": 0, "blood": 3, "dead_body": 3},
}

# ---------------------------------------------------------------------------
# 3. Misc asset tag registry (master brief §6.1, §8.1-8.2)
# ---------------------------------------------------------------------------
def _pair(base, theme, place, content_extra, func=None):
    common = [f"theme:{theme}", place] + ([func] if func else []) + content_extra
    stain_tone = "tone:horror" if theme == "farmer" else "tone:distressed"
    stain_tag = "content:blood" if theme == "farmer" else "content:goo"
    stain_suffix = "BLOODIED" if theme == "farmer" else "GOOED"
    return [
        {"id": f"{base}_CLEAN", "tags": common + ["tone:clean"]},
        {"id": f"{base}_{stain_suffix}", "tags": common + [stain_tone, stain_tag]},
    ]

MISC_ASSETS = []
for base in ["BARREL", "HAY_BALE", "SACK", "CRATE", "PALLET", "TOOL_ROLL", "CART_WHEEL", "CHAIN_HOOKS", "WATER_PUMP"]:
    MISC_ASSETS += _pair(base, "farmer", "place:billboard", ["content:farm"])
for base in ["DEER_TROPHY", "SHOTGUN_RACK"]:
    MISC_ASSETS += _pair(base, "farmer", "place:wall", ["content:trophy"])
MISC_ASSETS += [
    {"id": "LANTERN_WORKING", "tags": ["theme:farmer", "place:billboard", "func:light", "tone:clean"]},
    {"id": "LANTERN_BROKEN", "tags": ["theme:farmer", "place:billboard", "func:light", "tone:grim"]},
    {"id": "MURAL_DECAL", "tags": ["theme:farmer", "place:decal", "tone:clean", "content:farm"]},
    {"id": "BLOODY_HANDPRINT_DECAL", "tags": ["theme:farmer", "place:decal", "tone:horror", "content:blood"]},
]
for base in ["CARGO_CRATE", "HAZARD_DRUM", "OXYGEN_TANK", "CABLE_REEL", "WASTE_BAG"]:
    MISC_ASSETS += _pair(base, "alien", "place:billboard", ["content:industrial"])
for base in ["SPECIMEN_CANISTER", "BIO_SAMPLE"]:
    MISC_ASSETS += _pair(base, "alien", "place:billboard", ["content:organic"])
for base in ["MAINTENANCE_BENCH", "HOLO_TERMINAL", "REACTOR_CONSOLE"]:
    MISC_ASSETS += _pair(base, "alien", "place:billboard", ["content:industrial"], func="func:interactive")
MISC_ASSETS += [
    {"id": "LUMINAIRE_WORKING", "tags": ["theme:alien", "place:ceiling", "func:light", "tone:clean"]},
    {"id": "LUMINAIRE_FLICKERING_BROKEN", "tags": ["theme:alien", "place:ceiling", "func:light", "tone:distressed"]},
    {"id": "WARNING_BEACON_WORKING", "tags": ["theme:alien", "place:wall", "func:light", "tone:clean"]},
    {"id": "WARNING_BEACON_BROKEN", "tags": ["theme:alien", "place:wall", "func:light", "tone:distressed"]},
    {"id": "CRYO_POD_INTACT", "tags": ["theme:alien", "place:billboard", "func:blocking", "tone:clean"]},
    {"id": "CRYO_POD_BREACHED_FROM_INSIDE", "tags": ["theme:alien", "place:billboard", "func:blocking",
                                                       "tone:horror", "content:organic", "content:dead_body"]},
    {"id": "DECK_GRATE_CLEAN", "tags": ["theme:alien", "place:floor", "place:decal", "tone:clean"]},
    {"id": "DECK_GRATE_GOOED", "tags": ["theme:alien", "place:floor", "place:decal", "tone:distressed", "content:goo"]},
    {"id": "WALL_VENT_CLEAN", "tags": ["theme:alien", "place:wall", "place:decal", "tone:clean"]},
    {"id": "WALL_VENT_GOOED", "tags": ["theme:alien", "place:wall", "place:decal", "tone:distressed", "content:goo"]},
    {"id": "WARNING_PLACARD_DECAL", "tags": ["theme:alien", "place:decal", "tone:clean"]},
]
MISC_ASSET_BY_ID = {a["id"]: a for a in MISC_ASSETS}

# ---------------------------------------------------------------------------
# 4. Enemy eligibility (min_room_width) — from ART_BIBLE / sprite specs
# ---------------------------------------------------------------------------
ENEMY_MIN_WIDTH = {
    "FARM_FARMHAND": 192, "FARM_CULLER": 256, "FARM_PATRIARCH": 320,
    "SHIP_SPINDLE": 192, "SHIP_ENVOY": 224, "SHIP_MAW": 288,
}

# ---------------------------------------------------------------------------
# 5. Seal clusters (visual dead-ends, applied directly to an unmatched port)
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# 5b. Texture registry — not in misc_asset_tags.json (that's props/decals).
#     Small shared pool per theme, reused across room families rather than
#     one bespoke texture per room, matching how the engine section (master
#     brief §10.2) describes caching a shared texture/atlas pool.
# ---------------------------------------------------------------------------
TEXTURE_IDS = {
    "farmer": {
        "wall": ["FARM_WALL_BARN_WOOD_A", "FARM_WALL_BARN_WOOD_B", "FARM_WALL_STONE_CELLAR"],
        "floor": ["FARM_FLOOR_PLANKS", "FARM_FLOOR_DIRT"],
        "ceiling": ["FARM_CEILING_BARN_BEAMS", "FARM_CEILING_STONE_LOW"],
    },
    "alien": {
        "wall": ["SHIP_WALL_BULKHEAD_A", "SHIP_WALL_BULKHEAD_B", "SHIP_WALL_PANEL"],
        "floor": ["SHIP_FLOOR_DECKPLATE", "SHIP_FLOOR_GRATING"],
        "ceiling": ["SHIP_CEILING_PANEL", "SHIP_CEILING_PIPES"],
    },
}

SEAL_CLUSTERS = [
    {"id": "FARM_SEAL_BARN_DOOR", "theme": "farmer", "rarity": 1.0},
    {"id": "FARM_SEAL_GRAIN_CHUTE", "theme": "farmer", "rarity": 1.0},
    {"id": "SHIP_SEAL_FALSE_AIRLOCK", "theme": "alien", "rarity": 1.0},
    {"id": "SHIP_SEAL_BULKHEAD", "theme": "alien", "rarity": 1.0},
]

# ---------------------------------------------------------------------------
# 6. Route spine builder — route variants (A1/A2) differ in arc direction;
#    the content variant (B1) is an exact copy of A1's spine (same route).
# ---------------------------------------------------------------------------
def make_route_spine(ports, variant_letter):
    port_names = list(ports.keys())
    entry_port = port_names[0]
    exit_ports = port_names[1:] if len(port_names) > 1 else [port_names[0]]
    spine = [{"id": "enter", "pos": list(PORT_POS[entry_port]), "type": "room"}]
    mid = CELL // 2
    if variant_letter in ("A1", "B1"):
        spine.append({"id": "turn_1", "pos": [mid - 60, mid - 40], "type": "turn_left", "ease": 0.4})
        spine.append({"id": "look_1", "pos": [mid - 100, mid], "type": "look_point", "target": "FEATURE"})
        spine.append({"id": "turn_2", "pos": [mid + 40, mid + 60], "type": "turn_right", "ease": 0.6})
    else:
        spine.append({"id": "turn_1", "pos": [mid + 60, mid + 40], "type": "turn_right", "ease": 0.5})
        spine.append({"id": "look_1", "pos": [mid + 100, mid], "type": "look_point", "target": "FEATURE"})
        spine.append({"id": "turn_2", "pos": [mid - 40, mid - 60], "type": "turn_left", "ease": 0.5})
    for i, p in enumerate(exit_ports):
        spine.append({"id": f"exit_{i}", "pos": list(PORT_POS[p]), "type": "room", "port": p})
    return spine


def make_anchors(wall_candidates, wall_requires, floor_candidates, light_candidates,
                  decal_candidates, enemy_pool, room_width_class, utility_candidates=None):
    anchors = {}
    if wall_candidates:
        anchors["WALL_01"] = {"candidates": wall_candidates, "requires_all": [wall_requires],
                               "pos": ANCHOR_POS["WALL_01"]}
    anchors["FLOOR_PROP_01"] = {"candidates": floor_candidates, "pos": ANCHOR_POS["FLOOR_PROP_01"]}
    anchors["LIGHT_01"] = {"candidates": light_candidates, "pos": ANCHOR_POS["LIGHT_01"]}
    if decal_candidates:
        anchors["DECAL_01"] = {"candidates": decal_candidates, "requires_all": ["place:decal"],
                                "pos": ANCHOR_POS["DECAL_01"]}
    if utility_candidates:
        anchors["UTILITY_01"] = {"candidates": utility_candidates, "pos": ANCHOR_POS["UTILITY_01"]}
    eligible = [e for e in enemy_pool if ENEMY_MIN_WIDTH[e] <= room_width_class]
    anchors["ENEMY_01"] = {"candidates": eligible,
                            "min_room_width": min(ENEMY_MIN_WIDTH[e] for e in eligible) if eligible else None,
                            "pos": ANCHOR_POS["ENEMY_01"]}
    return anchors


def port(ptype, width, ceiling, floor=0, stair_ok=False, door=None):
    d = {"type": ptype, "width": width, "floor": floor, "ceiling": ceiling, "stair_ok": stair_ok}
    if door:
        d["door"] = door
    return d


BARN_DOOR = {"closed": True, "activation_radius": 64, "hold_open_ticks": 70}
PRESSURE_DOOR = {"closed": True, "activation_radius": 72, "hold_open_ticks": 60}

# ---------------------------------------------------------------------------
# 7. Family definitions
# ---------------------------------------------------------------------------
FAMILIES = [
    dict(family="FARM_BARN_HALL", theme="farmer", width_class=384,
         ports={"SOUTH": port("open", 256, 256), "NORTH": port("corridor", 128, 192, door=BARN_DOOR)},
         archetypes=["working_farm", "working_farm", "disturbed_farm"],
         wall=(["DEER_TROPHY_CLEAN", "SHOTGUN_RACK_CLEAN"], ["DEER_TROPHY_BLOODIED", "SHOTGUN_RACK_BLOODIED"]),
         wall_requires="place:wall",
         floor=(["HAY_BALE_CLEAN", "PALLET_CLEAN"], ["HAY_BALE_BLOODIED", "PALLET_BLOODIED"]),
         light=(["LANTERN_WORKING"], ["LANTERN_BROKEN"]),
         decal=(["MURAL_DECAL"], ["BLOODY_HANDPRINT_DECAL"]),
         utility=None,
         enemies=["FARM_FARMHAND", "FARM_CULLER", "FARM_PATRIARCH"]),

    dict(family="FARM_CELLAR", theme="farmer", width_class=192,
         ports={"SOUTH": port("corridor", 96, 160, floor=-32, stair_ok=True),
                "NORTH": port("corridor", 96, 160, floor=-32, stair_ok=True)},
         archetypes=["disturbed_farm", "disturbed_farm", "disturbed_farm"],
         wall=(None, None), wall_requires="place:wall",
         floor=(["SACK_CLEAN", "CRATE_CLEAN"], ["SACK_BLOODIED", "CRATE_BLOODIED"]),
         light=(["LANTERN_WORKING"], ["LANTERN_BROKEN"]),
         decal=(["MURAL_DECAL"], ["BLOODY_HANDPRINT_DECAL"]),
         utility=None,
         enemies=["FARM_FARMHAND"]),

    dict(family="FARM_RUIN_COURTYARD", theme="farmer", width_class=384,
         ports={"SOUTH": port("open", 256, 999), "NORTH": port("open", 256, 999),
                "EAST": port("corridor", 128, 192), "WEST": port("corridor", 128, 192)},
         archetypes=["disturbed_farm", "disturbed_farm", "massacre_site"],
         wall=(["DEER_TROPHY_CLEAN"], ["DEER_TROPHY_BLOODIED"]), wall_requires="place:wall",
         floor=(["CART_WHEEL_CLEAN", "BARREL_CLEAN"], ["CART_WHEEL_BLOODIED", "BARREL_BLOODIED"]),
         light=(["LANTERN_WORKING"], ["LANTERN_BROKEN"]),
         decal=(["MURAL_DECAL"], ["BLOODY_HANDPRINT_DECAL"]),
         utility=(["WATER_PUMP_CLEAN"], ["WATER_PUMP_BLOODIED"]),
         enemies=["FARM_FARMHAND", "FARM_CULLER", "FARM_PATRIARCH"]),

    dict(family="FARM_GRAIN_STORE", theme="farmer", width_class=288,
         ports={"SOUTH": port("corridor", 160, 224), "NORTH": port("corridor", 160, 224)},
         archetypes=["working_farm", "working_farm", "disturbed_farm"],
         wall=(["SHOTGUN_RACK_CLEAN"], ["SHOTGUN_RACK_BLOODIED"]), wall_requires="place:wall",
         floor=(["SACK_CLEAN", "PALLET_CLEAN"], ["SACK_BLOODIED", "PALLET_BLOODIED"]),
         light=(["LANTERN_WORKING"], ["LANTERN_BROKEN"]),
         decal=(["MURAL_DECAL"], ["BLOODY_HANDPRINT_DECAL"]),
         utility=None,
         enemies=["FARM_FARMHAND", "FARM_CULLER"]),

    dict(family="FARM_WORKSHOP", theme="farmer", width_class=256,
         ports={"SOUTH": port("corridor", 128, 192), "NORTH": port("corridor", 128, 192),
                "EAST": port("corridor", 96, 176)},
         archetypes=["working_farm", "working_farm", "disturbed_farm"],
         wall=(["SHOTGUN_RACK_CLEAN"], ["SHOTGUN_RACK_BLOODIED"]), wall_requires="place:wall",
         floor=(["TOOL_ROLL_CLEAN", "CRATE_CLEAN"], ["TOOL_ROLL_BLOODIED", "CRATE_BLOODIED"]),
         light=(["LANTERN_WORKING"], ["LANTERN_BROKEN"]),
         decal=(["MURAL_DECAL"], ["BLOODY_HANDPRINT_DECAL"]),
         utility=(["CHAIN_HOOKS_CLEAN"], ["CHAIN_HOOKS_BLOODIED"]),
         enemies=["FARM_FARMHAND", "FARM_CULLER"]),

    dict(family="SHIP_HANGAR", theme="alien", width_class=384,
         ports={"SOUTH": port("open", 256, 320), "NORTH": port("open", 256, 320),
                "EAST": port("corridor", 192, 256, door=PRESSURE_DOOR)},
         archetypes=["operational", "operational", "distressed"],
         wall=(["WARNING_BEACON_WORKING"], ["WARNING_BEACON_BROKEN"]), wall_requires="place:wall",
         floor=(["CARGO_CRATE_CLEAN", "HAZARD_DRUM_CLEAN"], ["CARGO_CRATE_GOOED", "HAZARD_DRUM_GOOED"]),
         light=(["LUMINAIRE_WORKING"], ["LUMINAIRE_FLICKERING_BROKEN"]),
         decal=(["WARNING_PLACARD_DECAL"], ["WALL_VENT_GOOED"]),
         utility=(["OXYGEN_TANK_CLEAN"], ["OXYGEN_TANK_GOOED"]),
         enemies=["SHIP_SPINDLE", "SHIP_ENVOY", "SHIP_MAW"]),

    dict(family="SHIP_BRIDGE", theme="alien", width_class=320,
         ports={"SOUTH": port("corridor", 192, 288), "NORTH": port("open", 256, 288)},
         archetypes=["clean_command", "clean_command", "operational"],
         wall=(["WARNING_BEACON_WORKING"], ["WARNING_BEACON_BROKEN"]), wall_requires="place:wall",
         floor=(["CABLE_REEL_CLEAN"], ["CABLE_REEL_GOOED"]),
         light=(["LUMINAIRE_WORKING"], ["LUMINAIRE_FLICKERING_BROKEN"]),
         decal=(["WARNING_PLACARD_DECAL"], ["WALL_VENT_GOOED"]),
         utility=(["HOLO_TERMINAL_CLEAN"], ["HOLO_TERMINAL_GOOED"]),
         enemies=["SHIP_SPINDLE", "SHIP_ENVOY", "SHIP_MAW"]),

    dict(family="SHIP_REACTOR_HALL", theme="alien", width_class=288,
         ports={"SOUTH": port("corridor", 192, 256), "NORTH": port("corridor", 192, 256),
                "WEST": port("corridor", 128, 224)},
         archetypes=["operational", "operational", "distressed"],
         wall=(["WALL_VENT_CLEAN"], ["WALL_VENT_GOOED"]), wall_requires="place:decal",
         floor=(["HAZARD_DRUM_CLEAN", "WASTE_BAG_CLEAN"], ["HAZARD_DRUM_GOOED", "WASTE_BAG_GOOED"]),
         light=(["LUMINAIRE_WORKING"], ["LUMINAIRE_FLICKERING_BROKEN"]),
         decal=(["DECK_GRATE_CLEAN"], ["DECK_GRATE_GOOED"]),
         utility=(["REACTOR_CONSOLE_CLEAN"], ["REACTOR_CONSOLE_GOOED"]),
         enemies=["SHIP_SPINDLE", "SHIP_ENVOY", "SHIP_MAW"]),

    dict(family="SHIP_CRYO_LAB", theme="alien", width_class=256,
         ports={"SOUTH": port("corridor", 128, 224), "NORTH": port("corridor", 128, 224)},
         archetypes=["operational", "operational", "overrun"],
         wall=(["WARNING_BEACON_WORKING"], ["WARNING_BEACON_BROKEN"]), wall_requires="place:wall",
         floor=(["SPECIMEN_CANISTER_CLEAN", "BIO_SAMPLE_CLEAN"], ["SPECIMEN_CANISTER_GOOED", "BIO_SAMPLE_GOOED"]),
         light=(["LUMINAIRE_WORKING"], ["LUMINAIRE_FLICKERING_BROKEN"]),
         decal=(["WARNING_PLACARD_DECAL"], ["WALL_VENT_GOOED"]),
         utility=(["CRYO_POD_INTACT"], ["CRYO_POD_BREACHED_FROM_INSIDE"]),
         enemies=["SHIP_SPINDLE", "SHIP_ENVOY"]),

    dict(family="SHIP_MAINTENANCE_BAY", theme="alien", width_class=224,
         ports={"SOUTH": port("corridor", 96, 176, floor=-24, stair_ok=True),
                "EAST": port("corridor", 96, 176, floor=-24, stair_ok=True)},
         archetypes=["distressed", "distressed", "overrun"],
         wall=(["WALL_VENT_CLEAN"], ["WALL_VENT_GOOED"]), wall_requires="place:decal",
         floor=(["CABLE_REEL_CLEAN", "WASTE_BAG_CLEAN"], ["CABLE_REEL_GOOED", "WASTE_BAG_GOOED"]),
         light=(["LUMINAIRE_WORKING"], ["LUMINAIRE_FLICKERING_BROKEN"]),
         decal=(["DECK_GRATE_CLEAN"], ["DECK_GRATE_GOOED"]),
         utility=(["MAINTENANCE_BENCH_CLEAN"], ["MAINTENANCE_BENCH_GOOED"]),
         enemies=["SHIP_SPINDLE", "SHIP_ENVOY"]),
]

START_CLUSTERS = [
    dict(family="FARM_START", theme="farmer", width_class=256,
         ports={"NORTH": port("corridor", 128, 224), "SOUTH": port("corridor", 128, 224)},
         archetype="working_farm"),
    dict(family="SHIP_START", theme="alien", width_class=256,
         ports={"NORTH": port("corridor", 192, 256), "SOUTH": port("corridor", 192, 256)},
         archetype="clean_command"),
]


def build_family_json(spec):
    variants = []
    letters = ["A1", "A2", "B1"]
    kinds = ["route", "route", "content"]
    for letter, kind, archetype in zip(letters, kinds, spec["archetypes"]):
        use_stained = (kind == "content")
        # Only WALL + FLOOR vary clean/stained between route and content variants.
        # LIGHT/DECAL/UTILITY stay on their clean index always. This keeps every
        # content variant's own stained-tag count low enough to fit its room
        # archetype's budget by construction (checked by hand against
        # room_archetype_budgets.json for all 10 families before this was
        # adopted) rather than relying on enforce_budget()'s swap-to-clean
        # fallback, which has nothing to fall back to when an anchor's
        # candidate list is stained-only.
        wall_pool = spec["wall"][1 if use_stained else 0]
        anchors = make_anchors(
            wall_candidates=wall_pool, wall_requires=spec["wall_requires"],
            floor_candidates=spec["floor"][1 if use_stained else 0],
            light_candidates=spec["light"][0],
            decal_candidates=spec["decal"][0],
            enemy_pool=spec["enemies"], room_width_class=spec["width_class"],
            utility_candidates=(spec["utility"][0] if spec["utility"] else None),
        )
        variants.append({
            "id": f"{spec['family']}_{letter}",
            "variant_type": kind,
            "room_archetype": archetype,
            "ports": spec["ports"],
            "route_spine": make_route_spine(spec["ports"], letter),
            "anchors": anchors,
        })
    return {
        "family": spec["family"], "theme": spec["theme"], "rarity": 1.0,
        "room_width_class": spec["width_class"], "variants": variants,
    }


def build_start_json(spec):
    spine = [{"id": "enter", "pos": [192, 192], "type": "room"}]
    for i, p in enumerate(spec["ports"].keys()):
        spine.append({"id": f"exit_{i}", "pos": list(PORT_POS[p]), "type": "room", "port": p})
    return {
        "family": spec["family"], "theme": spec["theme"], "rarity": 1.0,
        "room_width_class": spec["width_class"], "is_start": True,
        "variants": [{
            "id": f"{spec['family']}_A1", "variant_type": "route",
            "room_archetype": spec["archetype"], "ports": spec["ports"],
            "route_spine": spine,
            "anchors": {},
        }],
    }


def main():
    os.makedirs(OUT_CLUSTERS, exist_ok=True)
    os.makedirs(OUT_MANIFESTS, exist_ok=True)

    with open(os.path.join(OUT_MANIFESTS, "tag_vocabulary.json"), "w") as f:
        json.dump(TAG_VOCABULARY, f, indent=2)
    with open(os.path.join(OUT_MANIFESTS, "misc_asset_tags.json"), "w") as f:
        json.dump({"assets": MISC_ASSETS}, f, indent=2)
    with open(os.path.join(OUT_CLUSTERS, "room_archetype_budgets.json"), "w") as f:
        json.dump(ROOM_ARCHETYPE_BUDGETS, f, indent=2)
    with open(os.path.join(OUT_CLUSTERS, "seal_clusters.json"), "w") as f:
        json.dump({"seals": SEAL_CLUSTERS}, f, indent=2)
    with open(os.path.join(OUT_CLUSTERS, "enemy_min_width.json"), "w") as f:
        json.dump(ENEMY_MIN_WIDTH, f, indent=2)
    with open(os.path.join(OUT_MANIFESTS, "texture_ids.json"), "w") as f:
        json.dump(TEXTURE_IDS, f, indent=2)

    n_family_files = 0
    for spec in FAMILIES:
        data = build_family_json(spec)
        with open(os.path.join(OUT_CLUSTERS, f"{spec['family']}.json"), "w") as f:
            json.dump(data, f, indent=2)
        n_family_files += 1

    n_start = 0
    for spec in START_CLUSTERS:
        data = build_start_json(spec)
        with open(os.path.join(OUT_CLUSTERS, f"{spec['family']}.json"), "w") as f:
            json.dump(data, f, indent=2)
        n_start += 1

    total_variants = sum(len(build_family_json(s)["variants"]) for s in FAMILIES) + n_start + len(SEAL_CLUSTERS)
    print(f"Wrote {n_family_files} family files ({n_family_files*3} variants), "
          f"{n_start} start clusters, {len(SEAL_CLUSTERS)} seal clusters.")
    print(f"Total catalog size: {total_variants} (target ~36)")
    print(f"Tag vocabulary: {sum(len(v) for v in TAG_VOCABULARY.values())} tags across {len(TAG_VOCABULARY)} categories")
    print(f"Misc asset registry: {len(MISC_ASSETS)} tagged asset entries")


if __name__ == "__main__":
    main()
