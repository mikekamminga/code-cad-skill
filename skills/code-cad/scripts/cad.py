#!/usr/bin/env python3
"""One command for a code-CAD project.

    python3 cad.py new DIR [EXAMPLE]  start a project in DIR from the starter (a board
                                      case), or from an example: wall-hook
    python3 cad.py build [DIR]        run DIR/build.py in FreeCAD, quietly
    python3 cad.py review [DIR]       run DIR/review.py (the review document)
    python3 cad.py accept [DIR]       build, and make this build the reference
                                      that later builds are compared with
    python3 cad.py sweep DIR A=1,2,3  build once per value of a design number
                                      (no pictures, no slicer): one line each
    python3 cad.py coupons OUT_DIR    write the calibration test pieces (STL files,
                                      a picture, the sheet to fill in)
    python3 cad.py parts [NAME]       the shared library of measured bought parts:
                                      list it, or print one profile as Python
    python3 cad.py update [DIR]       refresh DIR/cadkit from this skill
    python3 cad.py doctor             what is installed on this computer

`build` exists because FreeCAD's command line is a poor judge of its own
runs: it exits 0 when the script crashed, and buries the checks under file
export chatter. This wrapper prints only the checks and exits

    0   a RESULT line ending in "ok"
    1   a RESULT line that says FAILED
    2   no RESULT line at all: the script did not finish

Environment variables (NO_PREVIEW=1, SET="A=1", profile choices) pass through.
"""

import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
NOISE = re.compile(r"^OCCT:|ccx_elset|^Read ccx results|Write\s+Done|\(\d+ ents\)|%\)|Statistics on Transfer|\*{6}|WorkSession|Transfer Mode|Transferring Shape|"
                   r"^saving|^Recompute|Step File Name|^FreeCAD \d|FreeCAD contributors|"
                   r"free and open-source|^\s*$")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
FREECAD = ["freecadcmd", "FreeCADCmd", "/opt/homebrew/bin/freecadcmd",
           "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd",
           "/Applications/FreeCAD.app/Contents/MacOS/FreeCADCmd", "/usr/bin/freecadcmd"]


def freecad():
    for c in [os.environ.get("FREECADCMD")] + FREECAD:
        if c and (shutil.which(c) or os.path.exists(c)):
            return shutil.which(c) or c
    return None


def _digest(folder):
    import hashlib
    h = hashlib.sha256()
    for name in sorted(os.listdir(folder)):
        if name.endswith(".py"):
            with open(os.path.join(folder, name), "rb") as fh:
                h.update(name.encode() + b"\0" + fh.read())
    return h.hexdigest()


def stale(folder):
    """A line to print if the project's copy of cadkit is not the skill's."""
    mine = os.path.join(folder, "cadkit")
    if not os.path.isdir(mine) or os.path.abspath(mine) == os.path.join(HERE, "cadkit"):
        return ""
    if _digest(mine) == _digest(os.path.join(HERE, "cadkit")):
        return ""
    return ("note: this project's cadkit differs from the skill's (newer checks may be missing): "
            "python3 %s update %s" % (os.path.abspath(__file__), folder))


def build(folder, script="build.py", env=None, quiet=False, lines=None):
    exe = freecad()
    if not exe:
        print("RESULT: FreeCAD's command line (freecadcmd) was not found: FAILED\n"
              "  Install FreeCAD (tested with 1.1 and 26.3), or set FREECADCMD=/path/to/freecadcmd")
        return 2
    path = os.path.join(folder, script)
    if not os.path.exists(path):
        print("RESULT: no %s in %s: FAILED" % (script, folder))
        return 2
    launch = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fc_launch.py")   # see there for why
    p = subprocess.Popen([exe, launch], cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, errors="replace", env=dict(os.environ, CAD_SCRIPT=os.path.abspath(path), **(env or {})))
    result = None
    for line in p.stdout:
        line = ANSI.sub("", line.rstrip("\n"))
        if NOISE.search(line):
            continue
        if not quiet:
            print(line, flush=True)
        if lines is not None:
            lines.append(line)
        if line.startswith(("RESULT:", "REVIEW:")):
            result = line
    p.wait()
    if not quiet and stale(folder):
        print(stale(folder))
    if result is None:
        result = "RESULT: the script ended without a RESULT line (it crashed or was stopped): FAILED"
        if p.returncode in (-9, 137) and sys.platform == "darwin":
            result += ("\n  macOS stopped FreeCAD itself. After installing or updating FreeCAD, open the app once "
                       "from Finder and allow it; then build again.")
        if lines is not None:
            lines.append(result)
        if not quiet:
            print(result)
        return 2
    return 0 if result.rstrip().endswith(": ok") or result.startswith("REVIEW:") and "FAILED" not in result else 1


