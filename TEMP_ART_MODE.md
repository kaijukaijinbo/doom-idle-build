# DOOM IDLE — Temp Art Mode Specification (Deliverable G)

**Status:** accepted and in production. This formalizes the pivot's G.1–G.7 with the
concrete IDs, paths, and naming this project actually uses, so the generator scripts
and the validator agree on the same contract.

## Why this exists

Prove the assembler, validator, atlas builder, and engine work end-to-end before the
128 final creature PNGs exist. Temp art is a functional, loudly-marked, file-isolated
stand-in — never a silent fallback, never mixed with final art. See rationale in
ART_BIBLE.md's companion discussion; restated briefly: the master brief's anti-placeholder
rule targets *silent* degradation, and temp art is the opposite of silent (manifest-
flagged, on-screen-watermarked, directory-isolated, flag-gated).

## Sprite-set ID scheme (resolves "which asset IDs" for G.6)

Enemy/weapon-layer sprite sets, each 8 views × 2 frames = 16 PNGs:

| Sprite set ID | Role | Count |
|---|---|---|
| `FARM_FARMHAND` | enemy body | 16 |
| `FARM_PATRIARCH` | enemy body | 16 |
| `FARM_CULLER` | enemy body (gun baked in) | 16 |
| `SHIP_SPINDLE` | enemy body | 16 |
| `SHIP_MAW_BODY` | enemy body | 16 |
| `SHIP_MAW_HAMMER` | weapon layer (Maw) | 16 |
| `SHIP_MAW_MACE` | weapon layer (Maw) | 16 |
| `SHIP_ENVOY` | enemy body (gun baked in) | 16 |

**Total: 128**, matching ART_BIBLE §2's corrected count.

First-person weapon overlays, 3 frames each (idle, swayA, swayB), 192×120 canvas:

| Weapon ID | Count |
|---|---|
| `FARM_RABBIT_FIREARM` | 3 |
| `SHIP_XENO_CARBINE` | 3 |

**Total: 6.**

File naming (unchanged from ART_BIBLE §4): `{set_id}_v{01-08}_f{1-2}.png` for enemy
sets, `{weapon_id}_f{idle|swayA|swayB}.png` for weapon overlays.

## G.1 — what temp art is (as specified, with one addition)

Flat-color silhouette, single interior contour line, 4-color palette
(`#FF00FF` body / `#00FFFF` weapon / `#FFFF00` prop/decal / `#000000` contour+text),
ID label in 5×7 bitmap font in rows 244–252 (below foot baseline), full dimensional
and frame-count parity with final art.

**Addition this project needs:** per-view silhouette must vary by at least width, so
that 8-view selection is actually testable (loading the same rectangle 8 times would
let a view-selection bug pass silently). Rule: front/back views render at full width;
3/4 views at 85% width; profile views at 60% width. This is a mechanical stand-in for
"silhouettes look different by rotation," not an attempt at anatomy.

## G.2–G.5 — as specified

Not an attempt at quality; not a replacement; not a fallback; not a preview. Isolated
to `assets/_temp/` mirroring `assets/`. Every manifest entry carries `"temp": true` or
`"temp": false`; missing field is a validator error. Build-mode switch via
`--art=temp` / `--art=final` (engine) and `Launch.vbs` / `Launch.vbs temp` (launcher,
built when deliverable F is reached). Swap path is a pure file-drop + manifest-flag
flip, proven by acceptance test 22.l once F exists.

## G.6 — generator scripts, status

| Script | Produces | Status |
|---|---|---|
| `tools/gen_temp_enemies.py` | 128 enemy/weapon-layer PNGs | **done, run this turn** |
| `tools/gen_temp_weapons.py` | 6 weapon-overlay PNGs | **done, run this turn** |
| `tools/validate_assets.py` | validator (deliverable A, reused here) | **done, run this turn** |
| `tools/gen_temp_props.py` | misc props, CLEAN/STAINED pairs | **blocked on B** (needs the cluster catalog's prop ID list) |
| `tools/gen_temp_textures.py` | wall/floor/ceiling textures | **blocked on B** |
| `tools/gen_temp_decals.py` | decals | **blocked on B** |
| `tools/gen_temp_fonts.py` | English bitmap font (real, final, `temp:false`) | pending — part of deliverable D |
| `tools/gen_temp_glyphs.py` | alien glyph atlas (real, final, `temp:false`) | pending — part of deliverable D |

The font/glyph scripts are correctly specified as producing *final*, not temp, output
(G.6's own text says so) — they're grouped with deliverable D, not G, in the work queue
for that reason, and are not blocked on anything.

## G.7 — why this doesn't violate the no-placeholder rule

As argued in the pivot request: the master brief's rule targets silent, unmarked
substitution. Temp art is declared in the manifest, watermarked on screen, isolated to
its own directory tree, and requires an explicit flag to load at all — on every axis
that matters, it's the opposite of what the rule prohibits. Accepted without
modification.
