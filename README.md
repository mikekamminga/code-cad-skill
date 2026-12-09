# code-cad

A skill for coding agents (Claude Code and others that read `SKILL.md`) to design physical parts as code and check them before anyone prints them.

The agent writes a part as a small Python project. One command builds it in FreeCAD, measures it against the rules of the process that will make it, asks a slicer for a second opinion, and ends in one line:

```
RESULT: 2 printed parts, 56 x 51 x 24 mm, 2 warnings: ok
```

The checks work like a linter for objects: each finding has a rule number, a part, a place and a fix.

| Family | What is checked |
| --- | --- |
| G | Solids are valid and in one piece; a cut that misses or a feature that floats is an error |
| A | Parts do not overlap; each part can reach its place in the order of assembly; each screw's tool has room; tolerance stacks |
| P | Printing on the chosen bed face without support: overhangs, ceilings, bridges, thin walls and skins, whole lines and layers, bed size |
| S | Plastic round heat-set inserts; bending in arms; strain in clips |
| M | Sizes of bought parts and printer numbers that nobody has measured yet |
| B | What changed since the build you last accepted |
| X | The slicer: does it slice, would it add support, time and plastic |
| R | The project's own requirements |

**Status: version 0.6.** 3D printing (FDM, 0.4 mm nozzle) is the only process built. The library, the checks, the starter project and one example run and are tested with planted faults. A fresh agent given only this skill and a six-line brief designed the wall hook that is now the second example; what it found unclear was fixed (see `evals/README.md`). **One design has been printed** (a guided whetstone jig of eight parts); the first fault found on the print, side fins cut loose by a window, became the joint check and the load simulation below. The test pieces for calibrating a printer have been built and sliced but not printed. The process numbers come from published guides, each with its source; see `docs/research`.

The starter project, as the build draws it (assembled, cut open, exploded in the order of assembly):

![The starter: a small case for a circuit board](docs/img/starter-assembled.png)

Each part as it lies on the bed. Blue is the face on the bed, amber a bridge, red would be a face that needs support:

