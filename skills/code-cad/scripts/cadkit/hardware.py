"""Bought hardware as shapes: screws, nuts, washers, heat-set inserts,
bearings, magnets, springs, pins and feet, from the numbers in
cadkit.fasteners, so that nobody draws an M3 screw again. Each function
returns one solid, upright on the origin: a screw's head faces +z and its
thread runs down -z from z = 0, a nut or washer stands on z = 0, an insert
hangs below it. Turn and place one with sh.aimed(shape, to, at). DETAIL
chooses between "check" (the default: plain solids, the true envelope, for
the checks) and "render" (sockets, chamfers, knurls, for pictures); set
CADKIT_DETAIL=render, or hardware.DETAIL, or pass detail= to one call.

Where the origin is:

    screws    the head faces +z and the thread runs down -z. z = 0 is the
              face the head bears on: the underside of a cap, button, hex or
              pan head; the TOP of a countersunk head (it lies flush) and of
              a set screw. `length` is the length a screw is sold by.
    nuts, washers, bearings, magnets, springs, pins, feet
              stand on z = 0 and rise to +z.
    inserts   hang below z = 0, the face they are melted in from.

In sh.aimed(shape, to, at), `to` is the way the head (or the top) faces
and `at` where the origin goes. The holes that match are in
cadkit.features (screw_cut, counterbore_above, nut_trap, nut_slot,
insert_hole, magnet_pocket) and come from the same numbers.

The two levels of detail:

    "check"   plain solids that are the true envelope: fast and safe for
              the overlap and assembly checks. The default.
    "render"  the look: sockets, chamfers, knurls, races. Always inside the
              "check" solid. Threads are not cut: a thread is a cylinder of
              its largest diameter, and the renderer paints it.

    CADKIT_DETAIL=render freecadcmd ...      # or hardware.DETAIL = "render"

Where a size is given ('M3'), a dict of the same numbers may be given
instead (a measured profile from parts.py).
"""

import math
import os

import Part
from FreeCAD import Vector as V

from . import shapes as sh
from . import fasteners as fa

DETAIL = os.environ.get("CADKIT_DETAIL", "check")
LEVELS = ("check", "render")


def _fine(detail):
    level = DETAIL if detail is None else detail
    if level not in LEVELS:
        raise ValueError("detail %r: use 'check' or 'render'" % (level,))
    return level == "render"


def _turned(path):
    """Solid of revolution about z from a closed outline in (r, z). An item
    is a point (r, z), or ("arc", (r, z) on the way, (r, z) at the end)."""
    def pt(q):
        return V(float(q[0]), 0.0, float(q[1]))
    first = prev = pt(path[0])
    edges = []
    for item in path[1:]:
        if item[0] == "arc":
            end = pt(item[2])
            edges.append(Part.Arc(prev, pt(item[1]), end).toShape())
        else:
            end = pt(item)
            if (end - prev).Length < 1e-7:
                continue
            edges.append(Part.LineSegment(prev, end).toShape())
        prev = end
    if (prev - first).Length > 1e-7:
        edges.append(Part.LineSegment(prev, first).toShape())
    solid = Part.Face(Part.Wire(edges)).revolve(V(0, 0, 0), V(0, 0, 1), 360)
    if solid.ShapeType != "Solid":
        solid = Part.Solid(Part.Shell(solid.Faces))
    if solid.Volume < 0:
        solid.reverse()
    return solid


def _dome(r, z0, r_top, z1):
    """Outline items from (r, z0) to (r_top, z1) along a ball centred on the
    axis: never wider than r."""
    zc = (r_top ** 2 + z1 ** 2 - r ** 2 - z0 ** 2) / (2.0 * (z1 - z0))
    if zc > z0 - 1e-6:                  # too flat a top for a ball: a cone
        return [(r_top, z1)]
    rho = math.hypot(r, z0 - zc)
    a = (math.atan2(z0 - zc, r) + math.atan2(z1 - zc, r_top)) / 2.0
    return [("arc", (rho * math.cos(a), zc + rho * math.sin(a)), (r_top, z1))]


def _shank(r, length, fine, tip=None, z_top=0.0, point=False):
    """Outline items of a thread from the axis at z = -length up to (r, z_top)."""
    if not fine:
        return [(0, -length), (r, -length), (r, z_top)]
    room = max(length + z_top, 0.1)
    if point:                           # a screw that makes its own hole
        return [(0, -length), (r, -length + min(1.6 * r, 0.6 * room)), (r, z_top)]
    c = min(tip if tip else 0.15 * r, 0.3 * r, room / 4.0)
    return [(0, -length), (r - c, -length), (r, -length + c), (r, z_top)]


