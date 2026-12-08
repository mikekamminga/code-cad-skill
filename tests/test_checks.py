"""Tests of the checks themselves, with planted faults.

A check that has never been seen to fail proves nothing. For every rule
there is a small shape here that must fail it and one that must pass.

    python3 skills/code-cad/scripts/cad.py build tests test_checks.py
"""

import io
import contextlib
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "code-cad", "scripts"))

from cadkit import shapes as sh, checks, features as ft, fasteners as fa, process, params, coupons
from cadkit import slicer, strength, render, baseline, library
from cadkit.report import Report
from cadkit.assembly import Step, driver
from cadkit.stack import Stack, lint_stack

P = process.get("fdm_04")
RESULTS = []


def expect(name, cond, detail=""):
    RESULTS.append((name, bool(cond)))
    print("  %-4s %-62s %s" % ("ok" if cond else "FAIL", name, detail))


def quiet(fn, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a, **k)


def rules(rep, level="error"):
    return {r["rule"] for r in rep.rows if not r["ok"] and r["level"] == level}


def printing(shape, bed_face=None):
    rep = Report()
    r = quiet(checks.lint_printing, rep, "t", shape, P, bed_face, (300, 300, 300))
    return rules(rep), r


print("\n== Shapes and guards ==")
b = sh.box(0, 0, 0, 10, 10, 10)
expect("box volume", abs(b.Volume - 1000) < 1e-6)
try:
    sh.cut_all(b, [sh.box(20, 20, 20, 5, 5, 5)], must_cut=True)
    expect("a cut that misses is an error", False)
except sh.ShapeError:
    expect("a cut that misses is an error", True)
try:
    sh.fuse_all([b, sh.box(20, 0, 0, 5, 5, 5)], one_piece=True)
    expect("a feature that floats beside the body is an error", False)
except sh.ShapeError:
    expect("a feature that floats beside the body is an error", True)
tall = sh.fuse_all([sh.box(0, 0, 0, 10, 20, 30), sh.box(10, 0, 0, 5, 20, 4)])     # L shape, marked corner
for face, low in (("-z", "z"), ("+z", "z"), ("+x", "x"), ("-x", "x"), ("+y", "y"), ("-y", "y")):
    s = sh.on_bed(tall, face)
    bb = sh.tight_box(s)
    want = dict(x=15, y=20, z=30)[low]
    expect("on_bed %s puts that face on z = 0" % face, abs(bb.ZMin) < 1e-6 and abs(bb.ZLength - want) < 1e-6,
           "height %.1f" % bb.ZLength)
s = sh.on_bed(tall, "+x")
expect("on_bed +x: the +x face (the low step) is down", s.common(sh.box(-50, -50, 0, 100, 100, 5)).Volume > 0
       and abs(s.common(sh.box(-50, -50, 0, 100, 100, 5)).Volume - 5 * 20 * 4) < 1e-3)

hole = sh.aimed(ft.countersink(4.5, 8.6, 9.0, 90.0, sink=0.4), "+x", at=(8.0, 0.0, 20.0))
plate = sh.box(0, -12, 0, 8, 24, 40)
cut = sh.holed(plate, hole, "countersink")
expect("aimed: a countersink drawn upright goes into a side face", checks.straight_through(cut, -1, 1, 19, 21, along="x")[0] > 0
       and abs((plate.Volume - cut.Volume) - 185.0) < 10.0, "removed %.0f mm3" % (plate.Volume - cut.Volume))
got, r = printing(cut, "-y")
expect("a 90 degree countersink lying on its side prints without support", not got, "steep %.1f" % r["steep"])
rim = sh.chamfer_rim(sh.cyl(0, 0, 0, 10, 5), "-z", 1.0)
expect("chamfer_rim takes the bed rim off a shape of any outline", rim.isValid() and 0 < sh.cyl(0, 0, 0, 10, 5).Volume - rim.Volume < 40)
back = sh.from_bed(tall, "+x")
on = sh.on_bed(tall, "+x")
c = on.Solids[0].CenterOfMass
bx, by, bz = back(c.x, c.y, c.z)
c0 = tall.Solids[0].CenterOfMass
expect("from_bed gives a point on the bed back in assembly coordinates",
       abs(bx - c0.x) + abs(by - c0.y) + abs(bz - c0.z) < 1e-6)

