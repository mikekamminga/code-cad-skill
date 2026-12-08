# Designing for assembly

Read when: writing `steps()`, choosing fasteners, deciding whether two parts should be one, or working out a tolerance stack.

## Fewer parts first

For each part ask three questions (the Boothroyd Dewhurst test). It must be a separate part only if:

1. it moves against the parts already there (movement a flexible section could give does not count), or
2. it must be another material, or be insulated from its neighbour, or
3. it must be separate so that other parts can be put in at all.

If none holds, merge it into its neighbour. Screws and clips are the first candidates to go. Then add back what printing asks for: a part that cannot print on one face is split (see `printing-rules.md`), and what the owner must open for service stays openable.

## The steps are data

`steps()` in `model.py` returns the order of assembly. Write it before drawing; it is used by the insertion check, the review document, the exploded picture and the instructions.

```python
Step("Board", ["board", "usb"], along="-z", travel=30,
     text="Lower the board onto the four posts, socket towards the window.",
     hold="rests on the posts; the screws come next"),
Step("Board screws", ["screw_board_1", "screw_board_2", "screw_board_3", "screw_board_4"],
     tools=[driver("a 2 mm hex key", at=L["board_screw_heads"], from_dir="+z", d=5, length=60,
                   ignore=("lid",))],
     hold="tightened into the inserts"),
```

- `add`: the names of the shapes that go on in this step (printed parts, stand-ins, hardware). A name stands for all its numbered copies.
- `along`: the direction the part moves as it goes on (`"-z"` is lowered from above). `travel`: how far out it starts.
- `tools`: `driver(name, at, from_dir, d, length)`; `at` is the list of points where the tool's tip must reach, `from_dir` the side the tool comes from. Make `d` the thickest part of the tool that enters, and `length` what must stay free behind the tip.
- `hold`: what keeps the parts in place after this step. If the answer is "a hand", change the design, with one exception: a single part held against a wall or a ceiling until its first screw bites. Say so in `hold`.
- `along=None` with `why="..."` for a move that is not straight (hooked in, flexed, threaded through). It is reported; say it to the owner.

Surroundings and use are steps too. For something fixed to a wall, the wall is the first step (a stand-in, listed in `CONTEXT` so it is drawn pale) and the part moves onto it. What the owner does every day (hanging the cable, sliding the phone in, opening the lid) is a last step with the thing carried as a stand-in: A210 then proves that it goes on and comes off.

`driver()` is one rod, by default 6 mm thick and 60 mm long, which suits a hex key. For a screwdriver give the handle's or bit holder's size; for a drill add a second, thicker rod further back (`checks.tool_hits` with the chuck's diameter).

The build then proves each step: A210 moves the part in along its direction past everything already placed, A211 puts the tool in.

## Rules that make assembly pleasant

- **From the bottom up, each part resting on the last.** Nothing has to be held in place while another part goes on. One direction for most steps, ideally from above.
- **Parts find their place.** Lips, tongues with a narrowed top, pegs, a chamfer at the mouth of every hole and pocket. A part that can go on two ways will be put on the wrong way: make the wrong way impossible (an off-centre peg, unequal hole spacing) or make the part fully symmetric so both ways are right.
- **Do not rely on small differences** between similar parts, least of all on dark plastic. Mark by shape in the part, not by colour or sticker.
- **One screw size, one tool.** If a second size cannot be avoided, make it clearly different (M2 and M3, not M3 in two lengths that are 2 mm apart).
- **No screw at the bottom of a deep hole,** unless it stays there for good and the tool reaches it through a hole.
- **Inserts where a screw is taken out more than once;** a screw straight into plastic only for a joint made once.
- **Screws clamp; shapes locate.** A tongue and groove or a lip takes side load and lines the parts up.
- **No tool for what is done in daily use.** Lids that are opened often, attachments that are swapped, batteries: a twist, a slide, a magnet, a clip in TPU.
- **Wires have a path and a place:** a channel, a port between chambers, anchors for a cable tie (`ft.tie_bridge`), room for the plug and for the fingers that pull it. Leave the spare length somewhere.
- **Opening it does not undo it.** What is serviced comes out without taking apart what is not. Connectors, not soldered leads, between halves that separate.
- **A thin edge that is handled gets a bead;** a part that is gripped gets a grip.

## Tolerance stacks

Where several sizes add up to one gap (a board on posts under a lid; a stack of plates in a slot), write the chain down and let the build check it:

```python
st = Stack("air above the tallest part")
st.add("rim height", L["z_top"] - L["floor"], p["tolerance"])        # opens the gap
st.add("post", -L["STANDOFF"], p["tolerance"])                       # closes it
st.add("board with parts", -(b["t"] + b["top_h"]), 0.3)
lint_stack(rep, "base", st, least=0.5)
```

- Worst case (every tolerance against you) for three or four sizes or for anything that must never touch. `statistical=True` (root sum of squares) only for long chains, and only after constant offsets are taken out: printed parts are off by a steady amount more than they scatter, and a steady amount adds up in full.
- A printed size is good to about 0.2 mm each way until the printer is calibrated; a bought part's tolerance is on its data sheet, and it is often larger than you expect (a circuit board's outline can be 0.2 to 0.3 mm off, a connector's place on it more).
- Fewer parts in the chain is the best fix. The second best is adjustment: a slot, a spring, a soft pad.

## Before showing the design

Walk the steps in your head with the cut-open and exploded pictures: where do the fingers go, which way does each plug come out, what happens when it is turned over to reach a screw, what is the last part on and is anything trapped behind it?
