"""Solid shapes and moves, on FreeCAD's Part module.

Everything is in mm. z is up. A function returns a new shape and changes
nothing it was given.
"""

import math

import Part
from FreeCAD import Vector as V

EPS = 1e-6


# --- plain solids -----------------------------------------------------------
def box(x0, y0, z0, dx, dy, dz):
    """Box from its lowest corner."""
    return Part.makeBox(dx, dy, dz, V(x0, y0, z0))


def cbox(cx, cy, z0, dx, dy, dz):
    """Box centred on (cx, cy), standing on z0."""
    return box(cx - dx / 2, cy - dy / 2, z0, dx, dy, dz)


def cyl(x, y, z0, r, h):
    """Upright cylinder standing on z0."""
    return Part.makeCylinder(r, h, V(x, y, z0))


def cyl_x(x0, y, z, r, length):
    """Cylinder along +x, starting at x0."""
    return Part.makeCylinder(r, length, V(x0, y, z), V(1, 0, 0))


def cyl_y(x, y0, z, r, length):
    """Cylinder along +y, starting at y0."""
    return Part.makeCylinder(r, length, V(x, y0, z), V(0, 1, 0))


def cone(x, y, z0, r0, r1, h):
    """Upright cone or frustum: radius r0 at z0, r1 at z0 + h."""
    if abs(r0 - r1) < EPS:
        return cyl(x, y, z0, r0, h)
    return Part.makeCone(r0, r1, h, V(x, y, z0))


def hexagon(x, y, z0, across_flats, h):
    """Upright hexagonal prism (a nut, a nut trap). Two flats face +y and -y."""
    r = across_flats / math.sqrt(3.0)
    pts = [(x + r * math.cos(math.radians(60 * i)), y + r * math.sin(math.radians(60 * i)))
           for i in range(6)]
    return prism(pts, z0, h)


def rbox(cx, cy, z0, dx, dy, dz, r, chamfer=0.0, bottom_fillet=0.0,
         chamfer_top=True, chamfer_bottom=True):
    """Box with rounded upright edges.

    chamfer        breaks the top and bottom rims (a bed-side chamfer hides
                   the squashed first layer; see the printing rules).
    bottom_fillet  rounds the bottom rim instead; for a cavity this leaves a
                   rounded inside corner between floor and wall.
    A fillet or chamfer the kernel refuses is skipped with a printed note; the
    box itself is always returned.
    """
    b = cbox(cx, cy, z0, dx, dy, dz)
    if r > 0.01:
        upright = [e for e in b.Edges
                   if abs(e.Vertexes[0].X - e.Vertexes[-1].X) < EPS
                   and abs(e.Vertexes[0].Y - e.Vertexes[-1].Y) < EPS]
        b = b.makeFillet(r, upright)
    if bottom_fillet > 0:
        rim = [e for e in b.Edges if all(abs(v.Z - z0) < EPS for v in e.Vertexes)]
        try:
            b = b.makeFillet(bottom_fillet, rim)
        except Exception as exc:
            print("  (bottom fillet skipped: %s)" % exc)
    if chamfer > 0:
        rims = [e for e in b.Edges
                if (chamfer_bottom and all(abs(v.Z - z0) < EPS for v in e.Vertexes))
                or (chamfer_top and all(abs(v.Z - (z0 + dz)) < EPS for v in e.Vertexes))]
        try:
            b = b.makeChamfer(chamfer, rims)
        except Exception as exc:
            print("  (rim chamfer skipped: %s)" % exc)
    return b


# --- prisms and solids of revolution ----------------------------------------
def _face(points):
    pts = [V(*p) for p in points]
    return Part.Face(Part.makePolygon(pts + [pts[0]]))


def prism(points_xy, z0, h):
    """Upright prism on a closed polygon given in (x, y)."""
    return _face([(x, y, z0) for x, y in points_xy]).extrude(V(0, 0, h))


def prism_x(points_yz, x0, dx):
    """Prism along +x on a closed polygon given in (y, z)."""
    return _face([(x0, y, z) for y, z in points_yz]).extrude(V(dx, 0, 0))


def prism_y(points_xz, y0, dy):
    """Prism along +y on a closed polygon given in (x, z)."""
    return _face([(x, y0, z) for x, z in points_xz]).extrude(V(0, dy, 0))


def revolve(points_rz, x=0.0, y=0.0):
    """Solid of revolution about an upright axis through (x, y), from a closed
    polygon given in (radius, z)."""
    s = _face([(r, 0, z) for r, z in points_rz]).revolve(V(0, 0, 0), V(0, 0, 1), 360)
    if x or y:
        s.translate(V(x, y, 0))
    return s


