"""Measuring a design: does it fit together, and can it be printed?

The functions in the first half measure and return numbers. The `lint_*`
functions in the second half hold those numbers against a process profile
(cadkit.process) and write findings into a Report. Rule ids are explained in
references/rules.md.

Shapes are FreeCAD Part shapes in mm. "As printed" means turned with
shapes.on_bed(): the bed is z = 0.
"""

import math
import re

import numpy as np
import MeshPart
import Part
from FreeCAD import Vector as V

from . import shapes as sh

TINY = 1e-3             # mm3: below this an overlap is rounding, not contact


def base_name(name):
    """'screw_tray_3' -> 'screw_tray': the part a numbered copy belongs to."""
    return re.sub(r"_\d+$", "", name)


# =============================================================================
# Measuring
# =============================================================================
def boxes_apart(a, b, gap=0.0):
    """True if the bounding boxes are further apart than gap: a cheap test before an exact one."""
    A, B = a.BoundBox, b.BoundBox
    return (A.XMin > B.XMax + gap or B.XMin > A.XMax + gap or
            A.YMin > B.YMax + gap or B.YMin > A.YMax + gap or
            A.ZMin > B.ZMax + gap or B.ZMin > A.ZMax + gap)


def overlap(a, b):
    """Volume two solids share, mm3."""
    if boxes_apart(a, b):
        return 0.0
    return a.common(b).Volume


def gap(a, b):
    """Smallest distance between two shapes, mm (0 if they touch or overlap)."""
    return a.distToShape(b)[0]


def wall_around(part, x, y, z, r, most=8.0):
    """Thinnest plastic around an upright hole of radius r at (x, y), at
    height z: the widest ring around the hole that is plastic all the way
    round, found by halving. Returns at most `most`."""
    def solid_ring(t):
        band = sh.cyl(x, y, z - 0.05, r + t, 0.1).cut(sh.cyl(x, y, z - 0.05, r + 0.02, 0.1))
        return part.common(band).Volume > band.Volume * 0.9995
    if not solid_ring(0.1):
        return 0.0
    lo, hi = 0.1, most
    if solid_ring(hi):
        return hi
    for _ in range(12):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if solid_ring(mid) else (lo, mid)
    return lo


def mass(shape, density, fill=1.0, shell=0.0):
    """Grams. density in g/cm3. With fill < 1, `shell` is the solid skin's
    thickness in mm and the rest is filled to `fill` (a rough estimate; the
    slicer's number is the real one)."""
    vol = shape.Volume
    if fill >= 1.0 or shell <= 0:
        return vol * fill * density / 1000.0
    skin = min(vol, shape.Area * shell)
    return (skin + (vol - skin) * fill) * density / 1000.0


def tip_angle(cog, feet_xy):
    """How far (degrees) a thing standing on `feet_xy` can lean before it
    falls over, in its weakest direction. cog: (x, y, z) above the floor.
    feet_xy: the corners it stands on, in order round the outline."""
    cx, cy, cz = cog
    best = None
    n = len(feet_xy)
    for i in range(n):
        (x0, y0), (x1, y1) = feet_xy[i], feet_xy[(i + 1) % n]
        ex, ey = x1 - x0, y1 - y0
        length = math.hypot(ex, ey)
        if length < 1e-9:
            continue
        d = abs((cx - x0) * ey - (cy - y0) * ex) / length   # CoG to this edge
        a = math.degrees(math.atan2(d, max(cz, 1e-9)))
        best = a if best is None else min(best, a)
    return best


# --- meshes for ray work ------------------------------------------------------
def mesh_tris(shape, lin=0.1, ang=0.35):
    """The shape as an array of triangles, shape (n, 3, 3)."""
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=lin, AngularDeflection=ang)
    if not mesh.Facets:
        return np.zeros((0, 3, 3))
    pts = np.array([[p.x, p.y, p.z] for p in mesh.Points])
    return pts[np.array([list(t.PointIndices) for t in mesh.Facets])]


def _ray_hits(orig, dirn, tri):
    """Moller-Trumbore for m rays against n triangles. Returns distances
    (m, n), inf where a ray misses."""
    a, e1, e2 = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    p = np.cross(dirn[:, None, :], e2[None, :, :])
    det = (e1[None] * p).sum(-1)
    okd = np.abs(det) > 1e-12
    inv = np.where(okd, 1.0 / np.where(okd, det, 1.0), 0.0)
    s = orig[:, None, :] - a[None]
    u = (s * p).sum(-1) * inv
    q = np.cross(s, e1[None])
    v = (dirn[:, None, :] * q).sum(-1) * inv
    t = (e2[None] * q).sum(-1) * inv
    hit = okd & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-4)
    return np.where(hit, t, np.inf)


