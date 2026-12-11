# DOOM IDLE — Art Bible (v1.2)

**v1.2 changelog:** corrected §8's color count (21, not 19); added Maw
Composite Anchors to §2 (how the weapon layer registers onto the body layer);
added an explicit exception to §1's idle-frame-delta rule for the Culler's
action-tick. (Companion file `sprite_production_specs.md` separately picked
up its own v1.1 fixes — Maw delta wording, Envoy cape default, reference-check
lines, deliverables lines — see that file's own changelog.)

**v1.1 changelog:** fixed the enemy sprite total (128, not 96 — Maw's weapon
variants clarified); added an explicit Weapon Attachment Rule; corrected the
Starship Xeno base-midtone brightness (Pale Steel is the base, the darker
blues are shadow tints, not the base); added five previously-missing
deliverable sections (misc asset variants, alien glyph atlas, English bitmap
font, weapon overlay frames, contact sheet spec); pinned concrete idle-tick
numbers; fixed a theme-name typo; added a tagging summary; updated the
reference-image status per the user's clearance confirmation. The anti-blob
contract, rotation convention, and lighting convention are unchanged from v1.0.

**Status:** authoritative reference for all art production. Any sprite, prop,
texture or decal that contradicts this document is wrong, not this document.
Source: Master Instruction Document v2.0, Sections 4–5.

---

## 1. Hard technical contract (restated — never violate)

| Rule | Value |
|---|---|
| Render target | 320×200, nearest-neighbor scaled only |
| Enemy source canvas | 256×256 |
| Enemy display cell | 64×64 (4× downscale) |
| Enemy foot baseline | row 240 of 256 (every enemy, every view) |
| Views per enemy | 8 (clockwise from front, see §4) |
| Idle frames per view | 2 |
| Sprites per enemy | 16 (8×2) each for Farmhand, Patriarch, Culler, Spindle, Envoy. Maw = 16 body + 16 hammer + 16 mace = 48. **Project total: 128 enemy PNGs**, not 96 — see §2. |
| Weapon overlay canvas | 192×120, anchored at (64,80) in 320×200 space |
| Weapon overlay screen rule | upper 60% of screen (above y=80) stays clear |
| HUD portrait | 128×128 source → 32×32 display |
| Colors per sprite frame | 32–48 max |
| Colors per theme (total) | 256 max |
| Gradients | ordered dithering (Bayer 4×4) or stepped bands only — no AA, no noise dither |
| Idle-frame delta | ≤2–4 px at extremities only; silhouette/pivot/equipment identical. **Exception: the Culler's coach-gun action-tick (§2) is the only permitted idle-frame silhouette/equipment change.** |
| Idle timing | frame 1 = 30 ticks, frame 2 = 35 ticks (65 ticks ≈ 1.86s @ 35Hz) — identical across all six enemies so the pack breathes in sync |

---

## 2. Weapon Attachment Rule (new in v1.1 — resolves an ambiguity in the master brief)

The master brief describes the Culler's shotgun and the Envoy's handgun but never states
whether the weapon is baked into the enemy's body sprite or drawn as a separate layered
sprite. Resolved as follows, and binding on all production:

| Enemy | Weapon handling | PNG count |
|---|---|---|
| Farmhand | no weapon | 16 |
| Patriarch | no weapon | 16 |
| Culler | coach gun **baked into all 16 body frames** | 16 |
| Spindle | no weapon | 16 |
| Maw | body is shared; weapon is a **separate layered sprite**, because the same body pairs with two weapon variants | 16 body + 16 hammer + 16 mace = 48 |
| Envoy | handgun **baked into all 16 body frames** | 16 |

**Project total: 16+16+16+16+48+16 = 128 enemy PNGs.**

For the Culler specifically, the "action tick" idle animation is expressed *within* the
baked-in frames: frame 1 shows the coach gun's action closed; frame 2 shows the action
ticked open a few degrees with the exposed hammers tilted back. No artist should author a
separate shotgun sprite for the Culler or a separate handgun sprite for the Envoy — only
the Maw gets separate weapon sprites, because only the Maw reuses one body across more
than one weapon.

**Maw composite anchors (added v1.2):** because the Maw's weapon is a separate layer, the
engine needs a pixel to register it against. For every one of the 16 frames, the artist
must mark:
- an anchor pixel on the body frame — the source-canvas coordinate where the two-handed
  grip sits in that frame's pose;
- a matching anchor pixel on the corresponding hammer frame and on the corresponding mace
  frame.

**The hammer anchor and the mace anchor must be identical for a given frame** (same body,
same grip, same hand position — only head shape and glow color differ, per the table
above). The engine composites by translating the weapon frame so its anchor pixel lands
exactly on the body frame's anchor pixel for that view/frame index. Exact anchor
coordinates are the artist's call per frame; this bible only fixes the requirement that
they exist, are recorded (in the asset manifest, one `{x,y}` pair per body frame and a
matching pair per weapon frame), and that hammer/mace anchors agree.

---

## 3. Anti-blob contract (the thing most likely to be violated — check every sprite against this)

A creature **fails review** if it has 0–1 concave silhouette indentations or a single
smooth continuous outline. Required, per creature, front view minimum:

1. **≥3 silhouette-breaking features** — named per-enemy in §15. Horns, straps, chains,
   spikes, torn cloth, asymmetric limbs, cables, armor flares, exposed anatomy, weapon
   mounts. These must be visible in the *outline itself*, not just painted detail inside it.
2. **Overlapping anatomical masses** — skull/ribcage/pelvis/shoulder girdle/limb segments
   drawn as distinct overlapping forms, each with its own internal dark contour where it
   meets the next mass. Never one outline around the whole body.
3. **At least one hard/angular edge somewhere** — claw, tooth, armor edge, bone spur.
   Nothing is 100% rounded.
4. **Negative space** between limbs/torso/appendages used deliberately for readability —
   don't let arms merge into the torso silhouette.

Reject-and-redo is mandatory, not optional, if a creature reads as a single rounded shape
at display size (64×64 for enemies, 32×32 for portraits).

---

## 4. Rotation convention

8 fixed views, enemy rotating **clockwise as seen from above**, fixed camera. Views are
true rotations, never mirrors of each other.

| # | Name | Angle | What the camera sees |
|---|---|---|---|
| 1 | FRONT | 0° | full front |
| 2 | FRONT-RIGHT-3/4 | 45° CW | front + right side |
| 3 | RIGHT-PROFILE | 90° CW | right profile |
| 4 | BACK-RIGHT-3/4 | 135° CW | back + right side |
| 5 | BACK | 180° | full back |
| 6 | BACK-LEFT-3/4 | 225° CW | back + left side |
| 7 | LEFT-PROFILE | 270° CW | left profile |
| 8 | FRONT-LEFT-3/4 | 315° CW | front + left side |

File naming: `{enemy_id}_v{01-08}_f{1-2}.png`, e.g. `FARM_FARMHAND_v03_f2.png`.

---

## 5. Lighting convention (camera-attached — never world-space)

- **Key light:** attached to camera, upper-left/front-left, for every view, every frame.
- **Rim light:** weak, attached to camera, upper-right.
- Because the light rotates *with* the camera, not around the character, shading does
  **not** flip or swing as the 8 views are authored — a sprite rotated to view 5 (BACK)
  still gets lit as if the same camera-relative key light were hitting whatever is now
  facing the camera. This keeps a turning character visually stable instead of flickering.
- Applies identically to enemies, weapons, props, portraits. One lighting rulebook, no
  exceptions per asset category.

---

## 6. Asset category rules (never mix these up)

| Category | Alpha? | Placement | View count |
|---|---|---|---|
| Billboard sprite (enemy, prop, barrel, hanging chain) | Yes | World position, camera-facing | Enemies: 8. Wall-mounted props: 1 (front only). Ceiling props: 1 (front/down only). |
| Wall/floor/ceiling texture | No (opaque) | Tiled on sector surface | 1, seamless |
| Decal (mural, vent, blood/goo stain, warning stripe) | Partial, non-tiling | Applied to a specific surface region | 1 |

Misassignment fails validation — e.g. a mural is a decal, never a billboard; a deck grate
is a floor decal, never a prop.

---

## 7. Tagging (summary — full vocabulary lives in `tag_vocabulary.json`, not yet produced)

Every misc asset (prop, decal, texture, light source) ships with tags in its manifest
entry, across five categories:

| Category | Tags | Meaning |
|---|---|---|
| theme | `theme:farmer`, `theme:alien` | hard filter — must match the room's theme |
| tone | `tone:clean`, `tone:distressed`, `tone:grim`, `tone:horror` | semantic register |
| content | `content:goo`, `content:blood`, `content:dead_body`, `content:organic`, `content:industrial`, `content:farm`, `content:trophy` | what the asset depicts |
| placement | `place:wall`, `place:floor`, `place:ceiling`, `place:decal`, `place:billboard` | where it can be placed |
| functional | `func:light`, `func:cover`, `func:blocking`, `func:interactive` | gameplay role |

The clean/stained variant system (§10) exists specifically so the assembler can pick by
content tag: a `CLEAN` barrel carries no `content:blood`; a `BLOODIED` barrel does. Room
archetype budgets (e.g. `clean_command` = 0 blood, `overrun` = 2 blood, 3 goo) filter
candidates by these tags at assembly time. An asset carrying a tag outside this list
fails validation.

---

## 8. Palette — Farmer's Curse / Rabbit Hunt

Hex swatches, role-tagged. 21 core colors shown; per-sprite selection still obeys the
32–48/frame cap (these are the anchors, not the full count — add local shading steps
around each as needed, within the per-frame and 256/theme budgets).

| Swatch | Hex | Role |
|---|---|---|
| Soot Black | `#0B0A08` | contour / deepest shadow |
| Charcoal Shadow | `#1C1814` | shadow |
| Wood Brown — dark | `#3A2A1E` | shadow (wood, leather) |
| Wood Brown — mid | `#5C4330` | midtone |
| Muddy Earth | `#4A3B28` | midtone (ground, fur base) |
| Rust — dark | `#6B3A1F` | midtone (metal decay) |
| Rust — highlight | `#9C5A2E` | highlight |
| Straw Ochre | `#B88A3A` | midtone (hay, straw hat) |
| Straw Ochre — light | `#D4AC5C` | highlight |
| Dull Cream | `#E8DCC0` | highlight (cloth, bone) |
| Lantern Amber | `#F2A33B` | emissive |
| Lantern Amber — hot | `#FFD37A` | emissive highlight |
| Moonlight Blue-Grey — dark | `#3E4756` | shadow (night exteriors) |
| Moonlight Blue-Grey — mid | `#6B7A8C` | midtone |
| Moonlight Blue-Grey — light | `#9BAAB8` | highlight |
| Blood Red — dark | `#5C1414` | danger marker only (never primary) |
| Blood Red — bright | `#8E1F1F` | danger marker only, Culler-tier enemies |
| Denim — dark | `#2B3A4A` | Farmhand overalls shadow |
| Denim — mid | `#445A70` | Farmhand overalls midtone |
| Skin — pale | `#D9B38C` | human skin, farmer/Culler/Farmhand face |
| Skin — shadow | `#A87F5E` | human skin shadow |

**Rule:** blood-red swatches are reserved for eyes, wounds, and small danger markers, and
the Culler, per the brief. Never use them as a base/fill color on cloth, fur, or props.

---

## 9. Palette — Starship Xeno

| Swatch | Hex | Role |
|---|---|---|
| Deep Navy Contour | `#0A1420` | contour (all alien creatures + gun) |
| Charcoal Contour | `#16202A` | contour alt / deep shadow |
| Graphite Structural | `#2B333B` | shadow (metal structure, not a wall/floor base) |
| Blue-Grey Structural | `#4A5560` | midtone (metal structure, not a wall/floor base) |
| **Pale Steel** | `#9FB0BC` | **base midtone for every wall and floor — the default fill, not a highlight** |
| Ivory Highlight | `#E8EDE8` | highlight (metal, trim, bone struts) |
| Desaturated Blue (shadow tint) | `#39505C` | **shadow tint applied on top of pale surfaces — never a base fill** |
| Desaturated Teal (shadow tint) | `#3A5C56` | **shadow tint applied on top of pale surfaces — never a base fill** |
| Cyan Energy | `#4FE6F2` | emissive (ship tech, carbine core) |
| Cyan Energy — hot | `#B6FBFF` | emissive highlight |
| Orange Warning | `#FF9A3C` | small accent only (hazard, mace glow) |
| Orange Warning — hot | `#FFC98A` | emissive highlight (orange variant) |
| Spindle Jade — dark | `#1F4A40` | Spindle skin shadow |
| Spindle Jade — mid | `#3C8A74` | Spindle skin midtone |
| Spindle Jade — light | `#7FD9B8` | Spindle skin highlight / bioluminescence |
| Maw Grey-Green — dark | `#333A2E` | Maw skin shadow |
| Maw Grey-Green — mid | `#5A6650` | Maw skin midtone |
| Envoy Porcelain | `#B9C4CC` | Envoy skin base |
| Envoy Porcelain — shadow | `#7E8E98` | Envoy skin shadow |
| Human Blood | `#7A1A1A` | rare, human-origin only |
| Alien Goo | `#5FBF4A` | biological fluid, intrusion rooms only |
| Alien Goo — dark | `#2E6B22` | biological fluid shadow |

**Rule (corrected in v1.1 — v1.0 had this backwards):** every wall and floor's **base
midtone is Pale Steel `#9FB0BC` or lighter.** `#39505C` and `#3A5C56` are shadow tints
applied *to* pale surfaces (corners, recesses, areas out of the key light) — they are
never the base fill a wall or floor starts from. If a room reads as a dim corridor at
320×200 instead of a lit, clean ship, the base color is wrong, not the lighting. Navy
contour lines are what separates alien creatures and the carbine from the pale steel
backdrop — contrast comes from the contour, not from darkening the backdrop.

---

## 10. Misc asset variants (new in v1.1 — was missing entirely)

Every stainable prop ships in at least two variants, same silhouette/pivot/dimensions,
the second a recolor-or-overlay pass at roughly 30% the cost of a fresh sprite:

| Side | Variant pair | Props requiring it |
|---|---|---|
| Farmer | `CLEAN` + `BLOODIED` | barrel, hay bale, sack, crate, deer trophy, shotgun rack, pallet, tool roll, chain hooks, water pump, cart wheel |
| Farmer | `WORKING` + `BROKEN` | lantern |
| Alien | `CLEAN` + `GOOED` | cargo crate, hazard drum, oxygen tank, cable reel, waste bag, specimen canister, bio sample, maintenance bench, holo terminal, reactor console |
| Alien | `WORKING` + `BROKEN` / `FLICKERING_BROKEN` | luminaire, warning beacon |
| Alien | `INTACT` + `BREACHED_FROM_INSIDE` | cryo pod |
| Alien | `CLEAN` + `GOOED` | deck grate (floor decal), wall vent (wall decal) |

The `CLEAN`/`WORKING`/`INTACT` variant is the base sprite; the assembler never invents
a stained look on the fly — both variants must exist on disk, tagged per §7, so room
archetype budgets (defined in the master brief, §6.5 — not duplicated in this bible)
can pick between them.

---

## 11. Alien glyph atlas (new in v1.1 — was missing entirely)

- 26 base glyphs + 10 numerals, original fictional script.
- Cell size **8×12 or 12×16 px**. Vertical column layout: read top-to-bottom, columns
  progress left-to-right.
- Inspired by the vertical flow and linked curves of traditional Hudum Mongol bichig —
  **not Mongolian words, not Hanzi-like boxes.**
- Ship as `glyph_atlas.png` + `glyph_mapping.csv` (Latin letter/number → glyph ID).
- Produce one readable test sheet rendering AMMO, HEALTH, ARMOR, STATUS through the
  glyph mapping, so the mapping can be checked before it's wired into the HUD.

---

## 12. English bitmap font (new in v1.1 — was missing entirely)

- **5×7 or 6×8 pixel font**, no anti-aliasing, no OS font substitution.
- Ship as `font_english.json` with glyph metrics (width, baseline, advance per
  character).
- Must cover at minimum: HEALTH, AMMO, ARMOR, STATUS, and the theme-selector labels
  (`Farmer's Curse`, `Starship Xeno`).

---

## 13. Weapon overlay frames (new in v1.1 — was missing entirely)

Each weapon ships **3 PNGs** on the 192×120 canvas, anchored at (64,80):

| Frame | Content |
|---|---|
| idle | resting pose |
| sway A | ≤3 px movement at muzzle and grip vs. idle |
| sway B | ≤3 px movement at muzzle and grip vs. idle, different direction/phase than sway A |

Rabbit Firearm: 3 PNGs. Xeno Carbine: 3 PNGs. **Total: 6 weapon-overlay PNGs.** The
upper 60% of the screen (above y=80) must stay clear in all three frames of both
weapons — no exceptions for a "dramatic" raised pose.

---

## 14. Contact sheet spec (new in v1.1 — was missing entirely)

Per enemy, three review artifacts, not optional:

| File | Content |
|---|---|
| `{enemy_id}_source_sheet.png` | 8×2 grid at 256×256 source resolution |
| `{enemy_id}_display_sheet.png` | 8×2 grid downsampled to display size (64×64 cell) |
| `{enemy_id}_vs_golden.png` | side-by-side against the theme's approved golden reference, at display size |

**Golden reference:** one approved enemy per theme, rendered at display size, is
designated the benchmark; every other enemy of that theme is compared against it for
consistency of line weight, palette discipline, and silhouette-break density before
being approved.

---

## 15. Per-enemy quick reference

| Enemy | Theme | Display height (px) | Required silhouette breaks (≥3) | Role |
|---|---|---|---|---|
| Farmhand | Farmer | 56–64, narrow | loose strap, torn bib flap, tufted ears, long clawed forearms, short tail | ambient |
| Patriarch | Farmer | 72–80, wide | mane spikes, hanging chain, torn flannel, heavy jaw, tail, knuckle-walk arms | ambient, large rooms only |
| Culler | Farmer | 64–72, medium | diagonal shotgun, dead rabbit on belt, wild hair, torn straps, hanging tool | ranged elite |
| Spindle | Alien | 56–64, wide leg span | radiating leg joints, egg sac, mandibles, pointed leg tips | ambient, non-radial |
| Maw | Alien | 64–72, wide | unhinged jaw, shoulder spikes, forearm spikes, weapon breaking outline | ambient, heavy |
| Envoy | Alien | 72–80, narrow | asymmetric shoulder cape, high collar, coat tails, handgun, elongated skull | ranged elite |

Full anatomy, clothing, gait, and per-view notes for each enemy are specified in the
Master Instruction Document §3.1–3.2 and are not duplicated here — this table is a
production checklist, not a replacement for those descriptions.

---

## 16. Reference-image status (from uploaded references)

Reference photos were supplied for all eight `CHECK REFERENCES FOR:` categories:
Farmhand, Patriarch, Culler, Rabbit gun, Spindle, Maw, Envoy, Alien Carbine (2–3 images
each). Per the user's confirmation, these references are cleared for use as visual
calibration guides for category, pose, and silhouette language. That confirmation
changes nothing about the handling rule: references may still not be traced,
color-picked, or reproduced pixel-for-pixel, and the written anatomy descriptions in
§3.1–3.2 of the master brief remain authoritative wherever a reference and the text
diverge. "Cleared for calibration use" and "safe to copy" are different things — this
document only ever asked for the former.

---

## 17. Open production question (flagged, not decided here)

This bible defines the *rules* the art must follow. It does not and cannot produce the
128 enemy PNGs, the misc asset variants, textures, decals, glyph atlas, or bitmap font
themselves — that requires either a human pixel artist or an image-generation pipeline,
neither of which this session has access to. `sprite_production_specs.md` (companion
file) bridges from these rules to a per-enemy, per-view production brief so that whoever
or whatever produces the actual PNGs has an actionable spec rather than just a rulebook.
