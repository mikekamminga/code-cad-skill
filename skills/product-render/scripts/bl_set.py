"""A place for the product to stand: a worktop, a wall behind it, daylight from a window, a few props.

Everything is made here from nothing (no texture files): wood, stone, tiles, cloth, a bowl, water drops.
Sizes are metres in Blender; props are given in the project's millimetres.
"""
import math
import random

import bpy
from mathutils import Matrix, Vector

import bl_materials as mats

MM = 0.001

#        worktop   wall       wall colour  light from the room (a Blender studio light), strength, dark picture?
SETS = {"oak": dict(top="oak", wall="tile", colour="#e4e1da", world="interior", strength=0.22, room="lebombo", room_strength=0.3, dark=False, warm=1.0),
        "walnut": dict(top="walnut", wall="plaster", colour="#3a3d42", world="interior", strength=0.1, dark=True, warm=1.0),
        "slate": dict(top="slate", wall="plaster", colour="#22252a", world="interior", strength=0.08, dark=True, warm=0.7),
        "concrete": dict(top="concrete", wall="plaster", colour="#b9b6b0", world="interior", strength=0.14, dark=False, warm=0.9)}


def _coords(b, scale=(1, 1, 1)):
    return b.v("MULTIPLY", b.node("ShaderNodeTexCoord").outputs["Object"], scale)


def _noise(b, vec, scale, detail=4.0, rough=0.55):
    n = b.node("ShaderNodeTexNoise", noise_dimensions="3D")
    b.put(n.inputs["Vector"], vec)
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = scale, detail, rough
    return n.outputs[0]


def _bump(b, p, height, strength, distance, base=None):
    n = b.node("ShaderNodeBump")
    n.inputs["Strength"].default_value, n.inputs["Distance"].default_value = strength, distance
    b.put(n.inputs["Height"], height)
    if base is not None:
        b.put(n.inputs["Normal"], base)
    b.put(p.inputs["Normal"], n.outputs[0])
    return n.outputs[0]


def _mixc(b, f, c1, c2):
    n = b.node("ShaderNodeMix", data_type="RGBA")
    b.put(n.inputs[0], f)
    b.put(n.inputs[6], c1)
    b.put(n.inputs[7], c2)
    return n.outputs[2]


def wood(name, light="#b59a78", deep="#a08361", joint="#5f4a33"):
    """A worktop of glued staves (butcher block), oiled: staves run along x, each its own tone and grain."""
    m, p, b = mats._principled(name, mats.linear(light), 0.4)
    co = b.node("ShaderNodeTexCoord").outputs["Object"]
    br = b.node("ShaderNodeTexBrick", offset=0.5)
    b.put(br.inputs["Vector"], co)
    b.put(br.inputs["Color1"], mats.linear(light))
    b.put(br.inputs["Color2"], mats.linear(deep))
    b.put(br.inputs["Mortar"], mats.linear(joint))
    for k, v in (("Scale", 1.0), ("Mortar Size", 0.0004), ("Mortar Smooth", 0.3), ("Bias", 0.0),
                 ("Brick Width", 0.41), ("Row Height", 0.031)):
        br.inputs[k].default_value = v
    shift = b.v("SCALE", br.outputs["Color"], scale=37.0)            # every stave is cut from another board
    g = b.v("ADD", b.v("MULTIPLY", co, (2.2, 70.0, 70.0)), shift)
    grain = _noise(b, g, 1.0, 7.0, 0.62)
    rings = b.node("ShaderNodeTexWave", wave_type="BANDS", bands_direction="Y")
    b.put(rings.inputs["Vector"], b.v("ADD", b.v("MULTIPLY", co, (0.6, 1.0, 1.0)), shift))
    for k, v in (("Scale", 55.0), ("Distortion", 9.0), ("Detail", 3.0), ("Detail Scale", 0.6)):
        rings.inputs[k].default_value = v
    tone = b.m("MULTIPLY_ADD", grain, 0.5, b.m("MULTIPLY_ADD", rings.outputs["Fac"], 0.22, 0.52))
    b.put(p.inputs["Base Color"], b.v("SCALE", br.outputs["Color"], scale=tone))
    b.put(p.inputs["Roughness"], b.m("MULTIPLY_ADD", grain, 0.22, 0.3))
    p.inputs["Coat Weight"].default_value, p.inputs["Coat Roughness"].default_value = 0.12, 0.25
    h = b.m("ADD", b.m("MULTIPLY", grain, 0.5), b.m("MULTIPLY", br.outputs["Fac"], -1.2))
    _bump(b, p, h, 0.35, 0.00025)
    return m