def thickness(shape, samples=1500, most=8.0, lin=0.08):
    """Wall thickness where two faces lie back to back, found with rays.

    From sample points on the surface a ray goes straight into the plastic;
    where it comes out through a face that looks the other way (within about
    25 degrees), the distance is a wall thickness. Corners and chamfers do
    not count. Returns dict(walls, floors, gaps) each with min, where (x, y, z)
    and count; walls are upright, floors are flat-lying skins, gaps are the
    same measured through the air (a slot or a small hole inside the part).
    None if nothing thinner than `most` was found."""
    tri = mesh_tris(shape, lin)
    out = dict(walls=None, floors=None, gaps=None)
    if not len(tri):
        return out
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(nrm, axis=1)
    keep = area > 1e-9
    tri, nrm, area = tri[keep], nrm[keep] / area[keep][:, None], area[keep]
    cen = tri.mean(axis=1)
    rng = np.random.default_rng(1)
    idx = np.arange(len(tri)) if len(tri) <= samples else \
        rng.choice(len(tri), size=samples, replace=False, p=area / area.sum())
    chunk = max(1, 1500000 // len(tri))
    found, slots = [], []
    for i in range(0, len(idx), chunk):
        ii = idx[i:i + chunk]
        t = _ray_hits(cen[ii] - nrm[ii] * 1e-3, -nrm[ii], tri)
        j = t.argmin(axis=1)
        tt = t[np.arange(len(ii)), j]
        back = (nrm[ii] * nrm[j]).sum(-1) < -0.9
        for k in np.nonzero(back & (tt < most))[0]:
            found.append((tt[k], ii[k]))
        # the same outward, through the air: a slot or hole inside the part
        t = _ray_hits(cen[ii] + nrm[ii] * 1e-3, nrm[ii], tri)
        j = t.argmin(axis=1)
        tt = t[np.arange(len(ii)), j]
        back = (nrm[ii] * nrm[j]).sum(-1) < -0.9
        for k in np.nonzero(back & (tt < most))[0]:
            slots.append((tt[k], ii[k]))
    for kind, flat in (("walls", False), ("floors", True)):
        sel = [(t, i) for t, i in found if (abs(nrm[i][2]) > 0.9) == flat]
        if sel:
            t, i = min(sel)
            out[kind] = dict(min=float(t), where=tuple(float(c) for c in cen[i]), count=len(sel))
    if slots:
        t, i = min(slots)
        out["gaps"] = dict(min=float(t), where=tuple(float(c) for c in cen[i]), count=len(slots))
    return out


def straight_through(shape, u0, u1, v0, v1, du=0.2, dv=0.1, along="z", beyond=None):
    """How many straight rays cross a window without touching `shape`: is a
    lens's view, an air path or a light path really open?

    along="z": rays run along z, the window is given in (x, y).
    along="y": rays run along y, the window is given in (x, z).
    along="x": rays run along x, the window is given in (y, z).
    beyond: only count material further along the ray than this.
    Returns (clear, total)."""
    tri3 = mesh_tris(shape, 0.03, 0.2)
    plane, ray = {"z": ((0, 1), 2), "y": ((0, 2), 1), "x": ((1, 2), 0)}[along]
    if beyond is not None:
        tri3 = tri3[tri3[:, :, ray].mean(axis=1) > beyond]
    tri = tri3[:, :, plane]
    keep = ((tri[:, :, 0].max(1) > u0) & (tri[:, :, 0].min(1) < u1) &
            (tri[:, :, 1].max(1) > v0) & (tri[:, :, 1].min(1) < v1))
    tri = tri[keep]
    us, vs = np.arange(u0, u1, du), np.arange(v0, v1, dv)
    if not len(tri):
        return len(us) * len(vs), len(us) * len(vs)
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    d = ((b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]))
    ok = np.abs(d) > 1e-12
    a, b, c, d = a[ok], b[ok], c[ok], d[ok]
    clear = total = 0
    for u in us:
        pv = vs[:, None]
        l1 = ((b[:, 1] - c[:, 1]) * (u - c[:, 0]) + (c[:, 0] - b[:, 0]) * (pv - c[:, 1])) / d
        l2 = ((c[:, 1] - a[:, 1]) * (u - c[:, 0]) + (a[:, 0] - c[:, 0]) * (pv - c[:, 1])) / d
        hit = ((l1 >= 0) & (l2 >= 0) & (l1 + l2 <= 1)).any(axis=1)
        clear += int((~hit).sum())
        total += len(vs)
    return clear, total


