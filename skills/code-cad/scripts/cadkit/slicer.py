"""The slicer as a second opinion.

The checks in cadkit.checks reason about the CAD shape. The slicer is the
program that really decides how a part is printed, so the build can ask it:
does this slice at all, how long does it take, how much plastic, does it
want support, are there bridges or walls hanging in the air?

Works with Bambu Studio's command line (and OrcaSlicer's, which shares it).
Nothing here needs the slicer: if it is not installed, `available()` is
False and the build goes on without this check and says so.

    from cadkit import slicer
    if slicer.available():
        r = slicer.slice_stl("out/body.stl", "out/slice/body",
                             machine="Bambu Lab H2D 0.4 nozzle",
                             process="0.20mm Standard @BBL H2D",
                             filament="Generic PETG @BBL H2D")
        r["ok"], r["minutes"], r["features"]["Bridge"], r["warnings"]

Plain Python, no FreeCAD: it can also be run by itself:

    python3 slicer.py part.stl out_dir "machine" "process" "filament"
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

APPS = [
    "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio",
    "/Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer",
]
# Line types in the G-code that say something about printability.
SUPPORT_FEATURES = ("Support", "Support interface", "Support transition")
# Seen in every sound print too (a top skin bridges the infill under it, a
# wall starts on a skin), so these are numbers to look at, not faults.
RISK_FEATURES = ("Bridge", "Overhang wall", "Floating vertical shell")


def find_app(path=None):
    """Path of the slicer binary: the argument, $SLICER, or a known install place."""
    for p in [path, os.environ.get("SLICER")] + APPS + [shutil.which("bambu-studio"),
                                                        shutil.which("orca-slicer")]:
        if p and os.path.exists(p):
            return p
    return None


def available(path=None):
    """True if a slicer was found."""
    return find_app(path) is not None


def profile_dir(app):
    """Where the slicer keeps its own (system) profiles."""
    root = os.path.join(os.path.dirname(os.path.dirname(app)), "Resources", "profiles", "BBL")
    return root if os.path.isdir(root) else None


def list_profiles(kind, contains="", app=None):
    """Names of system profiles. kind: machine, process or filament."""
    root = profile_dir(find_app(app))
    if not root:
        return []
    return sorted(f[:-5] for f in os.listdir(os.path.join(root, kind))
                  if f.endswith(".json") and contains.lower() in f.lower()
                  and "template" not in f and not f.startswith("fdm_"))


def flatten(kind, name, app=None, _root=None):
    """A system profile with everything it inherits written out. The command
    line wants such 'full' profiles; the files in the app are layered."""
    root = _root or profile_dir(find_app(app))
    path = name if os.path.isabs(name) else os.path.join(root, kind, name + ".json")
    with open(path) as fh:
        own = json.load(fh)
    out = {}
    parent = own.get("inherits")
    if parent:
        out.update(flatten(kind, parent, _root=root))
    for inc in own.get("include", []) or []:
        try:
            out.update(flatten(kind, inc, _root=root))
        except OSError:
            pass
    out.update(own)
    out.pop("inherits", None)
    out.pop("include", None)
    out["from"] = "system"
    return out


def _gcode_facts(path):
    facts = dict(features={}, layers=None, minutes=None, grams=None, length_mm=None)
    if not os.path.exists(path):
        return facts
    head = []
    with open(path, errors="replace") as fh:
        for i, line in enumerate(fh):
            if i < 400:
                head.append(line)
            if line.startswith("; FEATURE: "):
                name = line[11:].strip()
                facts["features"][name] = facts["features"].get(name, 0) + 1
    text = "".join(head)
    m = re.search(r"total layer number:\s*(\d+)", text)
    facts["layers"] = int(m.group(1)) if m else None
    m = re.search(r"total estimated time:\s*([0-9dhms ]+)", text)
    if m:
        mins = 0.0
        for num, unit in re.findall(r"(\d+)\s*([dhms])", m.group(1)):
            mins += int(num) * dict(d=1440, h=60, m=1, s=1 / 60.0)[unit]
        facts["minutes"] = round(mins, 1)
    m = re.search(r"total filament weight \[g\]\s*:\s*([0-9.,]+)", text)
    if m:
        facts["grams"] = round(sum(float(x) for x in m.group(1).split(",") if x), 2)
    m = re.search(r"total filament length \[mm\]\s*:\s*([0-9.,]+)", text)
    if m:
        facts["length_mm"] = round(sum(float(x) for x in m.group(1).split(",") if x), 1)
    return facts


def slice_stl(stl, out_dir, machine, process, filament, filaments=1, app=None,
              timeout=300, extra=(), support=True, bed_type="Textured PEI Plate",
              bridge_max=10.0, settings=None):
    """Slice one STL (already lying the way it prints) and report.

    machine, process, filament   names of system profiles (see list_profiles)
    filaments   how many times to load the filament (2 for a two-nozzle printer)
    bed_type    the plate in the printer; the slicer refuses a filament on a
                plate it is not meant for
    support     True: let the slicer add support where IT thinks the part needs
                it. Any support line in the result then means the slicer does
                not agree that the part prints without (support_lines > 0).
    settings    process settings to change, by the slicer's own names:
                dict(wall_loops=4, sparse_infill_density="30%")
    bridge_max  bridges up to this length (mm) are left without support, as
                the process profile allows them; the slicer's own default is
                to support every bridge
    Returns dict(ok, error, minutes, grams, layers, features, support_lines,
    risks, warnings, gcode, seconds). Never raises for a slicer failure: ok is
    False and `error` says why.
    """
    app = find_app(app)
    res = dict(ok=False, error="", minutes=None, grams=None, layers=None, features={},
               support_lines=0, risks={}, warnings="", gcode=None, app=app)
    if not app:
        res["error"] = "no slicer found (install Bambu Studio or set SLICER=/path/to/binary)"
        return res
    os.makedirs(out_dir, exist_ok=True)
    work = tempfile.mkdtemp(prefix="cadkit_slice_")
    try:
        mach = flatten("machine", machine, app)
        proc = flatten("process", process, app)
        proc["enable_support"] = "1" if support else "0"
        proc["max_bridge_length"] = "%g" % bridge_max
        for key, value in (settings or {}).items():     # e.g. wall_loops, sparse_infill_density
            proc[key] = str(value)
        fil = flatten("filament", filament, app)
        files = {}
        for tag, data in (("machine", mach), ("process", proc), ("filament", fil)):
            files[tag] = os.path.join(work, tag + ".json")
            with open(files[tag], "w") as fh:
                json.dump(data, fh)
        cmd = [app, "--debug", "2", "--slice", "0", "--curr-bed-type", bed_type,
               "--load-settings", "%s;%s" % (files["machine"], files["process"]),
               "--load-filaments", ";".join([files["filament"]] * filaments),
               "--outputdir", out_dir, "--export-3mf", "sliced.3mf"] + list(extra) + [os.path.abspath(stl)]
        env = dict(os.environ)
        env["CFFIXED_USER_HOME"] = os.path.join(work, "home")   # no dialogs from an earlier crash
        os.makedirs(env["CFFIXED_USER_HOME"], exist_ok=True)
        try:
            p = subprocess.run(cmd, cwd=work, env=env, capture_output=True, text=True, timeout=timeout)
            log = (p.stdout or "") + (p.stderr or "")
            code = p.returncode
        except subprocess.TimeoutExpired:
            log, code = "", None
            res["error"] = "slicer did not finish in %d s" % timeout
        with open(os.path.join(out_dir, "slicer.log"), "w") as fh:
            fh.write(" ".join(cmd) + "\n" + log)
        rj = os.path.join(out_dir, "result.json")
        result = {}
        if os.path.exists(rj):
            with open(rj) as fh:
                result = json.load(fh)
        gcode = os.path.join(out_dir, "plate_1.gcode")
        facts = _gcode_facts(gcode)
        res.update(minutes=facts["minutes"], layers=facts["layers"], grams=facts["grams"],
                   features=facts["features"], gcode=gcode if os.path.exists(gcode) else None)
        plates = result.get("sliced_plates") or []
        if plates:
            res["warnings"] = plates[0].get("warning_message", "") or ""
            used = sum(f.get("total_used_g", 0.0) for f in plates[0].get("filaments", []))
            if used:
                res["grams"] = round(used, 2)
        res["support_lines"] = sum(n for k, n in facts["features"].items() if k in SUPPORT_FEATURES)
        res["risks"] = {k: facts["features"][k] for k in RISK_FEATURES if k in facts["features"]}
        if code == 0 and result.get("return_code", 0) == 0 and res["gcode"]:
            res["ok"] = True
        elif not res["error"]:
            res["error"] = result.get("error_string") or "slicer exit code %s" % code
    except Exception as exc:
        res["error"] = "%s: %s" % (type(exc).__name__, exc)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return res


def lint_slice(rep, name, result, minutes_max=None):
    """X501 slices, X502 the slicer adds no support, X503 slicer warnings, and the
    time and weight as numbers. `result` is what slice_stl returned."""
    rep.check("X501", name, "slices without error", result["error"] or "yes", result["ok"], unit="",
              level="warn", fix="open the STL in the slicer and read its message")
    if not result["ok"]:
        return False
    if result["warnings"]:
        rep.warn("X503", name, "slicer warning", result["warnings"][:60])
    rep.check("X502", name, "support the slicer would add", result["support_lines"],
              result["support_lines"] == 0, unit="runs", level="warn",
              fix="open the sliced file and look where the support is; the shape checks missed it")
    rep.info(name, "print time per the slicer", result["minutes"] or 0, unit="min", rule="X510")
    if result["grams"]:
        rep.info(name, "plastic per the slicer", result["grams"], unit="g", rule="X511")
    if minutes_max and result["minutes"]:
        rep.check("X512", name, "print time", result["minutes"], result["minutes"] <= minutes_max,
                  unit="min", limit="<= %g" % minutes_max, level="warn")
    return True


if __name__ == "__main__":
    if len(sys.argv) < 6:
        print(__doc__)
        want = sys.argv[1] if len(sys.argv) == 2 else ""          # slicer.py X1C: only names holding that
        print("machines:", ", ".join(list_profiles("machine", "0.4 nozzle")[:40]))
        if want:
            for kind in ("process", "filament"):
                print("%s: %s" % (kind, ", ".join(list_profiles(kind, want))))
        else:
            print("process and filament profiles: give a word from the machine's name, e.g.  slicer.py X1C")
        sys.exit(2)
    r = slice_stl(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5],
                  filaments=int(os.environ.get("FILAMENTS", "1")))
    print(json.dumps({k: v for k, v in r.items()}, indent=1))
    sys.exit(0 if r["ok"] else 1)
