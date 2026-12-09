"""Tests of the stiffener joint check and the load simulation, with planted faults.

    python3 skills/code-cad/scripts/cad.py build tests test_loads.py
"""

import io
import contextlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "code-cad", "scripts"))

from cadkit import shapes as sh, checks, fem, process, strength
from cadkit.report import Report

P = process.get("fdm_04")
RESULTS = []


def expect(name, cond, detail=""):
    RESULTS.append((name, bool(cond)))
    print("  %-4s %-66s %s" % ("ok" if cond else "FAIL", name, detail))


def quiet(fn, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a, **k)


def warned(rep, rule):
    return any(r["rule"] == rule and not r["ok"] for r in rep.rows)


# A post on a foot with a fin beside it: the fault found on a printed jig. The window is cut through the
# post after the fin is joined, and takes away the wall the fin stood against.
def post(window, ties=0):
    foot = sh.box(-20, -40, 0, 40, 80, 8)
    body = sh.joined(foot, sh.box(-10, -4, 0, 20, 8, 120), "post")
    fin = sh.prism_x([(4, 0), (36, 0), (36, 8), (4, 100)], -3, 6)
    body = sh.stiffened(body, [fin], "side fin")
    if window:
        cut = sh.box(-7, -5, 14, 14, 10, 80)
        for i in range(ties):
            cut = cut.cut(sh.box(-8, -6, 14 + (i + 1) * 80.0 / (ties + 1) - 3, 16, 12, 6))
        body = sh.holed(body, cut, "window")
    return body


print("\n== S320: a stiffener still joined after the cuts ==")
for name, args, bad in (("no window", (False,), False), ("window behind the fin", (True,), True),
                        ("window with three ties across it", (True, 3), True)):
    sh.JOINTS.clear()
    shape = sh.settle(post(*args), "post")
    rep = Report("t")
    quiet(checks.lint_joints, rep, {"post": shape})
    j = sh.JOINTS["side fin"]
    expect("%s: %s" % (name, "warns" if bad else "passes"), warned(rep, "S320") == bad, "%.0f %% left" % (100 * j["share"]))
whole, cut3 = None, None
sh.JOINTS.clear(); sh.settle(post(True), "post"); cut0 = sh.JOINTS["side fin"]["share"]
sh.JOINTS.clear(); sh.settle(post(True, 3), "post"); cut3 = sh.JOINTS["side fin"]["share"]
expect("ties across the window give the fin more footing", cut3 > cut0 + 0.1, "%.0f %% -> %.0f %%" % (100 * cut0, 100 * cut3))

sh.JOINTS.clear()


@sh.part
def decorated():
    return post(True)


decorated()
expect("@sh.part settles the joints of its part function", "side fin" in sh.JOINTS and sh.JOINTS["side fin"]["part"] == "decorated"
       and not sh.PENDING)
sh.JOINTS.clear()
shape = post(True)                                    # not settled: the build finds the part by itself
rep = Report("t")
quiet(checks.lint_joints, rep, {"other": sh.box(200, 0, 0, 5, 5, 5), "post": shape})
expect("an unsettled stiffener is matched to the part it is in", sh.JOINTS.get("side fin", {}).get("part") == "post")
try:
    sh.stiffened(sh.box(0, 0, 0, 10, 10, 10), [sh.box(0, 0, 9.9, 10, 10, 5)], "ok")
    sh.PENDING.clear()
    sh.stiffened(sh.box(0, 0, 0, 10, 10, 10), [sh.box(30, 0, 0, 5, 5, 5)], "floating")
    expect("a stiffener that touches nothing is an error", False)
except sh.ShapeError:
    expect("a stiffener that touches nothing is an error", True)
sh.PENDING.clear()
sh.JOINTS.clear()

print("\n== Choosing faces ==")
b = sh.box(0, 0, 0, 100, 10, 5)
expect("side('-x') picks one end face", fem._faces(b, fem.side("-x")) and len(fem._faces(b, fem.side("-x"))) == 1)
expect("box() picks the faces inside it", len(fem._faces(b, fem.box(99, -1, -1, 101, 11, 6))) == 1)
expect("near() picks a hole's wall", len(fem._faces(sh.holed(b, sh.cyl(50, 5, -1, 2, 7), "h"), fem.near((50, 5, 2.5), 5))) == 1)