# --- does it print without support? -------------------------------------------
def _bridge_span(shape, face, z, step=0.25, reach=60.0):
    """A flat face that looks down is a ceiling: the printer has to bridge it.
    Returns the longest bridge needed (mm), or None if some of it has nothing
    to bridge between. A bridge runs in a straight line and needs plastic
    under both ends."""
    surf = face.Surface
    pts, sup = [], []
    for e in face.Edges:
        votes = 0
        for frac in (0.25, 0.5, 0.75):
            u = e.FirstParameter + frac * (e.LastParameter - e.FirstParameter)
            p, t = e.valueAt(u), e.tangentAt(u)
            d = V(t.y, -t.x, 0)
            if d.Length < 1e-9:
                continue
            d.normalize()
            q = p + d * 0.12
            if face.isPartOfDomain(*surf.parameter(q)):
                d = d * -1.0            # point away from the face
            under = p + d * 0.12 + V(0, 0, -0.12)
            votes += 1 if shape.isInside(under, 0.01, True) else -1
        n = max(2, int(e.Length / 0.5) + 1)
        for p in e.discretize(Number=n):
            pts.append((p.x, p.y))
            sup.append(votes > 0)
    if not any(sup):
        return None
    pts, sup = np.array(pts), np.array(sup)
    verts, tris = face.tessellate(0.5)
    mids = [(verts[a] + verts[b] + verts[c]) * (1.0 / 3.0) for a, b, c in tris]
    mids = mids[::max(1, len(mids) // 10)]
    worst = 0.0
    for m in mids:
        best = None
        for k in range(12):
            a = math.radians(15.0 * k)
            d = (math.cos(a), math.sin(a))
            length, ok = 0.0, True
            for sign in (1, -1):
                s = step
                while s < reach and face.isPartOfDomain(*surf.parameter(
                        V(m.x + sign * d[0] * s, m.y + sign * d[1] * s, z))):
                    s += step
                end = np.array([m.x + sign * d[0] * s, m.y + sign * d[1] * s])
                near = np.argmin(((pts - end) ** 2).sum(axis=1))
                if s >= reach or not sup[near]:
                    ok = False
                    break
                length += s
            if ok and (best is None or length < best):
                best = length
        if best is None:
            return None
        worst = max(worst, best)
    return worst


def _pierced_band(shape, face, z):
    """A ceiling with a hole going up through it (a screw well from below):
    the bridge lines have nothing to hold on to round the hole. Returns the
    width of the band of ceiling round the widest such hole, or 0."""
    outer = face.OuterWire
    worst = 0.0
    for w in face.Wires:
        if w.isSame(outer):
            continue
        c = w.BoundBox.Center
        if shape.isInside(V(c.x, c.y, z - 0.15), 0.01, True):
            continue                    # a post comes down here: that is support
        if shape.isInside(V(c.x, c.y, z + 0.15), 0.01, True):
            continue
        worst = max(worst, face.Area / max(outer.Length, 1e-6))
    return worst


def print_report(shape, overhang_deg=45.0, lying_hole_d=12.0, back=None):
    """How a part prints as it lies (z = 0 on the bed), from its faces.

      steep     mm2 of faces that lean further over than overhang_deg from
                upright and so need support
      holes     mm2 of that kind inside small round holes lying on their
                side, which print without support
      bridge    longest flat ceiling the printer must bridge, mm
      floating  mm2 of flat ceiling with nothing to bridge between
      pierced   widest band of ceiling (mm) round a hole that goes up through
                it: the lines round such a hole are drawn in the air
      contact   mm2 lying on the bed
      where     one line per problem, with a place on the part
      marks     [(x, y, z, kind)] for pictures
    """
    limit = -math.sin(math.radians(overhang_deg + 1.0))
    out = dict(steep=0.0, holes=0.0, bridge=0.0, floating=0.0, contact=0.0,
               pierced=0.0, where=[], marks=[])
    n = 5

    def at(face):
        c = face.CenterOfMass
        if back:        # say the place where the part is drawn, not where it lies on the bed
            return "x %.1f y %.1f z %.1f as assembled" % back(c.x, c.y, c.z), (c.x, c.y, c.z)
        return "x %.1f y %.1f z %.1f" % (c.x, c.y, c.z), (c.x, c.y, c.z)

    for f in shape.Faces:
        if f.BoundBox.ZMax < 0.05:
            out["contact"] += f.Area
            continue
        surf = f.Surface
        kind = type(surf).__name__
        u0, u1, v0, v1 = f.ParameterRange
        if kind == "Plane":
            nz = f.normalAt(u0, v0).z
            if nz < -0.999:
                z = f.BoundBox.ZMin
                span = _bridge_span(shape, f, z)
                text, xyz = at(f)
                if span is None:
                    out["floating"] += f.Area
                    out["where"].append("flat ceiling, %.0f mm2, nothing under its edges, at %s"
                                        % (f.Area, text))
                    out["marks"].append(xyz + ("floating",))
                else:
                    if span > out["bridge"]:
                        out["bridge"], out["bridge_at"] = span, text
                    out["marks"].append(xyz + ("bridge",))
                    band = _pierced_band(shape, f, z)
                    if band > out["pierced"]:
                        out["pierced"], out["pierced_at"] = band, text
            elif nz < limit:
                text, xyz = at(f)
                out["steep"] += f.Area
                out["where"].append("flat face leaning over, %.0f mm2, at %s" % (f.Area, text))
                out["marks"].append(xyz + ("steep",))
            continue
        total = down = 0
        for i in range(n):
            for j in range(n):
                u = u0 + (i + 0.5) / n * (u1 - u0)
                v = v0 + (j + 0.5) / n * (v1 - v0)
                if not f.isPartOfDomain(u, v):
                    continue
                total += 1
                if f.normalAt(u, v).z < limit and f.valueAt(u, v).z > 0.05:
                    down += 1
        if not total or not down:
            continue
        area = f.Area * down / total
        lying = (kind == "Cylinder" and abs(surf.Axis.z) < 0.1
                 and 2 * surf.Radius <= lying_hole_d + 1e-6)
        if lying:
            out["holes"] += area
        else:
            text, xyz = at(f)
            out["steep"] += area
            out["where"].append("%s leaning over, %.0f mm2, at %s" % (kind.lower(), area, text))
            out["marks"].append(xyz + ("steep",))
    return out


# --- assembly -------------------------------------------------------------------
DIRECTIONS = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0),
              "+z": (0, 0, 1), "-z": (0, 0, -1)}


