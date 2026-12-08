# Other ways of making a part

Read when: the part is laser cut, bent from sheet or milled, not printed.

**Only FDM printing is built.** There is no profile and no check here for any other process yet. If the owner asks for a laser-cut or sheet-metal part today, say so plainly: you can still model it with the library (the shapes, the fit and assembly checks, the bought-part profiles, the pictures and the report all work for any solid), but nothing checks that it can be made. Do not let a build's `ok` suggest otherwise: add `rep.not_checked("P000", part, "can this be made by <process>", "no profile for it yet")` so the RESULT line says it.

## What carries over unchanged

- `parts.py`, `layout()`, `steps()`, `contract()`: the structure of a project.
- G (solids), A (fit, way in, tool room, stacks), M (unmeasured numbers), B (changes), R (requirements).
- Pictures, the review document, STEP export, the bill of materials.

## What a new process needs

A process is added in three pieces, and in this order:

1. **A profile** in `cadkit/process.py`, like `FDM_04`: the numbers the process holds a design to, each with its source (`guide`, `datasheet`, `measured`), and the list of numbers to calibrate. `kind` names the family.
2. **Checks** in `cadkit/checks.py` that read the profile, with a rule number in the P family of that process, and a planted fault for each in `tests/test_checks.py`.
3. **Features** in `cadkit/features.py` that are already right for the process, and **test pieces** in `cadkit/coupons.py` that measure the profile's numbers.

Research the rules from sources that are read, not from memory, as was done for printing (`docs/research` in the repository shows the form: every number with where it was read).

## Notes for the two likely next ones

These are pointers for whoever builds the profile, from general knowledge. None of it is checked against a source yet; treat every number someone remembers as `assumed()`.

**Laser cutting (flat parts from sheet).** The model is a set of flat outlines, each with one thickness, exported as DXF or SVG rather than STL. Things a profile would hold: the sheet thicknesses that exist and their real tolerance, the width of the cut (kerf) and so the offset for a tight tab, the smallest hole and slot against thickness, the least web between two cuts, the bed size. Checks: every part is a prism of a stocked thickness; tabs and slots fit with the kerf taken into account; no web thinner than the limit; the outlines nest on the sheet. Assembly checks matter more here, because boxes of tabbed plates lock each other in: A210 already tests that.

**Sheet metal (cut and bent).** The model is a flat pattern plus bends. Things a profile would hold: thickness, inside bend radius, the bend allowance (K factor) that sets the flat length, the least flange length the tool can hold, the least distance from a hole to a bend, relief cuts at the ends of a bend. Checks: constant thickness everywhere; every bend has its radius and relief; flanges long enough; holes far enough from bends; the part can be unfolded without overlapping itself; the bends can be made in some order without the part hitting the tool.

**Milling** is a third: tool reach, inside corner radii no smaller than the cutter, how the part is held, how many times it is turned over.
