"""The review document for looking at in FreeCAD: assembled, exploded, cut
open, one view per assembly step, and the print layout.

Run it INSIDE the FreeCAD window (it needs the window for colours). In the
Python console, with the full path to this file:

    p = "/full/path/to/review.py"
    exec(open(p).read(), {"__file__": p, "__name__": "__main__"})

`freecadcmd review.py` runs it without a window as a check.
It only ever closes and rebuilds its own document.
"""

import os
import sys

try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()
if HERE not in sys.path:
    sys.path.insert(0, HERE)
for name in [m for m in sys.modules if m == "model" or m == "parts" or m.startswith("cadkit")]:
    del sys.modules[name]           # a FreeCAD window keeps old modules: load the files as they are now

from cadkit import review, params
import model

DOC = model.TITLE.replace(" ", "_") + "_review"


def main():
    L = model.layout(params.overrides(model.DEFAULTS))
    P, S, H = model.printed(L), model.stand_ins(L), model.hardware(L)
    review.build(DOC, dict(P, **S, **H), model.COLOURS, model.steps(L), model.PRINT,
                 os.path.join(HERE, "out"), printed=list(P),
                 bed=[float(v) for v in model.PRINTER["bed"]][:2])


try:
    main()
except Exception:
    import traceback
    traceback.print_exc()
    print("REVIEW: FAILED")