print("\n== Numbers with a source ==")
d = params.listing(38.0)
expect("a Dim is a float", d + 2 == 40.0 and d.src == "listing")
rows = params.unverified(dict(a=params.measured(1.0), b=params.assumed(2.0), c=dict(d=3.0), e=params.brief(40.0)))
expect("unverified lists assumed and unlabelled, not measured or from the brief", [r[0] for r in rows] == ["b", "c.d"])

print("\n== Printing: overhangs, ceilings, bridges ==")
block = sh.box(0, 0, 0, 20, 20, 10)
got, r = printing(block)
expect("a block prints", not got)
mushroom = sh.fuse_all([sh.cyl(0, 0, 0, 3, 10), sh.cyl(0, 0, 9.99, 12, 3)])
got, r = printing(mushroom)
expect("P102 a mushroom's cap hangs in the air", "P102" in got, "floating %.0f mm2" % r["floating"])
got, r = printing(sh.fuse_all([sh.cyl(0, 0, 0, 3, 10), sh.cone(0, 0, 9.99, 3, 12, 9), sh.cyl(0, 0, 18.99, 12, 3)]))
expect("the same cap on a 45 degree cone prints", not got, "steep %.1f" % r["steep"])
got, r = printing(sh.fuse_all([sh.cyl(0, 0, 0, 3, 10), sh.cone(0, 0, 9.99, 3, 12, 4), sh.cyl(0, 0, 13.98, 12, 3)]))
expect("P101 a cone flatter than 45 degrees needs support", "P101" in got, "steep %.0f mm2" % r["steep"])
table = lambda span: sh.fuse_all([sh.box(0, 0, 0, 3, 10, 8), sh.box(span + 3, 0, 0, 3, 10, 8),
                                  sh.box(0, 0, 7.99, span + 6, 10, 2)])
got, r = printing(table(8.0))
expect("an 8 mm bridge is fine", not got, "bridge %.1f" % r["bridge"])
got, r = printing(table(30.0))
expect("P103 a 30 mm bridge is too long", "P103" in got, "bridge %.1f" % r["bridge"])
expect("the bridge is measured right", abs(r["bridge"] - 30.0) < 1.0, "%.1f" % r["bridge"])
wall = sh.box(0, 0, 0, 30, 6, 30)
got, r = printing(wall.cut(sh.cyl_y(15, -1, 15, 2.5, 8)))
expect("a 5 mm hole lying on its side prints", not got)
got, r = printing(wall.cut(sh.cyl_y(15, -1, 15, 7, 8)))
expect("P101 a 14 mm round hole lying on its side does not", "P101" in got)
got, r = printing(wall.cut(ft.teardrop_y(15, -1, 15, 14, 8)))
expect("the same hole as a teardrop prints", not got, "bridge %.1f" % r["bridge"])
got, r = printing(wall.cut(sh.box(5, -1, 8, 20, 8, 10)))
expect("P103 a 20 mm window in an upright wall is a 20 mm bridge", "P103" in got, "%.1f" % r["bridge"])
got, r = printing(wall.cut(ft.window_y(15, -1, 8, 20, 6, 8, P)))
expect("the window with cut corners prints", not got, "bridge %.1f" % r["bridge"])
got, r = printing(sh.box(0, 0, 0, 400, 20, 5))
expect("P120 a part longer than the bed", "P120" in got)

print("\n== Printing: features ==")
plate = sh.box(-10, -10, 0, 20, 20, 10)
well = plate.cut(ft.counterbore_below(0, 0, 0, "M3", 4.0, 10.0, P))
got, r = printing(well)
expect("a screw well from below with its one-layer skin prints", not got, "bridge %.1f" % r["bridge"])
bare = plate.cut(sh.fuse_all([sh.cyl(0, 0, -0.01, 3.1, 4.01), sh.cyl(0, 0, 3.9, 1.7, 10)]))
got, r = printing(bare)
expect("P107 the same well without the skin: a ceiling with a hole through it", "P107" in got,
       "band %.2f" % r["pierced"])
