---
name: code-cad
description: Design physical parts as code (FreeCAD Python) and check them before anyone prints them. The build measures the model and reports like a linter - printing without support, bridges, thin walls, fit, assembly order and room for the tool, inserts, simple strength, bought sizes not yet measured - and asks a slicer for a second opinion. Use when the user wants to design, model, change or review a part for 3D printing (a case, enclosure, bracket, mount, holder, adapter, jig, replacement part), asks whether a design will print, fit or go together, wants STL or STEP files or a parametric model, or wants test pieces to calibrate a printer. Not for editing a mesh, sculpted or artistic models, or questions about slicer settings alone.
---

# Code CAD: design a part as code, and check it

You write the part as a small Python project. One command builds it in FreeCAD, measures it against the rules of the process that will make it, and ends in one line:

```
RESULT: 2 printed parts, 56 x 51 x 24 mm, 2 warnings: ok
```

That line, not a picture and not your own reading of the code, says whether the design is sound. The method is: decide how the thing is made and put together, write that down as data, draw, build, read the report, look at the pictures with set questions, then print small pieces before the whole.

Needs FreeCAD's command line, `freecadcmd` (tested with FreeCAD 1.1 and 26.3). A slicer (Bambu Studio) is used when present. Check first:

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/cad.py doctor
```

If FreeCAD is missing, say so and stop; do not fall back to guessing shapes without a build.

## The rules that matter most

1. **The build is the judge.** Never say a part prints, fits or can be assembled unless a check in this build said so. A picture that looks right proves nothing about a 0.3 mm gap.
2. **How it is made comes before what it looks like.** Before drawing, fill in `PRINT` (which face of each part lies on the bed, and the material) and `steps()` (the order the parts go on, from which side, with which tool). A shape drawn first and oriented later is usually redrawn.
3. **Every number has a source.** Sizes of bought parts are written as `measured()`, `datasheet()`, `standard()`, `listing()` or `assumed()`. The build lists what is not measured. A listing is not a measurement: sellers' drawings are often wrong by a millimetre.
4. **Positions are worked out, not typed.** All arithmetic lives in `layout()`, from the design numbers and the bought parts. A part function reads `L[...]`; it never holds a bare coordinate that depends on another part.
5. **Guard every cut and join.** Use `sh.holed`, `sh.joined`, `sh.cut_all(..., must_cut=True)`, and `sh.stiffened` for every rib, fin and gusset, with `@sh.part` above the part function: one solid is not the same as joined well enough to carry. A cut that misses and a feature that floats beside the body are the two commonest silent mistakes; these raise an error instead.
6. **Report honestly.** Three states: checked and passed, FAILED, and not checked. Never change a check, a limit or an `INTENDED` pair to make a failure go away unless you can say why the rule does not apply, and then say it in the report to the owner. Every warning ends with a fix or a stated reason. "Not checked" is told to the owner, not hidden.
7. **Two tries, then step back.** If the same check fails after two fixes, stop adjusting numbers. The concept is wrong for the process: choose another bed face, split the part, or change the joint. See `references/printing-rules.md`.
8. **Nothing is proven until it is printed.** The process numbers are guides until the calibration pieces have been printed and measured on this printer. Label every claim: checked by the build, slicer agrees, or printed and measured.
9. **Small pieces first.** Before a part that takes hours, print the piece that holds the risk (a joint, an insert, a window, a clip) and feed what you measure back into the numbers.

## The work, in order

Do not skip a stage; each is short.

1. **Brief.** What must it do, hold, survive? Where is it used (heat, sun, water, load)? Which printer and material? What may it not be bigger than? What is handled often, and by whom? Ask the owner only for what you cannot find out; state the rest as assumptions (`rep.assume`). Numbers the owner gave (a load, a size limit) are written as `brief(...)`.
2. **Bought parts.** List them in `parts.py`, one profile each, every size with its source. Look in the shared library of measured parts first (`cad.py parts`). Read the data sheet rather than trusting memory. Mark what the owner should measure; the build prints that list ("Caliper list").
3. **Concept, before CAD.** Half a page for the owner: the parts, the face each prints on, how they join (and what takes the load: screws only clamp), the order of assembly, what is done by hand in daily use. Give two options when there is a real choice. For anything larger than a simple bracket, wait for the owner's word before drawing it all.
4. **Contract.** List the requirements as checks before drawing (R001...): an outer size limit, air round a part, a plug's straight way in, a load on an arm, room for a hand or a tool. They become `contract()`, which measures the finished shapes. For every load, say which way it runs through the part and give it a load case in `loads()`: where the part is held, where it is pushed, how hard, how far it may move. The build simulates each one (`cadkit.fem`). Hand sums (`cadkit.strength`) are for arms and clips while sketching.
5. **Model.** `python3 ${CLAUDE_SKILL_DIR}/scripts/cad.py new DIR` gives a working starter (a small board case) with the whole structure; `cad.py new DIR wall-hook` gives a second example, one loaded part screwed to a wall. Replace the shapes and everything in `model.py` that names the old project (`TITLE`, `SLICER`, `PRINT`, `COLOURS`, `INTENDED`, `profiles()`, `bom()`); keep the structure. `build.py` is the same for every project. Draw each part as assembled, z up. A set of separate prints (samples, a kit of loose pieces) is modelled the same way: lay them out as they are shown, give `steps()` one step per group, and put a plate or tray in `stand_ins()` if they lie on one. `PRINT` is keyed by a part's base name: `clip_1`, `clip_2` share the row `clip`. `PROCESS` is one layer height for the whole build; a part printed finer or coarser is checked at that one. Use `cadkit.features` for what must print well: posts on cones, insert bosses, windows with cut corners, teardrop holes, screw wells with a skin. Do not draw screws, nuts, washers, inserts, bearings or magnets yourself: `cadkit.hardware` has them in standard sizes, and `cadkit.features` cuts the hole that matches each.
6. **Build and fix.** `python3 ${CLAUDE_SKILL_DIR}/scripts/cad.py build DIR`. Read from the bottom: the RESULT line, then "Failed checks", "Warnings", "Not checked". Each failure names the rule, the part, the place and a fix; `references/rules.md` explains each rule. Fix the cause in `layout()` or the part, not the symptom.
7. **Look.** Open `out/view_assembled.png` and `out/view_print.png` and answer the questions in `references/looking.md`. Red on the print view means support, amber a bridge, blue the bed face.
8. **Review with the owner.** `cad.py review DIR` in the FreeCAD window (or the pictures) plus a short report: what it is, what the build checked, the warnings with their reasons, what was not checked, what to measure, what to print first.
9. **Fit pieces, then the print.** `cadkit.coupons` for the printer's own numbers; a cut-out of the risky joint for the design. Then the parts.
10. **Close the loop.** Put measured sizes into `parts.py` as `measured()` and the printer's numbers into `process.tuned(...)`; rebuild; `cad.py accept DIR`.

## Reviewing a design without building it

When someone describes a part, or shows a file, and asks whether it will print, fit or hold: read `references/printing-rules.md` and `references/mistakes.md` first, then go through the part feature by feature against them, for the bed face as described AND for the bed face you would propose. Check each in turn: what hangs, every flat ceiling and window top as a bridge with its length, wall widths in whole lines, which way loaded arms and clips lie against the layers, the plastic round every insert, the way in for each part and each tool. Give numbers against limits, most serious first. Say that it is a review by reading, not a build; if the part matters, model it and let the build decide.

## Commands

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/cad.py new DIR            # start a project from the starter
python3 ${CLAUDE_SKILL_DIR}/scripts/cad.py build DIR          # build, check, write files; exit 0 ok, 1 FAILED, 2 crashed
python3 ${CLAUDE_SKILL_DIR}/scripts/cad.py sweep DIR GAP=0.5,1,2   # one line per value: where does it stop working?
python3 ${CLAUDE_SKILL_DIR}/scripts/cad.py accept DIR         # this build is the reference later builds are compared with
python3 ${CLAUDE_SKILL_DIR}/scripts/cad.py review DIR         # the review document (best run inside the FreeCAD window)
python3 ${CLAUDE_SKILL_DIR}/scripts/cad.py coupons DIR        # test pieces for calibrating a printer, with a sheet to fill in
python3 ${CLAUDE_SKILL_DIR}/scripts/cad.py parts [NAME]       # the shared library of measured bought parts
python3 ${CLAUDE_SKILL_DIR}/scripts/cad.py update DIR         # refresh the project's copy of cadkit from this skill
```

