# Looking at the pictures

Read when: every time you open the pictures of a build.

A picture cannot tell you a gap is 0.3 mm; the checks do that. A picture tells you what no check asked: that a part is upside down, that a window is on the wrong wall, that something obvious is missing. Looking without a question finds little, so answer these, one by one, in words, before you report. If an answer is "I cannot tell from this view", make a view that shows it (see the end).

Each panel has the size of the printed parts in its title (without stand-ins) and an axis mark at the low corner of what is drawn: x red, y green, z blue, with its length in the title. In the print view the axis mark is dark grey, because red there means support. Use them: say which way is up and how big the thing is before anything else.

## `out/view_assembled.png`: the thing as built

1. Which way is up, and does the overall size in the title match the brief?
2. Count the printed parts. Is each one there, and only once?
3. Is every bought part inside, the right way round? Find each connector: does it face its opening?
4. In the cut-open view: is there air where the brief asked for it? Does anything touch the lid? Is any wall visibly thinner than the others?
5. In the exploded view: do the parts come apart in the order of `steps()`? Is any part trapped behind another?
6. Every screw: can you see its head from outside, and a straight line for the tool?
7. Does anything stick out that would catch, or stand on a rounded face and wobble?
8. Follow every rib, fin and gusset to both ends. What does it join, over what length? Is there an opening behind it? Was it joined with `sh.stiffened()` so S320 measures it?
9. Follow each load from where it comes in to where the part is held. Does the path cross a window, a slot or a thin neck? Is there plastic nobody would miss?
10. Would a person know how to open it and which side is the front?

## `out/view_print.png`: each part as it lies on the bed

Blue is the face on the bed, amber a bridge, red a face that needs support.

1. Is the blue face the one named in `PRINT`, and is it flat and large enough to hold the part?
2. Is there any red? There should be none. If there is, which feature is it?
3. Is each amber patch a bridge you meant (a window top, a screw-well skin), with plastic at both ends?
4. From below: are the bed-side rims chamfered? Is there a hole or pocket in the bed face that should not be there?
5. Is the best face (the one people see) on the bed or upright, and not over a bridge?
6. Are arms, hooks and clips lying along the bed, not standing up?
7. Would a tall thin part fall over or shake at the top?

## The slicer's picture

When the slicer check ran, the sliced file is in `out/slice/<part>/`. If X502 reported support, open it in the slicer and look at where the support is; that is the place the shape checks and the slicer disagree about.

## Setting the standard views

In `model.py`: `CUT_AXIS, CUT_AT = "y", 0.0` chooses the plane of the cut-open view; pick one that goes through what matters (the default, x = 0, is useless for a part that sits on that plane). `CONTEXT = ("wall", "coil")` names stand-ins that are surroundings: they are drawn pale so the design stands out. If a stand-in hides what a question asks about, make another view without it.

## Making another view

```python
from cadkit import render
half = render.cut_open(everything, axis="y", at=0.0, keep="+")            # {name: shape}, cut on another plane
items = render.coloured(half, model.COLOURS, skip=("lid",))               # hide a part; gives [(shape, colour)]
render.picture([("cut on y = 0, from the back", items, 20, 120)],         # (title, items, elevation, azimuth)
               "out/back.png")
```

Keep the cameras fixed between builds, so that two pictures of the same view can be compared. When you change the design, look at the same views again; do not assume the others stayed right.

## In the FreeCAD window

`review.py` builds a document with groups: 01 Assembled, 02 Exploded, 03 Cut open, 04 Assembly steps (one group per step; the parts added in that step are coloured, earlier ones grey), 05 Print layout. Turn groups on and off; this is the best way for the owner to look. It only replaces a document of its own name. Leave other open documents alone.