![The starter's two parts as printed](docs/img/starter-print.png)

The second example, designed by a fresh agent from a six-line brief with only this skill:

![A wall hook for a coil of cable](docs/img/wall-hook-assembled.png)

## Two skills

| Skill | What it does |
| --- | --- |
| `code-cad` | Design a part as code and check it before printing (the rest of this page) |
| `product-render` | Show the design as a finished product, in Blender |

### Loads, simulated

A part that carries something gets a load case: where it is held, where it is pushed, how hard, how far it may move. The build meshes it and solves it with the CalculiX solver that comes with FreeCAD, in 10 to 20 seconds a case, and reports how far it moves, the stress, the pull across the layers, and the force at which the first limit is reached. A printed part is counted as a skin of walls round sparse infill, from the walls and infill it will be printed with; a push test on the print (a bottle of water and a ruler) replaces that estimate.

Ribs, fins and gussets are joined with `sh.stiffened()`. The build then measures how much of each one's footing is left after all the cuts, and re-runs each load without it to say what it is worth: "side fins, 18 % of the plastic, 10 times stiffer sideways, 1.05 times along the stroke".

### A hardware library

Screws (cap, button, countersunk, hex, set, self-tapping, wood), nuts (hex, thin, nyloc, square), washers, heat-set inserts, magnets, bearings, springs, dowel pins and rubber feet in standard sizes, M2 to M8: `from cadkit import hardware as hw`, then `hw.cap_screw("M3", 12)`. Plain solids for the checks; with sockets, chamfers and knurls for pictures (`CADKIT_DETAIL=render`, set by the render skill). `cadkit.features` cuts the hole, well, trap or pocket that matches each. Where each table was read from, and which numbers are from memory, is in `docs/research/hardware-dimensions.md`. Threads are not drawn.

![The hardware library at render detail](docs/img/hardware.png)

### product-render

One command exports a code-cad project from FreeCAD and photographs it:

```bash
python3 skills/product-render/scripts/render.py all DIR
```

- **Pictures that look printed.** A bead per layer on walls, wall loops and fill lines on top faces, a textured PEI or smooth plate on the face that lay on the bed, fuzzy skin, each from the part's own print direction, layer height and line width. Filament finishes and colours by name, or a real spool: `"bambu:PLA Matte/Charcoal"` (Bambu Lab's whole range, from Bambu Studio's own table).
- **Shots.** Hero, close-ups with depth of field, exploded in the order of assembly with clashing parts moved apart, labelled views, colourways.
- **Settings.** The paper studio, or a worktop by a window with a wall behind and props beside it (`--set oak`); surfaces generated, the room's light a CC0 photograph from Poly Haven fetched once.
- **Films.** A walk-through (turn, take apart, put together, the mechanism moving) and captioned promos with hard cuts, wide and vertical; `--keep` saves each as a Blender file that plays on the timeline.
- **A web viewer.** Turn the model, explode it, step through its assembly, watch the films.

![A printed jig on an oak worktop](docs/img/render-set.jpg)

![Every Bambu Lab PLA Matte colour on a textured plate](docs/img/render-filaments.jpg)

![Layer lines in a close-up](docs/img/render-closeup.jpg)

![The starter project, exploded, with no set-up at all](docs/img/render-starter-exploded.jpg)

It needs Blender 4.2 or newer (tested with 5.3 on Apple silicon), and Pillow and `ffmpeg` for labels, captions and films. **Status:** run end to end on three projects: a jig of eight printed parts, the untouched starter, and a plate of 25 samples that a fresh agent built from the documentation alone (its findings are in `evals/README.md`). The pictures show what a design looks like; they are not a check that it prints or fits, and stringing and motion blur are not drawn.

## What you need

- FreeCAD with its command line `freecadcmd` (tested with FreeCAD 1.1 and 26.3 on macOS).
- Optional: Bambu Studio, for the slicer check. Without it that check is reported as not done.
- Python 3 for the wrapper script. Nothing to install with pip: the checks use what ships inside FreeCAD.

## Install

As a plugin, from GitHub:

```bash
claude plugin marketplace add mikekamminga/code-cad-skill
```

```bash
claude plugin install code-cad@code-cad-skill
```

From a clone, give the path of the folder in place of `mikekamminga/code-cad-skill`. Or as a plain skill: copy or link the folder `skills/code-cad` into `~/.claude/skills/`.

To get a newer version later:

```bash
claude plugin marketplace update code-cad-skill
```

```bash
claude plugin update code-cad@code-cad-skill
```

Then ask for a part in plain words ("design a wall mount for this router, it is 160 by 110 by 30 mm, two screws"), or check the set-up first:

```bash
python3 skills/code-cad/scripts/cad.py doctor
```

## Try it by hand

```bash
python3 skills/code-cad/scripts/cad.py new /tmp/demo
```

```bash
python3 skills/code-cad/scripts/cad.py build /tmp/demo
```

The starter is a small case for a circuit board: base, lid, heat-set inserts, a window for a plug. A second example, one loaded part screwed to a wall, starts with `cad.py new /tmp/hook wall-hook`. Look at `/tmp/demo/out/view_assembled.png` and `view_print.png`, then break it on purpose:

```bash
python3 skills/code-cad/scripts/cad.py sweep /tmp/demo GAP=0.2,1.0,3.0
```

## What is in here

```
skills/code-cad/
  SKILL.md              the method: rules, stages, commands (what the agent reads first)
  references/           pages the agent reads when needed: printing rules with sources, the
                        checks rule by rule, assembly, looking at pictures, FreeCAD pitfalls,
                        calibration, the slicer, past mistakes, other processes, the API
  scripts/cad.py        new, build, sweep, accept, review, coupons, parts, update, doctor
  scripts/cadkit/       the library: shapes, features, fasteners, process profiles, checks,
                        assembly steps, strength sums, tolerance stacks, pictures, review
                        document, slicer, bill of materials, test pieces
  assets/template/      the starter project (a board case)
  assets/examples/      further examples: wall-hook
tests/test_checks.py    every rule with a shape that must fail it and one that must pass
evals/                  small design briefs for trying the skill with a fresh agent
docs/research/          what the rules are based on: every number with where it was read
tools/make_api.py       writes references/cadkit-api.md from the docstrings
```

## Working on the skill

```bash
python3 skills/code-cad/scripts/cad.py build tests test_checks.py
```

runs the tests (about a minute with the slicer, a few seconds with `NO_SLICE=1`).

```bash
python3 tools/make_api.py
```

after changing the library, and

```bash
claude plugin validate .
```

before sharing.

When a mistake gets past the build, the lasting fix is a check with a planted fault in the tests, and a line in `skills/code-cad/references/mistakes.md`. When a print teaches something, the number goes into a process profile with `measured()`.

## Adding a process

Laser cutting, sheet metal and milling are not built. `skills/code-cad/references/other-processes.md` says what carries over (most of it) and what each needs: a profile, checks with planted faults, features, test pieces.

## Licence

MIT, see [LICENSE](LICENSE).
