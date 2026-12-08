"""What changed since the build you last accepted.

A change to one number often moves a part you were not thinking about. The
build compares every printed part with the last accepted build and says
which ones differ, so a surprise shows up as a line in the report and not
on the printer.

    python3 cad.py accept DIR     # this build is the new reference
"""

import json
import os

from . import shapes as sh


def measure(shapes):
    """{name: volume, size, faces, centre} for each shape."""
    out = {}
    for name, s in shapes.items():
        x, y, z = sh.size(s)
        c = s.BoundBox.Center
        out[name] = dict(volume=round(s.Volume, 1), size=[round(x, 2), round(y, 2), round(z, 2)],
                         faces=len(s.Faces), centre=[round(c.x, 2), round(c.y, 2), round(c.z, 2)])
    return out


def _diff(old, new):
    out = []
    if abs(old["volume"] - new["volume"]) > 0.001 * max(old["volume"], 1.0):
        out.append("volume %.0f -> %.0f mm3" % (old["volume"], new["volume"]))
    if any(abs(a - b) > 0.02 for a, b in zip(old["size"], new["size"])):
        out.append("size %s -> %s" % (" x ".join("%g" % v for v in old["size"]),
                                      " x ".join("%g" % v for v in new["size"])))
    if any(abs(a - b) > 0.02 for a, b in zip(old["centre"], new["centre"])):
        out.append("centre moved")
    if old["faces"] != new["faces"]:
        out.append("faces %d -> %d" % (old["faces"], new["faces"]))
    return out


def lint_baseline(rep, shapes, path, accept=None):
    """B601: a part differs from the accepted build (a warning: say that you
    meant it by accepting). B602: a part appeared or went."""
    now = measure(shapes)
    accept = os.environ.get("ACCEPT") if accept is None else accept
    if accept:
        with open(path, "w") as fh:
            json.dump(now, fh, indent=1, sort_keys=True)
        rep.info("all", "this build is now the accepted reference (%s)" % os.path.basename(path))
        return True
    if not os.path.exists(path):
        rep.info("all", "no accepted build to compare with yet (python3 cad.py accept)")
        return True
    with open(path) as fh:
        old = json.load(fh)
    same = True
    for name in sorted(set(old) | set(now)):
        if name not in old or name not in now:
            rep.warn("B602", name, "part is %s since the accepted build" % ("new" if name in now else "gone"),
                     fix="if you meant it: python3 cad.py accept")
            same = False
            continue
        d = _diff(old[name], now[name])
        if d:
            rep.warn("B601", name, "changed since the accepted build: " + "; ".join(d),
                     fix="if you meant it: python3 cad.py accept")
            same = False
    if same:
        rep.info("all", "every part is as in the accepted build")
    return same
