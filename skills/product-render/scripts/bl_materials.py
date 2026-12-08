"""Materials for product renders of printed parts (Blender 4.2+ / 5.x, Cycles).

The printed-plastic material is one node group, "FDM Plastic". It works in the part's
own coordinates, in mm, from two facts about the part: which way is up on the printer
and where the bed was. From those it draws
  walls       one rounded bead per layer, each layer a little different from the last
  top faces   the straight lines of the top fill
  bed face    the grain of a textured plate
  undersides  rougher lines, as a bridge or an overhang prints
Seen from far away a layer is smaller than a pixel. The beads then fade out and the
highlight stretches across the layers instead (anisotropy), which is what the eye sees
on a real print at arm's length. Sharp CAD edges get a small rounded highlight.
"""
import bpy

MM = 0.001
BEVEL_SAMPLES = 6

# filament finishes: what the plastic does with light
FINISH = {
    "pla":       dict(rough=0.36, coat=0.12, aniso=0.55, sss=0.05, metal=0.0, sheen=0.0, depth=1.0),
    # matte filament is filled with fine powder: its skin scatters, it barely mirrors the room, so black stays black
    "pla_matte": dict(rough=0.66, coat=0.00, aniso=0.25, sss=0.02, metal=0.0, sheen=0.0, depth=0.9, spec=0.22),
    "pla_silk":  dict(rough=0.22, coat=0.35, aniso=0.80, sss=0.00, metal=0.45, sheen=0.0, depth=1.0),
    "petg":      dict(rough=0.20, coat=0.40, aniso=0.60, sss=0.12, metal=0.0, sheen=0.0, depth=1.1),
    "abs":       dict(rough=0.45, coat=0.05, aniso=0.45, sss=0.02, metal=0.0, sheen=0.1, depth=0.9),
    "pla_cf":    dict(rough=0.72, coat=0.00, aniso=0.20, sss=0.00, metal=0.0, sheen=0.03, depth=0.7, spec=0.25),
}
# filament colours, sRGB hex. Near the common spool colours; not measured from a spool.
COLOUR = {
    "black": "#161616", "graphite": "#2b2d30", "charcoal": "#3a3c40", "ash": "#8b8f92", "grey": "#a3a6a8",
    "silver": "#b8bbbd", "white": "#f2f1ec", "bone": "#e4dfd2", "ivory": "#ece6d6", "sand": "#c9b89a",
    "orange": "#ff6a13", "signal": "#f2540f", "amber": "#f0a21c", "yellow": "#f4d53a", "red": "#c12e1f",
    "maroon": "#7a1f23", "pink": "#e88bab", "purple": "#5e43b7", "navy": "#1f2f5c", "blue": "#0a62c4",
    "sky": "#56b7e6", "teal": "#00877f", "mint": "#8fd4b5", "green": "#00ae42", "olive": "#6b7a3a",
    "forest": "#1f5a3a", "brown": "#6f4b32", "terracotta": "#b4583a",
}