def fin(points_rz, thickness, angle_deg):
    """A flat plate standing on edge: polygon in (radius, z), `thickness`
    wide, turned about the z axis by angle_deg."""
    f = _face([(r, -thickness / 2, z) for r, z in points_rz]).extrude(V(0, thickness, 0))
    f.rotate(V(0, 0, 0), V(0, 0, 1), angle_deg)
    return f


def tube(points, r):
    """A round rod along a path of straight pieces: a wire, a cable, the room
    a tool needs. points: (x, y, z) tuples."""
    out = []
    pts = [V(*p) for p in points]
    for a, b in zip(pts, pts[1:]):
        d = b - a
        if d.Length < EPS:
            continue
        out.append(Part.makeCylinder(r, d.Length, a, d))
        out.append(Part.makeSphere(r, b))
    out.append(Part.makeSphere(r, pts[0]))
    return fuse_all(out)


def path_length(points):
    """Length of a line through the points."""
    pts = [V(*p) for p in points]
    return sum((b - a).Length for a, b in zip(pts, pts[1:]))


# --- rings and arcs about the z axis -----------------------------------------
def on_circle(r, angle_deg):
    """(x, y) of the point at angle_deg on a circle of radius r."""
    return r * math.cos(math.radians(angle_deg)), r * math.sin(math.radians(angle_deg))


def ring(r_out, r_in, z0, h, x=0.0, y=0.0):
    """A flat ring (a tube with a rectangular wall), standing on z0."""
    return cyl(x, y, z0, r_out, h).cut(cyl(x, y, z0 - 1, r_in, h + 2))


def arc_band(r_mid, width, a0, a1, z0, h):
    """Part of a flat ring about the z axis between the angles a0 < a1
    (degrees, less than 180 apart)."""
    band = ring(r_mid + width / 2, r_mid - width / 2, z0, h)
    far = 3.0 * (r_mid + width)
    n = 2 + int((a1 - a0) / 15.0)
    pts = [(0.0, 0.0)] + [on_circle(far, a0 + (a1 - a0) * i / (n - 1)) for i in range(n)]
    return band.common(prism(pts, z0 - 0.5, h + 1))


def arc_slot(r_mid, width, a0, a1, z0, h):
    """arc_band with round ends."""
    ends = [cyl(*on_circle(r_mid, a), z0, width / 2, h) for a in (a0, a1)]
    return fuse_all([arc_band(r_mid, width, a0, a1, z0, h)] + ends)


# --- combining ---------------------------------------------------------------
class ShapeError(Exception):
    """A boolean did not do what the model meant."""


def fuse_all(shapes, one_piece=False, what=""):
    """One solid from many. Seams between them are removed. With one_piece,
    a result in several pieces is an error: something was meant to be joined
    on and is floating beside the body."""
    shapes = [s for s in shapes if s is not None]
    out = shapes[0]
    if len(shapes) > 1:
        out = out.fuse(list(shapes[1:]))
    out = out.removeSplitter()
    if one_piece and len(out.Solids) != 1:
        raise ShapeError("%s: fused into %d pieces, not one. A feature does not touch "
                         "the body; let it overlap by 0.2 mm." % (what or "fuse", len(out.Solids)))
    return out


def cut_all(shape, cutters, must_cut=False, what=""):
    """Cut every cutter out of the shape. With must_cut, a cut that removes
    nothing is an error: the cutter is in the wrong place (a hole that misses
    its wall is the commonest silent mistake in code CAD)."""
    cutters = [c for c in cutters if c is not None]
    if not cutters:
        return shape
    out = shape.cut(cutters)
    if must_cut and shape.Volume - out.Volume < 1e-6:
        raise ShapeError("%s: the cut removed nothing; the cutter misses the part" % (what or "cut"))
    return out


def joined(body, feature, what=""):
    """Add a feature to a body and make sure it is really attached."""
    return fuse_all([body, feature], one_piece=True, what=what)


def holed(body, cutter, what=""):
    """Cut one opening and make sure it really removed something."""
    return cut_all(body, [cutter], must_cut=True, what=what)


# --- ribs, fins and gussets: joined, and still joined after the cuts -----------
PENDING = []        # stiffeners added, not yet compared with a finished part
JOINTS = {}         # what -> dict(part, before, after, share, ribs, volume, least)


