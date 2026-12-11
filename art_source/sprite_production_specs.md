# DOOM IDLE — Sprite Production Specs v1.1 (companion to ART_BIBLE.md v1.2)

**v1.1 changelog:** fixed the Maw's self-contradictory frame-2 delta wording; locked
the Envoy's cape to the left shoulder by default; added a "CHECK REFERENCES FOR" line
and a "Deliverables" line to every sheet.

**Format:** one consolidated sheet per enemy (6 sheets, not 128 near-duplicate files),
each covering all 8 views with frame-1 pose notes and a single frame-2 delta note per
enemy (the delta rule is narrow and uniform — "≤2–4 px at extremities" — so one line
covers all 16 frames instead of repeating it 16 times). Metadata block at the top of
each sheet per the requested format. Cross-reference: Master Instruction Document
§3.1–3.2 for full anatomy; ART_BIBLE.md for palettes, rotation convention, and the
Weapon Attachment Rule.

---

## SPRITE SPEC: FARM_FARMHAND

**CHECK REFERENCES FOR: Farmhand** — uploaded references exist, see ART_BIBLE §16,
category-only, never trace.

| Field | Value |
|---|---|
| Canvas | 256×256 |
| Foot baseline | row 240 |
| Display | 64×64 cell, 56–64 px tall, narrow silhouette |
| Weapon | none (claws/teeth only) |
| Role | ambient |

| View | Pose / silhouette emphasis |
|---|---|
| v01 FRONT (0°) | Human/wolf hybrid face fully readable — the unsettling centerpiece. Hunched shoulders, torn bib flap, one strap hanging, both long forearms visible hanging past knee level, pale skin at face/hands fading to fur at jaw/forearms. |
| v02 FRONT-RIGHT-3/4 (45°) | Face still readable (required). Hanging strap visible on far shoulder. Tail just beginning to peek past near hip. |
| v03 RIGHT-PROFILE (90°) | Jaw-to-muzzle transition in profile. Forearm length past the knee is the clearest read here. Clawed foot and tail trailing visible. |
| v04 BACK-RIGHT-3/4 (135°) | Hanging strap and tail become the dominant read. Plaid shirt visible at shoulder gap. |
| v05 BACK (180°) | Loose strap + short tail are the required back-view breaks. Hunched upper back, torn bib flap visible at the side. |
| v06 BACK-LEFT-3/4 (225°) | Mirrors v04. Strap/tail visible; tufted ear silhouette breaks the head edge. |
| v07 LEFT-PROFILE (270°) | Mirrors v03 on the opposite side. |
| v08 FRONT-LEFT-3/4 (315°) | Mirrors v02 — face still readable, bib flap visible on near side. |

**Frame 2 delta (all views):** ear tips flick ~2 px, tail tip sways ~2–3 px, claws flex
~2 px at the fingertips. Pose, foot baseline, and clothing identical to frame 1.

**Palette anchors:** denim `#2B3A4A`/`#445A70`, skin `#D9B38C`/`#A87F5E`, fur
`#4A3B28`, amber eyes `#F2A33B`.

**Reject if:** <3 silhouette breaks in v01; single smooth outline; face unreadable in
v01/v02/v08; feet not on row 240; >48 colors in any one frame.

**Deliverables:** source sheet, display sheet, vs-golden comparison per ART_BIBLE §14.

---

## SPRITE SPEC: FARM_PATRIARCH

**CHECK REFERENCES FOR: Patriarch** — uploaded references exist, see ART_BIBLE §16,
category-only, never trace.

| Field | Value |
|---|---|
| Canvas | 256×256 |
| Foot baseline | row 240 |
| Display | 64×64 cell, 72–80 px tall, notably wide |
| Weapon | none (jaws/claws only) |
| Role | ambient, large rooms only (`min_room_width 320`) |

