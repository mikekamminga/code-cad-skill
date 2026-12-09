# The checks, rule by rule

Read when: a check failed or warned and you need to know what it measures, its limit and what it cannot see.

Every finding in the build output has the form `status rule part what value (limit)`, with `where:` and `fix:` lines when it did not pass. Status is `ok`, `FAIL` (the build fails), `WARN` (the build passes; you fix it or give the owner the reason) or `SKIP` (not checked, counted in the RESULT line). The same findings are in `out/report.json`.

Each rule is tested with a planted fault in `tests/test_checks.py` of the skill's repository: a shape that must fail it and one that must pass.

## G: the shapes themselves

| Rule | Checks | Usual cause | Fix |
| --- | --- | --- | --- |
| G001 | Each printed part is a valid solid with volume | A boolean on faces that only just touch | Let cutters overshoot by 0.5 mm; let joined features overlap the body by 0.2 mm |
| G002 | Each part is one piece | A feature beside the body, not on it; or a cut that went right through | Check positions in `layout()`; use `sh.joined` so it fails at the feature |

A `ShapeError` raised while the model is built is the same family, found earlier: `sh.holed` and `cut_all(must_cut=True)` when a cut removed nothing, `sh.joined` and `fuse_all(one_piece=True)` when a feature is not attached.

## A: fit and assembly

| Rule | Checks | Limit | Blind spots |
| --- | --- | --- | --- |
| A201 | No two parts share space | overlap volume about zero | Pairs in `INTENDED` are skipped: keep that list to real cases (an insert in its boss, a screw in its insert) |
| A209 | Every step names parts that exist, and every part is put in place by some step | | |
| A210 | Each part can reach its place: it is drawn back against its direction of travel and must touch nothing already there on the way | no contact | A straight move only. A part that must be tilted, hooked in or flexed gets `along=None` with a `why`, which is reported as a warning: explain it |
| A211 | Each tool has room: a rod as thick as the driver, from the screw outward | nothing in the rod | The hand holding the tool is not modelled; give `d` and `length` that include it where space is tight |
| A212 | A step says what holds the parts once they are on (`hold=`) | warning | It is your word, not a measurement |
| A220 | A chain of sizes still leaves a gap when every tolerance is against you | least gap at or above the given least | Only the chains you write down (`Stack`) |

A210 is the check that most often shows a real design mistake: a lip, a lid's rim or a connector that the part cannot pass. Fix the design (change the order, open a slot, split a wall), not the step.

## P: printing, on the bed face in `PRINT`

| Rule | Checks | Limit (profile key) | Fix |
| --- | --- | --- | --- |
| P101 | Faces leaning over further than the limit | 45 degrees from upright (`overhang_deg`); round holes lying down up to `lying_hole_d` are let through | Cone or chamfer under it; teardrop for a hole; another bed face; split |
| P102 | Flat ceilings with no plastic under any edge | none allowed | Give it support on two opposite edges, or slope it |
| P103 | Longest bridge | `bridge_max` (10 mm) | Shorten, add a rib under it, cut the corners (`ft.window_x`) |
| P104 | Tall part on a small bed contact (warning) | height over root of contact area at most `tall_ratio`, a guess | Brim in the slicer, or lay it down |
| P105 | Thinnest wall, measured with rays (warning) | `min_wall` (0.84 mm) | Thicken to whole lines, or move the hole or edge that leaves the sliver |
| P106 | Thinnest floor or skin (warning) | `min_skin` (0.6 mm) | Thicken; a one-layer skin over a screw well is intended, so say so |
| P107 | A ceiling round a hole that goes up through it | band at most two lines wide | `ft.counterbore_below` leaves a one-layer skin; or print the other way up |
| P108 | Narrowest slot or small hole inside the part, measured with rays through the air (warning) | `clearance_in_place` (0.3 mm) | Widen it, or close it in the model |
| P110 | Named thin features are whole lines | `line` (0.42), at least `min_lines` | `process.lines(p, n)` |
| P111 | Named fit heights are whole layers | `layer` (0.2) | `process.layers(p, h)` |
| P120 | The part as printed fits the bed | `PRINTER["bed"]` | Split or turn |

The place given with a P finding is in the coordinates of the assembly, where the part is drawn, not as it lies on the bed.

How P101 to P103 work: every face of the solid, lying as it prints, is sorted by where its normal points. Flat faces looking down are ceilings; each is tested for plastic under its edges and for the longest straight span between supported edges. This is exact for flat ceilings and good for cones and cylinders. Blind spots: freeform surfaces are sampled coarsely; a bridge that is supported only at two corners counts as supported; nothing knows about cooling or speed. The slicer is the second opinion (X502).

P105 and P106 cast about 1,500 rays into the plastic from the surface and take the distance to the opposite face; P108 does the same outward, through the air. They find slivers nobody typed, but they sample: a thin spot smaller than a few mm across can be missed. P110 and P111 only look at the features listed in `thin_features()`: list every wall, lip and step whose size matters.

## S: strength and fasteners

| Rule | Checks | Limit | Notes |
| --- | --- | --- | --- |
| S301 | Plastic round each insert hole | the insert maker's wall (`fa.insert(...)["wall"]`) | Only the holes listed in `insert_holes()` |
| S310 | Bending stress at the root of an arm under a force | material strength over a safety factor of 3; the across-layers strength if `along=False` | A hand sum for a flat arm held at one end. Solid section unless `shell=` is given: see the note below |
| S311 | Strain at the root of a clip bent by its travel | the material's strain; halved across layers; 60 % for repeated use | Constant section or tapered |

