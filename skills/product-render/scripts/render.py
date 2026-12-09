#!/usr/bin/env python3
"""Product pictures, a film and an orbit viewer for a code-cad project.

    render.py init DIR                      a starter presentation.py in the project
    render.py export DIR                    the parts as meshes and scene.json (FreeCAD)
    render.py stills DIR [shot ...]         studio pictures (Blender); --colourway NAME --size 2400x1600 --samples 256
    render.py film DIR                      a short film from presentation.FILM; --draft renders every 8th frame small
    render.py films DIR                     list the films made so far in the viewer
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


def titles(fdir, notes):
    """Captions and fades, drawn on the rendered frames (kept as they are) into fdir/titled."""
    from PIL import Image, ImageDraw
    import labels
    dst = os.path.join(fdir, "titled")
    shutil.rmtree(dst, ignore_errors=True)
    os.makedirs(dst)
    by = {n["f"]: n for n in notes["frames"]}
    import finish
    look = finish.LOOKS.get(notes.get("finish") or "clean", finish.LOOKS["clean"])
    for png in sorted(glob.glob(os.path.join(fdir, "*.png"))):
        n = by.get(int(os.path.basename(png)[:-4]), {})
        img = Image.open(png)
        if any(look):
            img = finish.finish(img, *look)
        img = img.convert("RGBA")
        W, H = img.size
        tall = H > W
        if n.get("alpha", 0) > 0 and (n.get("text") or n.get("sub")):
            over = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(over)
            unit = W if tall else H
            big = labels.font(int(unit * (0.105 if n.get("title") else 0.066)), True)
            small = labels.font(int(unit * 0.036))
            ink = None                                   # chosen below from what is under the words
            al = int(255 * n["alpha"])
            lines = n.get("text", "").split("\n") if n.get("text") else []
            lh = big.size * 1.12
            block = lh * len(lines) + (small.size * 1.6 if n.get("sub") else 0)
            centre = tall or n.get("title")
            where = n.get("at") or ("top" if tall or n.get("title") else "bottom")
            mid = H * {"top": 0.13, "bottom": 0.82, "middle": 0.5}[where]
            y = mid - block / 2

            widest = max([d.textlength(t, font=big) for t in lines] + [d.textlength(n.get("sub", ""), font=small)])
            x0 = (W - widest) / 2 if centre else W * 0.06
            under = img.convert("L").crop((int(max(0, x0)), int(max(0, y)), int(min(W, x0 + widest)), int(min(H, y + block))))
            light = sum(under.resize((8, 4)).getdata()) / 32.0 > 135
            ink = (24, 24, 26) if light else (255, 255, 255)
            notes_dark = not light

            def put(xy, text, font, alpha):
                for dx, dy, sh in ((0, 2, 0.45), (0, 5, 0.25), (0, 9, 0.12)):       # a soft shadow, so it reads on anything
                    k = font.size / 40.0
                    d.text((xy[0] + dx * k, xy[1] + dy * k), text, font=font, fill=(0, 0, 0, int(alpha * sh)) if notes_dark
                           else (255, 255, 255, int(alpha * sh)))
                d.text(xy, text, font=font, fill=ink + (alpha,))
            for line in lines:
                x = (W - d.textlength(line, font=big)) / 2 if centre else W * 0.06
                put((x, y), line, big, al)
                y += lh
            if n.get("sub"):
                x = (W - d.textlength(n["sub"], font=small)) / 2 if centre else W * 0.06
                put((x, y + small.size * 0.4), n["sub"], small, int(al * 0.8))
            img = Image.alpha_composite(img, over)
        if n.get("black", 0) > 0:
            img = Image.blend(img, Image.new("RGBA", (W, H), (0, 0, 0, 255)), min(1.0, n["black"]))
        img.convert("RGB").save(os.path.join(dst, os.path.basename(png)))


def publish_films(out):
    """Every film in out/render goes into the viewer, which lists them under "Films"."""
    vdir = os.path.join(out, "viewer")
    scene = os.path.join(vdir, "scene.json")
    if not os.path.exists(scene):
        return
    os.makedirs(os.path.join(vdir, "films"), exist_ok=True)
    made = []
    for mp4 in sorted(glob.glob(os.path.join(out, "*.mp4")), key=lambda p: (os.path.basename(p) == "film.mp4", p)):
        base = os.path.basename(mp4)
        if base.endswith(("_draft.mp4", "_preview.mp4")):         # drafts are for checking, not for showing
            continue
        shutil.copy(mp4, os.path.join(vdir, "films", base))
        made.append(dict(file="films/" + base, title=base[:-4].replace("_", " ").capitalize()))
    sc = json.load(open(scene))
    sc["films_made"] = made
    json.dump(sc, open(scene, "w"))
    if made:
        print("FILMS in the viewer:", ", ".join(m["title"] for m in made))


def camera_finish(out):
    """Glow, dark corners and grain on the stills just rendered; the picture as rendered is kept in raw/."""
    import finish
    from PIL import Image
    path = os.path.join(out, "finish.json")
    if not os.path.exists(path):
        return
    for row in json.load(open(path)):
        look = finish.LOOKS.get(row["finish"], finish.LOOKS["clean"])
        png = os.path.join(out, row["stem"] + ".png")
        if not any(look) or not os.path.exists(png):
            continue
        os.makedirs(os.path.join(out, "raw"), exist_ok=True)
        raw = os.path.join(out, "raw", row["stem"] + ".png")
        shutil.copy(png, raw)
        finish.finish(Image.open(raw), *look).save(png)
    os.remove(path)


ROOMS = os.path.expanduser("~/.cache/code-cad/rooms")


def room(name, size="2k"):
    """A room's light as a picture all round (an HDRI) from Poly Haven, CC0, fetched once and kept in ROOMS.
    Returns the file, or None when it cannot be had: the set then uses the small room that ships with Blender."""
    import urllib.request
    path = os.path.join(ROOMS, "%s_%s.hdr" % (name, size))
    if os.path.exists(path):
        return path
    if os.environ.get("RENDER_OFFLINE"):
        return None
    try:
        req = urllib.request.Request("https://api.polyhaven.com/files/" + name, headers={"User-Agent": "code-cad-render"})
        files = json.load(urllib.request.urlopen(req, timeout=30))
        url = files["hdri"][size]["hdr"]["url"]
        os.makedirs(ROOMS, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "code-cad-render"})
        with urllib.request.urlopen(req, timeout=120) as r, open(path + ".part", "wb") as f:
            shutil.copyfileobj(r, f)
        os.replace(path + ".part", path)
        print("NOTE: room light %s fetched from Poly Haven (CC0) -> %s" % (name, path))
        return path
    except Exception as exc:                                 # no network, a wrong name: carry on without
        print("NOTE: room light %s not fetched (%s); using Blender's own" % (name, exc))
        return None


def stale(d, scene):
    """True when the project's code is newer than the exported shapes: pictures of an old model are worse than none."""
    then = os.path.getmtime(scene)
    files = [os.path.join(d, f) for f in os.listdir(d) if f.endswith(".py")]
    files += [os.path.join(d, "cadkit", f) for f in os.listdir(os.path.join(d, "cadkit"))] if os.path.isdir(os.path.join(d, "cadkit")) else []
    new = [f for f in files if os.path.isfile(f) and os.path.getmtime(f) > then]
    if new:
        print("EXPORT: %s changed since the last export; exporting again" % ", ".join(sorted(os.path.basename(f) for f in new)[:4]))
    return bool(new)