got, r = printing(sh.fuse_all([sh.box(-10, -10, 0, 20, 20, 2), ft.boss(0, 0, 1.99, 6, 10)]))
expect("a post on a cone prints", not got)
ins = fa.insert("M3", "cnc_kitchen")
post, hole = ft.insert_boss(0, 0, 1.99, 9.0, ins, P)
part = sh.fuse_all([sh.box(-10, -10, 0, 20, 20, 2), post]).cut(hole)
w = checks.wall_around(part, 0, 0, 9.0, float(ins["hole"]) / 2)
expect("an insert boss has the maker's wall", abs(w - float(ins["wall"])) < 0.06, "%.2f" % w)
rep = Report()
quiet(checks.lint_inserts, rep, "t", sh.box(0, 0, 0, 20, 20, 8).cut(sh.cyl(2.6, 10, 1, 2.0, 8)), [(2.6, 10, 6, 4.0)], 1.6)
expect("S301 an insert hole too near an edge", "S301" in rules(rep))
tongue = ft.rim_tongue(0, 0, 10, 60, 40, 6, 1.0, P)
groove = ft.rim_groove(0, 0, 10, 60, 40, 6, 1.0, P)
upper = sh.rbox(0, 0, 10, 60, 40, 6, 6).cut(groove)
expect("tongue and groove do not overlap", checks.overlap(tongue, upper) < 1e-3)
g = checks.gap(tongue, upper)
expect("and leave the snug clearance", abs(g - process.clearance(P, "snug")) < 0.03, "%.3f" % g)

print("\n== Thin walls and line widths ==")
rep = Report()
t = quiet(checks.lint_thickness, rep, "t", sh.fuse_all([sh.box(0, 0, 0, 30, 30, 3), sh.box(10, 0, 2.9, 0.5, 30, 12)]), P)
expect("P105 a 0.5 mm fin is found", "P105" in rules(rep, "warn") and abs(t["walls"]["min"] - 0.5) < 0.05,
       "%.2f" % t["walls"]["min"])
rep = Report()
t = quiet(checks.lint_thickness, rep, "t", sh.fuse_all([sh.box(0, 0, 0, 30, 30, 3), sh.box(10, 0, 2.9, 2.1, 30, 12)]), P)
expect("a 2.1 mm wall passes and is measured", "P105" not in rules(rep, "warn") and abs(t["walls"]["min"] - 2.1) < 0.1,
       "%.2f" % t["walls"]["min"])
rep = Report()
t = quiet(checks.lint_thickness, rep, "t", sh.box(0, 0, 0, 30, 30, 6).cut(sh.box(10, 5, 2, 0.2, 20, 5)), P)
expect("P108 a 0.2 mm slot would print shut", "P108" in rules(rep, "warn") and abs(t["gaps"]["min"] - 0.2) < 0.03,
       "%.2f" % t["gaps"]["min"])
rep = Report()
t = quiet(checks.lint_thickness, rep, "t", sh.box(0, 0, 0, 30, 30, 6).cut(sh.box(10, 5, 2, 1.0, 20, 5)), P)
expect("a 1 mm slot passes and is measured", "P108" not in rules(rep, "warn") and abs(t["gaps"]["min"] - 1.0) < 0.05,
       "%.2f" % t["gaps"]["min"])
rep = Report()
quiet(checks.lint_multiples, rep, [("t", "wall of 1.0", 1.0, "line"), ("t", "wall of 0.63", 0.63, "line"),
                                   ("t", "step of 1.9", 1.9, "layer")], P)
expect("P110 and P111: 1.0 and 0.63 are not whole lines, 1.9 not whole layers",
       len(rep.errors()) == 3, "%d errors" % len(rep.errors()))
rep = Report()
quiet(checks.lint_multiples, rep, [("t", "1.26", 1.26, "line"), ("t", "0.84", 0.84, "line"), ("t", "2.0", 2.0, "layer")], P)
expect("1.26, 0.84 and 2.0 pass", rep.ok())