| View | Pose / silhouette emphasis |
|---|---|
| v01 FRONT (0°) | Snarling face, mane spikes breaking the head/shoulder line, wedding band visible on the forward claw, torn flannel strips on shoulders, chain partly visible in the mane. |
| v02 FRONT-RIGHT-3/4 (45°) | Wedding band still visible (required). Mane spikes read clearly. Near arm forward in a knuckle-walk lean. |
| v03 RIGHT-PROFILE (90°) | Full quadruped profile, deep chest, chain swinging free of the mane, tail trailing. |
| v04 BACK-RIGHT-3/4 (135°) | Hunched back emphasized, chain visible hanging from mane into frame, tail visible. |
| v05 BACK (180°) | Hunched spine + tail + full chain drape — the dominant required read for this view. |
| v06 BACK-LEFT-3/4 (225°) | Mirrors v04. |
| v07 LEFT-PROFILE (270°) | Mirrors v03. |
| v08 FRONT-LEFT-3/4 (315°) | Wedding band visible again; mane spikes read clearly. |

**Frame 2 delta (all views):** mane rises ~3 px with breath, head sways ~2 px low,
ground-claws flex ~2 px. Pose and chain position otherwise identical to frame 1.

**Palette anchors:** fur `#0B0A08`/`#1C1814`, mane highlight `#D4AC5C`, muzzle/chest
`#E8DCC0`, chain `#6B3A1F`, eyes + single wound `#8E1F1F`.

**Reject if:** <3 breaks; wedding band missing from v01/v02/v08; mane reads as a
smooth cap with no spikes; feet not on row 240.

**Deliverables:** source sheet, display sheet, vs-golden comparison per ART_BIBLE §14.

---

## SPRITE SPEC: FARM_CULLER

**CHECK REFERENCES FOR: Culler** — uploaded references exist, see ART_BIBLE §16,
category-only, never trace.

| Field | Value |
|---|---|
| Canvas | 256×256 |
| Foot baseline | row 240 |
| Display | 64×64 cell, 64–72 px tall, medium |
| Weapon | coach gun, **baked into all 16 body frames** (Art Bible §2) |
| Role | ranged elite |

| View | Pose / silhouette emphasis |
|---|---|
| v01 FRONT (0°) | Crazed, blood-marked face. Coach gun held diagonally across the body, both hands. Dead rabbit visible hanging at the belt. |
| v02 FRONT-RIGHT-3/4 (45°) | Diagonal gun read continues. Rabbit visible. Wild hair breaks the head silhouette. |
| v03 RIGHT-PROFILE (90°) | Full barrel profile — length, brass bead sight, 1px barrel seam all readable. Rabbit visible at hip. |
| v04 BACK-RIGHT-3/4 (135°) | Barrel pokes out to one side past the body. Rabbit visible from behind. Torn strap visible. |
| v05 BACK (180°) | Overalls back, dead rabbit still visible, barrel poking out to the side. |
| v06 BACK-LEFT-3/4 (225°) | Mirrors v04. |
| v07 LEFT-PROFILE (270°) | Mirrors v03. |
| v08 FRONT-LEFT-3/4 (315°) | Mirrors v02. |

Rabbit is visible in all 8 views here (comfortably over the ≥5-of-8 minimum) — treat
that as the floor, not a target to trim toward.

**Frame 2 (action-tick, replaces the generic extremity-delta rule for this enemy):**
frame 1 = action closed; frame 2 = action ticked open a few degrees with the exposed
hammers tilted back ~2–4 px. This is the only idle-frame difference — do not also move
the rabbit, hair, or pose.

**Palette anchors:** blood-soaked denim (`#2B3A4A` base + `#5C1414` overlay), grey hair
`#9BAAB8`, gunmetal `#0B0A08`/`#1C1814`, walnut stock `#5C4330`, brass sight `#B88A3A`.

**Reject if:** gun not held diagonally; rabbit absent from ≥5 of 8 views; action
identical between the two frames; a separate shotgun sprite exists for this enemy
(violates the Weapon Attachment Rule).

**Deliverables:** source sheet, display sheet, vs-golden comparison per ART_BIBLE §14.

---

## SPRITE SPEC: SHIP_SPINDLE

**CHECK REFERENCES FOR: Spindle** — uploaded references exist, see ART_BIBLE §16,
category-only, never trace.

