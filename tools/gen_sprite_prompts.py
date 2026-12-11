#!/usr/bin/env python3
"""
gen_sprite_prompts.py — generates the 128 per-frame generative prompts
(deliverable E): one per view x frame x sprite-set (8 sets x 8 views x
2 frames), suitable for an image-gen pixel-art tool (Retro Diffusion,
PixelLab, etc.) or a human artist. Pulls pose notes, silhouette breaks,
palette anchors and reject criteria from the same source data already
authored in sprite_production_specs.md / ART_BIBLE.md — not reinvented.

Output:
  art_source/sprite_generation_prompts.json  — all 128, machine-usable
  art_source/sprite_generation_prompts_sample.md — a few for human review
"""
import os
import json
import sys

VIEWS = [
    ("v01", "FRONT", 0), ("v02", "FRONT-RIGHT-3/4", 45), ("v03", "RIGHT-PROFILE", 90),
    ("v04", "BACK-RIGHT-3/4", 135), ("v05", "BACK", 180), ("v06", "BACK-LEFT-3/4", 225),
    ("v07", "LEFT-PROFILE", 270), ("v08", "FRONT-LEFT-3/4", 315),
]
FRAMES = ["f1", "f2"]

ANTI_BLOB = ("0-1 concave silhouette indentations; a single smooth continuous outline (blob failure); "
             "soft anti-aliasing or true gradients instead of ordered dithering/stepped bands; "
             "more than 48 opaque colors in this one frame; feet/base not planted exactly on row 240; "
             "fewer than 3 silhouette-breaking features visible in this specific view where the spec calls for them")

LIGHTING = ("Single key light from the camera's upper-left/front-left, weak rim light from the camera's "
            "upper-right. Camera-attached: lighting does not rotate with the character between views.")

REF_NOTE = ("Uploaded references exist for this enemy (see ART_BIBLE.md section 16): composition/silhouette "
            "calibration only. Never trace, color-pick, or reproduce pixel-for-pixel. The anatomy description "
            "here is authoritative wherever a reference and this text diverge.")

