"""Things a product is shown with, drawn well enough for a close-up. For presentation.py (it runs inside FreeCAD):

    from standins import chef_knife, whetstone

Each returns shapes lying on the plane z = 0, to turn and move into place. Give them materials in KINDS.
"""
import Part
from FreeCAD import Vector as V


def chef_knife(blade_len=200.0, blade_w=45.0, blade_t=2.0, handle_len=125.0):
    """(blade, handle): a cook's knife flat on z = 0, edge along x = 0, spine at x = blade_w, point towards -y,
    the middle of the blade at y = 0. The blade has a belly and a point and tapers from spine to edge; the handle
    swells and thins like a moulded one. KINDS: blade "steel_brushed", handle "handle" (black) or "steel"."""
    w, n, t = float(blade_w), float(blade_len), float(blade_t)
    heel, tip = n / 2, -n / 2
    pts = [V(0, heel, 0), V(0, tip + 0.42 * n, 0), V(0.10 * w, tip + 0.2 * n, 0), V(0.34 * w, tip + 0.07 * n, 0),
           V(0.70 * w, tip, 0)]
    back = [V(0.70 * w, tip, 0), V(0.90 * w, tip + 0.22 * n, 0), V(w, tip + 0.5 * n, 0), V(w, heel, 0)]
    edge, spine = Part.BSplineCurve(), Part.BSplineCurve()
    edge.interpolate(pts)
    spine.interpolate(back)
    wire = Part.Wire([edge.toShape(), spine.toShape(), Part.makeLine(V(w, heel, 0), V(0, heel, 0))])
    plan = Part.Face(wire).extrude(V(0, 0, 40))
    plan.translate(V(0, 0, -10))
    prof = [V(0, 0, 0), V(w, 0, 0), V(w, 0, t), V(0.25 * w, 0, 0.75 * t), V(0, 0, 0)]
    wedge = Part.Face(Part.makePolygon(prof)).extrude(V(0, n + 2, 0))
    wedge.translate(V(0, tip - 1, 0))
    blade = wedge.common(plan)
    k = handle_len / 125.0
    rings = []
    for y, a, b in [(-2, 8.0, 2.2), (12, 10.5, 6.0), (60, 12.5, 8.0), (105, 13.0, 8.5), (122, 10.0, 6.5)]:
        e = Part.Ellipse(V(0, 0, 0), a, b).toShape()
        e.rotate(V(0, 0, 0), V(1, 0, 0), 90)
        e.translate(V(w * 0.62, heel + y * k, t / 2 + y * k * 0.03))
        rings.append(Part.Wire([e]))
    handle = Part.makeLoft(rings, True, False)
    return blade, handle


def whetstone(length=210.0, width=70.0, height=22.0, edge=1.0):
    """A bench stone on z = 0, long side along x, centred in x and y, its edges broken as a used stone's are.
    KINDS: "stone"."""
    s = Part.makeBox(length, width, height, V(-length / 2, -width / 2, 0))
    return s.makeChamfer(edge, s.Edges) if edge > 0 else s


def phone(length=150.0, width=72.0, thick=8.0, corner=10.0):
    """(body, screen): a phone lying on z = 0, screen up, long side along y, centred in x and y. The screen is a
    thin sheet let into the top with a narrow rim. KINDS: body "steel_black" or "plain", screen "glass_black"."""
    def slab(l, w, h, r, z):
        s = Part.makeBox(w, l, h, V(-w / 2, -l / 2, z))
        up = [e for e in s.Edges if abs(e.Vertexes[0].X - e.Vertexes[1].X) < 1e-6
              and abs(e.Vertexes[0].Y - e.Vertexes[1].Y) < 1e-6]
        return s.makeFillet(r, up)
    body = slab(length, width, thick, corner, 0)
    rim = 2.2
    glass = slab(length - 2 * rim, width - 2 * rim, 0.6, max(1.0, corner - rim), thick - 0.5)
    body = body.cut(glass)
    soft = [e for e in body.Edges if e.BoundBox.ZLength < 1e-6 and (abs(e.BoundBox.ZMin) < 1e-6
            or abs(e.BoundBox.ZMin - thick) < 1e-6) and e.Length > 40]
    try:
        body = body.makeFillet(1.2, soft)
    except Exception:                       # a fillet that will not build is not worth a failed export
        pass
    return body, glass
