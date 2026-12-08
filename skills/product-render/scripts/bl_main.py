"""Step 2 (run by Blender, through render.py): the studio.

    blender -b -P bl_main.py -- job.json

job.json: dict(scene=path to scene.json, out=folder, do="stills"|"film"|"glb"|"library",
               shots=[names], size=[w, h], samples=n, colourway=name)
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bl_materials as mats  # noqa: E402
import bl_set  # noqa: E402

if json.load(open(sys.argv[sys.argv.index("--") + 1])).get("do") == "film":
    mats.BEVEL_SAMPLES = 2                                # rounded edges cost rays: fewer per frame of a film

MM = 0.001
JOB = json.load(open(sys.argv[sys.argv.index("--") + 1]))
SC = json.load(open(JOB["scene"]))
ROOT = os.path.dirname(JOB["scene"])
OUT = JOB["out"]

DEFAULT_SHOTS = [dict(name="hero", az=-38, el=24), dict(name="rear", az=142, el=22),
                 dict(name="exploded", az=-38, el=20, explode=1.0)]
BACKDROPS = {"paper": "#eceae5", "warm": "#e2d9cb", "white": "#f6f5f3", "slate": "#3a3d42", "night": "#15171a",
             "sage": "#b9c2b4", "sky": "#b9c8d6"}


def smoother(t):
    t = min(1.0, max(0.0, t))
    return t * t * t * (t * (6 * t - 15) + 10)


# --- the product -----------------------------------------------------------------
class Product:
    def __init__(self):
        self.objs, self.rows = {}, {}
        for row in SC["parts"]:
            bpy.ops.wm.stl_import(filepath=os.path.join(ROOT, row["file"]), global_scale=MM)
            ob = bpy.context.selected_objects[0]
            ob.name = row["name"]
            bpy.context.view_layer.objects.active = ob
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.mesh.remove_doubles(threshold=1e-7)
            bpy.ops.object.mode_set(mode="OBJECT")
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28))
            self.objs[row["name"]], self.rows[row["name"]] = ob, row
        self.way = None
        self.motion = SC.get("motion") or {}

    def dress(self, way_name):
        """Give every part its material for a colourway (None: the project's filaments)."""
        if way_name == self.way and self.way is not None:
            return
        self.way = way_name or ""
        way = (SC.get("colourways") or {}).get(way_name or "", {})
        for name, ob in self.objs.items():
            row = self.rows[name]
            ob.data.materials.clear()
            if row["kind"] == "print":
                spec = way.get(row["base"], way.get("*", row.get("filament", "pla")))
                look = row.get("look", {})
                m = mats.fdm("fdm_" + name, spec, up=row["up"], bed=row["bed"], layer=look.get("layer", SC.get("layer", 0.2)),
                             line=look.get("line", SC.get("line", 0.42)), fallback=row["colour"],
                             plate=look.get("plate", "textured"), fuzzy=look.get("fuzzy", False),
                             loops=look.get("loops", 2), seam=look.get("seam"), centre=row["centre"])
            else:
                m = mats.other(way.get(row["base"], row["kind"]), "m_" + name, row["colour"])
            ob.data.materials.append(m)

    def pixel(self, angle):
        for ob in self.objs.values():
            for m in ob.data.materials:
                n = m.node_tree.nodes.get("FDM")
                if n:
                    n.inputs["Pixel"].default_value = angle

    def darkness(self):
        """Stops to open up for a dark product, 0 to 0.9: a photographer exposes a black product lighter than a
        grey card says, or it is one black mass. From the mean colour of the printed parts that are shown."""
        total, logs = 0.0, 0.0                       # big parts count for more: weighted by their size
        for ob in self.objs.values():
            if ob.hide_render:
                continue
            x, y, z = ob.dimensions
            area = x * y + y * z + z * x
            for m in ob.data.materials:
                g = m.node_tree.nodes.get("FDM")
                if g:
                    c = g.inputs["Color"].default_value
                    lum = max(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2], 1e-4)
                    total += area
                    logs += area * math.log2(lum)
        if not total:
            return 0.0
        return min(0.9, max(0.0, 0.45 * (math.log2(0.18) - logs / total)))

    def layers(self, px_mm, true=True):
        """Layers are drawn at their true height: where one is under a pixel the material fades the grooves into a
        sheen along them, as the eye sees a print from far away. true=False (a shot's coarse_layers=True) draws
        them a whole number of times coarser instead, no finer than about 2.4 pixels: readable as "printed" in a
        small picture, but out of scale. Returns that number (1: true size)."""
        layer, line = SC.get("layer", 0.2), SC.get("line", 0.42)
        n = 1 if true else max(1, math.ceil(2.4 * px_mm / layer))
        k = 1 if true else max(1, math.ceil(2.4 * px_mm / line))
        for ob in self.objs.values():
            for m in ob.data.materials:
                g = m.node_tree.nodes.get("FDM")
                if g:
                    g.inputs["Layer"].default_value = g.get("layer0", layer) * n     # each part keeps its own layer height
                    g.inputs["Line"].default_value = g.get("line0", line) * k
                    g.inputs["Depth"].default_value = g.get("depth0", 1.0) * min(n, 4) ** 0.5
        return n

    def pose(self, explode=0.0, per_part=None, hide=(), motion=None, phase=0.0):
        """explode 0..1 for all, or per_part {name: 0..1}; motion: name of a movement, phase in turns."""
        mv = self.motion.get(motion) if motion else None
        for name, ob in self.objs.items():
            row = self.rows[name]
            k = per_part.get(name, explode) if per_part else explode
            m = Matrix.Translation(Vector(row["explode"]) * MM * k)
            if mv and (row["base"] in mv["parts"] or name in mv["parts"]):
                s = math.sin(2 * math.pi * phase)
                piv = Vector(mv["pivot"]) * MM
                turn = Matrix.Rotation(math.radians(mv.get("swing", 0.0)) * math.sin(2 * math.pi * phase + mv.get("lag", 0.0)),
                                       4, Vector(mv["swing_axis"]))
                slide = Matrix.Translation(Vector(mv["slide_dir"]).normalized() * mv.get("slide", 0.0) * MM * s)
                m = m @ Matrix.Translation(piv) @ turn @ Matrix.Translation(-piv) @ slide
            ob.matrix_world = m
            off = (row["base"] in hide) or (name in hide)
            ob.hide_render = off
            ob.hide_viewport = off

    def box(self, names=None, explode=0.0, per_part=None):
        """Corner points (m) of the parts as posed; names: bases or part names (None: all shown)."""
        pts = []
        for name, row in self.rows.items():
            if names and row["base"] not in names and name not in names:
                continue
            if self.objs[name].hide_render:
                continue
            k = per_part.get(name, explode) if per_part else explode
            d = Vector(row["explode"]) * k
            b = row["box"]
            for x in (b[0], b[3]):
                for y in (b[1], b[4]):
                    for z in (b[2], b[5]):
                        pts.append((Vector((x, y, z)) + d) * MM)
        return pts


