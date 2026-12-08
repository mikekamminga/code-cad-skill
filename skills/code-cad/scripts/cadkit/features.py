"""Ready-made features that are already drawn for printing.

Each one encodes a rule from references/printing.md, so a model that uses
them starts out printable: a post stands on a cone, a hole lying on its side
is a teardrop, a screw well that opens downward has its one-layer skin.

Functions return a solid to add, a cutter to take away, or both (named in
the docstring). The holes for bought hardware (screw_cut, counterbore_above,
nut_trap, nut_slot, insert_hole, magnet_pocket) use the numbers that
cadkit.hardware draws the part from. `p` is a process profile (cadkit.process). Shapes are drawn
as assembled with z up; where a feature only prints one way up, it says so.
"""

import math

from . import shapes as sh
from . import fasteners as fa
from .process import hole_d, layers


# --- posts and bosses ---------------------------------------------------------
def boss(x, y, z0, d, h, root=1.5):
    """SOLID. A post with a 45 degree cone at its foot. A plain post meets the
    floor in one layer line and breaks there; the cone spreads the joint and
    prints without support. Prints standing up (foot down)."""
    post = sh.cyl(x, y, z0, d / 2, h)
    if root <= 0:
        return post
    return post.fuse(sh.cone(x, y, z0, d / 2 + root, d / 2, min(root, h)))


def insert_boss(x, y, z0, h, ins, p, root=1.5):
    """(SOLID, CUTTER). A boss for a heat-set insert melted in from the top:
    wide enough for the maker's minimum wall, on a cone. ins: fasteners.insert()."""
    d = hole_d(p, float(ins["hole"])) + 2 * float(ins["wall"])
    return boss(x, y, z0, d, h, root), insert_hole(x, y, z0 + h, ins, p)


def insert_hole(x, y, z_open, ins, p, down=True):
    """CUTTER. The blind hole for a heat-set insert, straight and without a
    chamfer, one mm deeper than the insert. z_open is the face the insert is
    melted in from; down=True means the hole runs downward from it."""
    r, depth = hole_d(p, float(ins["hole"])) / 2, float(ins["depth"])
    z0 = z_open - depth if down else z_open
    return sh.cyl(x, y, z0 - (0 if down else 0.01), r, depth + 0.01)


# --- screw holes ----------------------------------------------------------------
def countersink(d, head_d, length, head_angle=90.0, sink=0.4):
    """CUTTER, drawn on the origin: the hole for a countersunk screw whose
    head faces +z. One cone, `sink` deeper than the head needs (so the head
    ends up just under the face; a straight recess instead would be a roof
    in the air when the hole lies on its side), and the hole for the thread
    down to z = -length. Turn it and put it in place with sh.aimed(cutter, to, at):
    `to` is the side the head faces, `at` the point where the hole meets
    the face. A 90 degree cone lying on its side is a 45 degree roof and
    prints without support."""
    t = math.tan(math.radians(head_angle / 2.0))
    cone_h = (head_d - d) / 2.0 / t
    over = 0.5                      # the cone runs on past the face
    return sh.fuse_all([sh.cyl(0, 0, -length, d / 2.0, length + 0.01),
                        sh.cone(0, 0, -sink - cone_h, d / 2.0, head_d / 2.0 + (sink + over) * t,
                                cone_h + sink + over)])


def _screw(size, head="cap"):
    """A screw's numbers: a dict as given, 'pan' and 'wood' screws by their
    diameter, the metric heads by size."""
    if isinstance(size, dict):
        return size
    if head == "pan":
        return fa.plastic_screw(size)
    if head == "wood":
        return fa.wood_screw(size)
    return fa.screw(size, head)


def screw_hole(x, y, z0, h, size, p):
    """CUTTER. A clearance hole for a screw, upright."""
    return sh.cyl(x, y, z0, hole_d(p, float(_screw(size)["clear"])) / 2, h)


def screw_cut(size, length, p, head="cap", pocket=0.0, slack=0.7, sink=0.4):
    """CUTTER, drawn on the origin like the screw itself (cadkit.hardware):
    head towards +z, thread down to z = -length; turn and place both with
    sh.aimed(shape, to, at). size: 'M3', or a dict of the screw's numbers.
    head 'cap', 'button', 'hex', 'pan': the clearance hole below z = 0,
    where the head bears, and with `pocket` a well that deep above it for
    the head (head_d + slack wide; a hex head gets a round well, add room
    for a socket spanner yourself). A well that opens downward needs
    counterbore_below instead.
    head 'countersunk', 'wood': features.countersink; z = 0 is the face and
    the head ends `sink` under it, so place the screw at -sink.
    head 'set': the hole alone."""
    s = _screw(size, head)
    r = hole_d(p, float(s["clear"])) / 2
    if head in ("countersunk", "wood"):
        return countersink(2 * r, float(s["head_d"]), length, float(s.get("head_angle", 90.0)), sink)
    hole = sh.cyl(0, 0, -length, r, length + 0.01)
    if pocket <= 0 or "head_d" not in s:
        return hole
    return sh.fuse_all([hole, sh.cyl(0, 0, 0, (float(s["head_d"]) + slack) / 2, pocket)])