def stone_top(name, colour="#1d1e21", gloss=0.32):
    """Honed stone or cast concrete: one colour with clouds in it, a faint unevenness that shows in reflections."""
    col = mats.linear(colour)
    m, p, b = mats._principled(name, col, gloss)
    co = b.node("ShaderNodeTexCoord").outputs["Object"]
    cloud = _noise(b, co, 6.0, 8.0, 0.6)
    fine = _noise(b, co, 900.0, 3.0)
    b.put(p.inputs["Base Color"], b.v("SCALE", col, scale=b.m("MULTIPLY_ADD", cloud, 0.7, 0.62)))
    b.put(p.inputs["Roughness"], b.m("MULTIPLY_ADD", cloud, 0.25, gloss - 0.08))
    _bump(b, p, b.m("ADD", b.m("MULTIPLY", cloud, 1.0), b.m("MULTIPLY", fine, 0.03)), 0.25, 0.0006)
    return m


def tiles(name, colour="#ece8df", wide=0.15, high=0.075):
    """Glazed wall tiles in a brick bond; the plane's own x and y."""
    col = mats.linear(colour)
    m, p, b = mats._principled(name, col, 0.12)
    co = b.node("ShaderNodeTexCoord").outputs["Object"]
    br = b.node("ShaderNodeTexBrick", offset=0.5)
    b.put(br.inputs["Vector"], co)
    b.put(br.inputs["Color1"], col)
    b.put(br.inputs["Color2"], [c * 0.93 for c in col[:3]] + [1])
    b.put(br.inputs["Mortar"], [c * 0.55 for c in col[:3]] + [1])
    for k, v in (("Scale", 1.0), ("Mortar Size", 0.0025), ("Mortar Smooth", 0.25), ("Bias", 0.0),
                 ("Brick Width", wide), ("Row Height", high)):
        br.inputs[k].default_value = v
    b.put(p.inputs["Base Color"], br.outputs["Color"])
    b.put(p.inputs["Roughness"], b.m("MULTIPLY_ADD", br.outputs["Fac"], 0.7, 0.1))
    p.inputs["Coat Weight"].default_value = 0.4
    wavy = _noise(b, co, 14.0, 2.0)                                   # hand-made tiles are never flat
    _bump(b, p, b.m("ADD", b.m("MULTIPLY", br.outputs["Fac"], -1.0), b.m("MULTIPLY", wavy, 0.5)), 0.5, 0.0012)
    return m


def plaster(name, colour="#2a2d32"):
    col = mats.linear(colour)
    m, p, b = mats._principled(name, col, 0.9)
    co = b.node("ShaderNodeTexCoord").outputs["Object"]
    cloud = _noise(b, co, 3.0, 6.0)
    b.put(p.inputs["Base Color"], b.v("SCALE", col, scale=b.m("MULTIPLY_ADD", cloud, 0.5, 0.75)))
    _bump(b, p, _noise(b, co, 60.0, 6.0, 0.7), 0.3, 0.0015)
    return m


