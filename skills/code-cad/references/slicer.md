# The slicer as a second opinion

Read when: the slicer check failed, is missing, or the printer is not the one named in `build.py`.

The shape checks (P rules) reason about faces. The slicer is the program that will really turn the part into lines, so the build asks it too: does it slice, would it add support, how long and how much plastic. Where the two disagree, look.

## What runs

`cadkit/slicer.py` drives the command line of Bambu Studio (also tried: nothing else yet; OrcaSlicer has a similar command line and profile layout and should need little change, but that is untested). It:

1. reads the system profiles for the machine, the process and the filament by name, and flattens them (a system profile only holds what differs from its parent; the command line needs the whole thing);
2. switches support on, with bridges up to the process profile's `bridge_max` left alone;
3. slices the STL as it lies on the bed, in a temporary home folder, with a time limit;
4. reads the result: error or not, minutes, grams, layers, and how many runs of support it drew.

`doctor` shows whether a slicer was found. Without one the build reports `SKIP X501` and counts it as not checked: say so to the owner. `SLICER=/path/to/binary` points at another install.

## Choosing profiles

In `model.py`:

```python
SLICER = dict(machine="Bambu Lab H2D 0.4 nozzle", process="0.20mm Standard @BBL H2D",
              filament={"PETG": "Generic PETG @BBL H2D", "TPU": "Bambu TPU 95A HF @BBL H2D 0.4 nozzle"})
```

The names must be system profiles of the installed slicer. List them:

```bash
python3 <skill>/scripts/cadkit/slicer.py
```

or in Python: `slicer.list_profiles("machine", "0.4 nozzle")`, `slicer.list_profiles("filament", "PETG")`. Names differ by printer: for the H2D the process and filaments end in `@BBL H2D`; for the X1 Carbon the process is `0.20mm Standard @BBL X1C` and the filament plain `Generic PETG`. If X501 says a profile does not exist, list and pick. Keep `SLICER`, `PROCESS` and `PRINTER` in step: the same nozzle, layer height and printer. Ask the owner which printer and filament they have; do not assume.

A row of `PRINT` may ask for more than the standard: `dict(bed_face="-y", material="PETG", count=1, walls=6, infill=40)`. The build passes that to the slicer (`wall_loops`, `sparse_infill_density`) and writes it in `bom.md`, so the time and weight are for the part as it must be printed. The owner has to set the same in their slicer.

## Reading the result

| Finding | Meaning | Do |
| --- | --- | --- |
| X501 fails with an error text | The slicer refused: wrong plate for the filament, part too big, profile names that do not exist | Read `out/slice/<part>/slicer.log`; fix names or `bed_type` |
| X502: support runs > 0 | The slicer wants support somewhere the shape checks passed | Open `out/slice/<part>/sliced.3mf` in the slicer, find the support, fix the shape or accept it with a reason |
| X503 | The slicer's own warnings | Read them |
| X510, X511 | Minutes and grams | They go into `bom.md`; a part over a few hours deserves a fit piece first |

Things learned the hard way:

- A printer with two nozzles needs the filament given once per nozzle and fails with "filaments can not be mapped" on raw system profiles; flattening the profiles cures it. `slice_stl(..., filaments=2)` loads the filament twice if a profile needs it.
- The plate matters: a filament may be refused on a plate it is not meant for. `bed_type="Textured PEI Plate"` is the default here.
- The G-code's "Bridge" and "Floating vertical shell" lines are not a sign of trouble: sound parts have them (a top skin over infill, a wall starting on a skin). The only signal used is support the slicer adds.
- A slicer started from the command line can pop up a dialog left over from an earlier crash and hang; the temporary home folder prevents that.

## What the slicer does not tell you

It does not know the part's purpose: it will happily slice an arm standing up. It does not measure fits. Its time is for its own default speeds. And slicing is not printing: warping, stringing and a clip's feel only show on the printer.

## Running it by hand

```bash
python3 <skill>/scripts/cadkit/slicer.py part.stl out_dir "Bambu Lab H2D 0.4 nozzle" "0.20mm Standard @BBL H2D" "Generic PETG @BBL H2D"
```

prints the result as JSON.

`<skill>` in the commands is this skill's folder, the one that holds `SKILL.md`.