def _joint_points(rib, step=1.5, most=40):
    """Points on a shape's faces with the direction out of it, and the area each stands for."""
    out = []
    for k, f in enumerate(rib.Faces):
        u0, u1, v0, v1 = f.ParameterRange
        bb = f.BoundBox
        n = max(3, min(most, int(max(bb.XLength, bb.YLength, bb.ZLength) / step) + 1))
        pts = []
        for i in range(n):
            for j in range(n):
                u, v = u0 + (i + 0.5) * (u1 - u0) / n, v0 + (j + 0.5) * (v1 - v0) / n
                try:
                    if not f.isPartOfDomain(u, v):
                        continue
                    nrm = f.normalAt(u, v)
                except Exception:
                    continue
                pts.append((f.valueAt(u, v), nrm))
        out += [(pt, nrm, f.Area / len(pts), k) for pt, nrm in pts]
    return out


def stiffened(body, ribs, what, least=0.6):
    """Join ribs, fins or gussets to a body, and remember where they touch it.

    Use this, not fuse_all, for anything added to make a part stiffer or stronger. When the part is
    finished the build measures how much of that joint is left (S320): a window or slot cut
    afterwards can leave a rib hanging on by its ends while the part is still one solid.
    least: the share of the joint that must survive the cuts.
    Finish the part function with settle(), or put @sh.part above it."""
    ribs = [r for r in (ribs if isinstance(ribs, (list, tuple)) else [ribs]) if r is not None]
    out = fuse_all([body] + ribs, one_piece=True, what=what)
    pts = []
    for i, rib in enumerate(ribs):
        for pt, nrm, area, k in _joint_points(rib):
            if body.isInside(pt + nrm * 0.3, 1e-4, True):
                pts.append((pt, nrm, area, (i, k)))
    if not pts:
        raise ShapeError("%s: the stiffener does not touch the body anywhere" % what)
    PENDING.append(dict(what=what, ribs=ribs, pts=pts, least=least))
    return out


def _settle(j, shape, part=""):
    """A stiffener is as good as its worst footing: each of its faces that touched the body is counted
    by itself (a fin stands on the foot with one face and against the column with another), and the
    face that lost most decides. Faces that touched over less than 20 mm2 are left out."""
    faces = {}
    for pt, nrm, a, key in j["pts"]:
        f = faces.setdefault(key, [0.0, 0.0])
        f[0] += a
        if shape.isInside(pt + nrm * 0.3, 1e-4, True) and shape.isInside(pt - nrm * 0.3, 1e-4, True):
            f[1] += a
    big = [f for f in faces.values() if f[0] >= 20.0] or list(faces.values())
    before, after = min(big, key=lambda f: f[1] / f[0])
    JOINTS[j["what"]] = dict(part=part, before=before, after=after, share=after / before, ribs=j["ribs"],
                             volume=sum(r.common(shape).Volume for r in j["ribs"]), least=j["least"])


def settle(shape, part=""):
    """Measure every joint made with stiffened() against the finished shape. Returns the shape."""
    while PENDING:
        _settle(PENDING.pop(0), shape, part)
    return shape


def part(fn):
    """Put above a part function: joints made with stiffened() inside it are measured when it returns."""
    def wrapped(*a, **k):
        return settle(fn(*a, **k), fn.__name__)
    wrapped.__name__, wrapped.__doc__ = fn.__name__, fn.__doc__
    return wrapped


# --- moving ------------------------------------------------------------------
def moved(shape, dx=0.0, dy=0.0, dz=0.0):
    """A copy of the shape, moved."""
    s = shape.copy()
    s.translate(V(dx, dy, dz))
    return s


def rotated(shape, axis, angle_deg, about=(0, 0, 0)):
    """axis: 'x', 'y', 'z' or a vector."""
    s = shape.copy()
    ax = dict(x=V(1, 0, 0), y=V(0, 1, 0), z=V(0, 0, 1)).get(axis) if isinstance(axis, str) else V(*axis)
    s.rotate(V(*about), ax, angle_deg)
    return s


def mirrored(shape, plane="x"):
    """Mirror in the plane x = 0 ('x'), y = 0 ('y') or z = 0 ('z')."""
    n = dict(x=V(1, 0, 0), y=V(0, 1, 0), z=V(0, 0, 1))[plane]
    return shape.mirror(V(0, 0, 0), n)


# How a part is turned from the way it is modelled (as assembled) to the way
# it lies on the print bed. The bed face is named by the direction it points
# in the assembly.
BED_FACES = {
    None: None, "": None, "-z": None,           # as modelled: its underside on the bed
    "+z": ("x", 180), "flip": ("x", 180),       # upside down
    "-y": ("x", 90), "+y": ("x", -90),
    "-x": ("y", -90), "+x": ("y", 90),
}