def _socket(body, key, depth, z_top):
    """Cut a hex socket `depth` deep downward from z_top."""
    return body.cut(sh.hexagon(0, 0, z_top - depth, key, depth + 1.0))


def _cross(body, width, depth, z_top):
    """Cut a cross recess `width` across, downward from z_top."""
    slot = sh.cbox(0, 0, z_top - depth, width, 0.2 * width, depth + 1.0)
    return body.cut(slot.fuse(sh.rotated(slot, "z", 90)))


def _one(shape, what):
    shape = shape.removeSplitter()
    if len(shape.Solids) != 1:
        raise sh.ShapeError("%s: came out as %d solids, not one" % (what, len(shape.Solids)))
    return shape.Solids[0]


def _spec(size, head):
    return dict(size) if isinstance(size, dict) else fa.screw(size, head)


def _f(row, key, default=None):
    v = row.get(key, default)
    return None if v is None else float(v)


# --- screws -------------------------------------------------------------------
def cap_screw(size, length, detail=None):
    """Socket head cap screw (ISO 4762). z = 0 under the head; `length` of
    thread below it."""
    s, fine = _spec(size, "cap"), _fine(detail)
    r, R, k = _f(s, "d") / 2, _f(s, "head_d") / 2, _f(s, "head_h")
    c = 0.08 * R if fine else 0.0
    body = _turned(_shank(r, length, fine, _f(s, "pitch")) + [(R, 0), (R, k - c), (R - c, k), (0, k)])
    if fine and s.get("key"):
        body = _socket(body, _f(s, "key"), _f(s, "key_t", 0.5 * k), k)
    return _one(body, "cap screw")


def button_screw(size, length, detail=None):
    """Button head socket screw (ISO 7380). z = 0 under the head."""
    s, fine = _spec(size, "button"), _fine(detail)
    r, R, k = _f(s, "d") / 2, _f(s, "head_d") / 2, _f(s, "head_h")
    if not fine:
        return _one(_turned(_shank(r, length, False) + [(R, 0), (R, k), (0, k)]), "button screw")
    key = _f(s, "key", 1.2 * r)
    land = 0.12 * k
    body = _turned(_shank(r, length, True, _f(s, "pitch")) + [(R, 0), (R, land)]
                   + _dome(R, land, max(0.62 * R, 0.62 * key + 0.1 * R), k) + [(0, k)])
    return _one(_socket(body, key, _f(s, "key_t", 0.5 * k), k), "button screw")


def _flat_head(s, length, fine, drive):
    r, R = _f(s, "d") / 2, _f(s, "head_d") / 2
    t = math.tan(math.radians(_f(s, "head_angle", 90.0) / 2.0))
    k = (R - r) / t                     # height of the cone, from the thread to the sharp rim
    if length <= k:
        raise ValueError("a countersunk screw %g long is shorter than its head (%.2f)" % (length, k))
    if not fine:
        return _turned(_shank(r, length, False, z_top=-k) + [(R, 0), (0, 0)])
    rim = (R + _f(s, "head_d_min", 0.92 * 2 * R) / 2) / 2      # a real head has a short straight rim
    body = _turned(_shank(r, length, True, _f(s, "pitch"), z_top=-k, point=drive == "cross")
                   + [(rim, -(R - rim) / t), (rim, 0), (0, 0)])
    if drive == "cross":
        return _cross(body, 1.1 * rim, 0.55 * k, 0.0)
    return _socket(body, _f(s, "key", 1.2 * r), _f(s, "key_t", 0.55 * k), 0.0)


def countersunk_screw(size, length, detail=None):
    """Countersunk socket screw (ISO 10642). z = 0 is the TOP of the head,
    which lies flush; `length` is measured from there, as these are sold.
    In a features.countersink hole the head sits `sink` below the face."""
    return _one(_flat_head(_spec(size, "countersunk"), length, _fine(detail), "hex"), "countersunk screw")