| Field | Value |
|---|---|
| Canvas | 256×256 |
| Foot baseline | row 240 (leg-tip plant line) |
| Display | 64×64 cell, 56–64 px tall, wide leg span |
| Weapon | none (legs/mandibles only) |
| Role | ambient — **highest risk of radial-symmetry failure; verify explicitly** |

| View | Pose / silhouette emphasis |
|---|---|
| v01 FRONT (0°) | Cyan eye cluster + mandibles dominate. Legs radiate but joint angles must differ enough to avoid a radial/symmetric read. Egg sac just visible bulging behind. |
| v02 FRONT-RIGHT-3/4 (45°) | Eye cluster still partly visible. Near-side leg joints readable. Sac starting to emerge on the far side. |
| v03 RIGHT-PROFILE (90°) | **Key proof view:** head narrow at front, body thickens rearward into the egg sac — head and sac must read as visibly different masses, not a symmetric capsule. Full leg-joint profile. |
| v04 BACK-RIGHT-3/4 (135°) | Egg sac dominant. Mandibles no longer visible. Leg attachment to thorax underside visible. |
| v05 BACK (180°) | Egg sac is the full read — this view has no head features at all, by design. Bioluminescent spots visible on the sac. |
| v06 BACK-LEFT-3/4 (225°) | Mirrors v04. |
| v07 LEFT-PROFILE (270°) | Mirrors v03. |
| v08 FRONT-LEFT-3/4 (315°) | Mirrors v02. |

**Frame 2 delta:** legs shift *out of rhythm*, not in unison — offset 2 adjacent
leg-tips by ~2–4 px asymmetrically (this is also what keeps the silhouette from
reading as radially symmetric across the pair of frames). Egg sac pulses ±2 px.

**Palette anchors:** body `#1F4A40`/`#3C8A74`/`#7FD9B8`, eye cluster `#4FE6F2`,
mandible/leg tips `#E8EDE8`, contour `#0A1420`.

**Reject if:** v03/v07 profile doesn't clearly distinguish head end from sac end; legs
form one smooth radial blob with no joint breaks; silhouette looks the same (or
mirrored) across most of the 8 views; <3 breaks.

**Deliverables:** source sheet, display sheet, vs-golden comparison per ART_BIBLE §14.

---

## SPRITE SPEC: SHIP_MAW

**CHECK REFERENCES FOR: Maw** (and separately: Maw Hammer, Maw Mace) — uploaded
references exist, see ART_BIBLE §16, category-only, never trace.

| Field | Value |
|---|---|
| Canvas | 256×256 (body) + 256×256 (each weapon layer) |
| Foot baseline | row 240 |
| Display | 64×64 cell, 64–72 px tall, notably wide |
| Weapon | **separate layered sprite** — body (16) + hammer (16) + mace (16) = 48 (Art Bible §2) |
| Role | ambient, heavy |

| View | Pose / silhouette emphasis (body + weapon together) |
|---|---|
| v01 FRONT (0°) | Jaw unhinged, wide split silhouette. Shoulder spike armor flanks the head. Weapon held forward in both hands, head of weapon clearly visible. |
| v02 FRONT-RIGHT-3/4 (45°) | Jaw partially in profile. Weapon head visible. Forearm spike on the near arm prominent. |
| v03 RIGHT-PROFILE (90°) | Full jaw-hinge profile. Weapon head held to the side, visible. |
| v04 BACK-RIGHT-3/4 (135°) | Back spike armor entering view. Weapon held low, head still visible at hip level. |
| v05 BACK (180°) | Back spike armor (upper back) dominant. Weapon held low but its head remains visible, per the ≥6-of-8 requirement. |
| v06 BACK-LEFT-3/4 (225°) | Mirrors v04. |
| v07 LEFT-PROFILE (270°) | Mirrors v03. |
| v08 FRONT-LEFT-3/4 (315°) | Mirrors v02. |

Weapon head must be clearly visible in at least v01, v02, v03, v05, v07, v08 (6 of 8) —
v04/v06 may partially occlude it as the body turns, but no more than those two.

