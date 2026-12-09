# Closing the loop with real prints

Read when: the owner can print. Test pieces, what to measure, and how the results go back into the numbers.

Until something has been printed and measured, every process number is a value from a guide and every fit is a hypothesis. The build says so (M402) and keeps saying so until the numbers are measured. Three loops, from cheap to dear:

## 1. The printer's own numbers (once per printer and material)

```bash
python3 <skill>/scripts/cad.py coupons DIR
```

writes six small pieces as STL files, a picture and `calibration.md`, a sheet for the owner to fill in. Print them lying as they are, **without support**, with the settings meant for real parts. About two hours and 26 g of PETG in all, by the slicer's count for one printer profile.

| Piece | The owner does | Sets |
| --- | --- | --- |
| `fit_comb` and `fit_key` | Pushes the key into each slot, smallest gap first (the end with the cut corner). Notes the first slot it enters with a firm push, the first it slides in, the first it drops into | `clearance_snug`, `clearance_slide`, `clearance_loose` |
| `hole_plate`, holes | Measures each hole across. Average of (drawn - measured) / 2 | `hole_comp` |
| `hole_plate`, pins | Measures each pin. Average of (measured - drawn) / 2 | `contour_comp` |
| `bridge_wall` | Looks under each window top. The longest that is straight and closed | `bridge_max`; the longest that also looks good: `bridge_clean` |
| `overhang_fan` | Looks at the underside of each fin. The steepest that is still smooth | `overhang_deg` |
| `insert_bar` | Melts an insert into each hole. The one that goes in straight, sits flush and does not turn when a screw is tightened | the insert's `hole` |

Then the project uses a tuned profile in `model.py`:

```python
from cadkit.params import measured
PROCESS = process.tuned("fdm_04",
    clearance_snug=measured(0.20, "comb, PETG, 12 Dec"),
    clearance_slide=measured(0.25, "comb, PETG, 12 Dec"),
    hole_comp=measured(0.10, "hole plate, 12 Dec"),
    bridge_max=measured(15.0, "bridge wall, 12 Dec"))
```

Rebuild: fits, holes and limits follow, and M402 drops what was measured. Keep one tuned profile per printer and material, and say in the note when and with what it was measured.

Before trusting the pieces, rule out the usual causes of wrong sizes: wet filament, flow not calibrated, the slicer's own shrinkage and hole compensation already switched on (then do not correct twice). Callipers show trends of 0.05 mm, not hundredths.

The test pieces of this skill have been built and checked as shapes. Whether their ranges suit a given printer shows on the first print; change `coupons.CLEARANCES` and the other tables if a range is off.

## 2. The design's own risks (per project)

Print the piece that holds the risk, not the whole part:

```python
from cadkit import coupons
corner = coupons.piece(P["base"], x0, y0, z0, dx, dy, dz)     # a box-shaped cut-out of a part
render.export_part(corner, out, "fit_corner", model.PRINT["base"]["bed_face"])
```

Good candidates: one corner with the joint, an insert and a screw; the opening for a connector with the real plug; a clip or a twist lock; the pocket for a bought part. Each should print in under an hour. Tell the owner what to try and what to report: "does the plug go in fully", "how hard is the click", a caliper number.

## 3. The bought parts (as soon as they are on the desk)

The build prints a caliper list: every number of a bought part that is `listing`, `assumed` or unlabelled. The owner measures; you change the profile in `parts.py`:

```python
l=measured(50.3, "caliper, 12 Dec"), w=measured(30.1, "caliper, 12 Dec"),
```

and rebuild. Because every position comes from `layout()`, the model follows. Keep a measured part for the next project: `library.save("my_board", BOARDS["my_board"])` puts it in the shared library (`~/.cadkit/parts`), `library.part("my_board")` reads it back, and `cad.py parts` lists what is there. Read the checks again: a part that is 0.4 mm larger than its listing can close a gap.

Things a listing rarely gives and a caliper must: where a connector sits on a board and how far it sticks out, the height of the tallest part, the real diameter of a "30 mm" fan hole pattern, the room a plug's housing needs.

## 4. Push tests (per loaded part)

The simulation's stiffness for a printed part is an estimate from walls and infill. A push test replaces it with what this printer made, and takes five minutes:

1. Hold the part the way its `Load` says (clamp the foot to the table edge, screw the plate to a board).
2. Hang a known weight where the load acts, in its direction: a filled bottle on a string is 10 N per litre. A luggage scale pulls sideways.
3. Measure how far that point moves: a ruler behind it and a phone photo before and after, or a caliper's depth rod against a fixed block.
4. Put it in the load: `fem.Load(..., measured=(newtons, mm))`.

S335 compares it with the simulation and warns beyond a factor of two (then the hold, the walls printed or the material are not what the model says). S330 from then on uses the measured stiffness and says "printed and measured". Take the weight off and check the part comes back: if it stays bent, that load is already too much.

## After a print

Write down what was learned where the next build will use it:

- a measured number goes into `parts.py` or the tuned profile, with a note;
- a surprise the checks did not see becomes a check (see `rules.md`, "Adding a check") or a line in `mistakes.md` of the skill;
- then `cad.py accept DIR`, so the next change is compared with the version that was printed.

Say plainly in every report which of the three states each claim is in: checked by the build, the slicer agrees, or printed and measured.

`<skill>` in the commands is this skill's folder, the one that holds `SKILL.md`.
