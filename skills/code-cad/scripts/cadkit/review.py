"""A FreeCAD document for a person to look at: assembled, exploded, cut open,
one view per assembly step, and every part as it lies on the print bed.

Made from the same shapes, the same Step list and the same print table as
the build, so it cannot disagree with them. Run it inside the FreeCAD window
for colours and a saved picture; without a window it still builds and saves
the document (a check that the script runs).

The document is owned by this script: it closes and rebuilds a document of
its own name and never touches another open document.
"""

import os
import textwrap

import FreeCAD as App
import Part
from FreeCAD import Vector as V

from . import shapes as sh
from .checks import base_name, direction
from .render import GREY, cut_open, exploded

NEW = (1.00, 0.50, 0.05)            # goes on in this step
NEW_FASTENER = (0.10, 0.40, 0.95)   # screws, inserts, nuts of this step
EARLIER = (0.80, 0.81, 0.83)        # already in place
FASTENERS = ("screw", "insert", "nut", "washer", "bolt")


class Board:
    """Adds shapes to a document in groups, with colour where there is a window."""

    def __init__(self, doc):
        self.doc = doc
        self.gui = bool(App.GuiUp)
        self._n = 0

    def group(self, label, parent=None):
        """A folder in the document tree."""
        g = self.doc.addObject("App::DocumentObjectGroup", "g%d" % self._n)
        self._n += 1
        g.Label = label
        if parent is not None:
            parent.addObject(g)
        return g

    def add(self, group, label, shape, colour, at=(0, 0, 0), see_through=0):
        """One shape into a group, with its colour and place."""
        obj = self.doc.addObject("Part::Feature", "s%d" % self._n)
        self._n += 1
        obj.Label = label
        s = shape.copy()
        s.translate(V(*at))
        obj.Shape = s
        group.addObject(obj)
        if self.gui:
            v = obj.ViewObject
            v.ShapeColor = tuple(colour)
            v.LineColor = tuple(c * 0.55 for c in colour)
            v.LineWidth = 1.0
            v.Transparency = see_through
        return obj

    def label(self, group, lines, at):
        """A text label in the 3D view."""
        if not self.gui:
            return
        note = self.doc.addObject("App::Annotation", "note%d" % self._n)
        self._n += 1
        note.LabelText = list(lines)
        note.Position = V(*at)
        group.addObject(note)
        try:
            note.ViewObject.FontSize = 14
            note.ViewObject.TextColor = (0.1, 0.1, 0.1)
        except Exception:
            pass


def _colour(name, colours):
    keys = [k for k in colours if name.startswith(k)]
    return colours[max(keys, key=len)] if keys else GREY


def build(doc_name, shapes, colours, steps, print_table, out_dir, printed=None,
          bed=None, extra=(), cut_axis="x", step_lift=30.0):
    """Build and save the review document. Returns its path.

    shapes       {name: shape}, everything as assembled
    colours      {name start: (r, g, b)}
    steps        list of assembly.Step
    print_table  {part: dict(bed_face=, material=, count=)}
    printed      names of the printed parts (default: those in print_table)
    bed          (x, y) of the print bed, drawn for scale
    extra        functions f(board, origin) that add project-specific groups
    """
    if doc_name in App.listDocuments():     # only our own document
        App.closeDocument(doc_name)
    doc = App.newDocument(doc_name)
    board = Board(doc)
    whole = Part.makeCompound(list(shapes.values())).BoundBox
    col = max(whole.XLength, whole.YLength) * 1.9 + 60.0
    row = max(whole.YLength, whole.ZLength) * 2.2 + 80.0
    low = whole.YMin - 40.0

    g = board.group("01 Assembled")
    for name, s in shapes.items():
        board.add(g, name, s, _colour(name, colours))
    board.label(g, ["Assembled"], (whole.XMin, low, 0))

    g = board.group("02 Exploded")
    for name, s in exploded(shapes, steps, gap=step_lift).items():
        board.add(g, name + " (exploded)", s, _colour(name, colours), at=(col, 0, 0))
    board.label(g, ["Exploded", "in assembly order"], (col + whole.XMin, low, 0))

    g = board.group("03 Cut open")
    for name, s in cut_open(shapes, cut_axis).items():
        board.add(g, name + " (cut)", s, _colour(name, colours), at=(2 * col, 0, 0))
    board.label(g, ["Cut open on %s = 0" % cut_axis], (2 * col + whole.XMin, low, 0))

    top = board.group("04 Assembly steps")
    placed = []
    for i, step in enumerate(steps):
        g = board.group("step %d %s" % (i + 1, step.title), top)
        at = (i * col, -row, 0)
        new = [n for n in shapes if n not in placed and (n in step.add or base_name(n) in step.add)]
        for name in placed:
            board.add(g, "%d %s" % (i + 1, name), shapes[name], EARLIER, at=at, see_through=35)
        d = direction(step.along) if step.along is not None else V(0, 0, 0)
        for name in new:
            fast = base_name(name).startswith(FASTENERS)
            lift = step_lift * (1.6 if fast else 1.0)
            board.add(g, "%d %s" % (i + 1, name), shapes[name], NEW_FASTENER if fast else NEW,
                      at=(at[0] - d.x * lift, at[1] - d.y * lift, at[2] - d.z * lift))
        placed += new
        board.label(g, ["Step %d: %s" % (i + 1, step.title)] + textwrap.wrap(step.text, 40),
                    (at[0] + whole.XMin, at[1] + low, 0))

    g = board.group("05 Print layout")
    x = 0.0
    done = set()
    for name, s in shapes.items():
        key = base_name(name)
        if key in done or key not in print_table or (printed and name not in printed and key not in printed):
            continue
        done.add(key)
        row_ = print_table[key]
        lying = sh.on_bed(s, row_.get("bed_face"))
        w = lying.BoundBox.XLength
        board.add(g, "print " + key, lying, _colour(name, colours), at=(x + w / 2, -2 * row, 0))
        board.label(g, ["%s  x%d" % (key, row_.get("count", 1)), str(row_.get("material", "")),
                        "bed face: %s" % (row_.get("bed_face") or "-z")],
                    (x, -2 * row - lying.BoundBox.YLength / 2 - 25, 0))
        x += w + 40.0
    if bed:
        plane = Part.makePlane(bed[0], bed[1], V(-bed[0] - 40, -2 * row - bed[1] / 2, -0.2))
        board.add(g, "bed for scale", plane, (0.9, 0.9, 0.9), see_through=60)

    for n, fn in enumerate(extra):
        fn(board, ((3 + n) * col, 0, 0))

    doc.recompute()
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, doc_name + ".FCStd")
    doc.saveAs(path)
    if board.gui:
        import FreeCADGui as Gui
        view = Gui.ActiveDocument.ActiveView
        view.viewIsometric()
        Gui.SendMsgToActiveView("ViewFit")
        try:
            pics = os.path.join(out_dir, "review")
            os.makedirs(pics, exist_ok=True)
            view.saveImage(os.path.join(pics, "storyboard.png"), 2600, 1600, "White")
        except Exception as exc:
            print("  (no picture: %s)" % exc)
        doc.save()
    print("REVIEW: %d objects in %s, %s" % (len(doc.Objects), path,
                                           "with colours" if board.gui else "no window, no colours"))
    if not board.gui:
        App.closeDocument(doc.Name)
    return path