| S320 | The footing of each rib, fin or gusset after all cuts | 60 % of what it touched when it was joined (`least=`) | Only stiffeners joined with `sh.stiffened()`. Each face of the stiffener that touched the body is counted by itself and the worst decides: a fin still standing on the foot but cut loose from its column fails |
| S330 | How far a part moves under a load case | `max_move` of the `Load` | Simulated (below). The stiffness is brought down for walls and infill |
| S331 | Stress under that load | material strength over the safety factor | Judged on the stress 0.2 % of the part exceeds. A peak above the limit is a warning with its place: go and look there |
| S332 | Pull across the layers under that load | strength between layers over the safety factor | Only when the bed face lies along an axis |
| S333 | The force at which the first limit is reached, and which limit | tells only | The answer to "how hard can I push": the simulation is linear, so the limits scale with the force |
| S334 | What each stiffener is worth: the same load without it | tells; warns when a stiffener over 5 % of the plastic gains under 1.15 times on every load case | Needs `sh.stiffened()` and at least one `Load` on the part |
| S335 | A push test on the print against the simulation | within a factor 2 | With `measured=(newtons, mm)`; S330 then uses the measured stiffness |

### Load cases (S330 to S335)

`loads(L, P)` in `model.py` returns one `fem.Load` per thing a part carries: where it is held (`fem.side("-z")`, `fem.box(...)`, `fem.near(...)`), where it is pushed, the force as a vector in newtons, and how far it may move. The build meshes the part and solves it with CalculiX; both come with FreeCAD. One case takes 10 to 20 seconds. `NO_FEM=1` skips them (the loads are then listed as not checked). A model with no `loads()` gets one "not checked" line; a design that carries nothing returns `[]`.

What the result is worth:

- **A printed part is not solid.** The solver sees one even material. The build takes the skin (walls x line width, all round) in full and the infill by its density squared for stiffness and by its density for carrying load, mixed by volume, from `walls` and `infill` in `PRINT`. Three walls and 15 % infill come out near 40 % of solid for a part with 8 mm walls. The mix ignores that the skin sits where bending needs it, so it errs on the safe side: expect the print to be somewhat stiffer. There is no accepted ready-made material card for a printed part, because the answer changes with walls, infill, pattern and direction; this estimate and a push test are the honest pair.
- **Layers.** S332 compares the pull along the print's up direction with the strength between layers, which is about a third of the strength along the lines.
- **Sharp corners.** The peak stress at a sharp inside corner rises as the mesh gets finer and is not a material number. That is why S331 judges on the level 0.2 % of the part exceeds and reports the peak as a place. A peak at a thin link between two bodies is real: it found the fins of a tower that a window had cut loose.
- **Not seen:** buckling of thin walls, creep under a standing load, heat, fatigue, a bad layer, parts that slide or lift where the model says "held".
- **Linear.** Twice the force moves it twice as far. S333 uses that to give the force at the first limit, so there is no need to step the load up by hand.

Give every stiffener and every opening a reason. A window in a wall that carries bending takes stiffness out with the cube of what it removes; S334 and a build with the window closed (a design number, `SET=`) say what it costs.

The solid-section sum and the slicer can disagree in the same build: a part sliced with two walls and thin infill weighs a third of the solid and carries much less. Use `shell=` or set `walls` and `infill` in `PRINT`.

Nothing here checks fatigue, creep under a standing load, or heat. PETG and PLA soften in a hot car.

## M: what is not measured

| Rule | Checks |
| --- | --- |
| M401 | Numbers of bought parts that are `listing`, `assumed` or without a source (warning; the caliper list at the end of the build names them) |
| M402 | Fit numbers of the process profile not yet measured on this printer (warning until `process.tuned(...)` holds `measured()` values) |

These two warnings are honest and expected on a first build. They go to the owner as a list of what to measure, and they go away one by one.

## B: changes since the accepted build

| Rule | Checks |
| --- | --- |
| B601 | A part's volume, size, place or face count differs from `baseline.json` (warning) |
| B602 | A part is new or gone (warning) |

If you meant the change, run `cad.py accept DIR`. If you did not, you have found a side effect before the printer did.

## X: the slicer's opinion

| Rule | Checks | Notes |
| --- | --- | --- |
| X501 | The part slices without an error | SKIP when no slicer is installed or `NO_SLICE` is set |
| X502 | The slicer, told to add support where it thinks it is needed, adds none | Bridges up to `bridge_max` are left alone; anything it does add is where the shape checks and the slicer disagree. Open the sliced file and look |
| X503 | Slicer warnings | |
| X510, X511 | Print time and plastic, as numbers | Also in `bom.md` |
| X512 | Print time under a limit you set | |

## R: requirements

R001 and up are yours: `contract()` in `model.py`. Write one for every "must" in the brief that can be measured: an outer size, air round a part, a straight way for a plug or a cable (`checks.straight_through`), a gap (`checks.gap`), a wall round a hole (`checks.wall_around`), a tipping angle (`checks.tip_angle`), a weight (`checks.mass`).

## Adding a check

When a mistake gets past the build, the lasting fix is a check. Put it in `build.py` (one project) or in `cadkit/checks.py` (every project), give it the next free number in its family, and add a failing and a passing shape to `tests/test_checks.py`. A check that has never been seen to fail proves nothing.