def counterbore_above(x, y, z_top, size, depth, through, p, slack=0.7, head="cap"):
    """CUTTER. A well for a screw's head that opens UPWARD, with the
    clearance hole below it. Prints as it is. head: 'cap', 'button', 'hex',
    'pan' (fasteners.screw)."""
    s = _screw(size, head)
    return sh.fuse_all([
        sh.cyl(x, y, z_top - depth, (float(s["head_d"]) + slack) / 2, depth + 0.01),
        sh.cyl(x, y, z_top - depth - through, hole_d(p, float(s["clear"])) / 2, through + 0.01)])


def counterbore_below(x, y, z_bottom, size, depth, through, p, slack=0.7, head="cap"):
    """CUTTER. A well for a screw's head that opens DOWNWARD (the screw goes
    in from below). Its ceiling would be a ring hanging in the air, so one
    layer of plastic is left across the screw hole: the ceiling is then a
    plain bridge, and the screw pushes through the skin the first time."""
    s = _screw(size, head)
    skin = float(p["layer"])
    return sh.fuse_all([
        sh.cyl(x, y, z_bottom - 0.01, (float(s["head_d"]) + slack) / 2, depth + 0.01),
        sh.cyl(x, y, z_bottom + depth + skin, hole_d(p, float(s["clear"])) / 2, through)])


def nut_trap(x, y, z0, size, p, depth=None, fit="snug", kind="hex"):
    """CUTTER. A pocket that holds a nut against turning, opening upward
    from z0 - depth to z0: a hexagon with two flats facing +y and -y, or a
    square for kind='square'. kind: 'hex', 'thin', 'nyloc', 'square'
    (fasteners.nut); depth defaults to the nut's height and one layer."""
    n = fa.nut(size, kind)
    af = float(n["af"]) + 2 * float(p["clearance_" + fit])
    depth = float(n["h"]) + float(p["layer"]) if depth is None else depth
    if kind == "square":
        return sh.cbox(x, y, z0 - depth, af, af, depth + 0.01)
    return sh.hexagon(x, y, z0 - depth, af, depth + 0.01)


def nut_slot(x, y, z0, size, p, reach, kind="square", fit="snug", to="+x"):
    """CUTTER. A slot a nut is slid into from the side and then cannot turn:
    the nut ends up centred on (x, y) with its underside on z0, and the slot
    runs on `reach` from there to the side `to` ('+x', '-x', '+y', '-y'),
    where it must break out of the part. As wide as the nut's flats and the
    fit; as high as the nut, the fit and up to a layer (its ceiling is a
    bridge as wide as the nut). A hex nut lies with its flats along the
    slot. Add the screw's hole yourself (screw_hole)."""
    n = fa.nut(size, kind)
    c = float(p["clearance_" + fit])
    w = float(n["af"]) + 2 * c
    back = (float(n["af"]) / (2.0 if kind == "square" else math.sqrt(3.0))) + c
    slot = sh.box(-back, -w / 2, z0, back + reach, w, layers(p, float(n["h"]) + c))
    turn = {"+x": 0, "+y": 90, "-x": 180, "-y": 270}[to]
    return sh.moved(sh.rotated(slot, "z", turn) if turn else slot, x, y)


def magnet_pocket(x, y, z_open, d, h, p, fit="snug", down=True, extra=0.2):
    """CUTTER. A blind pocket for a disc magnet d across and h thick, pressed
    or glued in from the face at z_open; `extra` deeper than the magnet so
    that it ends under the face."""
    r, depth = hole_d(p, d + 2 * float(p["clearance_" + fit])) / 2, h + extra
    return sh.cyl(x, y, z_open - depth if down else z_open - 0.01, r, depth + 0.01)


# --- holes lying on their side -----------------------------------------------
def _teardrop_points(r, flat, n=28):
    pts = [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
           for a in [135 + i * 270.0 / n for i in range(n + 1)]]      # 135 round the bottom to 45
    tip = r * math.sqrt(2.0)
    if flat:
        w = tip - r                     # half the flat roof at the height of the circle's top
        pts += [(w, r), (-w, r)]
    else:
        pts.append((0.0, tip))
    return pts


def teardrop_y(x, y0, z, d, length, flat=None):
    """CUTTER. A hole of diameter d along +y that prints without support: a
    circle with a 45 degree roof. flat=True cuts the tip off at the height of
    the circle (a short bridge, 0.41 d wide); the default does that from
    d = 6 up. The tip points to +z: the part must be printed that way up."""
    flat = d >= 6.0 if flat is None else flat
    return sh.prism_y([(x + u, z + v) for u, v in _teardrop_points(d / 2, flat)], y0, length)