def hex_screw(size, length, detail=None):
    """Hexagon head screw (ISO 4017). z = 0 under the head; two flats face
    +y and -y."""
    s, fine = _spec(size, "hex"), _fine(detail)
    r, af, k = _f(s, "d") / 2, _f(s, "af"), _f(s, "head_h")
    head = sh.hexagon(0, 0, 0, af, k)
    if fine:                            # the 30 degree chamfer round the top
        far, top = af / math.sqrt(3.0) + 0.2, 0.46 * af
        head = head.common(_turned([(0, 0), (far, 0), (far, k - (far - top) * math.tan(math.radians(30))),
                                    (top, k), (0, k)]))
    shank = _turned(_shank(r, length, fine, _f(s, "pitch"), z_top=0.3 * k) + [(0, 0.3 * k)])
    return _one(head.fuse(shank), "hex screw")


def set_screw(size, length, detail=None):
    """Set screw, or grub screw (ISO 4026, flat point). No head: z = 0 is
    the end with the socket, and the screw runs down to -length."""
    s, fine = _spec(size, "set"), _fine(detail)
    r = _f(s, "d") / 2
    if not fine:
        return sh.cyl(0, 0, -length, r, length)
    c = min(0.15 * r, length / 4.0)
    body = _turned(_shank(r, length, True, _f(s, "pitch"), z_top=-c) + [(r - c, 0), (0, 0)])
    return _one(_socket(body, _f(s, "key", r), min(_f(s, "key_t", r), 0.6 * length), 0.0), "set screw")


def pan_screw(size, length, detail=None):
    """Pan head self-tapping screw for plastic, by its diameter ('3',
    '2.2'; fasteners.plastic_screw). z = 0 under the head. Its numbers are
    assumed: measure the screws."""
    s, fine = (dict(size) if isinstance(size, dict) else fa.plastic_screw(size)), _fine(detail)
    r, R, k = _f(s, "d") / 2, _f(s, "head_d") / 2, _f(s, "head_h")
    if not fine:
        return _one(_turned(_shank(r, length, False) + [(R, 0), (R, k), (0, k)]), "pan screw")
    land = 0.35 * k
    body = _turned(_shank(r, length, True, point=True) + [(R, 0), (R, land)] + _dome(R, land, 0.72 * R, k)
                   + [(0, k)])
    return _one(_cross(body, 1.15 * R, 0.5 * k, k), "pan screw")


def wood_screw(size, length, detail=None):
    """Countersunk wood screw, by its diameter ('4', '4.5';
    fasteners.wood_screw). z = 0 is the top of the head; `length` from
    there. Its head is assumed: measure the screws."""
    s = dict(size) if isinstance(size, dict) else fa.wood_screw(size)
    return _one(_flat_head(s, length, _fine(detail), "cross"), "wood screw")


SCREWS = dict(cap=cap_screw, button=button_screw, countersunk=countersunk_screw, hex=hex_screw, set=set_screw,
              pan=pan_screw, wood=wood_screw)


def screw(size, length, head="cap", detail=None):
    """Any of the screws by the name of its head: 'cap', 'button',
    'countersunk', 'hex', 'set', 'pan', 'wood'."""
    return SCREWS[head](size, length, detail)


# --- nuts and washers -----------------------------------------------------------
def _bore(body, r, h, fine):
    """The threaded hole of a nut: the thread's largest diameter, so that a
    screw drawn through it touches and does not overlap."""
    if not fine:
        return body.cut(sh.cyl(0, 0, -1, r, h + 2))
    c = min(0.12 * r, h / 5.0)
    return body.cut(_turned([(0, -1), (r + c, -1), (r + c, 0), (r, c), (r, h - c), (r + c, h), (r + c, h + 1),
                             (0, h + 1)]))


def _chamfered(prism, r_corner, r_flat, z0, z1, both=True):
    """A prism with its corners cut at 30 degrees, as nuts are: at z1, and
    at z0 too when `both`."""
    far = r_corner + 0.2
    dz = (far - r_flat) * math.tan(math.radians(30))
    low = [(r_flat, z0), (far, z0 + dz)] if both else [(far, z0)]
    return prism.common(_turned([(0, z0)] + low + [(far, z1 - dz), (r_flat, z1), (0, z1)]))


def _nut_spec(size, kind):
    return dict(size) if isinstance(size, dict) else fa.nut(size, kind)


def hex_nut(size, detail=None, kind="hex"):
    """Hexagon nut (ISO 4032). Stands on z = 0; two flats face +y and -y."""
    n, fine = _nut_spec(size, kind), _fine(detail)
    af, h, r = _f(n, "af"), _f(n, "h"), _f(n, "d") / 2
    body = sh.hexagon(0, 0, 0, af, h)
    if fine:
        body = _chamfered(body, af / math.sqrt(3.0), 0.46 * af, 0, h)
    return _one(_bore(body, r, h, fine), "nut")