ENEMIES = {
    "FARM_FARMHAND": {
        "subject": ("A young farm worker transforming into a werewolf: denim overalls with one strap torn and "
                    "hanging, plaid shirt mostly intact underneath, long forearms reaching past the knees, "
                    "digitigrade legs (human thighs, wolf shins, long clawed feet, one work boot burst open), "
                    "a human jawline with a short pushed-forward muzzle, pointed tufted ears, human-shaped amber "
                    "eyes, visible claws plus a dewclaw on each hand, a short newly-grown tail. Still more human "
                    "than wolf — that is the horror."),
        "weapon": "none — claws and teeth only",
        "palette": ["#2B3A4A (denim dark)", "#445A70 (denim mid)", "#D9B38C (skin pale)",
                    "#A87F5E (skin shadow)", "#4A3B28 (fur)", "#F2A33B (amber eyes)"],
        "reject_if": ("face unreadable in the FRONT or 3/4 views where it should be readable; feet not on row 240"),
        "frame2_delta": "ear tips flick ~2px, tail tip sways ~2-3px, claws flex ~2px at the fingertips",
        "views": {
            "v01": ("Human/wolf hybrid face fully readable — the unsettling centerpiece. Hunched shoulders, "
                    "torn bib flap, one strap hanging, both long forearms hanging past knee level, pale skin at "
                    "face/hands fading to fur at jaw/forearms.",
                    ["torn bib flap", "hanging overall strap", "tufted pointed ears", "long clawed forearms"]),
            "v02": ("Face still readable (required). Hanging strap visible on the far shoulder. Tail just "
                    "beginning to peek past the near hip.",
                    ["hanging overall strap", "tufted ears", "tail"]),
            "v03": ("Jaw-to-muzzle transition in profile. Forearm length past the knee is the clearest read here. "
                    "Clawed foot and tail trailing visible.",
                    ["long clawed forearm", "clawed foot", "tail"]),
            "v04": ("Hanging strap and tail become the dominant read. Plaid shirt visible at the shoulder gap.",
                    ["hanging overall strap", "tail", "torn bib flap"]),
            "v05": ("Loose strap and short tail are the required back-view breaks. Hunched upper back, torn bib "
                    "flap visible at the side.",
                    ["hanging overall strap", "tail"]),
            "v06": ("Mirrors v04. Strap/tail visible; tufted ear silhouette breaks the head edge.",
                    ["hanging overall strap", "tail", "tufted ears"]),
            "v07": ("Mirrors v03 on the opposite side.",
                    ["long clawed forearm", "clawed foot", "tail"]),
            "v08": ("Mirrors v02 — face still readable, bib flap visible on the near side.",
                    ["torn bib flap", "tufted ears"]),
        },
    },
    "FARM_PATRIARCH": {
        "subject": ("A fully-transformed werewolf, huge and hunched, rearing on two legs but built to run on "
                    "four: massive shoulders and chest tapering to narrower hips, a thick neck, a heavy mane "
                    "breaking the silhouette in spikes, a long snout with a heavy brow and oversized jaws, "
                    "thick digitigrade legs, long heavy knuckle-walking front arms, a short thick tail. Strips "
                    "of torn flannel around the shoulders, a leather belt with a rusted buckle, a rusted chain "
                    "tangled in the mane, and a wedding band on one claw — the one human trace left."),
        "weapon": "none — jaws and claws only",
        "palette": ["#0B0A08 (fur dark)", "#1C1814 (fur shadow)", "#D4AC5C (mane highlight)",
                    "#E8DCC0 (muzzle/chest)", "#6B3A1F (chain)", "#8E1F1F (eyes + one wound)"],
        "reject_if": "wedding band missing from a view where the spec requires it visible; mane reads as a smooth cap with no spikes",
        "frame2_delta": "mane rises ~3px with breath, head sways ~2px low, ground-claws flex ~2px",
        "views": {
            "v01": ("Snarling face, mane spikes breaking the head/shoulder line, wedding band visible on the "
                    "forward claw, torn flannel on the shoulders, chain partly visible in the mane.",
                    ["mane spikes", "wedding band", "torn flannel", "chain"]),
            "v02": ("Wedding band still visible (required). Mane spikes read clearly. Near arm forward in a "
                    "knuckle-walk lean.",
                    ["mane spikes", "wedding band", "knuckle-walk arm"]),
            "v03": ("Full quadruped profile, deep chest, chain swinging free of the mane, tail trailing.",
                    ["mane spikes", "hanging chain", "tail"]),
            "v04": ("Hunched back emphasized, chain visible hanging from the mane into frame, tail visible.",
                    ["hanging chain", "tail", "mane spikes"]),
            "v05": ("Hunched spine, tail, and full chain drape — the dominant required read for this view.",
                    ["hanging chain", "tail", "mane spikes"]),
            "v06": ("Mirrors v04.", ["hanging chain", "tail"]),
            "v07": ("Mirrors v03.", ["hanging chain", "tail"]),
            "v08": ("Wedding band visible again; mane spikes read clearly.", ["mane spikes", "wedding band"]),
        },
    },
    "FARM_CULLER": {
        "subject": ("A crazed middle-aged farmer, fully human (that is the point — he is what the player could "
                    "become): blood-soaked ripped denim overalls, torn plaid shirt, wild grey hair, blood on his "
                    "face, one work boot and one bare/mismatched foot, a dead rabbit hanging from his belt — the "
                    "visual pun to the player's rabbit gun. A side-by-side break-action coach gun with exposed "
                    "rabbit-ear hammers, a cracked walnut stock wrapped in friction tape, blued barrels with a "
                    "visible seam, a small brass bead front sight, a tiny carved rabbit on the stock, held "
                    "diagonally across the body in both hands."),
        "weapon": "coach gun BAKED INTO the body frames (see Weapon Attachment Rule) — never a separate sprite",
        "palette": ["#2B3A4A+#5C1414 (blood-soaked denim)", "#9BAAB8 (grey hair)", "#0B0A08 (gunmetal)",
                    "#5C4330 (walnut stock)", "#B88A3A (brass sight)"],
        "reject_if": ("gun not held diagonally; dead rabbit absent from 5+ of the 8 views; a separate shotgun "
                      "sprite exists for this enemy (violates the Weapon Attachment Rule — the gun must be baked "
                      "into every body frame)"),
        "frame2_delta": ("NOT a generic extremity delta — frame 1 shows the coach gun's action closed, frame 2 "
                         "shows it ticked open a few degrees with the exposed hammers tilted back ~2-4px. "
                         "Nothing else about the pose changes."),
        "views": {
            "v01": ("Crazed, blood-marked face. Coach gun held diagonally across the body, both hands. Dead "
                    "rabbit visible hanging at the belt.", ["diagonal shotgun", "dead rabbit", "wild hair"]),
            "v02": ("Diagonal gun read continues. Rabbit visible. Wild hair breaks the head silhouette.",
                    ["diagonal shotgun", "dead rabbit", "wild hair"]),
            "v03": ("Full barrel profile — length, brass bead sight, barrel seam all readable. Rabbit visible "
                    "at the hip.", ["shotgun barrel profile", "dead rabbit"]),
            "v04": ("Barrel pokes out to one side past the body. Rabbit visible from behind. Torn strap "
                    "visible.", ["barrel protruding", "dead rabbit", "torn strap"]),
            "v05": ("Overalls back, dead rabbit still visible, barrel poking out to the side.",
                    ["dead rabbit", "barrel protruding"]),
            "v06": ("Mirrors v04.", ["barrel protruding", "dead rabbit"]),
            "v07": ("Mirrors v03.", ["shotgun barrel profile", "dead rabbit"]),
            "v08": ("Mirrors v02.", ["diagonal shotgun", "dead rabbit", "wild hair"]),
        },
    },
    "SHIP_SPINDLE": {
        "subject": ("A spindly, low, non-humanoid alien: a thin horizontal central thorax, a small head at the "
                    "front with a cluster of cyan eyes and small mandibles, a bulbous egg sac at the rear (this "
                    "is the 'tail' for silhouette purposes), six to eight long thin legs with three visible "
                    "joints each ending in sharp points, wet jade/teal mottled skin, no fur, no hair, no "
                    "clothes. Not intelligent — pure feral biology."),
        "weapon": "none — legs and mandibles only",
        "palette": ["#1F4A40 (body dark)", "#3C8A74 (body mid)", "#7FD9B8 (body highlight/bioluminescence)",
                    "#4FE6F2 (eye cluster)", "#E8EDE8 (mandible/leg tips)"],
        "reject_if": ("the profile view does not clearly distinguish the head end from the egg-sac end; legs "
                      "form one smooth radial blob with no joint breaks; the silhouette looks the same or "
                      "mirrored across most of the 8 views — THIS ENEMY IS THE HIGHEST RISK OF RADIAL-SYMMETRY "
                      "FAILURE, check it explicitly"),
        "frame2_delta": ("legs shift OUT OF RHYTHM, not in unison — offset 2 adjacent leg-tips by ~2-4px "
                         "asymmetrically; egg sac pulses size by ~2px"),
        "views": {
            "v01": ("Cyan eye cluster + mandibles dominate. Legs radiate but joint angles must differ enough to "
                    "avoid a radial/symmetric read. Egg sac just visible bulging behind.",
                    ["radiating leg joints", "mandibles", "eye cluster"]),
            "v02": ("Eye cluster still partly visible. Near-side leg joints readable. Sac starting to emerge "
                    "on the far side.", ["leg joints", "eye cluster"]),
            "v03": ("KEY PROOF VIEW: head narrow at front, body thickens rearward into the egg sac — head and "
                    "sac must read as visibly different masses, not a symmetric capsule. Full leg-joint "
                    "profile.", ["head-to-sac transition", "leg joints"]),
            "v04": ("Egg sac dominant. Mandibles no longer visible. Leg attachment to the thorax underside "
                    "visible.", ["egg sac", "leg attachment"]),
            "v05": ("Egg sac is the entire read — no head features at all here, by design. Bioluminescent "
                    "spots visible on the sac.", ["egg sac", "bioluminescent spots"]),
            "v06": ("Mirrors v04.", ["egg sac", "leg attachment"]),
            "v07": ("Mirrors v03.", ["head-to-sac transition", "leg joints"]),
            "v08": ("Mirrors v02.", ["leg joints", "eye cluster"]),
        },
    },
    "SHIP_MAW_BODY": {
        "subject": ("A squat, wide, heavily armored alien: a barrel-shaped torso, short thick legs, heavy arms "
                    "with oversized forearms, a head dominated by an enormous lower jaw that unhinges sideways "
                    "(a wide split silhouette from the front), small eyes above the jaw, spike armor plates on "
                    "the shoulders/upper back/forearms, dark mottled grey-green skin under the armor. Slow but "
                    "lethal in one hit."),
        "weapon": ("body only — the weapon (hammer or mace) is a SEPARATE layered sprite per the Weapon "
                   "Attachment Rule; this prompt is for the body layer alone, with a two-handed grip pose left "
                   "open for the weapon layer to register against via its composite anchor"),
        "palette": ["#333A2E (skin dark)", "#5A6650 (skin mid)", "#4A5560 (armor)",
                    "#9FB0BC (armor highlight)", "#FF9A3C (hazard accent, small)", "#0A1420 (contour)"],
        "reject_if": "jaw does not read as unhinged/split in the FRONT view; fewer than 3 silhouette breaks",
        "frame2_delta": "jaw opens/closes ~2-3px at the tip, shoulders roll ~2px",
        "views": {
            "v01": ("Jaw unhinged, wide split silhouette. Shoulder spike armor flanks the head. Both hands "
                    "posed in a two-handed grip, forward.", ["unhinged jaw", "shoulder spikes", "forearm spikes"]),
            "v02": ("Jaw partially in profile. Forearm spike on the near arm prominent.",
                    ["unhinged jaw", "forearm spikes"]),
            "v03": ("Full jaw-hinge profile readable.", ["unhinged jaw", "shoulder spikes"]),
            "v04": ("Back spike armor entering view. Hands held low (two-handed grip continues below frame of "
                    "reference for the weapon layer).", ["back spike armor"]),
            "v05": ("Back spike armor (upper back) dominant.", ["back spike armor"]),
            "v06": ("Mirrors v04.", ["back spike armor"]),
            "v07": ("Mirrors v03.", ["unhinged jaw", "shoulder spikes"]),
            "v08": ("Mirrors v02.", ["unhinged jaw", "forearm spikes"]),
        },
    },
    "SHIP_MAW_HAMMER": {
        "subject": ("A two-handed block-headed maul: dark ship-metal haft and head, a cyan glowing core set "
                    "into the head, small spikes on the back of the head. This is a WEAPON-LAYER sprite only — "
                    "no creature body, transparent everywhere except the weapon itself — meant to be composited "
                    "onto the Maw body layer at a shared grip anchor point."),
        "weapon": "n/a — this IS the weapon layer",
        "palette": ["#2B333B (metal)", "#4FE6F2 (glow core)", "#B6FBFF (glow highlight)", "#0A1420 (contour)"],
        "reject_if": ("differs from the matching mace frame in anything but head shape and glow color — haft, "
                      "grip position, and swing pose must be pixel-identical between hammer and mace for the "
                      "same view/frame; weapon head not clearly visible (it must be, in >=6 of the 8 views)"),
        "frame2_delta": ("the delta is applied to the shared grip position; because the weapon is rigid, the "
                         "head moves with it; this motion is identical between hammer and mace"),
        "views": {v: ("Weapon held forward/visible per the matching body-layer pose for this view; head shape "
                      "is a block with a cyan glow core.", ["weapon head", "glow core"]) for v, _, _ in VIEWS},
    },
    "SHIP_MAW_MACE": {
        "subject": ("A two-handed RIGID mace (no chain): a straight haft matching the hammer's exactly, a short "
                    "spiked ball head, orange glowing spikes. WEAPON-LAYER sprite only — same haft, same grip, "
                    "same swing pose as SHIP_MAW_HAMMER in every view/frame; only head shape (ball vs block) and "
                    "glow color (orange vs cyan) differ."),
        "weapon": "n/a — this IS the weapon layer",
        "palette": ["#2B333B (metal, same haft as hammer)", "#FF9A3C (glow spikes)", "#FFC98A (glow highlight)",
                    "#0A1420 (contour)"],
        "reject_if": ("has a chain (it must be rigid); differs from the matching hammer frame in anything but "
                      "head shape and glow color; weapon head not clearly visible in >=6 of the 8 views"),
        "frame2_delta": "identical motion to the hammer's frame 2 — same grip delta, rigid head moves with it",
        "views": {v: ("Weapon held forward/visible per the matching body-layer pose for this view; head shape "
                      "is a short spiked ball with an orange glow.", ["weapon head", "glow spikes"]) for v, _, _ in VIEWS},
    },
    "SHIP_ENVOY": {
        "subject": ("A tall, thin, upright alien in layered ceremonial clothing: an elongated smooth pale skull, "
                    "high brow, small dark eyes, long fingers, thin elegant digitigrade legs, pale blue-grey "
                    "porcelain skin. A long structured coat (dark navy/charcoal, ivory/cyan trim), a high "
                    "collar, an ASYMMETRIC shoulder cape hanging from the LEFT shoulder (locked default — the "
                    "one break that must survive every view), a belt holster, a small chest insignia, a sleek "
                    "curved alien handgun with a cyan energy cell held relaxed in one hand, pointed downward."),
        "weapon": "handgun BAKED INTO the body frames (see Weapon Attachment Rule) — never a separate sprite",
        "palette": ["#B9C4CC (skin)", "#7E8E98 (skin shadow)", "#0A1420 (coat)", "#16202A (coat shadow)",
                    "#E8EDE8 (trim)", "#4FE6F2 (insignia/energy cell)", "#FF9A3C (holster accent, small)"],
        "reject_if": ("cape reads as symmetric from any angle; the two profile views (v03/v07) are mirror "
                      "images of each other instead of showing different shoulders; handgun exists as a "
                      "separate sprite (violates the Weapon Attachment Rule)"),
        "frame2_delta": "coat hem shifts ~2-3px, head turns ~2px, handgun hand flexes ~2px at the fingers",
        "views": {
            "v01": ("Elongated skull, high collar, handgun held low in one hand, chest insignia visible, cape "
                    "peeking past the left shoulder.", ["asymmetric cape", "high collar", "handgun"]),
            "v02": ("Cape visible, coat tail starting to show, handgun hand visible.",
                    ["asymmetric cape", "coat tail"]),
            "v03": ("Skull profile, coat tail length visible, cape prominent on this side (left shoulder "
                    "faces camera).", ["asymmetric cape", "coat tail", "elongated skull"]),
            "v04": ("Coat tails dominant, cape clearly asymmetric against the back silhouette.",
                    ["asymmetric cape", "coat tails"]),
            "v05": ("No face, no collar-front read — coat tails + asymmetric cape carry the entire view. Cape "
                    "must still break the silhouette off-center.", ["asymmetric cape", "coat tails"]),
            "v06": ("Mirrors v04.", ["asymmetric cape", "coat tails"]),
            "v07": ("THE OPPOSITE PROFILE FROM v03 — shows the bare shoulder where v03 showed the cape. This "
                    "asymmetry between v03 and v07 is the intended proof the cape is real, not mirrored art.",
                    ["bare shoulder (no cape)", "elongated skull"]),
            "v08": ("Mirrors v02.", ["asymmetric cape", "coat tail"]),
        },
    },
}