print("\n== Fit and assembly ==")
a_, b_ = sh.box(0, 0, 0, 10, 10, 10), sh.box(9, 0, 0, 10, 10, 10)
rep = Report()
quiet(checks.lint_overlaps, rep, {"a": a_, "b": b_})
expect("A201 two parts in the same place", "A201" in rules(rep))
rep = Report()
quiet(checks.lint_overlaps, rep, {"a": a_, "b": sh.box(10, 0, 0, 10, 10, 10)})
expect("touching is not overlapping", rep.ok())
rep = Report()
quiet(checks.lint_overlaps, rep, {"foot_1": a_, "tray": b_}, {("foot", "tray")})
expect("an intended pair is left alone", rep.ok())
# a pocket with a lip over it: the block is in its place but cannot get there from above
pocket = sh.box(-10, -10, 0, 20, 20, 12).cut(sh.box(-6, -6, 2, 12, 12, 8)).cut(sh.box(-3, -3, 9, 6, 6, 4))
block = sh.box(-5, -5, 2, 10, 10, 7)
steps = [Step("Pocket", ["pocket"]), Step("Block", ["block"], along="-z", travel=30)]
rep = Report()
quiet(checks.lint_assembly, rep, steps, {"pocket": pocket, "block": block})
expect("A210 a block under a lip cannot be lowered in", "A210" in rules(rep))
open_pocket = sh.box(-10, -10, 0, 20, 20, 12).cut(sh.box(-6, -6, 2, 12, 12, 11))
rep = Report()
quiet(checks.lint_assembly, rep, steps, {"pocket": open_pocket, "block": block})
expect("the same block into an open pocket goes in", rep.ok())
shelf = sh.fuse_all([sh.box(-10, -10, 0, 20, 20, 3), sh.box(-10, 5, 0, 20, 5, 30), sh.box(-10, -10, 25, 20, 20, 3)])
screw = sh.cyl(0, 0, 3, 2.7, 3)
tool = [driver("a hex key", [(0, 0, 6)], "+z", d=5)]
rep = Report()
quiet(checks.lint_assembly, rep, [Step("Shelf", ["shelf"]), Step("Screw", ["screw"], along="-y", travel=20, tools=tool)],
      {"shelf": shelf, "screw": screw})
expect("A211 a screw under a shelf has no room for its driver", "A211" in rules(rep))
rep = Report()
quiet(checks.lint_assembly, rep, [Step("Shelf", ["shelf"]), Step("Ghost", ["nothing"])], {"shelf": shelf})
expect("A209 a step that names a part that does not exist", "A209" in rules(rep))
clear, total = checks.straight_through(sh.box(0, 0, 0, 20, 20, 3).cut(sh.cyl(10, 10, -1, 4, 5)), 8, 12, 8, 12)
expect("straight_through: a hole is open", clear == total)
clear, total = checks.straight_through(sh.box(0, 0, 0, 20, 20, 3), 8, 12, 8, 12)
expect("straight_through: a plate is closed", clear == 0)
st = Stack("gap").add("cavity", 12.0, 0.2).add("post", -5.0, 0.2).add("board", -6.6, 0.3)
rep = Report()
quiet(lint_stack, rep, "t", st, 0.0)
expect("A220 a 0.4 gap with 0.7 of tolerance can close", "A220" in rules(rep), "least %.2f" % st.worst()[1])
expect("tip angle of a 100 mm cube standing on its base is 45 degrees",
       abs(checks.tip_angle((0, 0, 50), [(-50, -50), (50, -50), (50, 50), (-50, 50)]) - 45) < 0.01)

print("\n== Strength ==")
rep = Report()
quiet(strength.lint_beam, rep, "t", "arm", 50.0, 60.0, 10.0, 3.0, "PETG", along=False)
expect("S310 a 3 mm arm standing up under 50 N", "S310" in rules(rep))
rep = Report()
quiet(strength.lint_beam, rep, "t", "arm", 50.0, 60.0, 10.0, 12.0, "PETG", along=True)
expect("a 12 mm arm lying down carries it", rep.ok(), "%.1f MPa" % strength.beam_stress(50, 60, 10, 12))
rep = Report()
quiet(strength.lint_beam, rep, "t", "arm", 50.0, 60.0, 10.0, 12.0, "PETG", along=True, shell=0.84, rule="R010")
expect("the same arm counted as a 0.84 mm skin fails, under the rule number given", "R010" in rules(rep),
       "%.1f MPa" % strength.beam_stress(50, 60, 10, 12, shell=0.84))
rep = Report()
quiet(strength.lint_snap, rep, "t", "clip", 2.0, 10.0, 2.0, "PETG")
expect("S311 a short thick clip bent 2 mm", "S311" in rules(rep))
rep = Report()
quiet(strength.lint_snap, rep, "t", "clip", 1.0, 25.0, 1.26, "PETG")
expect("a long thin clip bent 1 mm lives", rep.ok(), "%.2f %%" % (100 * strength.snap_strain(1.0, 25.0, 1.26)))

