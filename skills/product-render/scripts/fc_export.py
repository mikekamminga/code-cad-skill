"""Step 1 (run by freecadcmd, through render.py): write the assembly for rendering.

Every part becomes a mesh. scene.json says what each part is made of, which way its
layers lie, where it sits in the exploded view and in which assembly step it goes on.
The project is a code-cad project (model.py); an optional presentation.py beside it
chooses filaments, shots and motion.
"""
import importlib
import json
import math
import os
import re
import sys

HERE = os.environ["RENDER_PROJECT"]
OUT = os.environ["RENDER_OUT"]
sys.path.insert(0, HERE)
sys.path.append(os.path.dirname(os.path.abspath(__file__)))     # standins.py, for presentation.py
import MeshPart  # noqa: E402
import model  # noqa: E402
from cadkit import params  # noqa: E402

UP = {"-z": (0, 0, 1), "+z": (0, 0, -1), "-y": (0, 1, 0), "+y": (0, -1, 0), "-x": (1, 0, 0), "+x": (-1, 0, 0)}
AXES = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0), "+z": (0, 0, 1), "-z": (0, 0, -1)}


def base_name(name):
    return re.sub(r"_\d+$", "", name)


def unit(v):
    n = math.sqrt(sum(c * c for c in v)) or 1.0
    return [c / n for c in v]


def spread(shapes, moves, order, tries=60):
    """Lengthen the moves of an exploded view until no moved part shares space with another.

    shapes {name: shape}, moves {name: (dx, dy, dz)}, order: names, first assembled first. Parts with the same
    move travel as one group. A group is pushed further along its own move, a step at a time, until it is clear
    of every group placed before it. Returns (moves, lengthened names, names still clashing)."""
    import FreeCAD
    groups, keys = {}, []
    for name in order:
        key = tuple(round(c, 2) for c in moves[name])
        if key not in groups:
            groups[key] = []
            keys.append(key)
        groups[key].append(name)
    placed, out, longer, stuck = [], dict(moves), [], []
    for key in keys:
        names = groups[key]
        v = FreeCAD.Vector(*key)
        if v.Length < 1e-6:
            placed += [shapes[n] for n in names]
            continue
        u = FreeCAD.Vector(v)
        u.normalize()
        inc = max(4.0, 0.12 * v.Length)
        for k in range(tries + 1):
            w = v + u * (inc * k)
            now = []
            for n in names:
                c = shapes[n].copy()
                c.translate(w)
                now.append(c)
            clash = False
            for c in now:
                for q in placed:
                    if c.BoundBox.intersect(q.BoundBox) and c.common(q).Volume > 1.0:
                        clash = True
                        break
                if clash:
                    break
            if not clash:
                break
        placed += now
        if k:
            (stuck if clash else longer).extend(names)
        for n in names:
            out[n] = (w.x, w.y, w.z)
    return out, longer, stuck