def thin_nut(size, detail=None):
    """Thin hexagon nut, a jam nut (ISO 4035)."""
    return hex_nut(size, detail, "thin")


def nyloc_nut(size, detail=None):
    """Self-locking nut with a nylon ring (DIN 985). The round collar with
    the ring is at the top (+z); the screw enters from below."""
    n, fine = _nut_spec(size, "nyloc"), _fine(detail)
    af, h, r = _f(n, "af"), _f(n, "h"), _f(n, "d") / 2
    if not fine:
        return _one(_bore(sh.hexagon(0, 0, 0, af, h), r, h, False), "nyloc nut")
    hh, rc = 0.64 * h, 0.45 * af
    f = 0.25 * (h - hh)
    body = _chamfered(sh.hexagon(0, 0, 0, af, hh), af / math.sqrt(3.0), 0.46 * af, 0, hh)
    body = body.fuse(_turned([(0, hh - 0.3), (rc, hh - 0.3), (rc, h - f), (rc - f, h), (0, h)]))
    return _one(_bore(body, r, h, True), "nyloc nut")


def square_nut(size, detail=None):
    """Thin square nut (DIN 562), the one that slides into a printed slot.
    Sides face x and y."""
    n, fine = _nut_spec(size, "square"), _fine(detail)
    af, h, r = _f(n, "af"), _f(n, "h"), _f(n, "d") / 2
    body = sh.cbox(0, 0, 0, af, af, h)
    if fine:
        body = _chamfered(body, af / math.sqrt(2.0), 0.62 * af, 0, h, both=False)
    return _one(_bore(body, r, h, fine), "square nut")


NUTS = dict(hex=hex_nut, thin=thin_nut, nyloc=nyloc_nut, square=square_nut)


def nut(size, kind="hex", detail=None):
    """Any of the nuts by its kind: 'hex', 'thin', 'nyloc', 'square'."""
    return NUTS[kind](size, detail)


def washer(size, kind="plain", detail=None):
    """Plain washer (ISO 7089), or kind='large' (see large_washer). Stands
    on z = 0."""
    w, fine = (dict(size) if isinstance(size, dict) else fa.washer(size, kind)), _fine(detail)
    ri, ro, t = _f(w, "d_in") / 2, _f(w, "d_out") / 2, _f(w, "t")
    c = 0.15 * t if fine else 0.0
    return _one(_turned([(ri, 0), (ro - c, 0), (ro, c), (ro, t - c), (ro - c, t), (ri, t)]), "washer")


def large_washer(size, detail=None):
    """Large washer, a penny washer (DIN 9021, the large series of ISO
    7093): spreads a screw's load over soft plastic."""
    return washer(size, "large", detail)


# --- heat-set inserts ---------------------------------------------------------------
def heat_insert(size, brand="generic", length=None, detail=None):
    """Heat-set insert. size: 'M3' with a brand of fasteners.INSERTS, or the
    dict fasteners.insert() gave. Hangs below z = 0, the face it is melted
    in from (features.insert_hole's z_open). The look ("render") has two
    knurled bands, a groove and the narrow end that finds the hole; only
    the largest diameter and the length are the maker's numbers."""
    ins = dict(size) if isinstance(size, dict) else fa.insert(size, brand, length)
    fine = _fine(detail)
    R, ln = _f(ins, "od") / 2, _f(ins, "length")
    r = _f(ins, "d") / 2 if "d" in ins else float(fa.screw(str(ins["size"]).rstrip("v"))["d"]) / 2
    if not fine:
        return _one(sh.ring(R, r, -ln, ln), "insert")
    root, groove, lead = [min(max(k * R, r + m), 0.97 * R) for k, m in ((0.87, 0.35), (0.8, 0.3), (0.72, 0.25))]
    core = _turned([(0, -ln), (lead, -ln), (groove, -0.84 * ln), (groove, 0), (0, 0)])

    def band(z0, z1, r_out):
        n = max(12, int(round(2 * math.pi * r_out / 0.55)))
        pts = [sh.on_circle(r_out if i % 2 else root, 180.0 * i / n) for i in range(2 * n)]
        return sh.prism(pts, z0, z1 - z0)
    body = core.fuse([band(-0.36 * ln, 0, R), band(-0.84 * ln, -0.5 * ln, max(0.95 * R, root + 0.1))])
    return _one(body.cut(sh.cyl(0, 0, -ln - 1, r, ln + 2)), "insert")


