"""Small test prints: they turn the process profile from a guess into fact.

Two kinds.

1. Calibration pieces, printed once per printer and material. Each answers
   one question and fills one or two numbers of the process profile:

       python: coupons.calibration_set(p) -> {name: (shape, bed_face)}
       text:   coupons.SHEET (what to measure, which number it sets)

2. Fit pieces, cut out of your own model: the one feature that must fit
   (a joint corner, a snap, a pocket for a display), printed in 20 minutes
   before the whole part is printed in five hours.

       coupons.piece(shape, x0, y0, z0, dx, dy, dz)

Print calibration pieces with the same slicer settings and filament as the
real parts, lying as they are drawn.
"""

import math

from . import shapes as sh

CLEARANCES = (0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40)
BRIDGES = (5.0, 10.0, 15.0, 20.0, 30.0)
OVERHANGS = (30, 40, 45, 50, 60, 70)
HOLES = (2.0, 3.0, 3.4, 4.0, 5.0, 6.0, 8.0)
PINS = (3.0, 4.0, 5.0, 6.0, 8.0)

SHEET = """# Calibration sheet

Printer: ____  Filament: ____  Slicer profile: ____  Date: ____

Print each piece lying as drawn, WITHOUT support, with the settings you will
use for real parts. Let them cool. Measure with a caliper; write the number down, then set
it in your process profile with `measured(value, "coupon, date")`.

| Piece | Do this | Sets |
| --- | --- | --- |
| `fit_comb` + `fit_key` | Push the key into each slot, smallest gap first (the end with the cut corner). Note the first slot it enters with a firm push, the first it slides in, the first it drops into. | `clearance_snug`, `clearance_slide`, `clearance_loose` |
| `hole_plate` | Measure each hole across (nominal %(holes)s). Average of (nominal - measured) / 2. Check with real screws: an M3 should pass the 3.4 hole. | `hole_comp` |
| `hole_plate` pins | Measure each pin (nominal %(pins)s). Average of (measured - nominal) / 2. | `contour_comp` |
| `bridge_wall` | Look under each window top (spans %(bridges)s). The longest that is straight and closed. | `bridge_max` (and `bridge_clean`: the longest that also looks good) |
| `overhang_fan` | Look at the underside of each fin (%(overhangs)s degrees from upright). The steepest that is still smooth. | `overhang_deg` |
| `insert_bar` | Melt an insert into each hole (drawn hole -0.2 to +0.2 in steps of 0.1, smallest at the cut corner). The one that goes in straight, sits flush and does not turn when a screw is tightened. | the insert's `hole` |
""" % dict(holes=", ".join("%g" % h for h in HOLES), pins=", ".join("%g" % d for d in PINS),
           bridges=", ".join("%g" % b for b in BRIDGES), overhangs=", ".join("%d" % a for a in OVERHANGS))


def piece(shape, x0, y0, z0, dx, dy, dz):
    """A box-shaped cut-out of a part, for printing one feature by itself."""
    return shape.common(sh.box(x0, y0, z0, dx, dy, dz))


def fit_comb(p, key_t=3.0, slot_l=12.0, plate_t=5.0):
    """Plate with slots key_t + 2 x clearance wide, clearance rising from the
    end with the cut corner. Returns (comb, key)."""
    pitch = key_t + 6.0
    length = pitch * len(CLEARANCES) + 6.0
    plate = sh.rbox(length / 2, 0, 0, length, slot_l + 10.0, plate_t, 2.0, chamfer=float(p["bed_chamfer"]))
    cuts = [sh.cbox(6.0 + pitch * i + key_t / 2, 0, -1, key_t + 2 * c, slot_l + 2 * c, plate_t + 2)
            for i, c in enumerate(CLEARANCES)]
    cuts.append(sh.prism([(0, -(slot_l + 10) / 2), (4, -(slot_l + 10) / 2), (0, -(slot_l + 10) / 2 + 4)], -1, plate_t + 2))
    key = sh.fuse_all([sh.cbox(0, 0, 0, key_t, slot_l, plate_t + 8.0),
                       sh.cbox(0, 0, plate_t + 8.0 - 0.01, key_t + 8.0, slot_l, 3.0)])
    return sh.cut_all(plate, cuts), key