def main():
    os.makedirs(OUT, exist_ok=True)
    try:
        pres = importlib.import_module("presentation")
    except ImportError:
        pres = None
    get = lambda k, d: getattr(pres, k, d) if pres else d  # noqa: E731
    L = model.layout(params.overrides(model.DEFAULTS))
    P, S, H = model.printed(L), model.stand_ins(L), model.hardware(L)
    if pres and hasattr(pres, "STAND_INS"):     # better-looking stand-ins for the pictures: {name: shape}
        new = pres.STAND_INS(L)
        S = {k: v for k, v in S.items() if not any(base_name(n) == k for n in new)}
        S.update(new)
    shapes = dict(P, **S, **H)
    skip = set(get("SKIP", ["counter"]))
    kinds = get("KINDS", {})                    # stand-ins: what they are made of
    filament = get("FILAMENT", {})              # printed part -> "preset" or "preset:colour"
    looks = get("PRINT_LOOK", {})               # part or "*" -> dict(layer=, line=, plate=, fuzzy=, loops=, seam=)
    up_of = get("PRINT_UP", None)               # f(L) -> {part: vector}: parts that are drawn tilted
    ups = up_of(L) if up_of else {}

    steps = model.steps(L)
    step_of, away = {}, {}
    for i, st in enumerate(steps):
        d = st.along
        d = AXES[d] if isinstance(d, str) else (tuple(d) if d is not None else (0, 0, -1))
        for name in shapes:
            if (name in st.add or base_name(name) in st.add) and name not in step_of:
                step_of[name] = i
                away[name] = [-c for c in unit(d)]
    explode = get("EXPLODE", {})                # part -> (dx, dy, dz) mm, overrides the default; or f(L)
    explode = explode(L) if callable(explode) else explode
    gap = get("EXPLODE_GAP", None)               # mm between one assembly step and the next; default from the size

    parts = []
    for name, shape in shapes.items():
        b = base_name(name)
        if b in skip or name in skip:
            continue
        mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.02, AngularDeflection=0.12, Relative=False)
        path = os.path.join(OUT, name + ".stl")
        mesh.write(path)
        bb = shape.BoundBox
        row = dict(name=name, base=b, file=os.path.basename(path), step=step_of.get(name, 0),
                   centre=[bb.Center.x, bb.Center.y, bb.Center.z],
                   box=[bb.XMin, bb.YMin, bb.ZMin, bb.XMax, bb.YMax, bb.ZMax],
                   colour=list(model.COLOURS.get(b, (0.7, 0.7, 0.7))))
        if name in P:
            pr = model.PRINT[b]
            up = unit(ups.get(b, UP[pr["bed_face"]]))
            hs = [v.Point.x * up[0] + v.Point.y * up[1] + v.Point.z * up[2] for v in shape.Vertexes]
            look = {k: pr[k] for k in ("layer", "line", "plate", "fuzzy", "loops", "seam") if k in pr}
            look.update(looks.get("*", {}))
            look.update(looks.get(b, {}))
            if isinstance(look.get("seam"), str):                    # "+x", "-y": a side of the part as assembled
                look["seam"] = [-c for c in UP[look["seam"]]]
            row.update(kind="print", up=up, bed=min(hs), filament=filament.get(b, filament.get("*", "pla")),
                       material=pr.get("material", "PLA"), look=look)
        elif name in H:
            row.update(kind=kinds.get(name, kinds.get(b, "brass" if "insert" in b else "steel_black")))
        else:
            row.update(kind=kinds.get(name, kinds.get(b, "plain")))
        if b in explode or name in explode:
            row["explode"] = list(explode.get(name, explode.get(b)))
        else:
            row["explode"] = None
            row["away"] = away.get(name, [0, 0, 1])
        parts.append(row)

    used = sorted({p["step"] for p in parts})               # steps that put nothing in the picture drop out
    for p in parts:
        p["step"] = used.index(p["step"])
    if gap is None:
        lo = [min(p["box"][i] for p in parts) for i in range(3)]
        hi = [max(p["box"][i + 3] for p in parts) for i in range(3)]
        gap = 0.3 * max(h - l for h, l in zip(hi, lo))
    for p in parts:                                         # what goes on later moves further: the first step stays put
        a = p.pop("away", None)
        if p["explode"] is None:
            p["explode"] = [c * float(gap) * p["step"] for c in a]
    if get("EXPLODE_CLEAR", True):                          # no part may land inside another
        order = [p["name"] for p in sorted(parts, key=lambda p: p["step"])]
        moves, longer, stuck = spread(shapes, {p["name"]: p["explode"] for p in parts}, order)
        for p in parts:
            p["explode"] = [round(c, 3) for c in moves[p["name"]]]
        if longer:
            print("NOTE: exploded view: moved further out to clear other parts: " + ", ".join(sorted(longer)))
        if stuck:
            print("NOTE: exploded view: STILL OVERLAPPING, give these an EXPLODE of their own: " + ", ".join(sorted(stuck)))
    steps = [steps[i] for i in used]
    bb = None
    for n, s in P.items():
        bb = s.BoundBox if bb is None else bb.united(s.BoundBox)
    scene = dict(title=model.TITLE, parts=parts,
                 centre=[bb.Center.x, bb.Center.y, bb.Center.z], size=[bb.XLength, bb.YLength, bb.ZLength],
                 # the studio floor lies under everything shown, a base plate or stand included
                 floor=float(get("FLOOR", min([bb.ZMin] + [shapes[p["name"]].BoundBox.ZMin for p in parts]))),
                 exposure=float(get("EXPOSURE", 0.0)),
                 steps=[dict(title=s.title, text=s.text, add=list(s.add)) for s in steps],
                 shots=get("SHOTS", []), colourways=get("COLOURWAYS", {}), labels=get("LABELS", {}),
                 motion=(pres.MOTION(L) if pres and hasattr(pres, "MOTION") else None),
                 film=get("FILM", None), films=get("FILMS", None), props=get("PROPS", []), set=get("SET", None), finish=get("FINISH", None), backdrop=get("BACKDROP", None), layer=float(get("LAYER", 0.2)), line=float(get("LINE", 0.42)))
    with open(os.path.join(OUT, "scene.json"), "w") as fh:
        json.dump(scene, fh, indent=1)
    print("EXPORT: %d parts -> %s" % (len(parts), OUT))


main()
