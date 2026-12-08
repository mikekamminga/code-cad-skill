# presentation.py

A plain Python file beside `model.py`. All of it is optional; without it you get three default shots in the project's CAD colours. It is imported by FreeCAD, so it may use `Part` to draw better stand-ins.

| Name | What it is |
| --- | --- |
| `FILAMENT` | `{part: "finish:colour"}` for printed parts; `"*"` for the rest. Finish alone keeps the CAD colour |
| `COLOURWAYS` | `{name: {part: "finish:colour", ..., "backdrop": name}}`: other colour schemes, chosen with `--colourway` or per shot |
| `BACKDROP` | `paper`, `warm`, `white`, `slate`, `night`, `sage`, `sky` or a hex colour |
| `KINDS` | `{name: kind}` for what is not printed: `steel_black` (default for hardware), `steel_zinc`, `steel_brushed`, `stone`, `rubber`, `handle`, `plain` |
| `SKIP` | Names left out of every picture (default `["counter"]`) |
| `PRINT_UP(L)` | `{part: (x, y, z)}`: the print direction, as assembled, of parts drawn tilted. Others follow `PRINT[part]["bed_face"]` |
| `STAND_INS(L)` | `{name: shape}`: better-looking stand-ins. `knife_1`, `knife_2` replace the model's `knife` and go on in its step |
| `EXPLODE` or `EXPLODE(L)` | `{part: (dx, dy, dz)}` in mm. Without it each part moves back out along its assembly step's direction by `EXPLODE_GAP` |
| `LAYER`, `LINE` | Layer height and line width in mm (0.2, 0.42) |
| `SHOTS` | The stills, see below |
| `FILM` | The cuts of the film, see below |
| `MOTION(L)` | `{name: dict(...)}`: how the thing moves in use, see below |

## Shots

```python
dict(name="hero", az=-40, el=20, focal=85)
dict(name="clamp", az=-72, el=10, focal=105, parts=["knob", "pad"], margin=2.0, fstop=18, mood="hard")
```

| Field | Meaning |
| --- | --- |
| `az`, `el` | Where the camera stands, degrees. az 0 looks along +y (FreeCAD's front view), 90 looks along -x; el is height above the horizon |
| `focal` | Lens in mm on a 36 mm sensor. 85 to 105 for product shots, 50 to 60 for a view as the user sees it |
| `parts` | Frame these parts only (a close-up). Or `box=[x0, y0, z0, x1, y1, z1]` in mm |
| `margin` | 1.1 fills the frame; 2 leaves the subject half the frame |
| `fstop` | Depth of field. Leave out for everything sharp; 16 to 22 for close-ups |
| `explode` | 0 to 1 |
| `hide` | Parts left out of this shot |
| `mood` | `soft` (default) or `hard`: a small key light that rakes across layer lines |
| `light_turn` | Degrees to turn the lights round the subject when it sits in its own shadow |
| `colourway`, `backdrop`, `size`, `samples`, `true_layers` | Per-shot overrides |
| `labels`, `title` | `labels=[dict(part="knob", text="Clamp knob", note="one line more")]`; `at=(x, y, z)` in place of `part` for an exact point; `side="left"` to force a side |

## Film

A list of cuts. Each starts where the last ended.

```python
FILM = [dict(seconds=5, shot="hero", orbit=360),            # a full turn
        dict(seconds=2, shot="exploded", explode=1.0),      # move to the exploded shot while coming apart
        dict(seconds=1.5, orbit=25),                        # drift
        dict(seconds=3.5, shot="hero", assemble=True),      # parts go on in assembly order
        dict(seconds=1.5, shot="use"),
        dict(seconds=4.5, motion="stroke", cycles=3)]       # it working
```

`shot` moves the camera there; `orbit` adds a turn; `explode` is where the parts end up; `assemble=True` puts parts on one step after another; `motion` plays a movement `cycles` times; `hide` leaves parts out. The layer size is fixed for the whole film so the lines do not crawl.

## Motion

```python
def MOTION(L):
    return {"stroke": dict(parts=[...], slide_dir=(x, y, z), slide=62.0,      # mm each way
                           pivot=(x, y, z), swing_axis=(x, y, z), swing=11.0,  # degrees each way
                           lag=0.9)}                                           # swing runs this far (rad) ahead of the slide
```

The named parts slide along a line and swing about an axis, both as a sine. Take the numbers from `layout()` and stay inside the limits the build checked, or the film shows a movement the real thing cannot make.