def cloth(name, colour="#d8d1c2", stripe="#3d5a73"):
    """Woven linen with two stripes: threads as a fine bump, a soft sheen."""
    col = mats.linear(colour)
    m, p, b = mats._principled(name, col, 0.92)
    co = b.node("ShaderNodeTexCoord").outputs["Object"]
    sep = b.node("ShaderNodeSeparateXYZ")
    b.put(sep.inputs[0], co)
    k = 2 * math.pi / 0.0011                                          # a thread every 1.1 mm
    weave = b.m("MAXIMUM", b.m("SINE", b.m("MULTIPLY", sep.outputs[0], k)), b.m("SINE", b.m("MULTIPLY", sep.outputs[1], k)))
    band = b.m("ABSOLUTE", b.m("SUBTRACT", b.m("ABSOLUTE", sep.outputs[1]), 0.062))
    on = b.m("SUBTRACT", 1.0, b.smooth(band, 0.006, 0.0075))
    uneven = _noise(b, b.v("MULTIPLY", co, (40.0, 900.0, 40.0)), 1.0, 2.0)
    base = _mixc(b, on, col, mats.linear(stripe))
    b.put(p.inputs["Base Color"], b.v("SCALE", base, scale=b.m("MULTIPLY_ADD", uneven, 0.3, 0.82)))
    p.inputs["Sheen Weight"].default_value, p.inputs["Sheen Roughness"].default_value = 0.6, 0.5
    p.inputs["Subsurface Weight"].default_value = 0.04
    _bump(b, p, weave, 0.6, 0.00012)
    return m


def glazed(name, colour="#e9e5db"):
    m, p, b = mats._principled(name, mats.linear(colour), 0.14)
    p.inputs["Coat Weight"].default_value = 0.6
    return m


def water(name):
    m, p, b = mats._principled(name, (1, 1, 1, 1), 0.0)
    p.inputs["Transmission Weight"].default_value = 1.0
    p.inputs["IOR"].default_value = 1.333
    return m


TOPS = {"oak": lambda n: wood(n), "walnut": lambda n: wood(n, "#5a4230", "#46311f", "#1e140c"),
        "slate": lambda n: stone_top(n, "#1d1e21", 0.3), "concrete": lambda n: stone_top(n, "#8b8a86", 0.5)}


def _plane(name, w, h):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _soft(ob, level=2):
    for poly in ob.data.polygons:
        poly.use_smooth = True
    ob.modifiers.new("sub", "SUBSURF").render_levels = level


class Place:
    """One set: its worktop and wall, built on first use and hidden when another is in use."""

    def __init__(self, name, floor_z, centre):
        spec = SETS[name]
        self.spec, self.z = spec, floor_z
        self.top = _plane("worktop_" + name, 6.0, 6.0)
        self.top.location = (centre[0], centre[1], floor_z)
        self.top.data.materials.append(TOPS[spec["top"]](name + "_top"))
        self.wall = _plane("wall_" + name, 9.0, 5.0)
        self.wall.data.materials.append((tiles if spec["wall"] == "tile" else plaster)(name + "_wall", spec["colour"]))

    def show(self, on):
        for ob in (self.top, self.wall):
            ob.hide_render = ob.hide_viewport = not on

    def behind(self, target, az, far):
        """Stand the wall behind the subject as the camera sees it."""
        t = Vector(target)
        rz = Matrix.Rotation(math.radians(az), 4, "Z")
        at = Vector((t.x, t.y, self.z)) + rz @ Vector((0.0, far, 0.0))
        self.wall.matrix_world = Matrix.Translation(at) @ rz @ Matrix.Rotation(math.pi / 2, 4, "X")


# --- props -----------------------------------------------------------------------
def towel(spec, z):
    w, d = [v * MM for v in spec.get("size", (300, 190))]
    obs = []
    for i, (k, lift, turn) in enumerate(((1.0, 0.0, 0.0), (0.93, 0.009, 2.5))):       # folded once: two layers
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        ob = bpy.context.object
        ob.scale = (w * k, d * k, 0.009)
        bpy.ops.object.transform_apply(scale=True)
        bev = ob.modifiers.new("bev", "BEVEL")
        bev.width, bev.segments = 0.004, 4
        _soft(ob, 2)
        tex = bpy.data.textures.new("towel_lumps", "CLOUDS")
        tex.noise_scale = 0.06
        dis = ob.modifiers.new("lumps", "DISPLACE")
        dis.texture, dis.strength, dis.direction = tex, 0.004, "Z"
        ob.matrix_world = (Matrix.Translation((spec["at"][0] * MM, spec["at"][1] * MM, z + 0.0055 + lift))
                           @ Matrix.Rotation(math.radians(spec.get("turn", 0.0) + turn), 4, "Z"))
        ob.data.materials.append(cloth("cloth_%d" % i, spec.get("colour", "#d8d1c2"), spec.get("stripe", "#3d5a73")))
        obs.append(ob)
    return obs


