"""Write the calibration test pieces: STL files, a picture and the sheet to
fill in. Run through the wrapper:

    python3 cad.py coupons OUT_DIR            # with an M3 insert bar
    INSERT=M2.5 BRAND=ruthex python3 cad.py coupons OUT_DIR
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
sys.path.insert(0, HERE)

from cadkit import coupons, fasteners as fa, process, render, shapes as sh

out = os.environ.get("COUPON_OUT") or os.path.join(os.getcwd(), "coupons")
p = process.get(os.environ.get("PROCESS", "fdm_04"))
ins = fa.insert(os.environ.get("INSERT", "M3"), os.environ.get("BRAND", "generic"))
os.makedirs(out, exist_ok=True)
pieces = coupons.calibration_set(p, ins)
bad = 0
for name, (shape, face) in pieces.items():
    ok = shape.isValid() and len(shape.Solids) == 1
    bad += not ok
    render.export_part(shape, out, name, face)
    x, y, z = sh.size(sh.on_bed(shape, face))
    print("  %-4s %-14s %5.0f x %3.0f x %3.0f mm" % ("ok" if ok else "FAIL", name, x, y, z))
if not os.environ.get("NO_PREVIEW"):
    render.print_views({n: s for n, (s, f) in pieces.items()},
                       {n: dict(bed_face=f) for n, (s, f) in pieces.items()}, p,
                       os.path.join(out, "coupons.png"))
with open(os.path.join(out, "calibration.md"), "w") as fh:
    fh.write(coupons.SHEET % dict(holes=", ".join("%g" % v for v in coupons.HOLES),
                                  pins=", ".join("%g" % v for v in coupons.PINS),
                                  bridges=", ".join("%g" % v for v in coupons.BRIDGES),
                                  overhangs=", ".join("%d" % v for v in coupons.OVERHANGS)))
print("  written to %s: one STL per piece, coupons.png, calibration.md" % out)
print("RESULT: %d test pieces for %s, insert %s: %s" % (len(pieces), p["label"], os.environ.get("INSERT", "M3"),
                                                       "ok" if not bad else "FAILED (%d)" % bad))
sys.stdout.flush()
sys.exit(1 if bad else 0)
