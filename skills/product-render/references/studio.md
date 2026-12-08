# The studio, and changing it

`scripts/bl_main.py` builds the same studio for every shot, sized to the product:

- **Sweep.** A paper floor that bends up into a back wall, turned to face the camera, so there is no horizon line.
- **Key** above and left of the camera, large and warm. **Fill** low on the right, weak and cool. **Rim** behind, a strip, to lift edges off the backdrop. **Top** overhead, for the floor.
- **World.** Blender's own `studio.exr` at low strength, for reflections in metal and gloss.
- Lights turn with the camera: an orbit looks like a turntable in a fixed studio.
- Cycles on the graphics chip alone, denoised, view transform "Khronos PBR Neutral". Adding the processor to the graphics chip makes every frame slower, not faster (measured on an M3 Max: 6 s against 17 s; the processor alone 40 s). `RENDER_DEVICE=cpu` forces the processor.
- A set (`--set oak`, see presentation.md) swaps the sweep for a worktop and a wall, the room light for Blender's own `interior.exr`, and the rig for `mood="window"` (daylight from the side, a real shadow) or `mood="evening"` (one warm lamp) in a dark set. Blender's bundled room image is small: for richer reflections a larger one can be loaded by hand.
- `mood="drama"` is low key: a small key from the side, a strong rim from behind, almost no fill. With `backdrop="night"` and `floor="gloss"` (a film setting) the product stands in a pool of light and mirrors faintly in the floor.

## When a picture is wrong

| What you see | Change |
| --- | --- |
| Colours pale, a white part has no surface | `EXPOSURE = -0.5` in presentation.py, or `exposure=` on the shot (stops; negative is darker) |
| Everything too dark, backdrop grey | `EXPOSURE = 0.5`. The plain studio is exposed for the product, like a grey card: the paper comes out light grey-white, not burnt |
| Dark part is one black mass | A lighter filament, `mood="hard"`, or more rim |
| Subject in its own shadow | `light_turn` on the shot (try 30 to 60), or another `az` |
| No layer lines in a close-up | Render larger: under about 1.5 pixels a layer fades. Or `mood="hard"` |
| Layer lines crawl or shimmer | More samples; in a film keep one layer size (the script does) |
| Lines run the wrong way on a part | `PRINT_UP` for that part, or its `bed_face` in the project |
| Whole part looks like plate grain | Its bed height is wrong: check `PRINT_UP` points away from the bed |
| Close-up nearly all blur | Higher `fstop` (22), or leave it out. Depth of field is true to the real size: round a 30 mm object, things 50 mm behind are soft at any f-stop |
| A base plate flickers in stripes or the product sinks in the floor | `FLOOR = z` in presentation.py (the floor is put under the lowest thing shown) |
| Dark grey gradient behind a low shot | That is `mood="hard"` seen from near the floor; use `mood="soft"` or raise `el` |
| In a set: flooring, not a worktop | Camera too high: `el` 12 to 16 so the wall is in the picture |
| In a set: flat, no shadow | The room light is too strong for the window: lower `strength` in `bl_set.SETS` |
| In a set: all blur but one line | A small thing close up: give `fstop` 16 to 22 |
| A caption cannot be read | It lies on the product: `caption_side`, or frame the cut looser |
| A film file is tens of MB | Grain does not compress: `finish="clean"` on the film, or a higher `-crf` in `render.py` |
| Orange looks salmon, red looks pink | The view transform is not "Khronos PBR Neutral" (older Blender): lower the light |

## Adding to the library

- A finish: a row in `FINISH` in `bl_materials.py` (roughness, clear coat, anisotropy, subsurface, metallic, sheen, relief depth).
- A colour: a row in `COLOUR`. Use the maker's hex if they publish one, and say when a colour is a guess.
- A backdrop: a row in `BACKDROPS` in `bl_main.py`.
- Another material: a branch in `other()`.
- A set: a row in `SETS` in `bl_set.py` (worktop, wall, wall colour, room image, strength, dark or not); a worktop in `TOPS`.
- A prop: a function in `bl_set.py` that takes its spec and the floor height and returns objects, added to `MAKERS`.

## What to keep in the repository

Commit `presentation.py`, the `.jpg` stills, the `.mp4` films and `out/render/viewer` (without `vendor/`, which is downloaded on first use). Leave out what can be made again and is large:

```
out/render/*.png
out/render/*.stl
out/render/raw/
out/render/frames*/
out/render/job*.json
out/render/palette.json
out/render/*.labels.json
out/render/*.blend*
out/render/viewer/vendor/
```

## By hand in Blender

`render.py library DIR` writes `print-materials.blend` with every finish and colour marked as an asset: add its folder under Preferences > File Paths > Asset Libraries and drag materials from the Asset Browser. Lengths inside the node group are in mm and the group expects the object in metres at true size. Set `Up` to the print direction in the object's own axes and `Bed` to the height of the bed face along it.

`--keep` on any render saves `studio.blend` with the lights, sweep and camera of the last shot. On a film it also saves `NAME.blend` with every frame keyed: open it, press Space, and the film plays in the viewport; move a key and render from Blender. In Blender: `Z` then Rendered for the materials, numpad 0 for the camera. Captions and the camera finish are put on afterwards and are not in the file.
