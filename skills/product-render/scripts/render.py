#!/usr/bin/env python3
"""Product pictures, a film and an orbit viewer for a code-cad project.

    render.py init DIR                      a starter presentation.py in the project
    render.py export DIR                    the parts as meshes and scene.json (FreeCAD)
    render.py stills DIR [shot ...]         studio pictures (Blender); --colourway NAME --size 2400x1600 --samples 256
    render.py film DIR                      a short film from presentation.FILM; --draft renders every 8th frame small
    render.py viewer DIR                    out/render/viewer: open index.html through a local web server
    render.py library DIR                   print-materials.blend: the filament materials as Blender assets
    render.py all DIR                       export, stills, viewer

Everything goes to DIR/out/render.
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FREECAD = ["freecadcmd", "FreeCADCmd", "/opt/homebrew/bin/freecadcmd",
           "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd", "/usr/bin/freecadcmd"]
BLENDER = ["/Applications/Blender.app/Contents/MacOS/Blender", "blender", "/usr/bin/blender",
           "C:/Program Files/Blender Foundation/Blender/blender.exe"]


def find(env, names):
    if os.environ.get(env):
        return os.environ[env]
    for n in names:
        p = n if os.path.isabs(n) else shutil.which(n)
        if p and os.path.exists(p):
            return p
    sys.exit("RESULT: %s not found; set %s=/path/to/it: FAILED" % (names[0], env))


THREE = "https://cdn.jsdelivr.net/npm/three@0.170.0/"
THREE_FILES = {"three.module.js": "build/three.module.js", "addons/controls/OrbitControls.js": "examples/jsm/controls/OrbitControls.js",
               "addons/loaders/GLTFLoader.js": "examples/jsm/loaders/GLTFLoader.js",
               "addons/utils/BufferGeometryUtils.js": "examples/jsm/utils/BufferGeometryUtils.js",
               "addons/environments/RoomEnvironment.js": "examples/jsm/environments/RoomEnvironment.js"}


def vendor(folder):
    """three.js beside the viewer, so the page works without a network. Fetched once."""
    import urllib.request
    for local, remote in THREE_FILES.items():
        path = os.path.join(folder, local)
        if not os.path.exists(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            urllib.request.urlretrieve(THREE + remote, path)


def jpegs(out):
    """A JPEG beside every PNG: a tenth of the size, for a repository or a web page."""
    try:
        from PIL import Image
    except ImportError:
        return print("NOTE: no Pillow, so no JPEG copies")
    for png in glob.glob(os.path.join(out, "*.png")):
        jpg = png[:-4] + ".jpg"
        if not os.path.exists(jpg) or os.path.getmtime(jpg) < os.path.getmtime(png):
            Image.open(png).convert("RGB").save(jpg, quality=92)


def export(d, out):
    env = dict(os.environ, RENDER_PROJECT=d, RENDER_OUT=out)
    r = subprocess.run([find("FREECADCMD", FREECAD), os.path.join(HERE, "fc_export.py")], env=env,
                       capture_output=True, text=True)
    at = r.stdout.rfind("EXPORT:")                      # freecadcmd exits 0 when a script fails
    if at < 0:
        tail = [line for line in (r.stdout + r.stderr).splitlines() if "%)" not in line and line.strip()]
        sys.exit("\n".join(tail[-30:]) + "\nRESULT: export: FAILED")
    print(r.stdout[at:].splitlines()[0])


def blender(job, out, show=("STILL:", "FILM:", "GLB:", "LIBRARY:", "NOTE:")):
    path = os.path.join(out, "job_%s.json" % job["do"])
    json.dump(job, open(path, "w"))
    r = subprocess.run([find("BLENDER", BLENDER), "-b", "--factory-startup", "-P", os.path.join(HERE, "bl_main.py"), "--", path],
                       capture_output=True, text=True)
    lines = [line for line in r.stdout.splitlines() if line.startswith(show)]
    print("\n".join(lines))
    if "Traceback" in r.stderr or "Error" in r.stderr or not lines:
        sys.exit(r.stderr[-4000:] + "\nRESULT: Blender: FAILED")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("do", choices=["init", "export", "stills", "film", "viewer", "library", "all"])
    ap.add_argument("dir")
    ap.add_argument("shots", nargs="*")
    ap.add_argument("--colourway")
    ap.add_argument("--backdrop")
    ap.add_argument("--size")
    ap.add_argument("--samples", type=int)
    ap.add_argument("--fps", type=int)
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--resume", action="store_true", help="film: keep the frames already rendered")
    ap.add_argument("--keep", action="store_true", help="also save studio.blend to open by hand")
    a = ap.parse_args()
    d = os.path.abspath(a.dir)
    if a.do == "init":
        dst = os.path.join(d, "presentation.py")
        if os.path.exists(dst):
            sys.exit("presentation.py is already there; nothing changed")
        shutil.copy(os.path.join(HERE, "..", "assets", "presentation.py"), dst)
        return print("INIT:", dst)
    out = os.path.join(d, "out", "render")
    os.makedirs(out, exist_ok=True)
    scene = os.path.join(out, "scene.json")
    job = dict(scene=scene, out=out, keep=a.keep)
    for k in ("colourway", "backdrop", "samples", "fps"):
        if getattr(a, k):
            job[k] = getattr(a, k)
    if a.size:
        job["size"] = [int(v) for v in a.size.lower().split("x")]
    if a.do in ("export", "all") or not os.path.exists(scene):
        export(d, out)
    if a.do in ("stills", "all"):
        blender(dict(job, do="stills", shots=a.shots), out)
        for lab in glob.glob(os.path.join(out, "*.labels.json")):
            subprocess.run([sys.executable, os.path.join(HERE, "labels.py"), lab], check=False)
        jpegs(out)
    if a.do == "film":
        if a.draft:
            job.update(size=[640, 360], samples=12, frames=[1, 10 ** 6, 8])
        fdir = os.path.join(out, "frames")
        if not a.resume and os.path.isdir(fdir):
            shutil.rmtree(fdir)
        blender(dict(job, do="film", resume=a.resume), out)
        fps = a.fps or 30
        ff = shutil.which("ffmpeg")
        if ff:
            rate = str(fps / 8) if a.draft else str(fps)
            mp4 = os.path.join(out, "film_draft.mp4" if a.draft else "film.mp4")
            subprocess.run([ff, "-y", "-loglevel", "error", "-framerate", rate, "-pattern_type", "glob", "-i",
                            os.path.join(fdir, "*.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17",
                            "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", mp4], check=True)
            print("FILM:", mp4)
        else:
            print("NOTE: ffmpeg not found; the frames are in", fdir)
    if a.do in ("viewer", "all"):
        blender(dict(job, do="glb"), out)
        vdir = os.path.join(out, "viewer")
        os.makedirs(vdir, exist_ok=True)
        src = os.path.join(HERE, "..", "assets", "viewer")
        vendor(os.path.join(src, "vendor"))
        shutil.copy(os.path.join(src, "index.html"), vdir)
        shutil.copytree(os.path.join(src, "vendor"), os.path.join(vdir, "vendor"), dirs_exist_ok=True)
        shutil.move(os.path.join(out, "model.glb"), os.path.join(vdir, "model.glb"))
        sc = json.load(open(scene))
        for p in sc["parts"]:
            p.pop("file", None)
        sc["palette"] = json.load(open(os.path.join(out, "palette.json")))
        json.dump(sc, open(os.path.join(vdir, "scene.json"), "w"))
        print("VIEWER: %s  (serve the folder: python3 -m http.server -d %s 8123)" % (vdir, vdir))
    if a.do == "library":
        blender(dict(job, do="library"), out)


main()
