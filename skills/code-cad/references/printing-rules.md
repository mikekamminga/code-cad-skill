# Rules for printed parts (FDM, 0.4 mm nozzle)

Read when: choosing a bed face, a joint, a wall, a hole, a clearance or a fastener; or a P or S rule failed and the fix is not obvious.

These are starting values from published guides for a tuned desktop printer. Guides disagree by a factor of two to ten on clearances and bridges, and nearly all of them say: print a test piece on your own printer before you rely on a fit. The numbers live in the process profile (`cadkit.process`, `fdm_04`); a design asks the profile and never types them. Sources are named in short at the end; the full list with links and what was actually read is in the repository under `docs/research/fdm-design-rules.md`.

## 1. First decision: the bed face

Each part lies on one flat face and prints without support. Support leaves a rough face, costs time and has to be picked out of holes. Choose the bed face per part by asking, in this order:

1. **Which way does the load run?** A print is weakest between its layers (see Strength). An arm, hook or clip must lie so that its length runs along the printed lines. This decides more than anything else.
2. **Which face has the detail that must be accurate?** Sizes in the bed plane are the most accurate; upright holes are rounder than lying ones.
3. **What would hang?** Turn the part so that openings face up or sideways, and what overhangs can be a 45 degree cone or chamfer.
4. **Which face is seen?** The bed face is smooth or textured like the plate; the top face shows lines; faces above support are rough.

`checks.bed_faces(shape, p)` ranks the six sides of a part by the support each would need, and a failed P101 or P102 names the sides that would need none. It knows nothing of loads: question 1 still comes first.

If no face works, split the part and join the pieces (tongue and groove, pegs, screws). Splitting is the accepted way out and not a defeat. Tilting the part 45 degrees is a second way out for brackets.

A wide window belongs in a part that lies down, where it is a plain hole, not in an upright wall, where its top is a bridge as long as the window is wide.

## 2. Overhangs, ceilings and bridges

| Rule | Value | Profile key | Checked by |
| --- | --- | --- | --- |
| A face may lean over at most this far from upright | 45 degrees | `overhang_deg` | P101 |
| A flat ceiling needs plastic under two opposite edges (a bridge) | | | P102 |
| Longest bridge | 10 mm; 5 mm on a face that is seen | `bridge_max`, `bridge_clean` | P103 |
| A ceiling with a hole going up through it (a screw well opening downward) | close the hole with a skin one layer thick | | P107 |
| A round hole lying on its side, plain | up to 6 mm (an assumption: no source gives a number) | `lying_hole_d` | P101 |

What sources say: 45 degrees is the common limit (Hubs, Protolabs, UltiMaker); Prusa gives 45 to 60 depending on nozzle and settings. Bridges: under 5 mm for no visible sag (Hubs), 10 mm (Protolabs, UltiMaker), up to 25 or 30 mm with tuned cooling or on filament data sheets. So 10 mm is a safe middle; raise it only after the bridge test piece.

Ways to make it print:

- **Cone or chamfer under what hangs** (`ft.boss`, `sh.cone`, `rbox(chamfer=...)`).
- **Teardrop** for a hole lying on its side (`ft.teardrop_x`, `ft.teardrop_y`): a 45 degree roof on the circle, with the tip cut flat for larger holes. Round holes lying down also print a little low in height, from the steps of the layers and a sagging roof (about 0.15 mm in one test).
- **Window with cut corners** (`ft.window_x`, `ft.window_y`, `ft.arch_y`): the flat top that must be bridged stays short.
- **One-layer skin** over a screw well that opens downward (`ft.counterbore_below`): the ceiling becomes a plain bridge; the screw pushes through the skin the first time.
- **Bridges on bridges**: after a few solid layers a second bridge can start on the first.
- **Chamfer, not fillet, on bed-side edges.** A fillet there starts as a nearly flat overhang.

Features are drawn for a part that prints the way it stands (z up). For a part that lies on another face, a hole into a side wall is drawn upright and turned: `sh.aimed(cutter, "+x", at=(x, y, z))`. A countersunk screw hole (`ft.countersink`) turned this way is a 45 degree cone lying down and prints as it is. The teardrops have their tip towards +z of the assembly: use them only when that is also up on the bed.

