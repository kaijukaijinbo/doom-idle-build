#!/usr/bin/env python3
"""
assemble.py — deterministic seeded cluster assembler (deliverable B).

Extends the master brief's pseudocode (which grows a tree and never
explicitly closes it into a loop) with real loop-closure: when a frontier
port's target grid cell is already occupied by another room, and that room
has a matching open port facing back, they're connected directly instead of
sealed. This is what makes "the full patrol loop is connected end-to-end"
achievable at all — a pure tree can't satisfy that requirement.

Usage:
    python3 assemble.py <farmer|alien> <seed>        # prints a summary
    python3 assemble.py <farmer|alien> <seed> --save <path.json>
"""
import sys
import json
import random
from collections import deque
from cluster_model import (load_catalog, all_variants, OPPOSITE, DIR_OFFSET,
                            TARGET_ROOM_COUNT, floors_compatible)


def weighted_choice(items, weights, rng):
    total = sum(weights)
    if total <= 0:
        return rng.choice(items)
    r = rng.uniform(0, total)
    upto = 0.0
    for item, w in zip(items, weights):
        upto += w
        if upto >= r:
            return item
    return items[-1]


def pick_seal(seals, theme, rng):
    pool = [s for s in seals if s["theme"] == theme]
    weights = [s["rarity"] for s in pool]
    return weighted_choice(pool, weights, rng)["id"]


def tags_of(asset_id, misc_assets):
    return set(misc_assets[asset_id]["tags"]) if asset_id in misc_assets else set()


def resolve_anchors(room, misc_assets, enemy_min_width, rng, log):
    for anchor_name, anchor in room.get("anchors", {}).items():
        candidates = anchor.get("candidates", [])
        if anchor_name == "ENEMY_01":
            eligible = [c for c in candidates if enemy_min_width.get(c, 0) <= room["room_width_class"]]
        else:
            requires = set(anchor.get("requires_all", []))
            forbids = set(anchor.get("forbids", []))
            eligible = [c for c in candidates
                        if requires.issubset(tags_of(c, misc_assets)) and not (forbids & tags_of(c, misc_assets))]
        if not eligible:
            room["anchors_resolved"][anchor_name] = None
            log.append(f"ANCHOR EMPTY: {room['instance_id']}.{anchor_name} (0 candidates after tag filtering)")
            continue
        room["anchors_resolved"][anchor_name] = rng.choice(eligible)


def content_counts(room, misc_assets):
    counts = {"goo": 0, "blood": 0, "dead_body": 0}
    for anchor_name, chosen in room["anchors_resolved"].items():
        if anchor_name == "ENEMY_01" or chosen is None:
            continue
        tags = tags_of(chosen, misc_assets)
        for key in counts:
            if f"content:{key}" in tags:
                counts[key] += 1
    return counts


def enforce_budget(room, budgets, misc_assets, log):
    archetype = room["room_archetype"]
    budget = budgets.get(archetype, {"goo": 999, "blood": 999, "dead_body": 999})
    for _ in range(10):  # bounded; real convergence happens in 0-2 passes
        counts = content_counts(room, misc_assets)
        over = [k for k in ("goo", "blood", "dead_body") if counts[k] > budget[k]]
        if not over:
            return
        key = over[0]
        tag = f"content:{key}"
        swapped = False
        for anchor_name, chosen in list(room["anchors_resolved"].items()):
            if anchor_name == "ENEMY_01" or chosen is None:
                continue
            if tag in tags_of(chosen, misc_assets):
                anchor_def = room["anchors"][anchor_name]
                alt = [c for c in anchor_def.get("candidates", []) if tag not in tags_of(c, misc_assets)]
                if alt:
                    log.append(f"BUDGET SWAP: {room['instance_id']}.{anchor_name} {chosen} -> {alt[0]} (over {key})")
                    room["anchors_resolved"][anchor_name] = alt[0]
                else:
                    log.append(f"BUDGET DROP: {room['instance_id']}.{anchor_name} {chosen} -> None (no safe alt, over {key})")
                    room["anchors_resolved"][anchor_name] = None
                swapped = True
                break
        if not swapped:
            log.append(f"BUDGET UNRESOLVED: {room['instance_id']} stays over {key} budget "
                       f"({counts[key]} > {budget[key]})")
            return