def direction(d):
    """A unit vector from '+x' ... '-z' or from an (x, y, z)."""
    v = V(*DIRECTIONS[d]) if isinstance(d, str) else V(*d)
    v.normalize()
    return v


def insertion_hits(shape, along, travel, placed, start=0.4):
    """Can a part reach its place? It is drawn back against its direction of
    travel and brought in again; on the way it must touch nothing that is
    already there.

    along   the direction the part moves in as it goes on ('-z': lowered)
    travel  how far out it starts, mm
    placed  {name: shape} of what is in place before this part
    The distances tried double from `start` up to `travel`, so the last
    millimetres before the seat, where joints and lips are, are looked at
    most closely. Returns [(distance, name, mm3)], empty if the way is free."""
    d = direction(along)
    dists, s = [], start
    while s < travel:
        dists.append(s)
        s *= 2
    dists.append(travel)
    bb = shape.BoundBox
    hits = []
    for name, other in placed.items():
        ob = other.BoundBox
        # anything outside the box swept by the part cannot be hit
        lo = [min(a, a - c * travel) for a, c in zip((bb.XMin, bb.YMin, bb.ZMin), (d.x, d.y, d.z))]
        hi = [max(a, a - c * travel) for a, c in zip((bb.XMax, bb.YMax, bb.ZMax), (d.x, d.y, d.z))]
        if (ob.XMin > hi[0] or ob.XMax < lo[0] or ob.YMin > hi[1] or ob.YMax < lo[1]
                or ob.ZMin > hi[2] or ob.ZMax < lo[2]):
            continue
        for dist in dists:
            back = shape.copy()
            back.translate(d * -dist)
            vol = overlap(back, other)
            if vol > TINY:
                hits.append((dist, name, vol))
                break
    return hits


