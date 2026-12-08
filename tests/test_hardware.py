"""Tests of the hardware library: every part, every size, both levels of detail.

Each must be one valid solid with a volume, the detailed shape must lie
inside the plain one (the plain one is what the checks see), and the hole
that features cuts for a part must take that part.

    python3 skills/code-cad/scripts/cad.py build tests test_hardware.py
    HARDWARE_SHEET=/full/path/hardware.png python3 ... build tests test_hardware.py   # and the picture
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "code-cad", "scripts"))

from cadkit import shapes as sh, features as ft, fasteners as fa, hardware as hw, process

P = process.get("fdm_04")
RESULTS = []
TOL = 0.002        # mm: how far the detailed shape may stand out of the plain one


def expect(name, cond, detail="", show=True):
    RESULTS.append((name, bool(cond)))
    if show or not cond:
        print("  %-4s %-62s %s" % ("ok" if cond else "FAIL", name, detail))


def sound(s):
    return s.isValid() and s.ShapeType == "Solid" and len(s.Solids) == 1 and s.Volume > 0


def inside(inner, outer):
    """(does inner lie in outer, what sticks out)."""
    a, b = sh.tight_box(inner), sh.tight_box(outer)
    box = (a.XMin >= b.XMin - TOL and a.YMin >= b.YMin - TOL and a.ZMin >= b.ZMin - TOL
           and a.XMax <= b.XMax + TOL and a.YMax <= b.YMax + TOL and a.ZMax <= b.ZMax + TOL)
    try:
        over = inner.cut(outer).Volume
    except Exception:       # the kernel gives up on some coiled surfaces: try points of the surface instead
        from cadkit.checks import mesh_tris
        from FreeCAD import Vector
        pts = mesh_tris(inner, 0.05, 0.3).reshape(-1, 3)[::7]
        out = sum(1 for q in pts if not outer.isInside(Vector(*q), TOL, True))
        return box and not out, "%d of %d surface points outside" % (out, len(pts))
    return box and over <= TOL * inner.Area and inner.Volume <= outer.Volume + 1e-6, \
        "%.4f mm3%s" % (over, "" if box else ", box too big")


print("\n== Every part, every size, both levels ==")
parts = hw.every()
kinds = {}
for name, make in parts:
    kind = name.split(" M")[0].rstrip(" 0123456789.x")
    try:
        plain, fine = make("check"), make("render")
        fits, over = inside(fine, plain)
        ok = sound(plain) and sound(fine) and fits
        note = "" if ok else "check sound %s, render sound %s, sticks out %s" % (sound(plain), sound(fine), over)
    except Exception as exc:
        ok, note = False, "%s: %s" % (type(exc).__name__, exc)
    expect(name, ok, note, show=False)
    n, good = kinds.get(kind, (0, 0))
    kinds[kind] = (n + 1, good + bool(ok))
for kind, (n, good) in kinds.items():
    print("  %-4s %-30s %d of %d" % ("ok" if n == good else "FAIL", kind, good, n))
print("  %d parts, each built twice" % len(parts))

print("\n== The level of detail ==")
old = hw.DETAIL
hw.DETAIL = "render"
expect("hardware.DETAIL = 'render' is used when a call does not say",
       len(hw.cap_screw("M3", 10).Faces) > len(hw.cap_screw("M3", 10, "check").Faces))
hw.DETAIL = old
expect("the default is 'check' (or CADKIT_DETAIL)", hw.DETAIL == os.environ.get("CADKIT_DETAIL", "check"))
try:
    hw.cap_screw("M3", 10, detail="pretty")
    expect("an unknown level is an error", False)
except ValueError:
    expect("an unknown level is an error", True)
expect("a dict of numbers works in place of a size",
       sound(hw.cap_screw(dict(d=5.0, head_d=8.3, head_h=4.9), 20, "render")))
expect("origins: a cap screw's head is above 0, its thread below",
       abs(hw.cap_screw("M4", 12).BoundBox.ZMin + 12) < 1e-6 and abs(hw.cap_screw("M4", 12).BoundBox.ZMax - 4) < 1e-6)
expect("origins: a countersunk screw ends at 0 and is as long as it is sold",
       abs(hw.countersunk_screw("M4", 12).BoundBox.ZMax) < 1e-6
       and abs(hw.countersunk_screw("M4", 12).BoundBox.ZLength - 12) < 1e-6)
expect("origins: an insert hangs below 0, a nut stands on it",
       abs(hw.heat_insert("M3").BoundBox.ZMax) < 1e-6 and abs(hw.hex_nut("M3").BoundBox.ZMin) < 1e-6)

print("\n== The hole takes the part ==")
block = sh.cbox(0, 0, -30, 40, 40, 60)


def clash(part, cutter):
    """Volume of the part that is still in plastic after the cut."""
    return part.common(block.cut(cutter)).Volume


for size in fa.SIZES:
    d = float(fa.screw(size)["d"])
    bad = []
    for head in ("cap", "button", "hex"):
        k = float(fa.screw(size, head)["head_h"])
        if clash(hw.screw(size, 4 * d, head), ft.screw_cut(size, 4 * d + 1, P, head, pocket=k + 1)) > 1e-6:
            bad.append(head)
    cs = hw.countersunk_screw(size, 4 * d)
    if clash(sh.moved(cs, dz=-0.4), ft.screw_cut(size, 4 * d + 1, P, "countersunk")) > 1e-6:
        bad.append("countersunk")
    for kind in hw.NUTS:
        h = float(fa.nut(size, kind)["h"])
        if clash(hw.nut(size, kind), ft.nut_trap(0, 0, h + 0.5, size, P, kind=kind, depth=h + 0.5)) > 1e-6:
            bad.append(kind + " nut in its trap")
        if clash(sh.moved(hw.nut(size, kind), dz=0.05), ft.nut_slot(0, 0, 0, size, P, 30, kind=kind)) > 1e-6:
            bad.append(kind + " nut in its slot")
    expect("%s: screws in screw_cut, nuts in nut_trap and nut_slot" % size, not bad, ", ".join(bad))
bad = []
for b, t in fa.INSERTS.items():
    for size in t:
        ins = fa.insert(size, b)
        part, hole = hw.heat_insert(ins), ft.insert_hole(0, 0, 0, ins, P)
        # an insert is wider than its hole (it melts its way in) and shorter than the hole is deep
        if not (float(ins["od"]) > float(ins["hole"]) and part.BoundBox.ZMin > hole.BoundBox.ZMin
                and float(ins["od"]) < float(ins["hole"]) + 2 * float(ins["wall"])):
            bad.append((b, size))
expect("every insert: wider than its insert_hole, inside the wall round it, not as deep", not bad, str(bad))
expect("a magnet in its pocket", clash(hw.magnet(6, 2), ft.magnet_pocket(0, 0, 2.2, 6, 2, P)) < 1e-6)
expect("the old cap-screw calls still work",
       abs(ft.counterbore_above(0, 0, 0, "M3", 3, 5, P).BoundBox.XLength - 6.2) < 1e-6
       and abs(ft.nut_trap(0, 0, 0, "M3", P).BoundBox.YLength - 5.8) < 1e-6
       and float(fa.screw("M3")["head_d"]) == 5.5 and float(fa.screw("M3")["nut_af"]) == 5.5)

if os.environ.get("HARDWARE_SHEET"):
    path = os.path.abspath(os.environ["HARDWARE_SHEET"])
    hw.sheet(path)
    print("\n  picture of the library: %s  <- LOOK AT IT" % path)

failed = [n for n, ok in RESULTS if not ok]
if failed:
    print("\nFailed:")
    for n in failed:
        print("  " + n)
print("\nRESULT: %d tests, %d failed: %s" % (len(RESULTS), len(failed), "ok" if not failed else "FAILED"))
sys.stdout.flush()
sys.exit(1 if failed else 0)