print("\n== The report ==")
rep = Report()
with contextlib.redirect_stdout(io.StringIO()) as out:
    rep.check("T001", "p", "fails", 1, False)
    rep.not_checked("T002", "p", "skipped", "no tool")
    code = rep.finish("test", tempfile.mkdtemp())
expect("a failed check gives exit code 1 and FAILED", code == 1 and "FAILED (1)" in out.getvalue())
expect("a skipped check is counted, not passed", "1 not checked" in out.getvalue())

print("\n== Choosing a bed face ==")
cup = sh.cyl(0, 0, 0, 15, 20).cut(sh.cyl(0, 0, -1, 12, 19))          # a cup, mouth down
ranked = checks.bed_faces(cup, P)
expect("a cup drawn mouth down: the best bed face is its closed end", ranked and ranked[0][0] == "+z",
       ", ".join("%s %.0f" % (t[0], t[1]) for t in ranked))

print("\n== The shared parts library ==")
os.environ["CADKIT_PARTS"] = tempfile.mkdtemp()
prof = dict(label="a board", l=params.measured(50.3, "caliper"), w=params.listing(30.0), holes=[1, 2])
library.save("my_board", prof)
back = library.part("my_board")
expect("a saved part comes back with its sources", back["l"] == 50.3 and back["l"].src == "measured"
       and back["l"].note == "caliper" and back["w"].src == "listing" and back["holes"] == [1, 2])
try:
    library.save("my_board", prof)
    expect("a part in the library is not replaced by accident", False)
except ValueError:
    expect("a part in the library is not replaced by accident", True)
expect("as_code gives Python for parts.py", 'l=measured(50.3, \'caliper\')' in library.as_code("my_board"))

print("\n== Changes since the accepted build ==")
ref = os.path.join(tempfile.mkdtemp(), "baseline.json")
rep = Report()
quiet(baseline.lint_baseline, rep, {"a": sh.box(0, 0, 0, 10, 10, 10)}, ref, accept=True)
rep = Report()
quiet(baseline.lint_baseline, rep, {"a": sh.box(0, 0, 0, 10, 10, 10)}, ref, accept=False)
expect("the same part again: no change reported", not rep.warnings())
rep = Report()
quiet(baseline.lint_baseline, rep, {"a": sh.box(0, 0, 0, 10, 10, 11), "b": sh.box(0, 0, 0, 1, 1, 1)}, ref, accept=False)
expect("B601 a part that grew and B602 a new part are reported",
       {r["rule"] for r in rep.warnings()} == {"B601", "B602"})

print("\n== Test pieces ==")
for name, (shape, face) in coupons.calibration_set(P, fa.insert("M3")).items():
    expect("coupon %s is one valid solid" % name, shape.isValid() and len(shape.Solids) == 1 and shape.Volume > 0)

print("\n== The slicer as a second opinion ==")
if not slicer.available() or os.environ.get("NO_SLICE"):
    print("  SKIP no slicer here (or NO_SLICE): the slicer tests did not run")
else:
    tmp = tempfile.mkdtemp()
    prof = ("Bambu Lab X1 Carbon 0.4 nozzle", "0.20mm Standard @BBL X1C", "Generic PETG")
    good = slicer.slice_stl(render.export_part(table(8.0), tmp, "good"), os.path.join(tmp, "g"), *prof)
    expect("the slicer slices a sound part and adds no support", good["ok"] and good["support_lines"] == 0,
           good["error"] or "%s min, %d support runs" % (good["minutes"], good["support_lines"]))
    bad = slicer.slice_stl(render.export_part(mushroom, tmp, "bad"), os.path.join(tmp, "b"), *prof)
    expect("the slicer adds support under the mushroom's cap", bad["ok"] and bad["support_lines"] > 0,
           bad["error"] or "%d support runs" % bad["support_lines"])
    long_ = slicer.slice_stl(render.export_part(table(30.0), tmp, "long"), os.path.join(tmp, "l"), *prof)
    expect("the slicer adds support under a 30 mm bridge", long_["ok"] and long_["support_lines"] > 0,
           long_["error"] or "%d support runs" % long_["support_lines"])

failed = [n for n, ok in RESULTS if not ok]
if failed:
    print("\nFailed:")
    for n in failed:
        print("  " + n)
print("\nRESULT: %d tests, %d failed: %s" % (len(RESULTS), len(failed), "ok" if not failed else "FAILED"))
sys.stdout.flush()
sys.exit(1 if failed else 0)