def sweep(folder, spec):
    """Build once per value. spec: 'KEY=v1,v2,v3'. The failed and warned rule
    numbers are listed per value, so the edge of what works is easy to see."""
    if "=" not in spec:
        print("sweep needs KEY=v1,v2,...")
        return 2
    key, values = spec.split("=", 1)
    base = os.environ.get("SET", "")
    worst = 0
    print("%-14s %s" % (key, "result"))
    for v in [x for x in values.split(",") if x]:
        out = []
        code = build(folder, env=dict(SET=(base + "," if base else "") + "%s=%s" % (key, v),
                                      NO_PREVIEW="1", NO_SLICE="1", NO_FEM="1"), quiet=True, lines=out)
        result = next((l for l in reversed(out) if l.startswith("RESULT:")), "RESULT: none")
        bad = sorted({l.split()[1] for l in out if l.startswith("  FAIL ") and len(l.split()) > 1})
        warn = sorted({l.split()[1] for l in out if l.startswith("  WARN ") and len(l.split()) > 1})
        print("%-14s %s%s%s" % (v, result[8:], "   failed: " + " ".join(bad) if bad else "",
                                "   warned: " + " ".join(warn) if warn else ""), flush=True)
        worst = max(worst, code)
    return worst


def new(folder, example=None):
    if os.path.exists(folder) and os.listdir(folder):
        print("%s exists and is not empty; nothing written" % folder)
        return 1
    examples = os.path.join(SKILL, "assets", "examples")
    if example and not os.path.isdir(os.path.join(examples, example)):
        print("no example %r (have: %s)" % (example, ", ".join(sorted(os.listdir(examples)))))
        return 1
    shutil.copytree(os.path.join(SKILL, "assets", "template"), folder, dirs_exist_ok=True)
    if example:     # an example is the starter with its own model.py and parts.py
        shutil.copytree(os.path.join(examples, example), folder, dirs_exist_ok=True)
    update(folder)
    print("New project in %s\n  1. parts.py: the bought parts and where each number comes from\n"
          "  2. model.py: PRINT and steps() first, then the shapes\n"
          "  3. python3 %s build %s" % (folder, os.path.abspath(__file__), folder))
    return 0


def update(folder):
    dst = os.path.join(folder, "cadkit")
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(os.path.join(HERE, "cadkit"), dst, ignore=shutil.ignore_patterns("__pycache__"))
    sys.path.insert(0, HERE)
    version = re.search(r'__version__ = "([^"]+)"', open(os.path.join(dst, "__init__.py")).read()).group(1)
    print("cadkit %s copied into %s" % (version, dst))
    return 0


def parts(name=None):
    sys.path.insert(0, HERE)
    from cadkit import library
    if name:
        print(library.as_code(name))
        return 0
    rows = library.summary()
    print("Parts library: %s" % library.folder())
    for n, label, todo in rows:
        print("  %-24s %-50s %s" % (n, label[:50], "%d not measured" % todo if todo else "all measured"))
    if not rows:
        print("  (empty: library.save(name, profile) in a project keeps a measured part)")
    return 0


def doctor():
    exe = freecad()
    print("freecadcmd: %s" % (exe or "NOT FOUND (needed)"))
    sys.path.insert(0, HERE)
    from cadkit import slicer
    app = slicer.find_app()
    print("slicer:     %s" % (app or "not found (optional: the slicer check is skipped)"))
    if app:
        print("            machine profiles with a 0.4 nozzle: %d" % len(slicer.list_profiles("machine", "0.4 nozzle")))
    return 0 if exe else 1


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, arg = argv[1], (argv[2] if len(argv) > 2 else ".")
    if cmd == "build":
        return build(os.path.abspath(arg), argv[3] if len(argv) > 3 else "build.py")
    if cmd == "review":
        return build(os.path.abspath(arg), "review.py")
    if cmd == "coupons":
        return build(HERE, "make_coupons.py", env=dict(COUPON_OUT=os.path.abspath(arg)))
    if cmd == "accept":
        return build(os.path.abspath(arg), env=dict(ACCEPT="1"))
    if cmd == "sweep":
        return sweep(os.path.abspath(arg), argv[3] if len(argv) > 3 else "")
    if cmd == "new":
        return new(os.path.abspath(arg), argv[3] if len(argv) > 3 else None)
    if cmd == "update":
        return update(os.path.abspath(arg))
    if cmd == "parts":
        return parts(argv[2] if len(argv) > 2 else None)
    if cmd == "doctor":
        return doctor()
    print("unknown command %r\n%s" % (cmd, __doc__))
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
