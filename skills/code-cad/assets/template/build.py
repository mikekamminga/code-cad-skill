"""Build the model, check it, write the files.

    freecadcmd build.py                      # everything
    NO_PREVIEW=1 freecadcmd build.py         # no pictures (fast)
    NO_SLICE=1 freecadcmd build.py           # do not ask the slicer
    NO_FEM=1 freecadcmd build.py             # no load simulation (fast)
    BOARD=other_board freecadcmd build.py    # another bought part (parts.py)
    SET="GAP=1.5,R=8" freecadcmd build.py    # other design numbers (model.py)
    ACCEPT=1 freecadcmd build.py             # this build is the new reference

Output goes to out/ beside this file: STEP (as assembled) and STL (as it lies
on the bed) per printed part, pictures, report.json, bom.md. A build that
differs from the default writes into out/<variant>/. The checks end in one
RESULT line; the exit code is 1 if a check failed.
"""

import os
import sys

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from cadkit import baseline, checks, fem, render, slicer, process, params, shapes as sh
from cadkit.report import Report
from cadkit.bom import Bom
from cadkit.process import MATERIALS
import parts as bought
import model

# This file is the same for every project: what differs is in model.py
# (TITLE, SLICER, PRINT, CUT_AXIS, CONTEXT, profiles(), bom(), contract()).
# Add a check here only when this project has a risk the standard ones miss.
SLICER = model.SLICER


def slicer_settings(row):
    """walls= and infill= of a PRINT row, by the slicer's own names."""
    out = {}
    if row.get("walls"):
        out["wall_loops"] = int(row["walls"])
    if row.get("infill"):
        out["sparse_infill_density"] = "%g%%" % row["infill"]
    return out


def main():
    over = params.overrides(model.DEFAULTS)
    L = model.layout(over)
    variant = params.variant_name(L["keys"], bought.CHOICES, over)
    out = os.path.join(HERE, "out", variant) if variant else os.path.join(HERE, "out")
    p = L["p"]
    rep = Report(model.TITLE + (" " + variant if variant else ""))

    P, S, H = model.printed(L), model.stand_ins(L), model.hardware(L)
    everything = dict(P, **S, **H)
    steps = model.steps(L)

    rep.section("Shapes")
    checks.lint_solids(rep, P)
    for name, s in P.items():
        x, y, z = sh.size(s)
        rep.info(name, "size as assembled %.1f x %.1f x %.1f, %d faces" % (x, y, z, len(s.Faces)),
                 s.Volume / 1000.0, unit="cm3")

    if not variant:
        baseline.lint_baseline(rep, P, os.path.join(HERE, "baseline.json"))

    rep.section("What it must do")
    model.contract(rep, L, P, S)

    rep.section("Loads (simulated; printed parts counted as skin and infill)")
    checks.lint_joints(rep, P)
    if hasattr(model, "loads"):
        fem.lint_loads(rep, model.loads(L, P), P, model.PRINT, p)
    else:
        rep.not_checked("S330", "all", "how far loaded parts move, and their stress",
                        "model.py has no loads(): give one Load per thing a part carries, or return []")

    rep.section("Fit")
    checks.lint_overlaps(rep, everything, model.INTENDED)

    rep.section("Assembly")
    checks.lint_assembly(rep, steps, everything, model.INTENDED)
    for n, st in enumerate(steps, 1):
        if not st.hold:
            rep.warn("A212", "step %d" % n, "%s: nothing is said to hold these parts" % st.title)

    rep.section("Printing (%s)" % p["label"])
    bed = [float(v) for v in model.PRINTER["bed"]]
    for name, s in P.items():
        row = model.PRINT[checks.base_name(name)]
        checks.lint_printing(rep, name, s, p, row["bed_face"], bed)
        checks.lint_thickness(rep, name, s, p)
    if hasattr(model, "thin_features"):
        checks.lint_multiples(rep, model.thin_features(L), p)
    else:
        rep.not_checked("P110", "all", "thin features in whole lines and layers", "model.py has no thin_features()")
    for name, holes, wall in (model.insert_holes(L) if hasattr(model, "insert_holes") else ()):
        checks.lint_inserts(rep, name, P[name], holes, wall)

    rep.section("Not yet measured")
    rows = checks.lint_unverified(rep, model.profiles(L))
    todo = process.uncalibrated(p)
    rep.check("M402", "printer", "fit numbers of the process profile not measured on this printer",
              len(todo), not todo, unit="", level="warn", where=", ".join(t[0] for t in todo),
              fix="print the calibration pieces (cadkit.coupons) and use process.tuned(...)")

    rep.section("Files")
    os.makedirs(out, exist_ok=True)
    bom = Bom()
    stls = {}
    for name, s in P.items():
        row = model.PRINT[checks.base_name(name)]
        stls[name] = render.export_part(s, out, name, row["bed_face"])
    render.save_fcstd(everything, os.path.join(out, "model.FCStd"))
    print("  STEP and STL for %s; model.FCStd" % ", ".join(P))

    sliced = {}
    if os.environ.get("NO_SLICE"):
        rep.not_checked("X501", "all", "second opinion from the slicer", "NO_SLICE is set")
    elif not slicer.available():
        rep.not_checked("X501", "all", "second opinion from the slicer", "no slicer found on this computer")
    else:
        rep.section("Slicer (%s)" % SLICER["machine"])
        for name, stl in stls.items():
            row = model.PRINT[checks.base_name(name)]
            r = slicer.slice_stl(stl, os.path.join(out, "slice", name), SLICER["machine"],
                                 SLICER["process"], SLICER["filament"][row["material"]],
                                 bridge_max=float(model.PROCESS["bridge_max"]),
                                 settings=slicer_settings(row))
            slicer.lint_slice(rep, name, r)
            sliced[name] = r

    for name, s in P.items():
        row = model.PRINT[checks.base_name(name)]
        r = sliced.get(name, {})
        grams = r.get("grams") or checks.mass(s, float(MATERIALS[row["material"]]["density"]), 0.2, 1.7)
        how = ", ".join(t for t in ("%d walls" % row["walls"] if row.get("walls") else "",
                                    "%g %% infill" % row["infill"] if row.get("infill") else "") if t)
        bom.print_(name, row["count"], row["material"], grams, row["bed_face"], r.get("minutes"), how)
    model.bom(L, bom)
    bom.write(out)

    if os.environ.get("NO_PREVIEW"):
        print("  (no pictures: NO_PREVIEW is set)")
    else:
        render.standard_views(everything, model.COLOURS, os.path.join(out, "view_assembled.png"), steps=steps,
                              cut_axis=getattr(model, "CUT_AXIS", "x"), cut_at=getattr(model, "CUT_AT", 0.0),
                              printed=set(model.PRINT), context=getattr(model, "CONTEXT", ()))
        render.print_views(P, model.PRINT, p, os.path.join(out, "view_print.png"))
        print("  view_assembled.png, view_print.png  <- LOOK AT THESE")

    if rows:
        print("\nCaliper list (not yet measured):")
        for path, value, src, note in rows:
            print("  %-34s %8.2f  %-8s %s" % (path, value, src, note))

    x, y, z = sh.size(sh.fuse_all(list(P.values())))
    return rep.finish("%d printed parts, %.0f x %.0f x %.0f mm" % (len(P), x, y, z), out)


try:
    code = main()
except Exception:
    import traceback
    traceback.print_exc()
    print("\nRESULT: the build script stopped with an error: FAILED")
    code = 1
sys.stdout.flush()
sys.exit(code)
