"""The assembly order, written once and used three times.

A list of Step objects is the single source for:
  - the check that every part can reach its place and every tool has room
    (checks.lint_assembly),
  - the step-by-step views in the FreeCAD review document (review.build),
  - the numbered instructions in the docs (steps_markdown).

    STEPS = [
        Step("Inserts", add=["insert_tray"], along=None, why="melted in with an iron",
             text="Melt the four M3 inserts into the tray's corner columns."),
        Step("Board", add=["board", "screw_board"], along="-z", travel=30,
             tools=[dict(name="a 2 mm hex key", at=board_screw_heads, **{"from": "+z"}, d=5.0)],
             text="Set the board on its four posts; four M2 screws."),
    ]

Decide this list BEFORE drawing the parts. If a step cannot be written down
as "this goes on in this direction, held by that", the design is not ready.
"""

DEFAULT_TRAVEL = 40.0


class Step:
    """One step of the assembly.

    title   two or three words
    add     names of what goes on in this step (printed parts, bought parts,
            screws); a name without a number adds all its numbered copies
    along   the direction the parts move in as they go on: '-z' (lowered),
            '+y' and so on, or a vector. None if the way in cannot be a
            straight move (give `why`): the check then warns, not passes.
    travel  how far out the parts start, mm
    tools   [dict(name=, at=[(x, y, z), ...], from='+z', d=, length=60,
            ignore=[names])]: a rod of diameter d must fit from each point
            out in the direction `from`
    text    what a person does, one or two sentences
    hold    what stops the parts falling off before the next step
            ("lies there", "the tongue", "two screws"); '' is a warning sign
    """

    def __init__(self, title, add, along="-z", travel=DEFAULT_TRAVEL, tools=(), text="",
                 why="", hold=""):
        self.title, self.add = title, list(add)
        self.along, self.travel = along, travel
        self.tools, self.text, self.why, self.hold = list(tools), text, why, hold


def driver(name, at, from_dir, d=6.0, length=60.0, ignore=()):
    """A tool entry for Step(tools=[...])."""
    return {"name": name, "at": list(at), "from": from_dir, "d": d, "length": length,
            "ignore": tuple(ignore)}


def steps_markdown(steps):
    """The steps as a numbered list for a docs page."""
    lines = []
    for n, s in enumerate(steps, 1):
        tools = ", ".join(sorted({t.get("name", "") for t in s.tools if t.get("name")}))
        line = "%d. **%s.** %s" % (n, s.title, s.text)
        if tools:
            line += " Tool: %s." % tools
        lines.append(line)
    return "\n".join(lines)