print("\n== Printed, not solid ==")
big = sh.box(0, 0, 0, 60, 60, 60)
k_solid = fem.printed(big, dict(walls=99, infill=100), P)[0]
k_thin = fem.printed(big, dict(walls=2, infill=15), P)[0]
k_more = fem.printed(big, dict(walls=4, infill=40), P)[0]
expect("solid print counts in full", abs(k_solid - 1.0) < 1e-6)
expect("two walls and 15 % infill is far less stiff, more walls and infill in between", k_thin < k_more < 1.0 and k_thin < 0.35,
       "%.2f, %.2f" % (k_thin, k_more))

print("\n== The solver against a hand sum ==")
why = fem.available()
if why:
    print("  SKIP %s: the simulation tests did not run" % why)
else:
    F, Lb, w, t, E = 10.0, 100.0, 10.0, 5.0, 3000.0
    r = quiet(fem.solve, b, fem.side("-x"), fem.side("+x"), (0, 0, -F), E)
    hand = 4.0 * F * Lb ** 3 / (E * w * t ** 3)
    expect("a flat arm bends as the beam formula says, within 8 %", abs(r["move"] / hand - 1) < 0.08, "%.2f mm, by hand %.2f" % (r["move"], hand))
    s_hand = strength.beam_stress(F, Lb, w, t)
    expect("and its stress is the beam formula's, within 25 %", abs(r["stress_typ"] / s_hand - 1) < 0.25, "%.1f MPa, by hand %.1f" % (r["stress_typ"], s_hand))
    expect("the most movement is at the free end", r["at"][0] > 95)

    def run(shape, max_move, measured=None, row=None):
        rep = Report("t")
        ld = fem.Load("post", "pushed sideways", fem.side("-z"), fem.side("+z"), (0, 20, 0), max_move, measured=measured)
        quiet(fem.lint_loads, rep, [ld], {"post": shape}, {"post": row or dict(bed_face="-z", material="PLA", walls=3, infill=15)}, P)
        return rep

    sh.JOINTS.clear(); shape = sh.settle(post(False), "post")
    rep = run(shape, 5.0)
    val = lambda rep, rule: [r["value"] for r in rep.rows if r["rule"] == rule]
    expect("S330 passes a post that moves less than allowed", not warned(rep, "S330"), "%.2f mm" % val(rep, "S330")[0])
    expect("S330 fails the same post held to a tenth of that", warned(run(shape, val(rep, "S330")[0] / 10), "S330"))
    expect("S333 gives the force at the first limit", val(rep, "S333") and val(rep, "S333")[0] > 20)
    expect("S334 says the fin makes the post stiffer", val(rep, "S334") and val(rep, "S334")[0] > 1.5, "%.1f x" % val(rep, "S334")[0])
    weak = run(shape, 5.0, row=dict(bed_face="-z", material="PLA", walls=1, infill=5))
    expect("fewer walls and less infill move further", val(weak, "S330")[0] > 1.3 * val(rep, "S330")[0])
    sim = val(rep, "S330")[0]
    m = run(shape, 5.0, measured=(20.0, sim * 1.4))
    expect("a push test replaces the estimate", abs(val(m, "S330")[0] - sim * 1.4) < 0.01 and not warned(m, "S335"))
    expect("S335 warns when print and simulation differ threefold", warned(run(shape, 5.0, measured=(20.0, sim * 3.0)), "S335"))
    # a fin that braces the wrong way: pushed along x, a fin in the y-z plane does little
    rep = Report("t")
    quiet(fem.lint_loads, rep, [fem.Load("post", "pushed along", fem.side("-z"), fem.side("+z"), (20, 0, 0), 50.0)],
          {"post": shape}, {"post": dict(bed_face="-z", material="PLA", walls=3, infill=15)}, P)
    expect("S334 warns about a stiffener that helps no load case", any(r["rule"] == "S334" and not r["ok"] for r in rep.rows),
           "%.2f x" % val(rep, "S334")[0])
    sh.JOINTS.clear()
    os.environ["NO_FEM"] = "1"
    rep = run(shape, 5.0)
    expect("NO_FEM reports the load as not checked", any(r["rule"] == "S330" and r["level"] == "skip" for r in rep.rows) or rep.skipped())
    del os.environ["NO_FEM"]

failed = [n for n, ok in RESULTS if not ok]
if failed:
    print("\nFailed:")
    for n in failed:
        print("  " + n)
print("\nRESULT: %d tests, %d failed: %s" % (len(RESULTS), len(failed), "ok" if not failed else "FAILED"))
sys.stdout.flush()
sys.exit(1 if failed else 0)