def teardrop_x(x0, y, z, d, length, flat=None):
    """CUTTER. As teardrop_y, along +x."""
    flat = d >= 6.0 if flat is None else flat
    return sh.prism_x([(y + u, z + v) for u, v in _teardrop_points(d / 2, flat)], x0, length)


def arch_y(x, y0, z0, w, h, length):
    """CUTTER. A window along +y with upright sides and a 45 degree pointed
    roof: for a wide opening in an upright wall (a plain rectangle's top would
    be a bridge as long as the window is wide). w wide, h high at the sides."""
    return sh.prism_y([(x - w / 2, z0), (x + w / 2, z0), (x + w / 2, z0 + h),
                       (x, z0 + h + w / 2), (x - w / 2, z0 + h)], y0, length)


def _window_points(w, h, flat):
    c = max(0.0, (w - flat) / 2)
    return [(-w / 2, 0), (w / 2, 0), (w / 2, h), (w / 2 - c, h + c), (-w / 2 + c, h + c), (-w / 2, h)]


def window_x(x0, y, z0, w, h, length, p, visible=True):
    """CUTTER. An opening through an upright wall, along +x: a clear
    rectangle w wide and h high (a plug, a display) with its top corners cut
    at 45 degrees, so the flat top that must be bridged is only as long as
    the profile allows (bridge_clean on a visible face, else bridge_max).
    The opening is taller than h by the height of the cut corners."""
    flat = min(w, float(p["bridge_clean" if visible else "bridge_max"]))
    return sh.prism_x([(y + u, z0 + v) for u, v in _window_points(w, h, flat)], x0, length)


def window_y(x, y0, z0, w, h, length, p, visible=True):
    """CUTTER. As window_x, along +y."""
    flat = min(w, float(p["bridge_clean" if visible else "bridge_max"]))
    return sh.prism_y([(x + u, z0 + v) for u, v in _window_points(w, h, flat)], y0, length)


# --- joints between two shells ---------------------------------------------
def rim_tongue(cx, cy, z0, dx, dy, r, inset, p, h=1.4, n_lines=3):
    """SOLID. A tongue standing on the rim of a rounded-rectangle shell
    (outline dx by dy, corner radius r), set `inset` in from the outside.
    Its top is narrowed so it finds the groove. Takes the side load between
    two shells and lines them up; the screws then only clamp."""
    t = n_lines * float(p["line"])
    h = layers(p, h)
    ox, oy, ro = dx - 2 * inset, dy - 2 * inset, max(r - inset, 0.5)
    outer = sh.rbox(cx, cy, z0, ox, oy, h, ro)
    inner = sh.rbox(cx, cy, z0 - 1, ox - 2 * t, oy - 2 * t, h + 2, max(ro - t, 0.3))
    band = outer.cut(inner)
    lead = min(t / 3, h / 2)
    try:        # narrow the top: chamfer the two top rims
        rims = [e for e in band.Edges if all(abs(v.Z - (z0 + h)) < 1e-6 for v in e.Vertexes)]
        band = band.makeChamfer(lead, rims)
    except Exception as exc:
        print("  (tongue lead-in skipped: %s)" % exc)
    return band


def rim_groove(cx, cy, z0, dx, dy, r, inset, p, h=1.4, n_lines=3, fit="snug", extra=0.3):
    """CUTTER. The groove for rim_tongue in the shell that sits on top, cut
    upward from z0. Wider than the tongue by the fit's clearance each side and
    deeper by `extra`, so the shells close on their rims, not on the tongue."""
    t = n_lines * float(p["line"])
    c = float(p["clearance_" + fit])
    h = layers(p, h + extra)
    ox, oy, ro = dx - 2 * inset + 2 * c, dy - 2 * inset + 2 * c, max(r - inset + c, 0.5)
    outer = sh.rbox(cx, cy, z0 - 0.01, ox, oy, h + 0.01, ro)
    inner = sh.rbox(cx, cy, z0 - 1, ox - 2 * t - 4 * c, oy - 2 * t - 4 * c, h + 2,
                    max(ro - t - 2 * c, 0.3))
    return outer.cut(inner)


# --- wires --------------------------------------------------------------------
def tie_bridge(x, y, z0, p, w=6.0, h=2.2, along="x", foot=2.4, t=1.2):
    """SOLID. A small bridge on a floor to pass a cable tie under: two feet
    and a flat top, the opening w wide and h high. The top is a printed
    bridge w long. along: the direction the tie runs under it ('x' or 'y')."""
    h = layers(p, h)
    t = layers(p, t)
    span, depth = w + 2 * foot, 4.0
    parts = [sh.cbox(-(w + foot) / 2, 0, 0, foot, depth, h), sh.cbox((w + foot) / 2, 0, 0, foot, depth, h),
             sh.cbox(0, 0, h, span, depth, t)]
    s = sh.fuse_all(parts)
    if along == "x":                    # the tie runs along x: the bridge spans y
        s = sh.rotated(s, "z", 90)
    return sh.moved(s, x, y, z0)