# --- other things printed projects reuse ------------------------------------------
def magnet(d, h, detail=None):
    """Disc magnet, d across and h thick. Stands on z = 0."""
    c = min(0.3, 0.12 * h, 0.1 * d) if _fine(detail) else 0.0
    return _turned([(0, 0), (d / 2 - c, 0), (d / 2, c), (d / 2, h - c), (d / 2 - c, h), (0, h)])


def bearing(name, detail=None):
    """Deep groove ball bearing by its name ('608', '625', '623';
    fasteners.BEARINGS) or a dict of d, od, w. Lies on z = 0, axis along z."""
    b, fine = (dict(name) if isinstance(name, dict) else fa.bearing(name)), _fine(detail)
    ri, ro, w = _f(b, "d") / 2, _f(b, "od") / 2, _f(b, "w")
    if not fine:
        return _one(sh.ring(ro, ri, 0, w), "bearing")
    c, s = 0.6 * _f(b, "r", 0.3), 0.07 * w
    r1, r2 = ri + 0.27 * (ro - ri), ro - 0.22 * (ro - ri)       # the shield lies between the two races
    return _one(_turned([(ri + c, 0), (r1, 0), (r1, s), (r2, s), (r2, 0), (ro - c, 0), (ro, c), (ro, w - c),
                         (ro - c, w), (r2, w), (r2, w - s), (r1, w - s), (r1, w), (ri + c, w), (ri, w - c),
                         (ri, c)]), "bearing")


def spring(od, length, wire=None, coils=None, detail=None):
    """Compression spring, od across and `length` long as it sits. "check"
    is the tube it fills (the room to leave for it); "render" is the coiled
    wire inside that tube. wire: its thickness (default od / 8)."""
    wire = od / 8.0 if wire is None else float(wire)
    tube = _one(sh.ring(od / 2.0, od / 2.0 - wire, 0, length), "spring")
    if not _fine(detail):
        return tube
    try:
        turns = coils or max(3, int(length / (2.5 * wire)))
        rise = length - 1.6 * wire
        r_mid = od / 2.0 - wire / 2.0 - 0.02
        pitch = rise / turns
        helix = Part.makeHelix(pitch, rise, r_mid)
        helix.translate(V(0, 0, 0.8 * wire))
        tangent = V(0, 2 * math.pi * r_mid, pitch)
        circle = Part.Wire(Part.makeCircle(wire / 2.0 - 0.02, V(r_mid, 0, 0.8 * wire), tangent))
        coil = Part.Wire(helix).makePipeShell([circle], True, True)
        if coil.isValid() and len(coil.Solids) == 1 and coil.Volume > 0:
            return coil.Solids[0]
    except Exception as exc:
        print("  (spring drawn as its tube: %s)" % exc)
    return tube


def dowel_pin(d, length, detail=None):
    """Parallel dowel pin (ISO 2338), d across. Stands on z = 0."""
    if not _fine(detail):
        return sh.cyl(0, 0, 0, d / 2.0, length)
    c = min(float(fa.DOWEL_CHAMFERS.get(float(d), 0.15 * d)), length / 4.0)
    s = c * math.tan(math.radians(15))  # a pin's chamfer is long and shallow
    return _turned([(0, 0), (d / 2 - s, 0), (d / 2, c), (d / 2, length - c), (d / 2 - s, length), (0, length)])


def rubber_foot(d, h, detail=None):
    """Stick-on rubber foot, d across and h high. z = 0 is the sticky
    face; turn it over (sh.aimed(foot, "-z", at)) to put it under a part."""
    R = d / 2.0
    if not _fine(detail):
        return sh.cyl(0, 0, 0, R, h)
    rt, f = 0.8 * R, min(0.25 * h, 0.2 * R)
    k = f * (1 - math.sqrt(0.5))
    return _turned([(0, 0), (R, 0), (R, 0.12 * h), (rt, h - f), ("arc", (rt - k, h - k), (rt - f, h)), (0, h)])