# --- the studio ------------------------------------------------------------------
class Studio:
    def __init__(self, radius, floor_z):
        self.r, self.z = radius, floor_z
        s = bpy.context.scene
        s.render.engine = "CYCLES"
        s.cycles.use_denoising = True
        s.cycles.use_adaptive_sampling = True
        s.cycles.adaptive_threshold = 0.015
        s.cycles.max_bounces = 8
        s.render.use_persistent_data = True
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.compute_device_type = "METAL" if sys.platform == "darwin" else "OPTIX"
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type != "CPU"]
            for d in prefs.devices:              # the graphics chip alone: with the processor added, every frame
                d.use = d.type != "CPU"          # waits for the slower one (measured: 17 s against 6 s on an M3 Max)
            if not gpus:
                raise RuntimeError("no graphics device found")
            s.cycles.device = "GPU"
            try:
                s.cycles.denoising_use_gpu = True
            except AttributeError:
                pass
            if os.environ.get("RENDER_DEVICE") == "cpu":
                s.cycles.device = "CPU"
        except Exception as exc:                                    # no graphics card: slower, same picture
            print("NOTE: rendering on the processor:", exc)
        try:                                                        # keeps a filament's colour as it is
            s.view_settings.view_transform = "Khronos PBR Neutral"
        except TypeError:
            s.view_settings.view_transform = "AgX"
        s.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        self.cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        s.collection.objects.link(self.cam)
        s.camera = self.cam
        self.cam.data.sensor_width = 36.0
        self.cam.data.clip_start, self.cam.data.clip_end = 0.005, 200.0
        self.lights = {}
        for name in ("key", "fill", "rim", "top"):
            ob = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
            s.collection.objects.link(ob)
            self.lights[name] = ob
        self.sweep = self._sweep()
        self.paper = None
        w = bpy.data.worlds.new("studio")
        w.use_nodes = True
        nt = w.node_tree
        bg = nt.nodes["Background"]
        self.bg = bg
        exr = os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles", "studiolights", "world", "studio.exr")
        self.env = self.turn = None
        self.places, self.place, self.props, self.centre = {}, None, None, (0.0, 0.0)
        if os.path.exists(exr):                                     # soft reflections for metal and gloss
            env = nt.nodes.new("ShaderNodeTexEnvironment")
            env.image = bpy.data.images.load(exr)
            nt.links.new(env.outputs[0], bg.inputs[0])
            co, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
            nt.links.new(co.outputs["Generated"], mp.inputs["Vector"])
            nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
            self.env, self.turn = env, mp
        bg.inputs[1].default_value = 0.25
        s.world = w

    def _world(self, name, strength):
        if self.env:
            exr = os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles", "studiolights", "world", name + ".exr")
            if os.path.basename(self.env.image.filepath) != os.path.basename(exr) and os.path.exists(exr):
                self.env.image = bpy.data.images.load(exr, check_existing=True)
        self.bg.inputs[1].default_value = strength

    def use_set(self, name, show_props=True):
        """Stand the product in a place (bl_set.SETS) and not on the paper sweep. Returns True for a dark picture."""
        if name not in bl_set.SETS:
            raise SystemExit("no set called %r; there are: %s" % (name, ", ".join(bl_set.SETS)))
        if name not in self.places:
            self.places[name] = bl_set.Place(name, self.z, self.centre)
        if self.props is None:
            self.props = bl_set.props(SC.get("props"), self.z)
        for n, pl in self.places.items():
            pl.show(n == name)
        for ob in self.props:
            ob.hide_render = ob.hide_viewport = not show_props
        self.place = self.places[name]
        self.sweep.hide_render = True
        spec = self.place.spec
        hdr = os.path.join(JOB.get("rooms") or "", "%s_2k.hdr" % spec.get("room", ""))
        if self.env and spec.get("room") and os.path.exists(hdr):     # a photographed room: richer reflections
            if os.path.basename(self.env.image.filepath) != os.path.basename(hdr):
                self.env.image = bpy.data.images.load(hdr, check_existing=True)
            self.bg.inputs[1].default_value = spec.get("room_strength", spec["strength"])
        else:
            self._world(spec["world"], spec["strength"])
        return spec["dark"]

    def _sweep(self):
        """A paper sweep: floor, a round bend, a back wall. Drawn facing -y; turned to the camera per shot."""
        r = self.r
        half, back, bend, high, n = 30 * r, 7 * r, 5 * r, 30 * r, 24
        prof = [(-40 * r, 0.0)]
        for i in range(n + 1):
            a = math.pi / 2 * i / n
            prof.append((back - bend + bend * math.sin(a), bend - bend * math.cos(a)))
        prof.append((back, high))
        verts, faces = [], []
        for y, z in prof:
            verts += [(-half, y, z), (half, y, z)]
        for i in range(len(prof) - 1):
            faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
        me = bpy.data.meshes.new("sweep")
        me.from_pydata(verts, [], faces)
        for p in me.polygons:
            p.use_smooth = True
        ob = bpy.data.objects.new("sweep", me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

    def backdrop(self, name, gloss=False):
        col = BACKDROPS.get(name or "paper", name or "paper")
        for pl in self.places.values():
            pl.show(False)
        for ob in self.props or []:
            ob.hide_render = True
        self.place, self.sweep.hide_render = None, False
        self._world("studio", 0.12)
        if self.paper is None:
            self.paper = mats.paper("paper", col)
            self.sweep.data.materials.append(self.paper)
        c = mats.linear(col)
        p = self.paper.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value = c
        p.inputs["Roughness"].default_value = 0.46 if gloss else 0.82      # gloss: the product mirrors faintly in the floor
        p.inputs["Specular IOR Level"].default_value = 0.45 if gloss else 0.25
        dark = sum(c[:3]) / 3 < 0.08
        self.bg.inputs[1].default_value = 0.06 if dark else 0.12
        return dark

    def aim(self, ob, at, to):
        ob.location = at
        ob.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()

    def frame(self, pts, az, el, focal, size, margin=1.1, target=None, dist=None, fstop=None, shift=(0, 0)):
        """Put the camera at az/el (degrees) so the points fill the picture. Returns (target, distance)."""
        a_, e_ = math.radians(az), math.radians(el)
        d = Vector((math.sin(a_) * math.cos(e_), -math.cos(a_) * math.cos(e_), math.sin(e_)))
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        right = Vector((math.cos(a_), math.sin(a_), 0.0))
        upv = Vector((-math.sin(a_) * math.sin(e_), math.cos(a_) * math.sin(e_), math.cos(e_)))
        th = math.atan(36.0 / (2 * focal))
        tv = math.atan(36.0 * size[1] / size[0] / (2 * focal))
        if target is None:                       # centre what the camera sees, not the box
            xs = [p.dot(right) for p in pts]
            ys = [p.dot(upv) for p in pts]
            zs = [p.dot(d) for p in pts]
            target = right * (min(xs) + max(xs)) / 2 + upv * (min(ys) + max(ys)) / 2 + d * (min(zs) + max(zs)) / 2
        target = Vector(target)
        if dist is None:
            dist = 0.0
            for p in pts:
                q = p - target
                dist = max(dist, q.dot(d) + abs(q.dot(right)) / math.tan(th), q.dot(d) + abs(q.dot(upv)) / math.tan(tv))
            dist *= margin
        cam = self.cam
        cam.data.lens = focal
        cam.data.shift_x, cam.data.shift_y = shift
        self.aim(cam, target + d * dist, target)
        cam.data.dof.use_dof = bool(fstop)
        if fstop:
            cam.data.dof.focus_distance = dist
            cam.data.dof.aperture_fstop = fstop
        return target, dist

    def light(self, target, az, reach, dark=False, mood="soft", turn=0.0, stops=0.0):
        """Lights follow the camera round the product, like a turntable in a fixed studio.
        The plain studio is exposed for the product, as with a grey card: a face in full light comes out at about
        its own colour, so white filament keeps its surface and a mid grey stays grey. stops: lighter or darker."""
        plain = self.place is None and mood in ("soft", "hard")
        bpy.context.scene.view_settings.exposure = (STUDIO_STOPS if plain else 0.0) + stops
        rot = Matrix.Rotation(math.radians(az + turn), 4, "Z")
        behind = Matrix.Rotation(math.radians(az), 4, "Z")          # the sweep stays behind the subject
        r = max(reach, 1e-3)
        t = Vector(target)
        k = (r / 0.25) ** 2
        #        where (camera's right, away from camera, up)   size   watts at r = 0.25 m   colour
        rig = {"key": ((-2.2, -1.6, 2.6), 2.2, 13.0, (1.0, 0.97, 0.93)),
               "fill": ((2.6, -2.0, 1.0), 4.0, 2.5, (0.92, 0.95, 1.0)),
               "rim": ((1.6, 2.6, 2.4), 1.6, 20.0, (1.0, 1.0, 1.0)),
               "top": ((0.0, 0.3, 4.0), 5.0, 3.5, (1.0, 1.0, 1.0))}
        if mood == "hard":
            rig["key"] = ((-2.4, -1.0, 2.2), 0.9, 20.0, (1.0, 0.95, 0.88))
            rig["fill"] = ((2.6, -2.0, 1.0), 4.0, 1.2, (0.9, 0.94, 1.0))
        if mood == "drama":                      # low key: light from the side and behind, little from the front
            rig = {"key": ((-2.8, -0.3, 1.7), 1.1, 24.0, (1.0, 0.95, 0.88)),
                   "fill": ((2.4, -2.2, 0.8), 3.0, 0.5, (0.85, 0.92, 1.0)),
                   "rim": ((1.5, 2.4, 2.2), 1.8, 40.0, (0.92, 0.96, 1.0)),
                   "top": ((0.0, 0.8, 4.0), 2.5, 1.2, (1.0, 1.0, 1.0))}
        if mood == "window":                     # daylight through a window at the side, a little from the room
            rig = {"key": ((-3.0, 0.7, 2.0), 1.3, 17.0, (1.0, 0.95, 0.88)),
                   "fill": ((2.6, -2.2, 1.0), 4.0, 0.9, (0.9, 0.94, 1.0)),
                   "rim": ((2.2, 1.7, 2.0), 1.4, 7.0, (1.0, 0.98, 0.95)),
                   "top": ((0.0, 0.0, 4.0), 5.0, 0.6, (1.0, 1.0, 1.0))}
        if mood == "evening":                    # one low warm lamp, the room nearly dark
            rig = {"key": ((-2.6, 0.4, 1.3), 1.2, 20.0, (1.0, 0.86, 0.7)),
                   "fill": ((2.6, -2.0, 1.0), 4.0, 0.5, (0.8, 0.88, 1.0)),
                   "rim": ((2.0, 1.7, 1.8), 1.4, 22.0, (0.85, 0.92, 1.0)),
                   "top": ((0.0, 0.5, 4.0), 3.0, 0.8, (1.0, 1.0, 1.0))}
        for name, (pos, size, watts, col) in rig.items():
            ob = self.lights[name]
            ob.data.shape = "DISK" if name != "rim" else "RECTANGLE"
            ob.data.size = size * r
            if name == "rim":
                ob.data.size_y = size * r * 0.35
            ob.data.energy = watts * k * (1.35 if dark else 1.0)
            ob.data.color = col
            self.aim(ob, t + rot @ (Vector(pos) * r), t)
        self.sweep.matrix_world = Matrix.Translation((t.x, t.y, self.z)) @ behind
        if self.place:
            self.place.behind(t, az, self.r * 1.25 + 0.28)
        if self.turn:                            # the room turns with the lights, so reflections agree with them
            self.turn.inputs["Rotation"].default_value = (0.0, 0.0, -math.radians(az + turn) if self.place else 0.0)


# --- shots -----------------------------------------------------------------------
def shot_named(name):
    for s in (SC.get("shots") or []) + DEFAULT_SHOTS:
        if s["name"] == name:
            return dict(s)
    raise SystemExit("no shot called %r" % name)


def anchors(studio, product, shot, size):
    """Where each label's point lands in the picture, in pixels from the top left."""
    from bpy_extras.object_utils import world_to_camera_view
    rows = []
    bpy.context.view_layer.update()
    for lab in shot.get("labels", []):
        if "at" in lab:
            p = Vector(lab["at"]) * MM
        else:
            pts = product.box([lab["part"]], shot.get("explode", 0.0))
            p = sum(pts, Vector()) / len(pts)
        c = world_to_camera_view(bpy.context.scene, studio.cam, p)
        rows.append(dict(text=lab["text"], note=lab.get("note", ""), side=lab.get("side"), x=c.x * size[0], y=(1 - c.y) * size[1]))
    return rows


def backdrop_for(shot):
    way = (SC.get("colourways") or {}).get(shot.get("colourway", JOB.get("colourway")) or "", {})
    return shot.get("backdrop") or JOB.get("backdrop") or way.get("backdrop") or SC.get("backdrop")


def soft_focus(span, dist, focal):
    """An f-number that keeps about the middle of the subject sharp and lets what is behind it go soft:
    small things close up need a small opening, or everything but one line is blur."""
    n = 0.6 * span * 1000.0 * focal ** 2 / (2 * 0.03 * (dist * 1000.0) ** 2)
    return max(5.6, min(22.0, n))


STUDIO_STOPS = -1.25      # measured: before this a lit grey of 46 % came out at 71 %


def set_for(shot):
    """The place a shot stands in: its own `set`, else the command's --set, else the project's SET. "" or "studio": none."""
    name = shot.get("set", JOB.get("set") or SC.get("set"))
    return None if name in (None, "", "studio", "paper") else name


def set_shot(studio, product, shot, size, reach):
    product.dress(shot.get("colourway", JOB.get("colourway")))
    product.pose(shot.get("explode", 0.0), hide=shot.get("hide", ()), motion=shot.get("motion"), phase=shot.get("phase", 0.0))
    place = set_for(shot)
    dark = studio.use_set(place, shot.get("props", True)) if place else studio.backdrop(backdrop_for(shot))
    focal = shot.get("focal", 70.0)
    pts = product.box(shot.get("parts"), shot.get("explode", 0.0))
    if shot.get("box"):                                  # frame this region, mm: x0, y0, z0, x1, y1, z1
        b = shot["box"]
        pts = [Vector((x, y, z)) * MM for x in (b[0], b[3]) for y in (b[1], b[4]) for z in (b[2], b[5])]
    target, dist = studio.frame(pts, shot.get("az", -38), shot.get("el", 24), focal, size, shot.get("margin", 1.1),
                                fstop=shot.get("fstop"), shift=shot.get("shift", (0, 0)))
    span = max((p - target).length for p in pts)
    if place and "fstop" not in shot:
        studio.frame(pts, shot.get("az", -38), shot.get("el", 24), focal, size, target=target, dist=dist,
                     fstop=soft_focus(span, dist, focal), shift=shot.get("shift", (0, 0)))
    mood = shot.get("mood", ("evening" if dark else "window") if place else "soft")
    studio.light(target, shot.get("az", -38), max(span, reach * 0.35), dark, mood, shot.get("light_turn", 0.0),
                 shot.get("exposure", SC.get("exposure", 0.0)) + product.darkness())
    product.pixel((36.0 / focal) / size[0])
    product.layers(dist * 1000.0 * (36.0 / focal) / size[0], not shot.get("coarse_layers", False))
    return target, dist


def stills(studio, product, reach):
    s = bpy.context.scene
    names = JOB.get("shots") or [x["name"] for x in (SC.get("shots") or DEFAULT_SHOTS)]
    done = []
    for name in names:
        shot = shot_named(name)
        size = shot.get("size", JOB.get("size", [2400, 1600]))
        s.render.resolution_x, s.render.resolution_y = size
        s.cycles.samples = shot.get("samples", JOB.get("samples", 256))
        set_shot(studio, product, shot, size, reach)
        way = shot.get("colourway", JOB.get("colourway"))
        stem = name + ("_" + JOB["colourway"] if JOB.get("colourway") and not shot.get("colourway") else "")
        stem += "_" + JOB["set"] if JOB.get("set") and "set" not in shot else ""
        look = shot.get("finish", JOB.get("finish") or SC.get("finish") or ("soft" if set_for(shot) else "clean"))
        done.append(dict(stem=stem, finish=look))
        s.render.filepath = os.path.join(OUT, stem + ".png")
        bpy.ops.render.render(write_still=True)
        if shot.get("labels"):
            json.dump(dict(size=size, labels=anchors(studio, product, shot, size), title=shot.get("title", ""),
                           dark=studio.backdrop(backdrop_for(shot))),
                      open(os.path.join(OUT, stem + ".labels.json"), "w"), indent=1)
        print("STILL:", s.render.filepath, way or "")
    json.dump(done, open(os.path.join(OUT, "finish.json"), "w"))


# --- film ------------------------------------------------------------------------
def film(studio, product, reach):
    """Frames for a film: a list of cuts.

    A cut without `start` carries on from where the last one ended (one continuous take):
        dict(seconds=, shot=name to move the camera to, orbit=degrees turned during the cut,
             explode=0..1 to reach, assemble=True, motion=name, cycles=n)
    A cut with `start` is a hard cut to that shot, then a slow steady move:
        dict(start=shot name, seconds=, orbit=, rise=degrees up, push=0.85 (end distance as a share of the start),
             explode_start=1.0, light_from=, light_to= (degrees the lights turn: a sweep of light), mood=,
             caption=, sub=, title=True (large, centred), fade_in=, fade_out= seconds)
    """
    s = bpy.context.scene
    name = JOB.get("film") or "film"
    named = SC.get("films") or {}
    if name != "film" and name not in named:
        raise SystemExit("no film called %r in FILMS; there are: %s" % (name, ", ".join(named) or "none"))
    spec = named.get(name) or dict(cuts=SC.get("film") or [dict(seconds=6, shot="hero", orbit=360)])
    cuts = spec["cuts"]
    fps = JOB.get("fps") or spec.get("fps", 30)
    size = JOB.get("size", [1280, 720])
    s.render.resolution_x, s.render.resolution_y = size
    s.cycles.samples = JOB.get("samples", 48)
    s.cycles.adaptive_threshold = 0.04                                 # a film forgives more noise than a still
    s.render.fps = fps
    frames = JOB["frames_dir"]
    os.makedirs(frames, exist_ok=True)
    way = JOB.get("colourway") or spec.get("colourway")
    product.dress(way)
    wayd = (SC.get("colourways") or {}).get(way or "", {})
    place = set_for(spec) if ("set" in spec or JOB.get("set")) else None
    if place:
        dark = studio.use_set(place, spec.get("props", True))
    else:
        dark = studio.backdrop(JOB.get("backdrop") or spec.get("backdrop") or wayd.get("backdrop") or SC.get("backdrop"),
                               gloss=spec.get("floor") == "gloss")
    plain = (("evening" if dark else "window") if place else "soft")
    look = spec.get("finish", JOB.get("finish") or SC.get("finish") or ("soft" if place else "clean"))
    n_steps = max(r["step"] for r in product.rows.values()) + 1
    px = lambda st: st["dist"] * 1000.0 * (36.0 / st["focal"]) / size[0]  # noqa: E731

    def cam_of(shot, ex):
        product.pose(ex, hide=shot.get("hide", ()))
        pts = product.box(shot.get("parts"), ex)
        if shot.get("box"):
            b = shot["box"]
            pts = [Vector((x, y, z)) * MM for x in (b[0], b[3]) for y in (b[1], b[4]) for z in (b[2], b[5])]
        focal = shot.get("focal", 70.0)
        target, dist = studio.frame(pts, shot.get("az", -38), shot.get("el", 24), focal, size, shot.get("margin", 1.1))
        span = max((p - target).length for p in pts)
        return dict(az=shot.get("az", -38), el=shot.get("el", 24), focal=focal, target=target.copy(), dist=dist,
                    fstop=shot.get("fstop", soft_focus(span, dist, focal) if place else None), span=max(span, reach * 0.35), mood=shot.get("mood", plain),
                    hide=tuple(shot.get("hide", ())), turn=shot.get("light_turn", 0.0))

    def as_shot(x):
        return dict(x) if isinstance(x, dict) else shot_named(x)

    first = cuts[0]
    state = dict(explode=first.get("explode_start", 0.0))
    state.update(cam_of(as_shot(first.get("start") or first.get("shot", "hero")), state["explode"]))
    product.layers(px(state))
    f, notes = 0, []
    only = JOB.get("frames")                                           # [first, last, step] to try a film cheaply
    for cut in cuts:
        n = max(1, int(round(cut.get("seconds", 2.0) * fps)))
        hard = "start" in cut
        if hard:
            state = dict(explode=cut.get("explode_start", 0.0))
            state.update(cam_of(as_shot(cut["start"]), state["explode"]))
            product.layers(px(state), not cut.get("coarse_layers", False))   # a hard cut may change the layer size
        a = dict(state)
        ex1 = cut.get("explode", 0.0 if cut.get("assemble") else a["explode"])
        b = dict(a)
        if cut.get("shot"):
            b.update(cam_of(as_shot(cut["shot"]), ex1))
            while b["az"] - a["az"] > 180:
                b["az"] -= 360
            while b["az"] - a["az"] < -180:
                b["az"] += 360
        b["explode"] = ex1
        hide = cut.get("hide", a["hide"] if hard else ())
        mood = cut.get("mood", a["mood"] if hard else plain)
        for i in range(n):
            t = (i + 1) / n
            e = t if cut.get("linear", hard) else smoother(t)
            em = e
            if cut.get("assemble"):                                    # stay wide until the parts are nearly home
                em = smoother((t - 0.55) / 0.45)
            az = a["az"] + (b["az"] - a["az"]) * em + cut.get("orbit", 0.0) * e
            el = a["el"] + (b["el"] - a["el"]) * em + cut.get("rise", 0.0) * e
            focal = a["focal"] + (b["focal"] - a["focal"]) * em
            dist = (a["dist"] + (b["dist"] - a["dist"]) * em) * (1.0 + (cut.get("push", 1.0) - 1.0) * e)
            target = a["target"].lerp(b["target"], em)
            per = None
            ex = a["explode"] + (b["explode"] - a["explode"]) * e
            if cut.get("assemble"):                                    # one step after another, each overlapping the next
                per = {}
                for pname, row in product.rows.items():
                    lo = row["step"] / (n_steps + 1.5)
                    per[pname] = a["explode"] * (1 - smoother((t - lo) / (2.5 / (n_steps + 1.5))))
                ex = 0.0 if t >= 1 else ex
            product.pose(ex, per_part=per, hide=hide, motion=cut.get("motion"), phase=cut.get("cycles", 1.0) * t)
            fstop = cut.get("fstop", a.get("fstop") if hard else (b.get("fstop") if cut.get("shot") else a.get("fstop")))
            studio.frame([target], az, el, focal, size, target=target, dist=dist, fstop=fstop)
            turn = cut.get("light_from", a.get("turn", 0.0) if hard else 0.0)
            turn = turn + (cut.get("light_to", turn) - turn) * e
            studio.light(target, az, a["span"] if hard else reach, dark, mood, turn,
                         cut.get("exposure", spec.get("exposure", SC.get("exposure", 0.0))) + product.darkness())
            product.pixel((36.0 / focal) / size[0])
            f += 1
            if JOB.get("keep"):                                        # a timeline to play and change in Blender
                bpy.context.view_layer.update()
                for ob in list(product.objs.values()) + [studio.cam] + list(studio.lights.values()):
                    ob.keyframe_insert("location", frame=f)
                    ob.keyframe_insert("rotation_euler", frame=f)
                for ob in product.objs.values():
                    ob.keyframe_insert("hide_render", frame=f)
                    ob.keyframe_insert("hide_viewport", frame=f)
                studio.cam.data.keyframe_insert("lens", frame=f)
                studio.cam.data.dof.keyframe_insert("focus_distance", frame=f)
                for ob in studio.lights.values():
                    ob.data.keyframe_insert("energy", frame=f)
            sec, left = (i + 1) / fps, (n - i - 1) / fps
            note = dict(f=f, black=0.0)
            if cut.get("fade_in"):
                note["black"] = max(note["black"], 1.0 - sec / cut["fade_in"])
            if cut.get("fade_out"):
                note["black"] = max(note["black"], 1.0 - left / cut["fade_out"])
            if cut.get("caption") or cut.get("sub"):
                wait = cut.get("caption_at", 0.15)
                note.update(text=cut.get("caption", ""), sub=cut.get("sub", ""), title=bool(cut.get("title")), at=cut.get("caption_side"),
                            alpha=max(0.0, min(1.0, (sec - wait) / 0.35, left / 0.3 if not cut.get("fade_out") else 1.0)))
            notes.append(note)
            if only and not (only[0] <= f <= only[1] and (f - only[0]) % only[2] == 0):
                continue
            s.frame_set(f)
            s.render.filepath = os.path.join(frames, "%05d.png" % f)
            if JOB.get("resume") and os.path.exists(s.render.filepath):
                continue
            bpy.ops.render.render(write_still=True)
        state = dict(b)
        state.update(az=b["az"] + cut.get("orbit", 0.0), el=b["el"] + cut.get("rise", 0.0), dist=b["dist"] * cut.get("push", 1.0))
    json.dump(dict(fps=fps, size=size, dark=dark, finish=look, frames=notes), open(os.path.join(frames, "notes.json"), "w"))
    if JOB.get("keep"):
        s.frame_start, s.frame_end = 1, f
        s.frame_set(1)
        s.render.filepath = os.path.join(OUT, "frame_")
        path = os.path.join(OUT, os.path.basename(frames).replace("frames_", "") + ".blend")
        bpy.ops.wm.save_as_mainfile(filepath=path)
        print("NOTE: timeline saved, press Space in Blender to play:", path)
    print("FILM: %d frames at %d a second -> %s" % (f, fps, frames))


def glb(product):
    """The parts as one file for the viewer: geometry only, the viewer has its own materials."""
    product.pose(0.0)
    for ob in bpy.context.scene.objects:
        ob.select_set(ob.name in product.objs)
    path = os.path.join(OUT, "model.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_materials="NONE", export_yup=True)
    json.dump(dict(finish=mats.FINISH, colour=mats.COLOUR, backdrop=BACKDROPS), open(os.path.join(OUT, "palette.json"), "w"))
    print("GLB:", path)


def library():
    """A .blend with every filament finish and colour as an asset, for use by hand in Blender."""
    for fin in mats.FINISH:
        for col in mats.COLOUR:
            m = mats.fdm("%s %s" % (fin.replace("_", " "), col), "%s:%s" % (fin, col))
            m.asset_mark()
            m.asset_data.tags.new(fin)
    for kind in ("steel_black", "steel_zinc", "steel_brushed", "stone", "rubber", "handle"):
        mats.other(kind, kind.replace("_", " ")).asset_mark()
    path = os.path.join(OUT, "print-materials.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    print("LIBRARY:", path)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    if JOB["do"] == "library":
        return library()
    product = Product()
    if JOB["do"] == "glb":
        return glb(product)
    size = Vector(SC["size"]) * MM
    reach = size.length / 2
    studio = Studio(reach, SC["floor"] * MM)
    studio.centre = (SC["centre"][0] * MM, SC["centre"][1] * MM)
    if JOB["do"] == "film":
        film(studio, product, reach)
    else:
        stills(studio, product, reach)
    if JOB.get("keep"):
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "studio.blend"))


try:
    main()
except SystemExit as stop:                       # a mistake in presentation.py or on the command line: say it plainly
    if stop.code not in (None, 0):
        print("FAILED:", stop.code)
    raise
