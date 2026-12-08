---
name: product-render
description: Show a design as a finished product before it is made - studio pictures in Blender that look 3D printed (layer lines, top fill, plate texture, real filament colours), close-ups, exploded and labelled views, a short film (turntable, taking apart, going together, the mechanism moving) and a web page to turn the model, explode it and step through its assembly. Works from a code-cad project (FreeCAD Python). Use when the user wants renders, product shots, a presentation, a video or an interactive 3D view of a part or assembly, wants to see what a print will look like, or asks for materials that look like PLA or PETG in Blender. Not for checking whether a part prints or fits (that is code-cad), and not for slicer previews of real toolpaths.
---

# Product render: show the design as if it exists

A code-cad project says what the parts are. This skill photographs them: one command exports the assembly from FreeCAD, Blender lights it in a studio and renders it with materials made for printed plastic, and a web page lets anyone turn it round.

Needs FreeCAD's command line (`freecadcmd`), Blender 4.2 or newer (tested with 5.3; set `BLENDER=/path` if it is not found), and for labels and films Pillow and `ffmpeg`.

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py init DIR       # a starter presentation.py in the project
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py all DIR        # export, every still, the viewer
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py stills DIR hero clamp --size 1200x800 --samples 64    # two shots, quick
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py stills DIR hero --colourway bone
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py film DIR --draft      # every 8th frame, small: under a minute
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py stills DIR hero --set oak # in a place: worktop, wall, window light, props (oak, concrete, walnut, slate)
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py film DIR --fps 24     # the walk-through film: run it in the background
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py film DIR promo --size 1080x1920    # a named film, vertical, with captions
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py viewer DIR     # out/render/viewer: serve the folder, open index.html
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py library DIR    # print-materials.blend: the materials as Blender assets
```

Everything lands in `DIR/out/render`. `--keep` also saves `studio.blend` to open and adjust by hand.

## The rules that matter most

1. **Look at every picture you made before you show it.** A render that ran is not a render that is right. Open the PNG and answer the questions under "Looking" below. Iterate small (`--size 1200x800 --samples 64`, about 20 s a shot), render large once.
2. **The picture is not a check.** It shows what the design looks like, not that it prints, fits or holds. Never use a render as evidence for those; that is the code-cad build's job. Say so when you hand pictures over.
3. **Say what is drawn truer than life and what is not.** Layers are drawn coarser than real in wide shots (see below), filament colours are near the common spool colours and not measured, stand-ins (a knife, a board, a hand) are as good as you drew them.
4. **Films take long: draft first.** A draft proves the cuts and the motion in a minute. A full film is about 5 to 10 seconds a frame at 720p on a fast laptop, more at 1080p. Then render the film in the background and tell the user how long it will take.
5. **The model stays the source.** Do not fix a shape in Blender. Change `model.py`, export again.

## The work, in order

1. **Read the project.** `model.py` must build (`cad.py build DIR` ends in `ok`). Note which parts are printed, their bed faces (`PRINT`), the assembly `steps()` and what moves in use.
2. **Write `presentation.py`** beside `model.py` (start from `init`). It holds only data: filaments, colourways, shots, labels, the film, the motion. The fields are in `references/presentation.md`.
3. **Choose the look.** One body colour and one accent reads as a product; three hues read as a toy. Pick a backdrop that separates the body: dark parts on `paper` or `warm`, light parts on `slate`. Offer the user a second colourway rather than asking first.
4. **Stills, small.** hero, rear, the view a user has, exploded, and a close-up of every joint, clamp or control someone will touch. Fix framing and light.
5. **Stills, large.** 2400 x 1600, 256 samples.
6. **Labels.** A shot with `labels=[...]` also gives `NAME_labelled.png`. Label what a person would ask about, in their words, six or seven at most.
7. **Film, draft then full.** Two kinds. The walk-through is one continuous take: turn, take apart, put together in assembly order, show it working. The promo is hard cuts: close details in low light with a caption each, the thing working, then the whole product and its name; render it wide and vertical. Look at a contact sheet of the draft frames: is each caption clear of the product, does anything fly out of frame?
8. **Viewer.** Serve `out/render/viewer` (it needs a web server, not a `file://` link) and open it for the user.
9. **Hand over.** The pictures, the film, the viewer, and what is not true to life.

## How the printed look is made

`scripts/bl_materials.py` builds one node group, **FDM Plastic**, driven by two facts per part that the export reads from the project: which way was up on the printer, and where the bed was.

| Where on the part | What is drawn |
| --- | --- |
| Walls | One rounded bead per layer; every layer a little different in strength and shade; beads wander slightly along their length |
| Top faces | Straight fill lines one extrusion wide, at 45 degrees |
| The face that lay on the bed | The grain of a textured plate; rougher, no gloss coat |
| Undersides off the bed | Coarser, rougher lines, as bridges and overhangs print |
| Sharp CAD edges | A 0.25 mm rounded highlight (Bevel node): no geometry is changed |

Far from the camera a 0.2 mm layer is smaller than a pixel. Two things then happen. The beads fade and the highlight stretches across the layers instead (anisotropy), which is what a print does at arm's length. And each shot draws its layers a whole number of times coarser, so that a layer is never under about 2.4 pixels: without that a print in a wide shot looks injection moulded. A close-up draws true 0.2 mm layers. `true_layers=True` on a shot turns the coarsening off.

Finishes: `pla`, `pla_matte`, `pla_silk`, `petg`, `abs`, `pla_cf`. Colours by name (`graphite`, `bone`, `orange`, ...) or hex: `"pla_matte:graphite"`, `"petg:#11aa55"`. Other materials: `steel_black`, `steel_zinc`, `steel_brushed`, `stone`, `rubber`, `handle`, `plain`. Colour is kept as it is by the view transform "Khronos PBR Neutral"; a filmic transform turns orange to salmon.

A part drawn tilted in the assembly prints in another direction than the world's: give its direction in `PRINT_UP`.

## Looking

For every still:
- Is the whole subject inside the frame, with air round it? Is anything cut by the edge that should not be?
- Can you tell the parts apart from the backdrop and from each other? Is the body's form readable, or one dark mass?
- Do the layer lines run the way each part really prints? (Wrong direction means a wrong `PRINT_UP` or bed face.)
- Is the brightest area still coloured, not white? Is the darkest part still showing form?
- In a close-up: is the thing the shot is named for sharp and near the middle?
- Exploded: is every part clear of the others, in the order it goes on, and nothing below the floor?
- Labels: does each line end on its part, without crossing another label?

For a film draft: does every cut start where the last ended, is anything flying out of frame, does the motion stay inside the real limits of the mechanism?

## What this does not do

Seams, stringing, supports' scars, ghosting and first-layer squish are not drawn. The top fill has no outline loops. Multi-colour within one part is not supported. The viewer's materials are simpler than the renders' (no top fill, no plate grain). None of this is a slicer preview: for real toolpaths, slice.

## Reference pages

| Page | Read when |
| --- | --- |
| `references/presentation.md` | Writing or changing `presentation.py`: every field, shots, labels, film cuts, motion |
| `references/studio.md` | A picture is too dark, flat, washed out or badly framed; adding a finish, a colour or a backdrop; working by hand in Blender |