## 3. Walls, floors, small features

| Rule | Value | Profile key | Checked by |
| --- | --- | --- | --- |
| Thin walls are a whole number of printed lines | 0.42 mm each (Bambu, Orca); Prusa 0.45 | `line`, use `process.lines(p, n)` | P110 |
| Never between one and two lines wide | at least 2 lines, 0.84 mm | `min_lines`, `min_wall` | P110, P105 |
| A wall that carries something | 4 lines, 1.68 mm | `wall` | by design |
| Heights that decide a fit are whole layers | 0.2 mm each | `layer`, use `process.layers(p, h)` | P111 |
| A floor or skin that must close | 3 layers, 0.6 mm (an assumption) | `min_skin` | P106 |
| Smallest upright hole | 2 mm | `min_hole_d` | by design |
| Smallest pin | 3 mm; under 5 mm it is all outline, give it a cone at the foot | `min_pin_d` | by design |
| A post is at most 5 diameters tall | | `post_ratio` | by design |
| Engraved text | stroke 0.6 mm, 0.5 mm deep; engrave rather than emboss; best on upright faces | `text_stroke` | by design |

P105 and P106 measure the real part with rays, so they also find thin strips nobody typed: the sliver left between a hole and an edge, or between a window and a rim.

## 4. Fits and tolerances

Gap per side between two printed faces (`process.clearance(p, fit)`):

| Fit | Gap | What it is for |
| --- | --- | --- |
| `snug` | 0.15 | locates; pushed in by hand |
| `slide` | 0.25 | slides freely |
| `loose` | 0.40 | drops in |
| `in_place` | 0.30 | parts printed together that must come apart |

Published values run from 0.05 to 0.6. Service bureaus and older guides say 0.5 to 0.6; tuned desktop printers work at 0.15 to 0.4. For TPU: 0.25 tight, 0.40 normal, 0.50 loose.

What to expect from the printer:

- A size may be off by about 0.2 mm each way (`tolerance`). Service promises are looser: plus or minus 0.5 % with a floor of 0.5 mm.
- **The error is mostly a constant offset, not scatter.** One study on a current printer found outer sizes about 0.12 mm small with a spread of only 0.03 to 0.04 mm. Upright holes print small by about 0.1 to 0.15 mm per side. So measure the offset once (see `calibration.md`) and put it in the profile (`hole_comp`, `contour_comp`); do not widen every gap.
- Standard fit letters (H7/g6) do not apply to printed parts as they come. A measured offset plus a clearance per kind of fit does the same job.
- Round pins in round holes rarely fit as printed. For a press fit use a hexagonal or square hole, or crush ribs; for a precise bore, drill or ream it.
- Add lead-in chamfers to holes, pegs and tabs: they swallow small errors.
- Where a size cannot be printed accurately enough, design adjustment in: a slot, a shim, opposing screws.

## 5. The first layer

The first layer is squashed wider ("elephant's foot") by about 0.2 to 0.3 mm per side; slicers take about that much off again.

- Every rim on the bed gets a 45 degree chamfer of 0.5 mm (`bed_chamfer`; `rbox(chamfer=...)` for a rounded box, `sh.chamfer_rim(shape, bed_face, size)` for any outline). No check confirms the chamfer is there: look for it in the print view from below. Guides ask for the chamfer and give no size; 0.5 covers the effect.
- Nothing fine sits in the first layer of a fit: a groove's first layer is narrower than drawn.
- Upright edges are rounded (smoother path, less warping); bed-side edges are chamfered.
- Large flat parts warp: round the corners, keep walls even, prefer bulky rounded shapes. No guide gives a size limit; the build does not check warping.
- A tall part on a small foot comes loose (P104 warns; the limit is a guess). Add a brim or lay it down.

## 6. Strength