Useful while iterating: `NO_PREVIEW=1` (no pictures), `NO_SLICE=1` (no slicer) and `NO_FEM=1` (no load simulation) make a build take a few seconds; `SET="GAP=1.5,R=8"` tries other design numbers without editing. Run the full build, with slicer and pictures, before you report. Always use `cad.py build` and not `freecadcmd` directly: FreeCAD exits 0 when a script crashes.

## What is in a project

| File | Holds |
| --- | --- |
| `parts.py` | Bought parts as profiles of sourced numbers; a second profile fits another part (`BOARD=other`) |
| `model.py` | Everything about this design. Numbers: `DEFAULTS`, `layout()`. Shapes: one function per printed part, `printed()`, `stand_ins()`, `hardware()` (from the hardware library). Making: `PROCESS`, `PRINTER`, `SLICER`, `PRINT` (bed face, material, count, and `walls`/`infill` where strength needs them). Assembly: `steps()`, `INTENDED`. Requirements: `contract()`, `loads()` (the load cases), `thin_features()`, `insert_holes()`. For the build: `TITLE`, `COLOURS`, `CUT_AXIS`, `CONTEXT`, `profiles()`, `bom()` |
| `build.py` | The checks in order, the files, the slicer, the pictures. The same for every project; add a check here only when a project has a risk the standard ones do not see |
| `review.py` | The review document: assembled, exploded, cut open, one group per assembly step, print layout |
| `cadkit/` | A copy of the library, so the project builds on any computer. Do not edit it in a project; change the skill and run `update` |
| `baseline.json` | Sizes and volumes of the accepted build; the build warns (B601) when a part changed that you did not mean to change |
| `out/` | STEP (as assembled), STL (lying as it prints), `model.FCStd`, `report.json`, `bom.md`, pictures, slicer output |