def build_prompt(set_id, data, view_code, view_name, angle, frame):
    pose, breaks = data["views"][view_code]
    frame_note = ("idle primary pose" if frame == "f1" else
                  f"idle secondary — {data['frame2_delta']}")
    prompt = (
        f"256x256 canvas, transparent RGBA background, feet/base planted exactly on row 240. "
        f"View: {view_name} ({angle} degrees clockwise from front, camera fixed, enemy rotates). "
        f"Frame: {frame} ({frame_note}). "
        f"Subject: {data['subject']} "
        f"Weapon: {data['weapon']}. "
        f"Pose for this view: {pose} "
        f"Silhouette-breaking features to emphasize in the outline itself (need 3 or more visible where the "
        f"spec calls for them): {', '.join(breaks)}. "
        f"Shade internal contours wherever overlapping anatomical masses meet (skull/jaw, shoulder/torso, "
        f"pelvis/thigh, armor plate edges) — never a single smooth outline around the whole body. "
        f"Palette (32-48 opaque colors max this frame, ordered dithering or stepped bands only, no soft "
        f"anti-aliasing, no true gradients): {'; '.join(data['palette'])}. "
        f"{LIGHTING} {REF_NOTE}"
    )
    negative = f"{data['reject_if']}; {ANTI_BLOB}."
    return prompt, negative