**Frame 2 delta:** jaw opens/closes ~2–3 px at the tip, shoulders roll ~2 px. The delta
is applied to the shared grip position; because the weapon is rigid, the head moves
with it; this movement is identical between hammer and mace.

**Hammer vs. mace — the only two permitted differences:** head shape (block vs.
spiked ball) and glow color (cyan vs. orange). Haft, grip position, and swing pose are
identical in every frame between the two variants.

**Palette anchors — body:** skin `#333A2E`/`#5A6650`, armor `#4A5560`/`#9FB0BC`
highlights, orange hazard accents `#FF9A3C`, contour `#0A1420`.
**Hammer add-on:** metal `#2B333B`, glow `#4FE6F2`/`#B6FBFF`.
**Mace add-on:** metal `#2B333B` (same haft), glow `#FF9A3C`/`#FFC98A`. No chain on
the mace — it is rigid.

**Reject if:** hammer and mace differ in anything but head shape/glow color; weapon
head absent in more than 2 of 8 views; jaw doesn't read as unhinged/split in v01;
<3 breaks.

**Deliverables:** source sheet, display sheet, vs-golden comparison per ART_BIBLE §14
— one set for the body, one for hammer, one for mace.

---

## SPRITE SPEC: SHIP_ENVOY

**CHECK REFERENCES FOR: Envoy** — uploaded references exist, see ART_BIBLE §16,
category-only, never trace.

| Field | Value |
|---|---|
| Canvas | 256×256 |
| Foot baseline | row 240 |
| Display | 64×64 cell, 72–80 px tall, notably narrow |
| Weapon | alien handgun, **baked into all 16 body frames** (Art Bible §2) |
| Role | ranged elite |

**Cape shoulder (locked v1.1):** hangs from the **LEFT** shoulder by default — keep it
on that same shoulder in every one of the 8 views. If a specific uploaded reference
clearly shows it on the right shoulder instead, the right shoulder may be used, but the
choice must be stated at the top of this sheet and never changed mid-production. This
is the one break required to survive the full rotation — it must never become
symmetric or disappear.

| View | Pose / silhouette emphasis |
|---|---|
| v01 FRONT (0°) | Elongated skull, high collar, handgun held low in one hand, chest insignia visible, cape visible peeking past the chosen shoulder. |
| v02 FRONT-RIGHT-3/4 (45°) | Cape visible, coat tail starting to show, handgun hand visible. |
| v03 RIGHT-PROFILE (90°) | Skull profile, coat tail length visible, cape prominent or absent here depending on which side it hangs — this is the "bare shoulder" proof view on one side. |
| v04 BACK-RIGHT-3/4 (135°) | Coat tails dominant, cape clearly asymmetric against the back silhouette. |
| v05 BACK (180°) | No face, no collar-front read — coat tails + asymmetric cape carry the entire view. Cape must still break the silhouette off-center. |
| v06 BACK-LEFT-3/4 (225°) | Mirrors v04. |
| v07 LEFT-PROFILE (270°) | The opposite profile from v03 — shows the "bare" shoulder where v03 showed the cape, or vice versa. This asymmetry between v03 and v07 is the intended proof that the cape is real, not mirrored art. |
| v08 FRONT-LEFT-3/4 (315°) | Mirrors v02. |

**Frame 2 delta:** coat hem shifts ~2–3 px, head turns ~2 px, handgun hand flexes
~2 px at the fingers.

**Palette anchors:** skin `#B9C4CC`/`#7E8E98`, coat `#0A1420`/`#16202A`, trim
`#E8EDE8`, insignia/energy cell `#4FE6F2`, holster accent `#FF9A3C` (small only).

**Reject if:** cape reads as symmetric from any angle; v03 and v07 are mirror images
of each other instead of showing different shoulders; silhouette is a single smooth
coat-shaped blob; handgun exists as a separate sprite (violates the Weapon Attachment
Rule); <3 breaks visible in v01.

**Deliverables:** source sheet, display sheet, vs-golden comparison per ART_BIBLE §14.