def tool_hits(point, towards, tool_d, length, solids):
    """Room for a tool: a rod of diameter tool_d from `point` (the screw
    head, the button, the plug) out in the direction `towards` (where the
    hand or the driver comes from). Returns [(name, mm3)] of what it hits."""
    d = direction(towards)
    rod = Part.makeCylinder(tool_d / 2, length, V(*point), d)
    return [(name, v) for name, v in ((n, overlap(rod, s)) for n, s in solids.items())
            if v > TINY]


# =============================================================================
# Linting: numbers against limits, into a Report
# =============================================================================
def lint_solids(rep, parts, pieces=None):
    """G001 valid solid, G002 one piece. pieces: {name: n} for a part that is
    meant to be more than one solid."""
    pieces = pieces or {}
    ok = True
    for name, s in parts.items():
        good = s.isValid() and s.Volume > 0 and not s.isNull()
        ok &= rep.check("G001", name, "valid solid, volume", s.Volume / 1000.0, good, unit="cm3",
                        fix="a boolean left a broken shape: look for faces that only just "
                            "touch (make cutters overshoot by 0.5 mm, fuse with an overlap)")
        n = len(s.Solids)
        want = pieces.get(base_name(name), 1)
        if n != want:
            ok &= rep.check("G002", name, "number of separate pieces", n, False, unit="",
                            limit="= %d" % want,
                            fix="a feature is not joined to the body, or a cut went through")
    return ok


def lint_overlaps(rep, shapes, intended=()):
    """A201: no two things share space, except pairs that are meant to (a
    soft part squeezed, a screw in its thread). intended: pairs of base
    names, e.g. {("foot", "base_tray")}."""
    want = {frozenset(p) for p in intended}
    names = sorted(shapes)
    pairs, total, bad = 0, 0.0, []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if frozenset((base_name(a), base_name(b))) in want:
                continue
            pairs += 1
            v = overlap(shapes[a], shapes[b])
            if v > TINY:
                total += v
                bad.append("%s x %s %.2f mm3" % (a, b, v))
    return rep.check("A201", "all", "unintended overlap, %d pairs" % pairs, total, not bad,
                     unit="mm3", limit="= 0", where="; ".join(bad[:8]),
                     fix="two things are drawn in the same place: move one, or cut a pocket")


def bed_faces(shape, process):
    """How the part would print on each of its six sides, best first:
    [(bed_face, support_mm2, bridge_mm, height_mm, contact_mm2)]. Support is
    overhang plus ceilings in the air. Only flat sides with real contact are
    listed. A help for choosing, not a verdict: it knows nothing of loads."""
    out = []
    for face in ("-z", "+z", "-x", "+x", "-y", "+y"):
        s = sh.on_bed(shape, face)
        r = print_report(s, process["overhang_deg"], process["lying_hole_d"])
        if r["contact"] < 20.0:
            continue
        out.append((face, r["steep"] + r["floating"], r["bridge"], sh.tight_box(s).ZLength, r["contact"]))
    return sorted(out, key=lambda t: (round(t[1]), t[2] > process["bridge_max"], t[3]))