def on_bed(shape, bed_face=None, centre=True):
    """The part the way it lies on the print bed: the face that points in the
    direction `bed_face` in the assembly ('-z', '+z', '-x', '+x', '-y', '+y')
    is turned down and set on z = 0. With centre, x and y are centred too."""
    if bed_face not in BED_FACES:
        raise ValueError("bed face %r: use one of -z +z -x +x -y +y" % (bed_face,))
    s = shape.copy()
    turn = BED_FACES[bed_face]
    if turn:
        s.rotate(V(0, 0, 0), V(1, 0, 0) if turn[0] == "x" else V(0, 1, 0), turn[1])
    bb = tight_box(s)
    s.translate(V(-(bb.XMin + bb.XMax) / 2 if centre else 0,
                  -(bb.YMin + bb.YMax) / 2 if centre else 0, -bb.ZMin))
    return s


def from_bed(shape, bed_face=None, centre=True):
    """A function that takes a point (x, y, z) on the part as it lies on the
    bed (see on_bed) back to where that point is in the assembly."""
    s = shape.copy()
    turn = BED_FACES[bed_face]
    axis = None
    if turn:
        axis = V(1, 0, 0) if turn[0] == "x" else V(0, 1, 0)
        s.rotate(V(0, 0, 0), axis, turn[1])
    bb = tight_box(s)
    shift = V(-(bb.XMin + bb.XMax) / 2 if centre else 0, -(bb.YMin + bb.YMax) / 2 if centre else 0, -bb.ZMin)

    def back(x, y, z):
        q = V(x, y, z) - shift
        if axis is not None:
            import FreeCAD as App
            q = App.Rotation(axis, -turn[1]).multVec(q)
        return q.x, q.y, q.z
    return back


def aimed(shape, to="+x", at=(0, 0, 0)):
    """A shape drawn standing on the origin (pointing +z) turned to point
    along `to` ('+x', '-x', '+y', '-y', '+z', '-z') and moved to `at`. For
    features that the library draws upright: a screw hole into a side wall."""
    turn = {"+z": None, "-z": ("x", 180), "+x": ("y", 90), "-x": ("y", -90),
            "+y": ("x", -90), "-y": ("x", 90)}[to]
    s = shape.copy()
    if turn:
        s.rotate(V(0, 0, 0), V(1, 0, 0) if turn[0] == "x" else V(0, 1, 0), turn[1])
    s.translate(V(*at))
    return s


def chamfer_rim(shape, face="-z", size=0.5, what=""):
    """Chamfer every edge that lies in the outermost flat side of the shape
    in the direction `face`: the rim on the bed, for a part of any outline
    (rbox has its own). Raises ShapeError if FreeCAD cannot do it."""
    k = "xyz".index(face[1])
    bb = shape.BoundBox
    lim = [(bb.XMin, bb.XMax), (bb.YMin, bb.YMax), (bb.ZMin, bb.ZMax)][k][0 if face[0] == "-" else 1]

    def span(e):
        b = e.BoundBox
        return [(b.XMin, b.XMax), (b.YMin, b.YMax), (b.ZMin, b.ZMax)][k]
    edges = [e for e in shape.Edges if abs(span(e)[0] - lim) < 1e-6 and abs(span(e)[1] - lim) < 1e-6]
    if not edges:
        raise ShapeError("%s: no edges on the %s side to chamfer" % (what or "chamfer_rim", face))
    try:
        out = shape.makeChamfer(size, edges)
    except Exception as exc:
        raise ShapeError("%s: FreeCAD could not chamfer the %s rim by %g (%s)" % (what or "chamfer_rim", face, size, exc))
    if not out.isValid() or out.Volume >= shape.Volume or out.Volume < 0.5 * shape.Volume:
        raise ShapeError("%s: chamfering the %s rim by %g gave a broken shape" % (what or "chamfer_rim", face, size))
    return out


# --- measuring ---------------------------------------------------------------
def tight_box(shape):
    """Bounding box that follows the shape. The plain BoundBox can be several
    mm too large around cones, fillets and turned parts."""
    try:
        return shape.optimalBoundingBox(False)
    except Exception:
        return shape.BoundBox


def size(shape):
    """(x, y, z) of the tight box round the shape."""
    bb = tight_box(shape)
    return bb.XLength, bb.YLength, bb.ZLength