def main(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    entries = []
    for set_id, data in ENEMIES.items():
        for view_code, view_name, angle in VIEWS:
            for frame in FRAMES:
                prompt, negative = build_prompt(set_id, data, view_code, view_name, angle, frame)
                entries.append({
                    "id": f"{set_id}_{view_code}_{frame}",
                    "sprite_set_id": set_id, "view": view_code, "view_name": view_name,
                    "angle_deg": angle, "frame": frame,
                    "canvas": [256, 256], "foot_baseline_row": 240, "transparent_bg": True,
                    "prompt": prompt, "negative_prompt": negative,
                })

    json_path = os.path.join(out_dir, "sprite_generation_prompts.json")
    with open(json_path, "w") as f:
        json.dump({"prompts": entries}, f, indent=2)

    sample_ids = ["FARM_FARMHAND_v01_f1", "FARM_FARMHAND_v05_f2", "SHIP_SPINDLE_v03_f1",
                  "SHIP_MAW_HAMMER_v01_f1", "SHIP_MAW_MACE_v01_f1", "SHIP_ENVOY_v07_f1",
                  "FARM_CULLER_v01_f2"]
    by_id = {e["id"]: e for e in entries}
    lines = ["# Sprite Generation Prompts — sample (7 of 128)",
             "",
             "Full set: `sprite_generation_prompts.json`. Format suitable for pasting into an "
             "image-gen pixel-art tool (Retro Diffusion, PixelLab) or handing to a human artist "
             "alongside ART_BIBLE.md.", ""]
    for sid in sample_ids:
        e = by_id[sid]
        lines += [f"## {e['id']}", "", "**Prompt:**", "", e["prompt"], "",
                  "**Reject / negative prompt:**", "", e["negative_prompt"], "", "---", ""]
    md_path = os.path.join(out_dir, "sprite_generation_prompts_sample.md")
    with open(md_path, "w") as f:
        f.write("\n".join(lines))

    print(f"Generated {len(entries)} prompts (expected 128)")
    print(f"Full JSON: {json_path}")
    print(f"Sample (7 of 128) for review: {md_path}")
    return len(entries), json_path, md_path


if __name__ == "__main__":
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "art_source"
    main(out_dir)