def linear(c):
    """sRGB hex or (r, g, b) 0..1 -> linear RGBA."""
    if isinstance(c, str):
        c = c.lstrip("#")
        c = tuple(int(c[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c[:3]) + (1.0,)


BAMBU_FINISH = (("matte", "pla_matte"), ("silk", "pla_silk"), ("metal", "pla_silk"), ("-cf", "pla_cf"), ("-gf", "pla_cf"),
                ("petg", "petg"), ("pc", "petg"), ("translucent", "petg"), ("abs", "abs"), ("asa", "abs"), ("tpu", "abs"))


def bambu(kind, colour):
    """(finish name, hex) of a Bambu Lab filament as Bambu Studio lists it: bambu("PLA Matte", "Charcoal")."""
    from bambu import BAMBU
    kinds = {k.lower(): k for k in BAMBU}
    k = kinds.get(kind.strip().lower())
    if k is None:
        raise SystemExit("no Bambu filament type %r; there are: %s" % (kind, ", ".join(sorted(BAMBU))))
    c = BAMBU[k].get(colour.strip().lower())
    if c is None:
        raise SystemExit("no %s colour %r; there are: %s" % (k, colour, ", ".join(sorted(BAMBU[k]))))
    return next((f for key, f in BAMBU_FINISH if key in k.lower()), "pla"), c


def filament(spec, fallback=(0.7, 0.7, 0.7)):
    """"finish:colour" (pla_matte:graphite, petg:#11aa55) or a real spool, "bambu:PLA Matte/Charcoal"
    -> (finish dict, linear colour)."""
    name, _, col = (spec or "pla").partition(":")
    if name == "bambu":
        kind, _, colour = col.partition("/")
        name, col = bambu(kind, colour)
    fin = FINISH.get(name, FINISH["pla"])
    rgb = linear(COLOUR.get(col, col) if col else fallback)
    # no plastic is as black as #000000 or as white as #ffffff: a maker's swatch is, a print is not
    return fin, tuple(min(0.82, max(0.016, v)) for v in rgb[:3]) + (1.0,)


class B:
    """Short hand for wiring nodes."""

    def __init__(self, nt):
        self.nt = nt

    def node(self, kind, **kw):
        n = self.nt.nodes.new(kind)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif v is not None:
            if sock.type == "VECTOR" and hasattr(v, "__len__"):
                v = tuple(v)[:3]
            sock.default_value = v

    def m(self, op, a, b=None, c=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def v(self, op, a, b=None, scale=None):
        n = self.node("ShaderNodeVectorMath", operation=op)
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        if scale is not None:
            self.put(n.inputs[3], scale)
        return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs["Vector"]

    def smooth(self, x, lo, hi):
        n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        self.put(n.inputs["Value"], x)
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = lo, hi
        return n.outputs["Result"]

    def lerp(self, f, a, b):
        return self.m("MULTIPLY_ADD", f, self.m("SUBTRACT", b, a), a)

    def vmix(self, f, a, b):
        n = self.node("ShaderNodeMix", data_type="VECTOR")
        self.put(n.inputs[0], f)
        self.put(n.inputs[4], a)
        self.put(n.inputs[5], b)
        return n.outputs[1]

    def bead(self, t):
        """Round bead profile over one period: 0 in the groove, 1 on the crest."""
        f = self.m("FRACT", t)
        x = self.m("SUBTRACT", self.m("MULTIPLY", f, 2.0), 1.0)
        return self.m("SQRT", self.m("SUBTRACT", 1.0, self.m("MULTIPLY", x, x), clamp=True))


INPUTS = [("Color", "NodeSocketColor", (0.5, 0.5, 0.5, 1)), ("Up", "NodeSocketVector", (0, 0, 1)),
          ("Top Dir", "NodeSocketVector", (0.7071, 0.7071, 0)), ("Layer", "NodeSocketFloat", 0.2),
          ("Line", "NodeSocketFloat", 0.42), ("Bed", "NodeSocketFloat", 0.0), ("Roughness", "NodeSocketFloat", 0.4),
          ("Coat", "NodeSocketFloat", 0.1), ("Anisotropy", "NodeSocketFloat", 0.5), ("Subsurface", "NodeSocketFloat", 0.05),
          ("Metallic", "NodeSocketFloat", 0.0), ("Sheen", "NodeSocketFloat", 0.0), ("Depth", "NodeSocketFloat", 1.0),
          ("Pixel", "NodeSocketFloat", 0.0), ("Edge", "NodeSocketFloat", 0.25),
          ("Plate", "NodeSocketFloat", 0.0),       # the bed face: 0 textured PEI, 1 smooth plate
          ("Fuzzy", "NodeSocketFloat", 0.0),       # fuzzy skin on the walls, 0 or 1
          ("Loops", "NodeSocketFloat", 0.0),       # wall loops drawn round the edge of top faces (0: none)
          ("Seam", "NodeSocketFloat", 0.0), ("Seam Dir", "NodeSocketVector", (0, 1, 0)),
          ("Centre", "NodeSocketVector", (0, 0, 0)),
          ("Specular", "NodeSocketFloat", 0.5)]    # how much of the room the surface mirrors (0.5: plain plastic)


def fdm_group():
    """The node group 'FDM Plastic' (made once). Lengths are in mm; Pixel is the angle of one pixel in rad."""
    if "FDM Plastic" in bpy.data.node_groups:
        return bpy.data.node_groups["FDM Plastic"]
    g = bpy.data.node_groups.new("FDM Plastic", "ShaderNodeTree")
    for name, kind, default in INPUTS:
        s = g.interface.new_socket(name=name, in_out="INPUT", socket_type=kind)
        s.default_value = default
    g.interface.new_socket(name="BSDF", in_out="OUTPUT", socket_type="NodeSocketShader")
    b = B(g)
    I = b.node("NodeGroupInput").outputs
    out = b.node("NodeGroupOutput")

    up = b.v("NORMALIZE", I["Up"])
    pos = b.v("SCALE", b.node("ShaderNodeTexCoord").outputs["Object"], scale=1.0 / MM)        # mm, the part's own frame
    nrm = b.node("ShaderNodeVectorTransform", vector_type="NORMAL", convert_from="WORLD", convert_to="OBJECT")
    g.links.new(b.node("ShaderNodeNewGeometry").outputs["True Normal"], nrm.inputs[0])
    nrm = nrm.outputs[0]
    h = b.v("DOT_PRODUCT", pos, up)                         # height above the origin along the print direction
    nz = b.v("DOT_PRODUCT", nrm, up)
    top = b.smooth(nz, 0.86, 0.97)
    down = b.smooth(b.m("MULTIPLY", nz, -1.0), 0.86, 0.97)
    on_bed = b.m("MULTIPLY", down, b.m("SUBTRACT", 1.0, b.smooth(b.m("SUBTRACT", h, I["Bed"]), 0.05, 0.35)))
    under = b.m("SUBTRACT", down, on_bed)
    wall = b.m("SUBTRACT", 1.0, b.m("ADD", top, down), clamp=True)

    # how many pixels a layer covers from here: under about one, the beads cannot be seen
    cam = b.node("ShaderNodeCameraData").outputs["View Distance"]
    px = b.m("MAXIMUM", b.m("MULTIPLY", b.m("MULTIPLY", cam, 1.0 / MM), I["Pixel"]), 1e-9)   # mm per pixel
    seen = b.smooth(b.m("DIVIDE", I["Layer"], px), 0.7, 2.2)

    # walls: a bead per layer; every layer has its own strength, and wanders a little along its length
    u = b.m("DIVIDE", h, I["Layer"])
    layer_id = b.m("FLOOR", u)
    rnd = b.node("ShaderNodeTexWhiteNoise", noise_dimensions="1D")
    b.put(rnd.inputs["W"], layer_id)
    rnd = rnd.outputs["Value"]
    flat = b.v("ADD", b.v("SUBTRACT", pos, b.v("SCALE", up, scale=h)), b.v("SCALE", up, scale=b.m("MULTIPLY", layer_id, 3.17)))
    wander = b.node("ShaderNodeTexNoise", noise_dimensions="3D")
    b.put(wander.inputs["Vector"], flat)
    wander.inputs["Scale"].default_value, wander.inputs["Detail"].default_value = 0.35, 3.0
    h_wall = b.m("ADD", b.m("MULTIPLY", b.bead(u), b.m("MULTIPLY_ADD", rnd, 0.35, 0.8)),
                 b.m("MULTIPLY", wander.outputs[0], 0.9))
    # fuzzy skin: the nozzle jitters sideways, so the wall is a fine random pebble and the layers disappear in it
    fz = b.node("ShaderNodeTexNoise", noise_dimensions="3D")
    b.put(fz.inputs["Vector"], pos)
    fz.inputs["Scale"].default_value, fz.inputs["Detail"].default_value, fz.inputs["Roughness"].default_value = 4.6, 2.0, 0.6
    fuzz = b.m("MULTIPLY", I["Fuzzy"], wall)
    h_wall = b.lerp(I["Fuzzy"], h_wall, b.m("ADD", b.m("MULTIPLY", fz.outputs[0], 2.3), b.m("MULTIPLY", b.bead(u), 0.25)))
    # a seam: where each layer starts and stops, a ragged line up the wall on the side it is put
    rel = b.v("SUBTRACT", pos, I["Centre"])
    sd = b.v("NORMALIZE", I["Seam Dir"])
    across = b.m("ABSOLUTE", b.v("DOT_PRODUCT", rel, b.v("CROSS_PRODUCT", up, sd)))
    jit = b.m("MULTIPLY_ADD", rnd, 0.5, 0.25)                # each layer's blob is a little wider or narrower
    seam = b.m("MULTIPLY", b.m("MULTIPLY", I["Seam"], wall),
               b.m("MULTIPLY", b.m("SUBTRACT", 1.0, b.smooth(across, 0.05, 0.5)),
                   b.m("MULTIPLY", b.smooth(b.v("DOT_PRODUCT", rel, sd), 0.0, 1.0), b.smooth(b.v("DOT_PRODUCT", nrm, sd), 0.25, 0.6))))
    h_wall = b.m("ADD", h_wall, b.m("MULTIPLY", seam, b.m("MULTIPLY", jit, 7.0)))
    # top fill and undersides: straight lines one extrusion wide
    t = b.m("DIVIDE", b.v("DOT_PRODUCT", pos, I["Top Dir"]), I["Line"])
    rnd_t = b.node("ShaderNodeTexWhiteNoise", noise_dimensions="1D")
    b.put(rnd_t.inputs["W"], b.m("FLOOR", t))
    h_top = b.m("MULTIPLY", b.bead(t), b.m("MULTIPLY_ADD", rnd_t.outputs["Value"], 0.4, 0.7))
    # wall loops round the edge of a top face: a wide Bevel node tells how near an edge is, the loops follow it
    ring = b.node("ShaderNodeBevel", samples=max(2, BEVEL_SAMPLES - 2))
    b.put(ring.inputs["Radius"], b.m("MULTIPLY", b.m("MULTIPLY", I["Loops"], I["Line"]), MM))
    lean = b.m("SUBTRACT", 1.0, b.v("DOT_PRODUCT", ring.outputs["Normal"], b.node("ShaderNodeNewGeometry").outputs["True Normal"]))
    near = b.m("MULTIPLY", b.smooth(lean, 0.0005, 0.004), b.smooth(I["Loops"], 0.0, 0.5))
    reach_in = b.m("SUBTRACT", 1.0, b.m("DIVIDE", b.m("ARCCOSINE", b.m("SUBTRACT", 1.0, lean), clamp=True), 0.7854), clamp=True)
    h_top = b.lerp(near, h_top, b.m("MULTIPLY", b.bead(b.m("MULTIPLY", reach_in, I["Loops"])), 0.9))
    # bed face: a textured PEI plate leaves a pebbled, slightly sparkling skin; a smooth plate a glossy flat one
    # in which the first layer's lines can just be seen
    peb = b.node("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="SMOOTH_F1")
    b.put(peb.inputs["Vector"], pos)
    peb.inputs["Scale"].default_value, peb.inputs["Smoothness"].default_value = 6.0, 0.45
    fine = b.node("ShaderNodeTexNoise", noise_dimensions="3D")
    b.put(fine.inputs["Vector"], pos)
    fine.inputs["Scale"].default_value, fine.inputs["Detail"].default_value = 22.0, 3.0
    pebbles = b.m("ADD", b.m("MULTIPLY", peb.outputs["Distance"], -1.6), b.m("MULTIPLY", fine.outputs[0], 0.5))
    grain_h = b.lerp(I["Plate"], pebbles, b.m("MULTIPLY", h_top, 0.12))
    height = b.m("ADD", b.m("ADD", b.m("MULTIPLY", wall, b.m("MULTIPLY", h_wall, 0.17)),       # mm deep: more than a real groove, a bump map shades too softly
                            b.m("MULTIPLY", top, b.m("MULTIPLY", h_top, 0.085))),
                 b.m("ADD", b.m("MULTIPLY", under, b.m("MULTIPLY", h_top, 0.12)),
                     b.m("MULTIPLY", on_bed, b.m("MULTIPLY", grain_h, 0.16))))
    seen_all = b.m("MAXIMUM", seen, b.m("MAXIMUM", on_bed, fuzz))   # plate grain and fuzz are coarser than a layer: keep them longer

    bevel = b.node("ShaderNodeBevel", samples=BEVEL_SAMPLES)
    b.put(bevel.inputs["Radius"], b.m("MULTIPLY", I["Edge"], MM))
    bump = b.node("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    b.put(bump.inputs["Distance"], b.m("MULTIPLY", b.m("MULTIPLY", I["Depth"], MM), seen_all))
    b.put(bump.inputs["Height"], height)
    b.put(bump.inputs["Normal"], bevel.outputs["Normal"])

    # the grooves run round the part on walls, along the fill lines on top
    groove = b.vmix(b.m("ADD", top, down, clamp=True), b.v("CROSS_PRODUCT", up, nrm), b.v("CROSS_PRODUCT", up, I["Top Dir"]))
    tang = b.node("ShaderNodeVectorTransform", vector_type="VECTOR", convert_from="OBJECT", convert_to="WORLD")
    b.put(tang.inputs[0], groove)
    unseen = b.m("SUBTRACT", 1.0, seen)

    p = b.node("ShaderNodeBsdfPrincipled")
    tint = b.m("MULTIPLY_ADD", b.m("SUBTRACT", rnd, 0.5), b.m("MULTIPLY", wall, 0.07), 1.0)   # layer to layer shade
    b.put(p.inputs["Base Color"], b.v("SCALE", I["Color"], scale=tint))
    rough = b.m("ADD", I["Roughness"], b.m("ADD", b.m("MULTIPLY", unseen, 0.10),
                b.m("ADD", b.m("MULTIPLY", on_bed, b.lerp(I["Plate"], 0.10, -0.44)), b.m("ADD", b.m("ADD", b.m("MULTIPLY", under, 0.2), b.m("MULTIPLY", fuzz, 0.18)),
                    b.m("MULTIPLY", b.m("SUBTRACT", rnd, 0.5), 0.06)))), clamp=True)
    b.put(p.inputs["Roughness"], rough)
    b.put(p.inputs["Metallic"], I["Metallic"])
    b.put(p.inputs["Normal"], bump.outputs["Normal"])
    b.put(p.inputs["Coat Normal"], bump.outputs["Normal"])
    b.put(p.inputs["Anisotropic"], b.m("MULTIPLY", b.m("MULTIPLY", I["Anisotropy"], b.m("MULTIPLY_ADD", unseen, 0.75, 0.25)),
                                       b.m("SUBTRACT", 1.0, fuzz)))
    b.put(p.inputs["Tangent"], b.v("NORMALIZE", tang.outputs[0]))
    b.put(p.inputs["Coat Weight"], b.lerp(on_bed, I["Coat"], b.m("MULTIPLY", I["Plate"], 0.7)))
    p.inputs["Coat Roughness"].default_value = 0.18
    b.put(p.inputs["Specular IOR Level"], I["Specular"])
    b.put(p.inputs["Sheen Weight"], I["Sheen"])
    p.inputs["Sheen Roughness"].default_value = 0.5
    b.put(p.inputs["Subsurface Weight"], I["Subsurface"])
    p.inputs["Subsurface Radius"].default_value = (1.0, 1.0, 1.0)
    p.inputs["Subsurface Scale"].default_value = 0.6 * MM
    g.links.new(p.outputs[0], out.inputs["BSDF"])
    return g


def fdm(name, spec, up=(0, 0, 1), bed=0.0, layer=0.2, line=0.42, fallback=(0.7, 0.7, 0.7), depth=1.0,
        plate="textured", fuzzy=False, loops=2, seam=None, centre=(0, 0, 0)):
    """A printed-plastic material for one part. up, bed and centre are in the part's own frame, mm.
    plate: "textured" (PEI) or "smooth"; fuzzy: fuzzy skin on the walls; loops: wall loops shown round top faces;
    seam: None, or the side the seam is on as a vector (it is made square to up)."""
    fin, col = filament(spec, fallback)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    gn = nt.nodes.new("ShaderNodeGroup")
    gn.node_tree = fdm_group()
    gn.name = "FDM"
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(gn.outputs[0], out.inputs["Surface"])
    ux, uy, uz = up
    ref = (1.0, 0.0, 0.0) if abs(ux) < 0.9 else (0.0, 1.0, 0.0)
    a = (uy * ref[2] - uz * ref[1], uz * ref[0] - ux * ref[2], ux * ref[1] - uy * ref[0])
    n = sum(c * c for c in a) ** 0.5
    a = tuple(c / n for c in a)
    c = (uy * a[2] - uz * a[1], uz * a[0] - ux * a[2], ux * a[1] - uy * a[0])
    top = tuple((a[i] + c[i]) * 0.7071 for i in range(3))            # fill lines at 45 degrees
    vals = dict(Color=col, Up=up, Layer=layer, Line=line, Bed=bed, Roughness=fin["rough"], Coat=fin["coat"],
                Anisotropy=fin["aniso"], Subsurface=fin["sss"], Metallic=fin["metal"], Sheen=fin["sheen"],
                Depth=fin["depth"] * depth, Specular=fin.get("spec", 0.5))
    vals["Top Dir"] = top
    vals.update(Plate=0.0 if plate == "textured" else 1.0, Fuzzy=1.0 if fuzzy else 0.0, Loops=float(loops or 0),
                Seam=1.0 if seam else 0.0, Centre=tuple(centre))
    if seam:
        k = sum(seam[i] * up[i] for i in range(3))
        vals["Seam Dir"] = tuple(seam[i] - k * up[i] for i in range(3))
    if fuzzy:
        vals["Depth"] *= 1.5
    for k, v in vals.items():
        gn.inputs[k].default_value = v
    gn["depth0"], gn["layer0"], gn["line0"] = vals["Depth"], layer, line
    m.diffuse_color = col
    return m


def _principled(name, colour, rough, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = colour
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    m.diffuse_color = colour
    return m, p, B(m.node_tree)


def _edge(b, p, radius_mm, bump=None):
    bev = b.node("ShaderNodeBevel", samples=BEVEL_SAMPLES)
    bev.inputs["Radius"].default_value = radius_mm * MM
    if bump is None:
        b.put(p.inputs["Normal"], bev.outputs["Normal"])
    else:
        b.put(bump.inputs["Normal"], bev.outputs["Normal"])
        b.put(p.inputs["Normal"], bump.outputs["Normal"])


def other(kind, name, colour=(0.7, 0.7, 0.7)):
    """Materials for what is not printed: screws, blades, stone, rubber, wood, plain paint."""
    col = linear(colour)
    if kind.startswith("plain:"):                # plain:#b08d57, a painted thing in a colour of your own
        kind, col = "plain", linear(kind[6:])
    if kind == "pei_plate":                      # a printer's textured PEI build plate: gold, pebbled, a soft sheen
        m, p, b = _principled(name, linear("#6e5627"), 0.48, 0.55)
        peb = b.node("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="SMOOTH_F1")
        b.put(peb.inputs["Vector"], b.v("SCALE", b.node("ShaderNodeNewGeometry").outputs["Position"], scale=1.0 / MM))
        peb.inputs["Scale"].default_value, peb.inputs["Smoothness"].default_value = 6.0, 0.45
        bump = b.node("ShaderNodeBump")
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 1.0, 0.12 * MM
        b.put(bump.inputs["Height"], b.m("MULTIPLY", peb.outputs["Distance"], -1.0))
        b.put(p.inputs["Normal"], bump.outputs["Normal"])
        b.put(p.inputs["Roughness"], b.m("MULTIPLY_ADD", peb.outputs["Distance"], 0.5, 0.36))
    elif kind == "steel_black":                    # black oxide screws
        m, p, b = _principled(name, linear("#1b1b1d"), 0.38, 1.0)
        _edge(b, p, 0.12)
    elif kind in ("steel", "steel_zinc"):
        m, p, b = _principled(name, linear("#c9cbcc"), 0.28, 1.0)
        _edge(b, p, 0.12)
    elif kind == "steel_brushed":                # a blade: fine scratches across it
        m, p, b = _principled(name, linear("#d2d4d6"), 0.24, 1.0)
        p.inputs["Anisotropic"].default_value = 0.75
        tan = b.node("ShaderNodeVectorTransform", vector_type="VECTOR", convert_from="OBJECT", convert_to="WORLD")
        tan.inputs[0].default_value = (0.0, 1.0, 0.0)       # the grind runs from spine to edge; blades lie along y
        b.put(p.inputs["Tangent"], tan.outputs[0])
        n = b.node("ShaderNodeTexNoise", noise_dimensions="3D")
        b.put(n.inputs["Vector"], b.v("MULTIPLY", b.node("ShaderNodeTexCoord").outputs["Object"], (60.0, 4000.0, 4000.0)))
        n.inputs["Scale"].default_value = 1.0
        b.put(p.inputs["Roughness"], b.m("MULTIPLY_ADD", n.outputs[0], 0.14, 0.17))
        _edge(b, p, 0.08)
    elif kind == "stone":                        # a whetstone: fine even grit, a little soaked in
        m, p, b = _principled(name, col, 0.9)
        n = b.node("ShaderNodeTexNoise", noise_dimensions="3D")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 9000.0, 3.0
        blot = b.node("ShaderNodeTexNoise", noise_dimensions="3D")
        blot.inputs["Scale"].default_value, blot.inputs["Detail"].default_value = 60.0, 5.0
        b.put(p.inputs["Base Color"], b.v("SCALE", col, scale=b.m("MULTIPLY_ADD", blot.outputs[0], 0.25, 0.86)))
        bump = b.node("ShaderNodeBump")
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 0.6, 0.00004
        b.put(bump.inputs["Height"], n.outputs[0])
        _edge(b, p, 0.6, bump)
    elif kind == "brass":                        # heat-set inserts
        m, p, b = _principled(name, linear("#c9a24a"), 0.3, 1.0)
        _edge(b, p, 0.08)
    elif kind == "glass_black":                  # a screen that is off
        m, p, b = _principled(name, linear("#050506"), 0.04)
        p.inputs["Coat Weight"].default_value = 1.0
        p.inputs["Coat Roughness"].default_value = 0.02
    elif kind == "rubber":
        m, p, b = _principled(name, linear("#1a1a1a"), 0.75)
        _edge(b, p, 0.3)
    elif kind == "handle":                       # a moulded black handle
        m, p, b = _principled(name, linear("#19191b"), 0.5)
        p.inputs["Coat Weight"].default_value = 0.2
        _edge(b, p, 0.8)
    else:
        m, p, b = _principled(name, col, 0.55)
        _edge(b, p, 0.2)
    return m


def paper(name, colour):
    """The studio sweep: matte, a touch of grain."""
    m, p, b = _principled(name, linear(colour), 0.82)
    p.inputs["Specular IOR Level"].default_value = 0.25
    return m
