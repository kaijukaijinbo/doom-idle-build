#!/usr/bin/env python3
"""
validate_assembly.py — validates an assembled map against the master brief's
12 checks (deliverable B). Takes the in-memory dict assemble.assemble()
returns, or a saved JSON file in the same shape.

Checks implemented (brief's numbering):
  1.  every opened port is connected or sealed
  2.  every connected_to reference points to a real room + real port
  3.  no route segment passes within clearance of a func:blocking anchor
  4.  every door on a CONNECTED port has well-formed door fields
  5.  every connected port pair with differing floor heights is stair_ok
      on at least one side, within STAIR_MAX_DELTA
  6.  every anchor has >=1 candidate after tag/eligibility filtering
  7.  every anchor actually RESOLVED to a non-None candidate (stricter
      than 6: catches budget-driven drops to None too)
  8.  no room exceeds its room_archetype's content budget
  9.  the whole assembly has >=2 turn_left and >=2 turn_right nodes
  10. the connectivity graph is one connected component, start has
      degree>=2, and the graph contains a cycle (tree-only would fail)
  11. no two connected rooms share a family
  12. no route segment passes within clearance of the ENEMY_01 anchor

Exit code 0 on pass, 1 on any failure.
"""
import sys
import json
import math
from cluster_model import load_catalog, STAIR_MAX_DELTA

CLEARANCE = 60.0  # local units; anchors sit in corners, route runs near center


def tags_of(asset_id, misc_assets):
    return set(misc_assets[asset_id]["tags"]) if asset_id in misc_assets else set()


def point_segment_distance(p, a, b):
    px, py = p
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    if dx == dy == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    cx, cy = ax + t * dx, ay + t * dy
    return math.hypot(px - cx, py - cy)


def route_min_distance_to_point(route_spine, point):
    best = math.inf
    for i in range(len(route_spine) - 1):
        a = tuple(route_spine[i]["pos"])
        b = tuple(route_spine[i + 1]["pos"])
        best = min(best, point_segment_distance(point, a, b))
    if len(route_spine) == 1:
        best = min(best, math.hypot(route_spine[0]["pos"][0] - point[0], route_spine[0]["pos"][1] - point[1]))
    return best