Across the layers a print carries one third to two thirds of what it carries along them (independent tests of PLA and PETG; ASA without a warm chamber is lower; makers' sheets report more). Design on a third to a half (`z_strength` 0.4).

- **Put pull and bending along the printed lines.** This matters most for arms, hooks and clips.
- **Posts stand on a cone** (`ft.boss`). A plain post meets the floor in one layer line and that line carries all the bending.
- **Arms and ribs are wide at the root**, with a fillet there: at least half the root thickness.
- **Thick and solid beats ribbed.** The moulding rule that ribs must be thinner than the wall exists to avoid sink marks and does not apply to printing. More outlines add more strength than more infill.
- **Screws only clamp.** A tongue and groove, a lip or pegs take the side load and line the parts up (`ft.rim_tongue`, `ft.rim_groove`).
- **Nothing that flexes stands upright.** A clip printed upright bends across its layers and snaps. Lay it down, or make it in TPU.
- Sums: `strength.lint_beam` (S310) for an arm, `strength.lint_snap` (S311) for a clip. Hand formulas with a safety factor of 3; good for "three times too thin", not for the last 20 %. Pass `rule="R010"` to file a sum under a requirement.
- **A sum on the solid section is only true for a solid print.** A slicer's standard is two walls and thin infill. Either pass `shell=process.lines(p, 2)` so only the skin is counted, or ask for what the sum assumes in `PRINT` (`walls=6, infill=40`): the build gives that to the slicer and writes it in the parts list. Compare the slicer's grams with the solid weight when in doubt.
- Nothing here sums a bracket tipping on its screws, pressure under a screw head or pull-out from a wall; write those as your own requirement checks (the wall-hook example has all three).

Clips: bending strain at the root is `deflection x thickness / (0.67 x length squared)`; a clip that thins to half at the tip bends 60 % further for the same strain. A clip used again and again may see about 60 % of the one-time strain. Prefer small travel and a hard stop, and give a way to release it. PLA is a poor clip material; PETG, ABS, nylon and TPU are named as suitable.

## 7. Fasteners

**Heat-set inserts** where a screw is taken out more than once. Numbers per size (`fa.insert(size, brand)`):

| Size | Insert diameter | Hole | Least wall round the hole |
| --- | --- | --- | --- |
| M2 | 3.6 | 3.2 | 1.3 |
| M2.5 | 4.6 | 4.0 | 1.6 |
| M3 | 4.6 | 4.0 | 1.6 |
| M4 | 6.3 | 5.6 to 5.7 | 2.1 |
| M5 | 7.1 | 6.4 to 6.5 | 2.6 |

- Blind hole: insert length plus 1 mm, straight, no chamfer (`ft.insert_hole`, `ft.insert_boss`). S301 checks the wall.
- Printed holes come out small: print the insert test piece and adjust in 0.1 mm steps.
- Ask for more than 50 % infill round inserts in the slicer.
- An insert pulled towards the face it was melted in from is in its weaker direction. Where the load is real, put it in from the far side or use a nut.

**Other ways:**

- Screw straight into plastic: for a joint assembled once. Around the hole leave at least one screw diameter of plastic.
- Nut in a pocket (`ft.nut_trap`): 0.1 mm per side; a side slot for a square nut is easier to load.
- Printed threads: not below M5, and coarse.
- Keep to one screw size and one tool for the whole thing.

## 8. Flexible parts (TPU 95A)

Walls at least 0.8 mm (1.0 unsupported). Stiffness comes from wall thickness and infill as much as from the hardness grade. Large TPU parts warp. Use TPU for what must flex or grip: pads, feet, button caps, washers.

Living hinges in rigid plastic last tens to a few hundred bends: 0.4 to 0.6 mm thick, at least two layers, lying flat, the line running across the hinge.

## 9. Standards

There is no free numeric standard for printed-part design. ISO/ASTM 52910 gives general guidance without numbers. ASTM F3529-21 and VDI 3405 Blatt 3.4 are the design documents for material extrusion; both are paid, and their values were not read for this page. ISO 2768 general tolerances were written for machined and sheet parts.

## Sources named above

Hubs and Protolabs Network design guides; Protolabs design-rules poster; UltiMaker design guide; Prusa "Modeling with 3D printing in mind" and material data sheets; Markforged design guide; Stratasys FDM design guide; CNC Kitchen (insert poster, strength tests); SPIROL (inserts in printed parts); Bayer snap-fit guide; Bambu Lab wiki (compensation) and data sheets; OrcaSlicer documentation; a euspen conference paper on a Bambu X1C; "The 3D printing design rules" by Rahix; the Boothroyd Dewhurst DFMA pages.