# --- one of everything ------------------------------------------------------------
def every(sizes=None):
    """[(name, function of detail)] for every part in every size, for the
    tests and the picture of the library (tests/test_hardware.py)."""
    out = []
    sizes = fa.SIZES if sizes is None else sizes

    def add(name, fn, *args, **kw):
        out.append((name, lambda detail=None: fn(*args, detail=detail, **kw)))
    for size in sizes:
        d = float(fa.screw(size)["d"])
        for head in ("cap", "button", "countersunk", "hex"):
            for length in (2 * d, 5 * d):
                add("%s screw %s x %g" % (head, size, length), screw, size, length, head)
        for length in (d, 3 * d):
            add("set screw %s x %g" % (size, length), set_screw, size, length)
        for kind in NUTS:
            add("%s nut %s" % (kind, size), nut, size, kind)
        for kind in ("plain", "large"):
            add("%s washer %s" % (kind, size), washer, size, kind)
    for size in fa.PLASTIC_SCREWS:
        add("pan screw %s x %g" % (size, 4 * float(size)), pan_screw, size, 4 * float(size))
    for size in fa.WOOD_SCREWS:
        add("wood screw %s x %g" % (size, 8 * float(size)), wood_screw, size, 8 * float(size))
    for brand, table in fa.INSERTS.items():
        for size, row in table.items():
            for length in row["lengths"]:
                add("insert %s %s x %g" % (brand, size, length), heat_insert, size, brand, length)
    for name in fa.BEARINGS:
        add("bearing %s" % name, bearing, name)
    for d, h in ((3, 1), (6, 2), (10, 3), (20, 5)):
        add("magnet %g x %g" % (d, h), magnet, d, h)
    for od, length in ((4, 10), (8, 20), (12, 15)):
        add("spring %g x %g" % (od, length), spring, od, length)
    for d in sorted(fa.DOWEL_CHAMFERS):
        add("dowel pin %g x %g" % (d, 4 * d), dowel_pin, d, 4 * d)
    for d, h in ((8, 2.5), (12, 4), (20, 8)):
        add("rubber foot %g x %g" % (d, h), rubber_foot, d, h)
    return out


def sheet(path, size="M5", cols=6):
    """Write a picture with one of each part at "render" detail (screws and
    nuts in `size`), to see that the library draws what it says."""
    from . import render
    from .checks import mesh_tris
    d = float(fa.screw(size)["d"])
    steel, brass, black, dark = (0.66, 0.68, 0.72), (0.84, 0.66, 0.24), (0.2, 0.2, 0.22), (0.42, 0.43, 0.46)
    ins = sorted(k for k in fa.INSERTS["cnc_kitchen"] if k in fa.SIZES and float(fa.screw(k)["d"]) <= d)[-1]
    rows = [
        ("cap_screw %s x %g" % (size, 4 * d), cap_screw(size, 4 * d, "render"), steel),
        ("button_screw %s x %g" % (size, 3 * d), button_screw(size, 3 * d, "render"), steel),
        ("countersunk_screw %s x %g" % (size, 4 * d), countersunk_screw(size, 4 * d, "render"), steel),
        ("hex_screw %s x %g" % (size, 4 * d), hex_screw(size, 4 * d, "render"), steel),
        ("set_screw %s x %g" % (size, 1.6 * d), set_screw(size, 1.6 * d, "render"), dark),
        ("pan_screw 3.5 x 13", pan_screw("3.5", 13, "render"), steel),
        ("wood_screw 4 x 30", wood_screw("4", 30, "render"), brass),
        ("hex_nut %s" % size, hex_nut(size, "render"), steel),
        ("thin_nut %s" % size, thin_nut(size, "render"), steel),
        ("nyloc_nut %s" % size, nyloc_nut(size, "render"), steel),
        ("square_nut %s" % size, square_nut(size, "render"), steel),
        ("washer %s" % size, washer(size, detail="render"), steel),
        ("large_washer %s" % size, large_washer(size, "render"), steel),
        ("heat_insert %s cnc_kitchen" % ins, heat_insert(ins, "cnc_kitchen", detail="render"), brass),
        ("magnet 10 x 3", magnet(10, 3, "render"), steel),
        ("bearing 608", bearing("608", "render"), steel),
        ("bearing 623", bearing("623", "render"), steel),
        ("spring 8 x 20", spring(8, 20, detail="render"), steel),
        ("dowel_pin 4 x 16", dowel_pin(4, 16, "render"), steel),
        ("rubber_foot 12 x 4", rubber_foot(12, 4, "render"), black),
    ]
    panels = []
    for title, shape, colour in rows:
        panels.append((title, [("tris", mesh_tris(shape, 0.01, 0.15), colour)], 28, -50))
    return render.picture(panels, path, cols=cols, size=(3.4, 3.6))
