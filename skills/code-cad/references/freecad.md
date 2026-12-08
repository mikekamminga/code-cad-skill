# FreeCAD from Python: what goes wrong, and the way round it

Read when: a shape came out wrong, FreeCAD raised an error, or you work in the FreeCAD window.

The library (`cadkit`) wraps the parts of FreeCAD's `Part` module that are needed and hides most of what follows. Use it first; drop to `Part` only for what it lacks, and then keep these in mind. Tested with FreeCAD 1.1.

## Running

- **Use `cad.py build`, not `freecadcmd` by hand.** `freecadcmd script.py` exits 0 when the script crashed, and it buries your output under export chatter. The wrapper prints only the checks and exits 2 when there is no RESULT line.
- A script run by `freecadcmd` must end with `sys.stdout.flush()` before `sys.exit(code)`, or output is lost when it is redirected.
- `freecadcmd -c "..."` one-liners are fragile. Write a small script file and run that.
- The Python inside FreeCAD is not your system Python. It has numpy and matplotlib; do not count on other packages. `slicer.py` is plain Python and also runs outside FreeCAD.
- A project carries its own copy of `cadkit/`, so it builds anywhere FreeCAD is installed. `cad.py update DIR` refreshes it.

## Booleans

- **Coincident faces break booleans.** Two solids that only just touch (a post standing exactly on a floor, a cutter ending exactly on a face) give invalid shapes or leave a skin of zero thickness. Let a joined feature reach 0.2 mm into the body, and let a cutter overshoot by 0.5 mm on every open side. The features in `cadkit.features` already do.
- **A cut that misses is silent.** `shape.cut(cutter)` returns the shape unchanged when the cutter is in the wrong place. Use `sh.holed` or `sh.cut_all(..., must_cut=True)`.
- **A fuse of things that do not touch is silent too.** The result is a compound of two solids that looks fine on screen. Use `sh.joined` or `sh.fuse_all(..., one_piece=True)`; G002 catches what is left.
- Fuse first, cut after. Cut all the holes of a part in one `cut_all` at the end, so a later joined feature cannot fill a hole again.
- `fuse_all` removes the seams between the pieces (`removeSplitter`). Without that, face counts and the printing check see extra edges.
- Fillets and chamfers go last and fail often on complex edges. Prefer building the rounded or chamfered shape directly: `sh.rbox(..., r, chamfer=...)`, `sh.cone`, `sh.revolve`, a prism on a polygon that already has the chamfer.
- A shape can be a `Compound` holding one solid. Use `shape.Volume`, `shape.BoundBox`, `shape.Solids`; `CenterOfMass` exists only on a solid.

## Measuring

- **`shape.BoundBox` can be several mm too large** round cones, fillets and turned parts. Use `sh.tight_box(shape)` or `sh.size(shape)`.
- `a.distToShape(b)[0]` is the gap between two shapes (`checks.gap`); `a.common(b).Volume` their overlap (`checks.overlap`). Both are slow on big parts: test bounding boxes first (`checks.boxes_apart`).
- `shape.isInside(point, tol, True)` tells whether a point is in the plastic. The checks use it for "is there plastic under this edge".
- Angles in FreeCAD's API are degrees for rotations and radians in `math`. The library takes degrees everywhere.

## Placing and turning

- Draw every part where it sits in the assembly, z up. Do not draw a part "as printed" and move it into place; the bed face is data (`PRINT`), and `sh.on_bed` turns the part for export and for the printing checks.
- `sh.moved`, `sh.rotated`, `sh.mirrored` return copies. FreeCAD's own `translate` and `rotate` change the shape in place, which bites when a shape is reused.
- Copies of a part get numbered names: `screw_lid_1`, `screw_lid_2`. `checks.base_name` strips the number; colours, `PRINT` and `INTENDED` use the name without it.

## Units and files

- Everything is mm. STEP keeps exact geometry (for other CAD); STL is a mesh, written lying on the bed so the slicer opens it the right way up.
- `render.export_part` meshes at 0.05 mm. A coarser mesh shows facets on round faces in the print.

## In the FreeCAD window

- **Touch only your own document.** The review script closes and rebuilds only the document with its own name. Other open documents belong to the user or to other sessions: never close, save or change them.
- **Python modules stay loaded in the window.** After you edit `model.py`, a second run of `review.py` would use the old one; the starter's `review.py` drops `model`, `parts` and `cadkit` from `sys.modules` first. Keep that.
- Colours and transparency need the window (`ViewObject`); headless, the review document is built without them.
- Long jobs block the window. Build and check headless; use the window for looking.

## When FreeCAD raises

| Message | Usual meaning |
| --- | --- |
| `ShapeError: ... the cut removed nothing` | The cutter does not reach the body: check the position in `layout()` and the direction the cutter runs |
| `ShapeError: ... fused into 2 pieces, not one` | The feature is beside the body or only touches it: let it overlap by 0.2 mm |
| `Part.OCCError: BRep_API: command not done` | A fillet or chamfer too large for its edge, or a boolean on bad input: check the inputs with `isValid()` |
| `Null shape` | A cut removed everything, or a prism was made from an open or self-crossing polygon |
| The build prints no RESULT line | The script crashed before the end: read the traceback above |

## FreeCAD 26 and a script's file name

FreeCAD 26 loads the file given to `freecadcmd` as a module, by its name. A file called `build.py` is then taken for the `build` package inside FreeCAD and nothing of yours runs: no output, exit 0. `cad.py` therefore starts every project script through `scripts/fc_launch.py`, which runs it by path. Starting `freecadcmd build.py` by hand works on FreeCAD 1.1 only; use `cad.py`.

A newly installed FreeCAD on macOS must be opened once from Finder before `freecadcmd` works: until then macOS stops the command line without a message in the terminal (exit 137) and shows a "Not Opened" window.
