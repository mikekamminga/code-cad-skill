---
name: product-render
description: Show a design as a finished product before it is made - studio pictures in Blender that look 3D printed (layer lines, top fill, plate texture, real filament colours), close-ups, exploded and labelled views, a short films (a walk-through; a captioned promo in wide and vertical), settings to stand it in (a worktop, a wall, window light, props) and a web page to turn the model, explode it and step through its assembly. Works from a code-cad project (FreeCAD Python). Use when the user wants renders, product shots, a presentation, a video or an interactive 3D view of a part or assembly, wants to see what a print will look like, or asks for materials that look like PLA or PETG in Blender. Not for checking whether a part prints or fits (that is code-cad), and not for slicer previews of real toolpaths.
---

# Product render: show the design as if it exists

A code-cad project says what the parts are. This skill photographs them: one command exports the assembly from FreeCAD, Blender lights it in a studio and renders it with materials made for printed plastic, and a web page lets anyone turn it round.

Needs FreeCAD's command line (`freecadcmd`), Blender 4.2 or newer (tested with 5.3; set `BLENDER=/path` if it is not found), and for labels and films Pillow and `ffmpeg`.

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py init DIR       # a starter presentation.py in the project
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py all DIR        # export, every still, the viewer
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py export DIR     # after any change to model.py or presentation.py
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py stills DIR hero clamp --size 1200x800 --samples 64    # two shots, quick
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py stills DIR hero --colourway bone
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py stills DIR hero --set oak      # on a worktop, by a window, with props
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py film DIR --draft               # the walk-through, every 8th frame, small: a minute
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py film DIR promo --draft         # a named film from FILMS
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py film DIR promo --size 720x1280 # full, vertical: run it in the background
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py film DIR promo --resume        # words or finish changed: no frame is rendered again
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py viewer DIR     # out/render/viewer: serve the folder, open index.html
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py films DIR      # list the films made so far in the viewer again
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py film DIR promo --keep         # also promo.blend: the film as a timeline to play in Blender
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py filaments DIR PLA Matte      # the Bambu Lab colours by name
python3 ${CLAUDE_SKILL_DIR}/scripts/render.py library DIR    # print-materials.blend: the materials as Blender assets
```

Everything lands in `DIR/out/render` (`--out FOLDER` for a trial beside it): `NAME.png` and a `NAME.jpg` a tenth its size, `NAME.mp4`, `viewer/`. `--keep` also saves `studio.blend` to open and adjust by hand. A mistake in a name (a shot, a set, a film) ends in a line starting `FAILED:` that lists the names there are.

## The rules that matter most

1. **Look at every picture you made before you show it.** A render that ran is not a render that is right. Open the PNG and answer the questions under "Looking" below. Iterate small (`--size 1200x800 --samples 64`, about 20 s a shot), render large once.
2. **The picture is not a check.** It shows what the design looks like, not that it prints, fits or holds. Never use a render as evidence for those; that is the code-cad build's job. Say so when you hand pictures over.
3. **Say what is drawn truer than life and what is not.** Layers are drawn coarser than real in wide shots (see below), filament colours are near the common spool colours and not measured, stand-ins (a knife, a board, a hand) are as good as you drew them.
4. **Settle the look on stills, then film.** A still takes under a minute, a film half an hour: choose the set, the light, the colourway and the framing of every cut as stills first. Then a draft film (a minute) proves the cuts, the motion and the captions; look at a contact sheet of its frames. Only then the full film, in the background, with the time said to the user: about 2 seconds a frame at 720p on an M3 Max, three times that at 1080p.
5. **One render at a time.** Two renders share one graphics chip and each takes twice as long; queue them (`a && b`) and the first is watchable sooner. A queued command reads the scripts and `scene.json` when it starts, so do not change either under a queue: try things with `--out`.
6. **The model stays the source.** Do not fix a shape in Blender. Change `model.py`, export again.

## The work, in order

1. **Read the project.** `model.py` must build (`cad.py build DIR` ends in `ok`). Note which parts are printed, their bed faces (`PRINT`), the assembly `steps()` and what moves in use.
2. **Write `presentation.py`** beside `model.py` (start from `init`). It holds only data: filaments, colourways, shots, labels, the film, the motion. The fields are in `references/presentation.md`.
3. **Choose the look.** One body colour and one accent reads as a product; three hues read as a toy. Pick a backdrop that separates the body: dark parts on `paper` or `warm`, light parts on `slate`. Offer the user a second colourway rather than asking first.
4. **Stills, small.** hero, rear, the view a user has, exploded, and a close-up of every joint, clamp or control someone will touch. Fix framing and light. The paper studio shows the object; a set (`--set oak`) shows it as a photograph of a thing someone owns. Use the studio for exploded and labelled views and the set for hero, in-use and close-up shots, with a lower camera and `PROPS` that say where it is used.
5. **Stills, large.** 2400 x 1600, 256 samples.
6. **Labels.** A shot with `labels=[...]` also gives `NAME_labelled.png`. Label what a person would ask about, in their words, six or seven at most.
7. **Film, draft then full.** Two kinds. The walk-through is one continuous take: turn, take apart, put together in assembly order, show it working. The promo is hard cuts: close details in low light with a caption each, the thing working, then the whole product and its name; render it wide and vertical. Look at a contact sheet of the draft frames: is each caption clear of the product, does anything fly out of frame?
8. **Viewer.** Serve `out/render/viewer` (it needs a web server, not a `file://` link) and open it for the user. Every film made is copied into it and plays under its Films button.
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