The library by module, with every function, is in `references/cadkit-api.md`. Read it before writing shapes; most of what you need exists. Hardware is plain solids for the checks; `CADKIT_DETAIL=render` gives it sockets, chamfers and knurls for pictures.

## What the build checks, and what it cannot

Checked: solids valid (G), parts not overlapping (A201), each part can reach its place along its direction and the tool has room (A210, A211), tolerance stacks (A220), overhangs, ceilings and bridges on the chosen bed face (P101 to P107), wall and skin thickness and narrow slots by rays (P105, P106, P108), widths in whole lines and heights in whole layers (P110, P111), bed size (P120), plastic round inserts (S301), bending in arms and strain in clips (S310, S311), the footing of ribs and fins after all cuts (S320), how far each loaded part moves, its stress, its pull across the layers, the force at its first limit and what each stiffener is worth, by simulation with walls and infill counted (S330 to S334), a push test on the print against that simulation (S335), unmeasured numbers (M401, M402), changes since the accepted build (B601), and what the slicer makes of it: slices at all, support it would add, time and grams (X501 to X512).

Not checked by anything here, so think and say so: warping of large flat parts, where the seam falls, surface quality, heat and creep, fatigue, whether a hand or a cable physically fits where a person needs it, and how flexible parts feel. The simulation is linear and takes a printed part as an even material brought down for its walls and infill: an estimate on the safe side until a push test replaces it (`references/calibration.md`). It does not see buckling, creep, heat or fatigue. Strength sums are hand formulas for "three times too thin", not for the last 20 %. They take the section as solid unless you pass `shell=`: a part printed with two walls and thin infill is much weaker than its solid sum, so either check it as a skin or ask for more walls and infill in `PRINT` (the build passes them to the slicer and the parts list).

## Reporting to the owner

Lead with the RESULT line and what it means. Then: warnings with fix or reason; not checked; what rests on unmeasured numbers; what to print first. Say "checked by the build", "the slicer agrees" or "printed and measured"; never a bare "this will work". Attach the two pictures. Keep the build output out of the message unless asked.

## Reference pages

Read a page when its line applies; do not read them all up front.

| Page | Read when |
| --- | --- |
| `references/cadkit-api.md` | Before writing or changing shapes: every function of the library with its arguments |
| `references/printing-rules.md` | Choosing a bed face, a joint, a wall, a hole, a clearance, a fastener; or a P or S rule failed and the fix is not obvious |
| `references/rules.md` | A check failed or warned and you need what it measures, its limit and its blind spots |
| `references/assembly.md` | Writing `steps()`, choosing fasteners, deciding whether two parts should be one, a tolerance stack |
| `references/looking.md` | Every time you open the pictures: the questions to answer |
| `references/freecad.md` | A shape came out wrong, FreeCAD raised an error, or you work in the FreeCAD window |
| `references/calibration.md` | The owner can print: test pieces, what to measure, how results go back into the numbers |
| `references/slicer.md` | The slicer check failed, is missing, or the printer is not the one in `build.py` |
| `references/mistakes.md` | Before you report a design as ready: mistakes made before, each with the check that catches it |
| `references/other-processes.md` | The part is laser cut, bent from sheet or milled, not printed |