def hole_plate(p, plate_t=4.0):
    """Plate with upright round holes and upright pins of nominal sizes."""
    pitch = 12.0
    n = max(len(HOLES), len(PINS))
    length = pitch * n + 6.0
    plate = sh.rbox(length / 2, 0, 0, length, 28.0, plate_t, 2.0, chamfer=float(p["bed_chamfer"]))
    cuts = [sh.cyl(9.0 + pitch * i, 7.0, -1, d / 2, plate_t + 2) for i, d in enumerate(HOLES)]
    pins = [sh.cyl(9.0 + pitch * i, -7.0, plate_t - 0.01, d / 2, 6.0) for i, d in enumerate(PINS)]
    return sh.fuse_all([sh.cut_all(plate, cuts)] + pins)


def bridge_wall(p, t=3.0, window_h=5.0):
    """An upright wall with windows of rising width: each window's top is a bridge."""
    post = 4.0
    length = sum(BRIDGES) + post * (len(BRIDGES) + 1)
    foot = sh.rbox(length / 2, 0, 0, length, 14.0, 1.2, 2.0)
    wall = sh.cbox(length / 2, 0, 1.19, length, t, window_h + 4.0)
    cuts, x = [], post
    for b in BRIDGES:
        cuts.append(sh.box(x, -t, 1.2, b, 2 * t, window_h))
        x += b + post
    return sh.fuse_all([foot, sh.cut_all(wall, cuts)])


def overhang_fan(p, t=2.0, w=10.0, h=14.0):
    """Fins leaning further and further from upright, on a common foot."""
    pitch = 20.0
    length = pitch * len(OVERHANGS) + 8.0
    foot = sh.rbox(length / 2, 0, 0, length, w + 6.0, 1.2, 2.0)
    fins = []
    for i, a in enumerate(OVERHANGS):
        x = 8.0 + pitch * i
        lean = h * math.tan(math.radians(a))
        fins.append(sh.prism_y([(x, 1.19), (x + t, 1.19), (x + t + lean, 1.19 + h), (x + lean, 1.19 + h)],
                               -w / 2, w))
    return sh.fuse_all([foot] + fins)


def insert_bar(p, ins, h=None):
    """A bar of bosses with insert holes from 0.2 under to 0.2 over the
    drawn size, smallest at the cut corner. ins: fasteners.insert()."""
    steps = (-0.2, -0.1, 0.0, 0.1, 0.2)
    h = float(ins["depth"]) + 1.6 if h is None else h
    d_out = float(ins["hole"]) + 2 * float(ins["wall"]) + 0.6
    pitch = d_out + 3.0
    length = pitch * len(steps) + 4.0
    bar = sh.rbox(length / 2, 0, 0, length, d_out + 3.0, h, 2.0, chamfer=float(p["bed_chamfer"]))
    cuts = [sh.cyl(2.0 + pitch * (i + 0.5), 0, h - float(ins["depth"]), (float(ins["hole"]) + s) / 2,
                   float(ins["depth"]) + 1) for i, s in enumerate(steps)]
    cuts.append(sh.prism([(0, -(d_out + 3) / 2), (3, -(d_out + 3) / 2), (0, -(d_out + 3) / 2 + 3)], -1, h + 2))
    return sh.cut_all(bar, cuts)


def calibration_set(p, ins=None):
    """{name: (shape, bed_face)}. All lie as drawn (bed_face None)."""
    comb, key = fit_comb(p)
    out = {"fit_comb": (comb, None), "fit_key": (key, "+z"), "hole_plate": (hole_plate(p), None),
           "bridge_wall": (bridge_wall(p), None), "overhang_fan": (overhang_fan(p), None)}
    if ins is not None:
        out["insert_bar"] = (insert_bar(p, ins), None)
    return out