def lint_printing(rep, name, shape, process, bed_face=None, bed=None, level="error"):
    """P101 overhang, P102 floating ceiling, P103 bridge, P104 bed contact,
    P107 ceiling with a hole through it, P120 bed size. Returns the
    print_report dict."""
    s = sh.on_bed(shape, bed_face)
    r = print_report(s, process["overhang_deg"], process["lying_hole_d"], sh.from_bed(shape, bed_face))
    where = "; ".join(r["where"][:4])
    rep.check("P101", name, "faces needing support", r["steep"], r["steep"] < 0.5, unit="mm2",
              limit="= 0", where=where, level=level,
              fix="turn it into a %d degree cone or chamfer, choose another bed face, or "
                  "split the part" % process["overhang_deg"])
    rep.check("P102", name, "ceiling with nothing to bridge from", r["floating"],
              r["floating"] < 0.5, unit="mm2", limit="= 0", where=where, level=level,
              fix="give the ceiling plastic under two opposite edges, or slope it at "
                  "%d degrees" % process["overhang_deg"])
    rep.check("P103", name, "longest bridge", r["bridge"], r["bridge"] <= process["bridge_max"] + 1e-6,
              limit="<= %g" % process["bridge_max"], where=r.get("bridge_at", ""), level=level,
              fix="shorten the span, add a rib under it, or cut its corners at 45 degrees")
    rep.check("P107", name, "ceiling round a hole that goes up through it", r["pierced"],
              r["pierced"] <= 2 * process["line"] + 1e-6, limit="<= %g" % (2 * process["line"]),
              where=r.get("pierced_at", ""), level=level,
              fix="close the hole with a skin one layer thick and push through it after "
                  "printing (features.counterbore_below), or print the part the other way up")
    if r["steep"] >= 0.5 or r["floating"] >= 0.5:
        better = [t for t in bed_faces(shape, process) if t[1] < 0.5 and t[2] <= process["bridge_max"]]
        if better:
            print("        other bed faces that need no support: %s (check the load direction first)"
                  % ", ".join("'%s' (%.0f mm high)" % (t[0], t[3]) for t in better[:3]))
        else:
            print("        no side of this part prints without support as it is drawn")
    bb = sh.tight_box(s)
    tall = bb.ZLength / max(1e-6, math.sqrt(max(r["contact"], 1e-6)))
    rep.check("P104", name, "height over the root of the bed contact", tall,
              tall <= process["tall_ratio"], unit="", limit="<= %g" % process["tall_ratio"],
              level="warn", fix="a tall part on a small foot comes loose: add a brim or lay it down")
    if bed:
        fits = bb.XLength <= bed[0] and bb.YLength <= bed[1] and bb.ZLength <= bed[2]
        rep.check("P120", name, "size as printed", "%.0f x %.0f x %.0f" % (bb.XLength, bb.YLength, bb.ZLength),
                  fits, unit="mm", limit="bed %g x %g x %g" % tuple(bed))
    return r


def lint_thickness(rep, name, shape, process, level="warn"):
    """P105 thin wall, P106 thin skin, P108 narrow slot, measured with rays (see thickness)."""
    t = thickness(shape)
    for kind, rule, key, what in (("walls", "P105", "min_wall", "thinnest wall"),
                                  ("floors", "P106", "min_skin", "thinnest floor or skin")):
        if t[kind] is None:
            continue
        x, y, z = t[kind]["where"]
        rep.check(rule, name, what, t[kind]["min"], t[kind]["min"] >= process[key] - 0.02,
                  limit=">= %g" % process[key], where="x %.1f y %.1f z %.1f (as assembled)" % (x, y, z),
                  level=level, fix="thicken it to a whole number of lines or layers, or say why it is thin")
    if t["gaps"] is not None:
        x, y, z = t["gaps"]["where"]
        least = float(process["clearance_in_place"])
        rep.check("P108", name, "narrowest slot or hole inside the part", t["gaps"]["min"],
                  t["gaps"]["min"] >= least - 0.02, limit=">= %g" % least,
                  where="x %.1f y %.1f z %.1f (as assembled)" % (x, y, z), level=level,
                  fix="a gap this narrow prints shut: widen it, or close it in the model")
    return t


def lint_multiples(rep, items, process):
    """P110 widths in whole lines, P111 heights in whole layers.
    items: [(part, what, value, "line" | "layer")]."""
    ok = True
    for part, what, value, kind in items:
        unit = process["line"] if kind == "line" else process["layer"]
        n = value / unit
        if kind == "line":
            # two lines side by side overlap a little: accept n lines within 8 %
            good = n >= process["min_lines"] - 0.08 and abs(n - round(n)) <= 0.08 * max(1.0, round(n))
            lim = "whole lines of %g, at least %d" % (unit, process["min_lines"])
        else:
            good = abs(n - round(n)) < 0.02
            lim = "whole layers of %g" % unit
        ok &= rep.check("P110" if kind == "line" else "P111", part, what, value, good, limit=lim,
                        fix="nearest: %.2f" % (max(round(n), 1) * unit))
    return ok


def lint_inserts(rep, name, shape, holes, min_wall):
    """S301: plastic around every heat-set insert or screw hole.
    holes: [(x, y, z, hole_d)] as assembled, z a height inside the hole."""
    worst, at = None, ""
    for x, y, z, d in holes:
        w = wall_around(shape, x, y, z, d / 2)
        if worst is None or w < worst:
            worst, at = w, "x %.1f y %.1f z %.1f" % (x, y, z)
    if worst is None:
        return None
    rep.check("S301", name, "thinnest wall around %d insert holes" % len(holes), worst,
              worst >= min_wall - 1e-6, limit=">= %g" % min_wall, where=at,
              fix="widen the boss, or move the hole away from the edge")
    return worst