def bowl(spec, z):
    r, h, wall = spec.get("r", 62) * MM, spec.get("h", 46) * MM, 0.0035
    prof = []
    n = 14
    for i in range(n + 1):                                           # outside, foot to rim
        a = math.pi / 2 * i / n
        prof.append((0.45 * r + 0.55 * r * math.sin(a), h * (1 - math.cos(a))))
    prof = [(0.0, 0.0), (0.45 * r, 0.0)] + prof[1:]
    prof.append((r - wall * 0.5, h + wall * 0.4))
    for i in range(n, -1, -1):                                       # inside, rim to bottom
        a = math.pi / 2 * i / n
        prof.append((0.45 * r - wall + 0.55 * r * math.sin(a), wall + (h - wall) * (1 - math.cos(a))))
    prof.append((0.0, wall))
    me = bpy.data.meshes.new("bowl")
    me.from_pydata([(x, 0.0, y) for x, y in prof], [(i, i + 1) for i in range(len(prof) - 1)], [])
    ob = bpy.data.objects.new("bowl", me)
    bpy.context.scene.collection.objects.link(ob)
    sc = ob.modifiers.new("turn", "SCREW")
    sc.steps = sc.render_steps = 72
    sc.use_merge_vertices, sc.use_smooth_shade, sc.use_normal_calculate = True, True, True
    ob.location = (spec["at"][0] * MM, spec["at"][1] * MM, z)
    ob.data.materials.append(glazed("bowl", spec.get("colour", "#e9e5db")))
    lvl = spec.get("fill", 0.7)
    a = math.acos(max(-1.0, min(1.0, 1 - (lvl * h - wall) / (h - wall))))
    bpy.ops.mesh.primitive_circle_add(radius=0.45 * r - wall + 0.55 * r * math.sin(a) + 0.0005, vertices=72, fill_type="NGON")
    wt = bpy.context.object
    wt.location = (spec["at"][0] * MM, spec["at"][1] * MM, z + lvl * h)
    wt.data.materials.append(water("water"))
    return [ob, wt]


def drops(spec, z):
    """Water spilt on the worktop: flat beads of every size."""
    rnd = random.Random(spec.get("seed", 4))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=24, ring_count=12)
    first = bpy.context.object
    for poly in first.data.polygons:
        poly.use_smooth = True
    first.data.materials.append(water("water_drops"))
    obs = [first]
    sx, sy = [v * MM for v in spec.get("spread", (120, 80))]
    for i in range(spec.get("n", 40)):
        ob = first if i == 0 else bpy.data.objects.new("drop", first.data)
        if i:
            bpy.context.scene.collection.objects.link(ob)
            obs.append(ob)
        r = MM * (0.8 + 3.2 * rnd.random() ** 2.5)
        x, y = rnd.gauss(0, sx / 2.5), rnd.gauss(0, sy / 2.5)
        ob.matrix_world = (Matrix.Translation((spec["at"][0] * MM + x, spec["at"][1] * MM + y, z - r * 0.12))
                           @ Matrix.Rotation(rnd.random() * 6.28, 4, "Z")
                           @ Matrix.Diagonal((r * (1 + 0.3 * rnd.random()), r, r * 0.42, 1.0)))
    return obs


MAKERS = dict(towel=towel, bowl=bowl, drops=drops)


def props(specs, z):
    out = []
    for spec in specs or []:
        if spec.get("kind") in MAKERS:
            out += MAKERS[spec["kind"]](spec, z)
        else:
            print("NOTE: no prop called", spec.get("kind"))
    return out
