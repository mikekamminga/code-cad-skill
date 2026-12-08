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
| `EXPLODE` or `EXPLODE(L)` | `{part: (dx, dy, dz)}` in mm. Without it each part moves back out the way it went on, one `EXPLODE_GAP` (default 0.3 of the largest size) further for every assembly step, so the first step stays put |
| `LAYER`, `LINE` | Layer height and line width in mm (0.2, 0.42) |
| `SET`, `PROPS`, `FINISH` | A place to stand it in, things beside it, what the camera adds: see "A place to stand" |
| `SHOTS` | The stills, see below |
| `FILM`, `FILMS` | The walk-through film; named films such as a promo: see "Film" |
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
| `fstop` | Depth of field. Leave out for everything sharp (in a set: chosen from the subject's size so its middle is sharp and the wall soft); 16 to 22 for close-ups in the studio, 5.6 to 11 in a set |
| `explode` | 0 to 1 |
| `hide` | Parts left out of this shot |
| `mood` | `soft` (default) or `hard`: a small key light that rakes across layer lines; `drama`: low key, for a dark backdrop. In a set the default is `window` (daylight from the side) or, in a dark set, `evening` (one warm lamp) |
| `light_turn` | Degrees to turn the lights round the subject when it sits in its own shadow |
| `colourway`, `backdrop`, `set`, `props`, `finish`, `size`, `samples`, `true_layers` | Per-shot overrides. `set="studio"` keeps a shot on the paper sweep when the project has a `SET` |
| `labels`, `title` | `labels=[dict(part="knob", text="Clamp knob", note="one line more")]`; `at=(x, y, z)` in place of `part` for an exact point; `side="left"` to force a side |

## A place to stand: sets, props, camera finish

On the paper sweep a product looks like a catalogue entry. In a set it looks photographed: a worktop, a wall behind it, light from a window at the side, things beside it, the background out of focus.

```python
SET = "oak"            # every shot stands here unless it says set="studio"; or leave it out and pass --set oak
PROPS = [dict(kind="towel", at=(-330, 215), turn=14, size=(300, 190), colour="#d8d1c2", stripe="#3d5a73"),
         dict(kind="bowl", at=(330, 175), r=62, fill=0.7),
         dict(kind="drops", at=(-60, -135), spread=(170, 70), n=46, seed=7)]     # mm, on the worktop
FINISH = "soft"        # what the camera adds: clean (nothing), soft, film (more glow, darker corners, more grain)
```

| Set | Worktop | Wall | Light |
| --- | --- | --- | --- |
| `oak` | pale oak staves | white glazed tiles | daylight |
| `concrete` | grey cast concrete | pale plaster | daylight |
| `walnut` | dark walnut staves | charcoal plaster | one warm lamp, evening |
| `slate` | honed black stone | near-black plaster | one warm lamp, evening |

Everything is made from nothing in `bl_set.py`: no texture files to find. A shot or a film may name its own `set`, `props=False`, `finish`. In a set a shot without `fstop` gets one worked out from its size. A whole-product shot wants a low camera (`el` 12 to 16) so the wall shows, and f/8 to f/11; a close-up wants f/5.6. Put props where they do not touch the product from any shot you use: look at the plan of the part boxes in `scene.json`. The picture as rendered is kept in `raw/`; the finish is put on a copy.

## Film

`FILM` is the plain walk-through; `FILMS = {name: dict(cuts=[...], backdrop=, colourway=, floor="gloss", fps=24)}` holds named films, rendered with `render.py film DIR name`. `--size 1080x1920` gives a vertical film (`name_vertical.mp4`): shots are framed again for the tall picture, so one storyboard serves both.

A film is a list of cuts. There are two kinds.

**A continuous take**: a cut without `start` carries on from where the last ended.

```python
FILM = [dict(seconds=5, shot="hero", orbit=360),            # a full turn
        dict(seconds=2, shot="exploded", explode=1.0),      # move to the exploded shot while coming apart
        dict(seconds=3.5, shot="hero", assemble=True),      # parts go on in assembly order
        dict(seconds=4.5, motion="stroke", cycles=3)]       # it working
```

**A hard cut**: `start` jumps to a shot (a name, or a shot written in place), then the camera makes one slow steady move. This is what makes a film look like an advertisement and not a demonstration.

```python
CLOSE = dict(focal=105, fstop=8, mood="drama")
FILMS = {"promo": dict(backdrop="night", floor="gloss", fps=24, cuts=[
    dict(start=dict(CLOSE, parts=["knob"], az=-82, el=8, margin=2.2), seconds=2.2, orbit=14, push=0.9,
         caption="Clamp the stone."),
    dict(start=dict(az=-40, el=14, focal=85, mood="drama"), explode_start=1.0, assemble=True, seconds=2.6),
    dict(start=dict(az=-56, el=18, focal=85, margin=1.25, mood="drama"), seconds=3.2, orbit=18, push=0.94,
         caption="Product name", sub="one line under it", title=True, fade_out=0.6)])}
```

| Field | Meaning |
| --- | --- |
| `seconds` | Length of the cut. Two to three seconds for a close-up, four or five for the thing working |
| `shot` | Move the camera to this shot during the cut |
| `start` | Hard cut to this shot first |
| `orbit`, `rise`, `push` | The move: degrees round, degrees up, end distance as a share of the start (0.9 pushes in) |
| `explode`, `explode_start`, `assemble` | Where the parts end up; where they start after a hard cut; put them on step by step |
| `motion`, `cycles` | Play a movement |
| `light_from`, `light_to` | Degrees the lights turn round the subject during the cut: light sweeping over layer lines |
| `mood`, `fstop`, `hide`, `true_layers` | As for a shot |
| `caption`, `sub`, `title`, `caption_side` | Words on the picture. `\n` breaks a line; `title=True` is large and centred; side `top`, `bottom` or `middle` |
| `fade_in`, `fade_out` | Seconds from or to black |

Captions are drawn after rendering, on copies of the frames (`frames_NAME/titled`), so changing words costs seconds: run the film again with `--resume`. Each caption is dark or white by what lies under it. Wide films put captions bottom left and titles top centre; vertical films put both top centre. Frame the last cut loose (`margin` 1.5 or more) so the title has room.

Writing a film that sells: open close, on a detail, in low light; one idea per cut, said in at most five words; show the thing working in the middle; put the whole product and its name last. Fifteen to twenty seconds is enough. Keep every move slow and in one direction.

The layer size is fixed within a take so the lines do not crawl; a hard cut may change it.

## Motion

```python
def MOTION(L):
    return {"stroke": dict(parts=[...], slide_dir=(x, y, z), slide=62.0,      # mm each way
                           pivot=(x, y, z), swing_axis=(x, y, z), swing=11.0,  # degrees each way
                           lag=0.9)}                                           # swing runs this far (rad) ahead of the slide
```

The named parts slide along a line and swing about an axis, both as a sine. Take the numbers from `layout()` and stay inside the limits the build checked, or the film shows a movement the real thing cannot make.