def assemble(theme, seed):
    log = []
    families, starts, seals, budgets, enemy_min_width, misc_assets, _ = load_catalog()
    rng = random.Random(seed)
    variants_pool = [v for v in all_variants(families) if v[1] == theme]

    start_fam = starts[theme]
    start_variant = start_fam["variants"][0]
    rooms = {}
    grid = {}
    frontier = []
    recent_families = deque(maxlen=6)

    start_id = f"{start_variant['id']}#0"
    rooms[start_id] = {
        "instance_id": start_id, "family": start_fam["family"], "variant_id": start_variant["id"],
        "theme": theme, "grid_pos": (0, 0), "room_width_class": start_fam["room_width_class"],
        "room_archetype": start_variant["room_archetype"],
        "ports": {d: dict(p, connected_to=None, sealed=None) for d, p in start_variant["ports"].items()},
        "route_spine": start_variant["route_spine"], "anchors": start_variant.get("anchors", {}),
        "anchors_resolved": {}, "is_start": True,
    }
    grid[(0, 0)] = start_id
    for d in rooms[start_id]["ports"]:
        frontier.append((start_id, d))

    counter = 1
    while frontier and len(rooms) < TARGET_ROOM_COUNT:
        idx = rng.randrange(len(frontier))
        room_id, port_dir = frontier.pop(idx)
        room = rooms[room_id]
        if room["ports"][port_dir]["connected_to"] is not None or room["ports"][port_dir]["sealed"] is not None:
            continue

        gx, gy = room["grid_pos"]
        ox, oy = DIR_OFFSET[port_dir]
        target_cell = (gx + ox, gy + oy)
        needed_dir = OPPOSITE[port_dir]

        if target_cell in grid:
            r2_id = grid[target_cell]
            r2 = rooms[r2_id]
            r2_port = r2["ports"].get(needed_dir)
            if (r2_port is not None and r2_port["connected_to"] is None and r2_port["sealed"] is None
                    and floors_compatible(room["ports"][port_dir], r2_port)):
                room["ports"][port_dir]["connected_to"] = {"room": r2_id, "port": needed_dir}
                r2_port["connected_to"] = {"room": room_id, "port": port_dir}
                log.append(f"LOOP CLOSED: {room_id}.{port_dir} <-> {r2_id}.{needed_dir}")
                frontier[:] = [(rid, d) for (rid, d) in frontier if not (rid == r2_id and d == needed_dir)]
            else:
                seal_id = pick_seal(seals, theme, rng)
                room["ports"][port_dir]["sealed"] = seal_id
                log.append(f"SEALED (cell occupied, no compatible back-port): {room_id}.{port_dir} -> {seal_id}")
            continue

        candidates, weights = [], []
        for fam_name, fam_theme, width_class, variant, rarity in variants_pool:
            if fam_name == room["family"]:
                continue
            if needed_dir not in variant["ports"]:
                continue
            if not floors_compatible(room["ports"][port_dir], variant["ports"][needed_dir]):
                continue
            w = rarity
            if fam_name in recent_families:
                w *= 0.5
            if fam_name in list(recent_families)[-2:]:
                w *= 0.25
            candidates.append((fam_name, fam_theme, width_class, variant, rarity))
            weights.append(w)

        if not candidates:
            seal_id = pick_seal(seals, theme, rng)
            room["ports"][port_dir]["sealed"] = seal_id
            log.append(f"SEALED (no candidate for port): {room_id}.{port_dir} -> {seal_id}")
            continue

        fam_name, fam_theme, width_class, variant, rarity = weighted_choice(candidates, weights, rng)
        new_id = f"{variant['id']}#{counter}"
        counter += 1
        new_ports = {d: dict(p, connected_to=None, sealed=None) for d, p in variant["ports"].items()}
        new_ports[needed_dir]["connected_to"] = {"room": room_id, "port": port_dir}
        room["ports"][port_dir]["connected_to"] = {"room": new_id, "port": needed_dir}

        rooms[new_id] = {
            "instance_id": new_id, "family": fam_name, "variant_id": variant["id"], "theme": fam_theme,
            "grid_pos": target_cell, "room_width_class": width_class,
            "room_archetype": variant["room_archetype"], "ports": new_ports,
            "route_spine": variant["route_spine"], "anchors": variant.get("anchors", {}),
            "anchors_resolved": {},
        }
        grid[target_cell] = new_id
        recent_families.append(fam_name)
        log.append(f"PLACED {new_id} at {target_cell} via {room_id}.{port_dir}")
        for d in new_ports:
            if d != needed_dir:
                frontier.append((new_id, d))

    # --- Closing pass -----------------------------------------------------
    # The master brief's pseudocode grows a tree and never explicitly closes
    # it; a pure tree can't satisfy "the full patrol loop is connected
    # end-to-end (start -> return to start)". Rather than hope random grid
    # coincidence produces a loop, explicitly close one: first try to use
    # any of START's still-open ports (that's what gives the camera an
    # actual loop *through* start, not just a cycle somewhere else in the
    # graph); then do a general pass pairing up any other remaining open
    # ports. These are graph/gameplay shortcuts, not claims about Euclidean
    # adjacency — the engine (deliverable F) renders the transition as a
    # short connector, the way many level generators handle "loop back"
    # shortcuts that don't correspond to simple grid adjacency.
    def all_open_ports():
        return [(rid, d) for rid, r in rooms.items() for d, p in r["ports"].items()
                if p["connected_to"] is None and p["sealed"] is None]

    start_room = rooms[start_id]
    start_open = [d for d, p in start_room["ports"].items()
                  if p["connected_to"] is None and p["sealed"] is None]
    if start_open:
        start_dir = start_open[0]
        for rid, d in all_open_ports():
            if rid == start_id:
                continue
            other = rooms[rid]
            if other["family"] == start_room["family"]:
                continue
            if floors_compatible(start_room["ports"][start_dir], other["ports"][d]):
                start_room["ports"][start_dir]["connected_to"] = {"room": rid, "port": d}
                other["ports"][d]["connected_to"] = {"room": start_id, "port": start_dir}
                log.append(f"LOOP CLOSED (shortcut through start): {start_id}.{start_dir} <-> {rid}.{d}")
                break

    pending = all_open_ports()
    used = set()
    for i in range(len(pending)):
        rid1, d1 = pending[i]
        if (rid1, d1) in used:
            continue
        p1 = rooms[rid1]["ports"][d1]
        if p1["connected_to"] is not None or p1["sealed"] is not None:
            continue
        for j in range(i + 1, len(pending)):
            rid2, d2 = pending[j]
            if (rid2, d2) in used or rid2 == rid1:
                continue
            p2 = rooms[rid2]["ports"][d2]
            if p2["connected_to"] is not None or p2["sealed"] is not None:
                continue
            if rooms[rid1]["family"] == rooms[rid2]["family"]:
                continue
            if floors_compatible(p1, p2):
                p1["connected_to"] = {"room": rid2, "port": d2}
                p2["connected_to"] = {"room": rid1, "port": d1}
                log.append(f"LOOP CLOSED (shortcut): {rid1}.{d1} <-> {rid2}.{d2}")
                used.add((rid1, d1))
                used.add((rid2, d2))
                break

    for room_id, port_dir in all_open_ports():
        p = rooms[room_id]["ports"][port_dir]
        if p["connected_to"] is None and p["sealed"] is None:
            seal_id = pick_seal(seals, theme, rng)
            p["sealed"] = seal_id
            log.append(f"SEALED (closing-pass leftover): {room_id}.{port_dir} -> {seal_id}")

    for room in rooms.values():
        resolve_anchors(room, misc_assets, enemy_min_width, rng, log)
    for room in rooms.values():
        enforce_budget(room, budgets, misc_assets, log)

    return {"theme": theme, "seed": seed, "rooms": rooms, "log": log, "start_id": start_id}


def to_jsonable(assembled):
    rooms = {}
    for rid, r in assembled["rooms"].items():
        r2 = dict(r)
        r2["grid_pos"] = list(r["grid_pos"])
        rooms[rid] = r2
    return {"theme": assembled["theme"], "seed": assembled["seed"], "start_id": assembled["start_id"],
            "rooms": rooms, "log": assembled["log"]}


if __name__ == "__main__":
    theme = sys.argv[1]
    seed = int(sys.argv[2])
    result = assemble(theme, seed)
    print(f"theme={theme} seed={seed}: {len(result['rooms'])} rooms placed, {len(result['log'])} log lines")
    if "--save" in sys.argv:
        out_path = sys.argv[sys.argv.index("--save") + 1]
        with open(out_path, "w") as f:
            json.dump(to_jsonable(result), f, indent=2)
        print(f"saved -> {out_path}")