def lint_joints(rep, parts):
    """S320: how much of each stiffener's joint is left in the finished part. Stiffeners are the ribs,
    fins and gussets added with shapes.stiffened()."""
    from . import shapes as sh
    while sh.PENDING:                               # the part function did not settle: find the part it is in
        j = sh.PENDING.pop(0)
        inside = {n: sum(r.common(parts[n]).Volume for r in j["ribs"]) for n in parts}
        best = max(inside, key=inside.get, default=None)
        if best and inside[best] > 0.5 * sum(r.Volume for r in j["ribs"]):
            sh._settle(j, parts[best], best)
        else:
            rep.not_checked("S320", "?", "joint of %s" % j["what"],
                            "the part was moved after the stiffener was added: put @sh.part above the part function")
    for what, j in sh.JOINTS.items():
        rep.check("S320", j["part"] or "?", "%s: least footing left after the cuts" % what, 100.0 * j["share"],
                  j["share"] >= j["least"], unit="%", level="warn",
                  limit=">= %d (%.0f of %.0f mm2)" % (100 * j["least"], j["after"], j["before"]),
                  fix="a cut made after the stiffener was joined took its footing away: keep the cut clear of "
                      "it, or leave ties across the opening")
    return sh.JOINTS


def lint_unverified(rep, profiles, level="warn", show=12):
    """M401: sizes of bought parts that nobody has measured yet."""
    from .params import unverified
    rows = unverified(profiles)
    if not rows:
        rep.check("M401", "bought parts", "every size measured or from a datasheet", 0, True, unit="")
        return rows
    rep.check("M401", "bought parts", "sizes not measured", len(rows), False, unit="",
              level=level, where=", ".join(r[0] for r in rows[:show]) + (" ..." if len(rows) > show else ""),
              fix="measure them (see the caliper list in the report) and set measured(...)")
    return rows


def lint_assembly(rep, steps, shapes, intended=()):
    """A210 every part can reach its place, A211 every tool has room.

    steps: a list of assembly.Step. shapes: {name: shape}, everything as
    assembled (printed parts, bought parts' stand-ins, screws). A step's
    `add` names match shapes by base name: "screw_tray" adds screw_tray_1..4.
    """
    want = {frozenset(p) for p in intended}
    placed, ok = {}, True
    for n, step in enumerate(steps, 1):
        new = {k: s for k, s in shapes.items()
               if k in step.add or base_name(k) in step.add}
        missing = [a for a in step.add if not any(k == a or base_name(k) == a for k in shapes)]
        if missing:
            ok &= rep.check("A209", "step %d" % n, "parts named in the step that do not exist",
                            ", ".join(missing), False, unit="")
        if step.along is None:
            rep.warn("A210", "step %d" % n, "%s: way in not checked (%s)" % (step.title, step.why or "no direction given"))
        else:
            hits = []
            for name, s in new.items():
                others = {k: o for k, o in placed.items()
                          if frozenset((base_name(k), base_name(name))) not in want}
                hits += [(name,) + h for h in insertion_hits(s, step.along, step.travel, others)]
            where = "; ".join("%s meets %s %.1f mm before its place" % (a, b, d) for a, d, b, v in hits[:5])
            ok &= rep.check("A210", "step %d" % n, "%s: way in %s is free" % (step.title, step.along),
                            len(hits), not hits, unit="hits", where=where,
                            fix="change the order, the direction, or open the path")
        placed.update(new)
        for tool in step.tools:
            solids = {k: s for k, s in placed.items() if base_name(k) not in tool.get("ignore", ())}
            hits = []
            for p in tool["at"]:
                hits += tool_hits(p, tool["from"], tool["d"], tool.get("length", 60.0), solids)
            where = "; ".join(sorted({h[0] for h in hits})[:6])
            ok &= rep.check("A211", "step %d" % n, "%s: room for %s at %d places"
                            % (step.title, tool.get("name", "the tool"), len(tool["at"])),
                            len(hits), not hits, unit="hits", where=where,
                            fix="move the screw, shorten what is in the way, or drive it in an earlier step")
    left = [k for k in shapes if k not in placed]
    if left:
        ok &= rep.check("A209", "steps", "things no step puts in place", ", ".join(sorted({base_name(k) for k in left})),
                        False, unit="", level="warn")
    return ok