def validate(assembled):
    rooms = assembled["rooms"]
    start_id = assembled["start_id"]
    _, _, _, budgets, enemy_min_width, misc_assets, _ = load_catalog()
    errors = []

    # 1 & 2: every port connected or sealed; every connected_to reference valid
    for rid, room in rooms.items():
        for d, p in room["ports"].items():
            if p["connected_to"] is None and p["sealed"] is None:
                errors.append(f"[1] {rid}.{d}: neither connected nor sealed")
            if p["connected_to"] is not None:
                other_id = p["connected_to"]["room"]
                other_port = p["connected_to"]["port"]
                if other_id not in rooms:
                    errors.append(f"[2] {rid}.{d}: connected_to references nonexistent room {other_id}")
                elif other_port not in rooms[other_id]["ports"]:
                    errors.append(f"[2] {rid}.{d}: connected_to references nonexistent port {other_id}.{other_port}")
                elif rooms[other_id]["ports"][other_port]["connected_to"] != {"room": rid, "port": d}:
                    errors.append(f"[2] {rid}.{d}: connection not reciprocated by {other_id}.{other_port}")

    # 3 & 12: clearance between route and blocking/enemy anchors (same room's own space)
    for rid, room in rooms.items():
        spine = room["route_spine"]
        for anchor_name, chosen in room.get("anchors_resolved", {}).items():
            anchor_def = room["anchors"].get(anchor_name, {})
            pos = anchor_def.get("pos")
            if pos is None:
                continue
            if anchor_name == "ENEMY_01":
                if chosen is None:
                    continue
                d = route_min_distance_to_point(spine, pos)
                if d < CLEARANCE:
                    errors.append(f"[12] {rid}.{anchor_name} at {pos} is only {d:.1f} units from the route "
                                   f"(< {CLEARANCE})")
            else:
                if chosen is None or "func:blocking" not in tags_of(chosen, misc_assets):
                    continue
                d = route_min_distance_to_point(spine, pos)
                if d < CLEARANCE:
                    errors.append(f"[3] {rid}.{anchor_name} ({chosen}) at {pos} is only {d:.1f} units from the "
                                   f"route (< {CLEARANCE})")

    # 4: door validity on connected ports
    for rid, room in rooms.items():
        for d, p in room["ports"].items():
            if p.get("door") and p["connected_to"] is not None:
                door = p["door"]
                if not (isinstance(door.get("closed"), bool)
                        and isinstance(door.get("activation_radius"), (int, float)) and door["activation_radius"] > 0
                        and isinstance(door.get("hold_open_ticks"), (int, float)) and door["hold_open_ticks"] > 0):
                    errors.append(f"[4] {rid}.{d}: malformed door entity {door}")

    # 5: stair elevation consistency on connected ports
    for rid, room in rooms.items():
        for d, p in room["ports"].items():
            if p["connected_to"] is None:
                continue
            other = rooms[p["connected_to"]["room"]]["ports"][p["connected_to"]["port"]]
            delta = abs(p["floor"] - other["floor"])
            if delta != 0:
                if delta > STAIR_MAX_DELTA:
                    errors.append(f"[5] {rid}.{d}: floor delta {delta} exceeds STAIR_MAX_DELTA {STAIR_MAX_DELTA}")
                elif not (p.get("stair_ok") or other.get("stair_ok")):
                    errors.append(f"[5] {rid}.{d}: floor delta {delta} but neither side is stair_ok")

    # 6 & 7: anchor candidate resolution
    for rid, room in rooms.items():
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
                errors.append(f"[6] {rid}.{anchor_name}: 0 candidates after tag/eligibility filtering")
            resolved = room.get("anchors_resolved", {}).get(anchor_name, "MISSING")
            if resolved is None:
                errors.append(f"[7] {rid}.{anchor_name}: resolved to None (budget drop with no safe alternative)")
            elif resolved == "MISSING":
                errors.append(f"[7] {rid}.{anchor_name}: declared but never resolved")

    # 8: room archetype budgets
    for rid, room in rooms.items():
        archetype = room["room_archetype"]
        budget = budgets.get(archetype, {"goo": 999, "blood": 999, "dead_body": 999})
        counts = {"goo": 0, "blood": 0, "dead_body": 0}
        for anchor_name, chosen in room.get("anchors_resolved", {}).items():
            if anchor_name == "ENEMY_01" or chosen is None:
                continue
            tags = tags_of(chosen, misc_assets)
            for key in counts:
                if f"content:{key}" in tags:
                    counts[key] += 1
        for key in counts:
            if counts[key] > budget[key]:
                errors.append(f"[8] {rid} ({archetype}): {key} count {counts[key]} > budget {budget[key]}")

    # 9: turn variety across the whole assembly
    n_left = sum(1 for r in rooms.values() for n in r["route_spine"] if n["type"] == "turn_left")
    n_right = sum(1 for r in rooms.values() for n in r["route_spine"] if n["type"] == "turn_right")
    if n_left < 2 or n_right < 2:
        errors.append(f"[9] route has only {n_left} left turns and {n_right} right turns (need >=2 each)")

    # 10: connectivity — single component including start, start degree>=2, graph has a cycle
    adj = {rid: [] for rid in rooms}
    n_edges = 0
    for rid, room in rooms.items():
        for d, p in room["ports"].items():
            if p["connected_to"] is not None:
                other = p["connected_to"]["room"]
                adj[rid].append(other)
    for rid in rooms:
        n_edges += len(adj[rid])
    n_edges //= 2  # each undirected edge counted from both ends

    visited = set()
    stack = [start_id]
    while stack:
        node = stack.pop()
        if node in visited:
            continue
        visited.add(node)
        stack.extend(n for n in adj[node] if n not in visited)
    if len(visited) != len(rooms):
        errors.append(f"[10] graph not fully connected from start: reached {len(visited)}/{len(rooms)} rooms")
    start_degree = len(adj.get(start_id, []))
    if start_degree < 2:
        errors.append(f"[10] start room degree is {start_degree}, need >=2 for a loop through start")
    if n_edges < len(rooms):
        errors.append(f"[10] graph has {n_edges} edges for {len(rooms)} rooms — no cycle exists (pure tree)")

    # 11: no two connected rooms share a family
    for rid, room in rooms.items():
        for d, p in room["ports"].items():
            if p["connected_to"] is not None:
                other_id = p["connected_to"]["room"]
                if rooms[other_id]["family"] == room["family"] and other_id != rid:
                    errors.append(f"[11] {rid} and {other_id} are connected and share family {room['family']}")

    return errors


if __name__ == "__main__":
    path = sys.argv[1]
    with open(path) as f:
        assembled = json.load(f)
    errs = validate(assembled)
    if errs:
        print(f"VALIDATION FAILED — {len(errs)} error(s) for {path}:")
        for e in errs:
            print(f"  - {e}")
        sys.exit(1)
    else:
        print(f"VALIDATION PASSED — {path} ({len(assembled['rooms'])} rooms)")
        sys.exit(0)