Layers are always drawn at their true height and lines at their true width, from each part's own print settings. Far from the camera a 0.2 mm layer is smaller than a pixel: the beads then fade and the highlight stretches across the layers instead (anisotropy), which is what a print does at arm's length. A wide shot therefore shows little of the layers, as a photograph would; the close-ups show them. `coarse_layers=True` on a shot draws them a whole number of times coarser so that a small picture still reads as printed, at the price of being out of scale.

Per part, from `PRINT_LOOK`: layer height and line width, a textured PEI or smooth plate on the bed face, fuzzy skin, wall loops round top faces, a seam.

Real spools: `"bambu:PLA Matte/Charcoal"` takes the colour Bambu Studio lists for that filament (all types and colours; `render.py filaments . PLA Matte`). A maker's swatch is a screen colour, not a measurement of printed plastic; pure black and white are pulled in to what plastic can be.

Finishes: `pla`, `pla_matte`, `pla_silk`, `petg`, `abs`, `pla_cf`.

The plain studio is exposed for the product, as a photographer does with a grey card: a face in full light comes out at about the filament's own colour, white keeps its surface, and the paper behind is light, not burnt out. A mostly dark product is opened up by up to a stop, as a photographer would, so that black parts keep their shape. Compare a colour you know against its swatch before trusting the rest; `EXPOSURE` in presentation.py moves it. Colours by name (`graphite`, `bone`, `orange`, ...) or hex: `"pla_matte:graphite"`, `"petg:#11aa55"`. Other materials: `steel_black`, `steel_zinc`, `steel_brushed`, `stone`, `rubber`, `handle`, `plain`. Colour is kept as it is by the view transform "Khronos PBR Neutral"; a filmic transform turns orange to salmon.

A part drawn tilted in the assembly prints in another direction than the world's: give its direction in `PRINT_UP`.

## Looking

For every still:
- Is the whole subject inside the frame, with air round it? Is anything cut by the edge that should not be?
- Can you tell the parts apart from the backdrop and from each other? Is the body's form readable, or one dark mass?
- Do the layer lines run the way each part really prints? (Wrong direction means a wrong `PRINT_UP` or bed face.)
- Is the brightest area still coloured, not white? Is the darkest part still showing form?
- In a close-up: is the thing the shot is named for sharp and near the middle?
- Exploded: is every part clear of the others, in the order it goes on, and nothing below the floor? (The export moves clashing parts apart and says which: check they still read as belonging where they go.)
- Labels: does each line end on its part, without crossing another label?

In a set: is there a shadow that says where the light is? Is the wall soft and the subject sharp? Does any prop touch or hide the product, or draw the eye from it? Is white (a bowl, tiles) still white and not grey or burnt?

For a film draft: does every cut start where the last ended, is anything flying out of frame, does the motion stay inside the real limits of the mechanism? Is every caption clear of the product for the whole cut, not only its first frame? Check wide and vertical separately: the framing differs.

A stand-in that was good enough for a check (a block for a stone, a slab for a blade) is the weakest thing in a close-up. Draw it better in `STAND_INS` or keep it out of focus.

## What this does not do

Stringing, supports' scars, ghosting and first-layer squish are not drawn; a seam only as one straight line where you ask for it. Wall loops follow edges by a trick of light, not by toolpath. Screw threads are smooth. No motion blur. The sets are generated, not photographed: four worktops, two kinds of wall, three props; the room reflected in metal is Blender's small bundled image. The top fill has no outline loops. Multi-colour within one part is not supported. The viewer's materials are simpler than the renders' (no top fill, no plate grain). None of this is a slicer preview: for real toolpaths, slice.

## Reference pages

| Page | Read when |
| --- | --- |
| `references/presentation.md` | Writing or changing `presentation.py`: every field, shots, labels, sets and props, film cuts and captions, motion |
| `references/studio.md` | A picture is too dark, flat, washed out or badly framed; adding a finish, a colour, a backdrop, a set or a prop; what to commit; working by hand in Blender |
