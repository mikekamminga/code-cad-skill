# Mistakes made before, and what catches each

Read when: before you report a design as ready. Go down the list and ask of each: could this be in my design, and did the check that catches it really run?

These come from real projects built this way (cases for electronics, mounts, a small appliance with a fan). When a new mistake gets past the build, add it here with the check that would have caught it; if there is no such check, write one (see `rules.md`).

## Thinking

| Mistake | What it cost | What catches it now |
| --- | --- | --- |
| Drawing first, thinking about printing later: plain posts, flat fins, screws in deep wells | A whole model redrawn | The order of work: `PRINT` and `steps()` before shapes; `cadkit.features` for posts, wells and windows |
| Showing a quick first model to be cleaned up later | The owner's trust; a crude model reads as low quality | Stage 3 (concept on half a page) and a full build before anything is shown |
| Judging a design from a picture | Gaps of 0.3 mm and overlaps of 1 mm look the same | Rule 1: the RESULT line is the judge; pictures answer set questions only |
| Trusting a rule of thumb from memory ("round holes lying down print up to 12 mm"; "inserts need 1.6 mm of wall") | Rules that no source supports, or that hold for one size only | Numbers live in the process profile with their source; `assumed()` values are listed |
| Fixing a failed check by nudging numbers three times | An hour, and a worse design | Rule 7: two tries, then change the concept |
| Saying "this will print" for a design nobody printed | A claim that was only a hope | Three states in every report: checked by the build, slicer agrees, printed and measured |

## Shapes

| Mistake | What catches it |
| --- | --- |
| A hole that misses its wall: the cut removes nothing and nothing complains | `sh.holed`, `cut_all(must_cut=True)` |
| A feature beside the body, joined to nothing | `sh.joined`, `fuse_all(one_piece=True)`, G002 |
| A cutter ending exactly on a face: a broken shape or a zero-thickness skin | Overshoot cutters by 0.5 mm, overlap joins by 0.2 mm; G001 |
| A sliver of wall nobody drew: 0.2 mm left between a window and the rim above it | P105, P106 (rays); in `layout()`, a rule such as "the rim is at least 2 mm above the window" |
| A size read from `BoundBox` that was 3 mm too large round a cone | `sh.size`, `sh.tight_box` |
| A later feature filling a hole cut earlier | Join everything, then cut all holes in one `cut_all` |
| A post standing half a millimetre from a wall: a crevice that prints as a mess and a post that is weaker than it need be | P108 reports the narrowest gap (it found this one in the starter project); tie the post to the wall with a web |
| A coordinate typed in one part that should have followed another part | Everything in `layout()`; B601 shows when an unrelated part moved |

## Printing

| Mistake | What catches it |
| --- | --- |
| A wide window in an upright wall: its top is a bridge as long as the window is wide | P103; put the window in a part that lies down, or `ft.window_x` |
| A screw well that opens downward: its ceiling is a ring in the air | P107; `ft.counterbore_below` |
| A plain post on a floor: it breaks at the first layer line | `ft.boss`, `ft.insert_boss` |
| A strength sum on the solid section for a part the slicer prints with two walls and thin infill: the real stress is about double | `lint_beam(shell=...)`, or `walls` and `infill` in `PRINT`; compare the slicer's grams with the solid weight |
| A straight recess for a screw head in a hole that lies on its side: its roof hangs | P101; `ft.countersink` is one cone |
| A hook or clip standing up: it bends across its layers and snaps | Bed face chosen by load first; S310, S311 with `along=False` show the cost |
| A wall 2.5 lines wide: printed as 2 with a gap | P110; `process.lines(p, n)` |
| A fit height of 1.9 mm with 0.2 mm layers | P111; `process.layers(p, h)` |
| A fine groove in the first layer, narrowed by the squashed layer | Bed chamfer on every rim; no fit detail in the first layer |
| Taking the slicer's "bridge" lines as a fault | Only support the slicer adds counts (X502) |
| A part checked on the wrong face, because it was drawn as printed and moved later | Parts are drawn as assembled; `PRINT` holds the bed face; `on_bed` does the turning |

## Strength

| Mistake | What catches it |
| --- | --- |
| A fin joined to a column, then a window cut through the column behind it: one solid, prints well, and the fin hangs on by foot and tip. Found on the printed part | S320: join stiffeners with `sh.stiffened()`; put `@sh.part` above the part function |
| A rib or gusset added "for strength" with no load it is there for; a fifth of the part's plastic | A `Load` in `loads()` for everything a part carries; S334 says what each stiffener is worth |
| Windows and cut-outs for looks in a wall that carries bending | S330 with and without them (`SET=`); keep loaded sections plain |
| Calling a part strong from a solid-section sum when it prints as two walls and thin infill | S330 to S332 count walls and infill from `PRINT`; `shell=` in the hand sums |
| Trusting the simulated stiffness of a part nobody has pushed | S335: hang a weight on the print, measure, give `measured=` |

## Fit and assembly

| Mistake | What catches it |
| --- | --- |
| A part that is in its place in the model but cannot get there: a lip in the way, a connector that must pass a wall | A210 |
| A screw whose driver has no straight way to it | A211 with a `driver(...)` for every screw |
| A plug that reaches its socket only if the cable has no housing | A requirement with `checks.straight_through` over the plug's whole outline, plus the plug's body as a stand-in |
| A board drawn from a shop listing that was 1 mm off | M401 and the caliper list; `measured()` before printing what depends on it |
| A gap that closes when three sizes are each a little off | A220 with a `Stack` |
| Parts that must be held in place while another goes on | `hold=` on every step (A212); build from the bottom up |
| Two parts drawn overlapping "because the screw goes in there", hiding a real overlap | Keep `INTENDED` to exact pairs; A201 checks the rest |
| A wire with no path, found when the lid would not close | Stand-ins for wires and plugs (`sh.tube`), a port and tie anchors drawn in |

## Running and reporting

| Mistake | What catches it |
| --- | --- |
| A project building with an old copy of the library, without a check that was added since | `cad.py build` prints a note when the project's `cadkit` differs from the skill's; `cad.py update DIR` |
| A build that "passed" because the script crashed and FreeCAD exited 0 | `cad.py build`: no RESULT line is exit 2 |
| Output lost when the build's output was piped to a file | `sys.stdout.flush()` before `sys.exit` (in the starter) |
| The FreeCAD window showing the model from before the last edit | `review.py` clears the loaded modules first |
| Closing or changing a document in the FreeCAD window that belonged to someone else | Only the document with the project's own name is touched |
| A skipped check read as a passed one | SKIP is counted in the RESULT line and listed under "Not checked" |
| A check that never failed, so nobody knew whether it worked | `tests/test_checks.py`: every rule has a planted fault |
| A warning left standing without a word | Every warning is fixed or explained in the report to the owner |
