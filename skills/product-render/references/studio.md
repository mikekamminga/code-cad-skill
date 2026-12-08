# The studio, and changing it

`scripts/bl_main.py` builds the same studio for every shot, sized to the product:

- **Sweep.** A paper floor that bends up into a back wall, turned to face the camera, so there is no horizon line.
- **Key** above and left of the camera, large and warm. **Fill** low on the right, weak and cool. **Rim** behind, a strip, to lift edges off the backdrop. **Top** overhead, for the floor.
- **World.** Blender's own `studio.exr` at low strength, for reflections in metal and gloss.
- Lights turn with the camera: an orbit looks like a turntable in a fixed studio.
- Cycles, denoised, view transform "Khronos PBR Neutral".
- A set (`--set oak`, see presentation.md) swaps the sweep for a worktop and a wall, the room light for Blender's own `interior.exr`, and the rig for `mood="window"` (daylight from the side, a real shadow) or `mood="evening"` (one warm lamp) in a dark set. Blender's bundled room image is small: for richer reflections a larger one can be loaded by hand.
- `mood="drama"` is low key: a small key from the side, a strong rim from behind, almost no fill. With `backdrop="night"` and `floor="gloss"` (a film setting) the product stands in a pool of light and mirrors faintly in the floor.

## When a picture is wrong

| What you see | Change |
| --- | --- |
| Backdrop burnt to white, colours pale | Light watts in `Studio.light` (they scale with the product's size squared), or a darker `BACKDROP` |
| Dark part is one black mass | A lighter filament, `mood="hard"`, or more rim |
| Subject in its own shadow | `light_turn` on the shot (try 30 to 60), or another `az` |
| No layer lines in a close-up | Render larger: under about 1.5 pixels a layer fades. Or `mood="hard"` |
| Layer lines crawl or shimmer | More samples; in a film keep one layer size (the script does) |
| Lines run the wrong way on a part | `PRINT_UP` for that part, or its `bed_face` in the project |
| Whole part looks like plate grain | Its bed height is wrong: check `PRINT_UP` points away from the bed |
| Close-up nearly all blur | Higher `fstop` (22), or leave it out |
| Orange looks salmon, red looks pink | The view transform is not "Khronos PBR Neutral" (older Blender): lower the light |

## Adding to the library

- A finish: a row in `FINISH` in `bl_materials.py` (roughness, clear coat, anisotropy, subsurface, metallic, sheen, relief depth).
- A colour: a row in `COLOUR`. Use the maker's hex if they publish one, and say when a colour is a guess.
- A backdrop: a row in `BACKDROPS` in `bl_main.py`.
- Another material: a branch in `other()`.

## By hand in Blender

`render.py library DIR` writes `print-materials.blend` with every finish and colour marked as an asset: add its folder under Preferences > File Paths > Asset Libraries and drag materials from the Asset Browser. Lengths inside the node group are in mm and the group expects the object in metres at true size. Set `Up` to the print direction in the object's own axes and `Bed` to the height of the bed face along it.

`--keep` on any render saves `studio.blend` with the lights, sweep and camera of the last shot.