def export(d, out):
    env = dict(os.environ, RENDER_PROJECT=d, RENDER_OUT=out, CADKIT_DETAIL="render")   # hardware drawn in full
    r = subprocess.run([find("FREECADCMD", FREECAD), os.path.join(HERE, "fc_export.py")], env=env,
                       capture_output=True, text=True)
    at = r.stdout.rfind("EXPORT:")                      # freecadcmd exits 0 when a script fails
    if at < 0:
        tail = [line for line in (r.stdout + r.stderr).splitlines() if "%)" not in line and line.strip()]
        sys.exit("\n".join(tail[-30:]) + "\nRESULT: export: FAILED")
    for line in r.stdout.splitlines():
        if "NOTE:" in line:
            print(line[line.index("NOTE:"):])
    print(r.stdout[at:].splitlines()[0])


def blender(job, out, show=("STILL:", "FILM:", "GLB:", "LIBRARY:", "NOTE:")):
    path = os.path.join(out, "job_%s.json" % job["do"])
    json.dump(job, open(path, "w"))
    r = subprocess.run([find("BLENDER", BLENDER), "-b", "--factory-startup", "-P", os.path.join(HERE, "bl_main.py"), "--", path],
                       capture_output=True, text=True)
    lines = [line for line in r.stdout.splitlines() if line.startswith(show)]
    print("\n".join(lines))
    said = [line for line in r.stdout.splitlines() if line.startswith("FAILED:")]
    if said:
        sys.exit("\n".join(said) + "\nRESULT: Blender: FAILED")
    if "Traceback" in r.stderr or "Error" in r.stderr or not lines:
        sys.exit(r.stderr[-4000:] + "\nRESULT: Blender: FAILED")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("do", choices=["init", "export", "stills", "film", "films", "filaments", "viewer", "library", "all"])
    ap.add_argument("dir")
    ap.add_argument("shots", nargs="*")
    ap.add_argument("--colourway")
    ap.add_argument("--backdrop")
    ap.add_argument("--set", help="stand it in a place: oak, walnut, slate, concrete (studio: the paper sweep)")
    ap.add_argument("--finish", help="what the camera adds: clean, soft, film")
    ap.add_argument("--out", help="write here and not to DIR/out/render")
    ap.add_argument("--size")
    ap.add_argument("--samples", type=int)
    ap.add_argument("--fps", type=int)
    ap.add_argument("--draft", action="store_true")
    ap.add_argument("--resume", action="store_true", help="film: keep the frames already rendered")
    ap.add_argument("--keep", action="store_true", help="also save studio.blend to open by hand")
    a = ap.parse_args()
    if a.do == "filaments":                         # render.py filaments . ["PLA Matte"]: the Bambu colours by name
        sys.path.insert(0, HERE)
        from bambu import BAMBU
        want = " ".join(a.shots).lower()
        for kind in sorted(BAMBU):
            if not want:
                print("%-22s %d colours" % (kind, len(BAMBU[kind])))
            elif kind.lower() == want:
                for name, col in sorted(BAMBU[kind].items()):
                    print('  "bambu:%s/%s"  %s' % (kind, name.title(), col))
        return
    d = os.path.abspath(a.dir)
    if a.do == "init":
        dst = os.path.join(d, "presentation.py")
        if os.path.exists(dst):
            sys.exit("presentation.py is already there; nothing changed")
        shutil.copy(os.path.join(HERE, "..", "assets", "presentation.py"), dst)
        return print("INIT:", dst)
    out = os.path.abspath(a.out) if a.out else os.path.join(d, "out", "render")
    os.makedirs(out, exist_ok=True)
    scene = os.path.join(out, "scene.json")
    job = dict(scene=scene, out=out, keep=a.keep, rooms=ROOMS)
    if a.set:
        job["set"] = a.set
    if a.finish:
        job["finish"] = a.finish
    for k in ("colourway", "backdrop", "samples", "fps"):
        if getattr(a, k):
            job[k] = getattr(a, k)
    if a.size:
        job["size"] = [int(v) for v in a.size.lower().split("x")]
    if a.do in ("export", "all") or not os.path.exists(scene) or stale(d, scene):
        export(d, out)
    if a.do in ("stills", "film", "all") and (a.set or '"set": "' in open(scene).read()):
        room("lebombo")                                      # the room the oak set asks for (bl_set.SETS)
    if a.do in ("stills", "all"):
        blender(dict(job, do="stills", shots=a.shots), out)
        camera_finish(out)
        for lab in glob.glob(os.path.join(out, "*.labels.json")):
            subprocess.run([sys.executable, os.path.join(HERE, "labels.py"), lab], check=False)
        jpegs(out)
    if a.do == "film":
        name = a.shots[0] if a.shots else "film"         # film DIR promo: presentation.FILMS["promo"]
        if a.draft:
            w, h = job.get("size", [1280, 720])
            job.update(size=[w // 2, h // 2], samples=12, frames=[1, 10 ** 6, 8])
        w, h = job.get("size", [1280, 720])
        stem = name + ("_vertical" if h > w else "") + ("_draft" if a.draft else "")
        fdir = os.path.join(out, "frames_" + stem)
        if not a.resume and os.path.isdir(fdir):
            shutil.rmtree(fdir)
        blender(dict(job, do="film", film=name, resume=a.resume, frames_dir=fdir), out)
        notes = json.load(open(os.path.join(fdir, "notes.json")))
        titles(fdir, notes)
        ff = shutil.which("ffmpeg")
        if ff:
            rate = str(notes["fps"] / 8) if a.draft else str(notes["fps"])
            mp4 = os.path.join(out, stem + ".mp4")
            subprocess.run([ff, "-y", "-loglevel", "error", "-framerate", rate, "-pattern_type", "glob", "-i",
                            os.path.join(fdir, "titled", "*.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                            "-movflags", "+faststart", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", mp4], check=True)
            print("FILM:", mp4)
            publish_films(out)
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
        publish_films(out)
        print("VIEWER: %s  (serve the folder: python3 -m http.server -d %s 8123)" % (vdir, vdir))
    if a.do == "films":                              # put the films made so far into the viewer again
        src = os.path.join(HERE, "..", "assets", "viewer", "index.html")
        if os.path.isdir(os.path.join(out, "viewer")):
            shutil.copy(src, os.path.join(out, "viewer"))
        publish_films(out)
    if a.do == "library":
        blender(dict(job, do="library"), out)


main()
