"""Pictures without a window (matplotlib inside freecadcmd), and files.

The pictures are for LOOKING AT. A build that passes its checks can still be
wrong in a way only a picture shows (a post through a button, a window in
the wrong wall). After every build that changed a shape: open the pictures.

    panel = (title, items, elevation, azimuth)
    item  = (shape, (r, g, b))          a solid in one colour
          | ("tris", triangles, rgbs)   ready triangles with a colour each
"""

import math
import os

import numpy as np
import MeshPart

from . import shapes as sh
from .checks import mesh_tris, base_name

GREY = (0.62, 0.63, 0.66)
PROBLEM = (0.90, 0.16, 0.13)     # needs support
BRIDGE = (0.98, 0.66, 0.10)      # flat ceiling: a bridge
BED = (0.25, 0.55, 0.85)         # lies on the bed


def triangles(shape, max_edge=6.0, lin=0.2):
    """Triangles of a shape, none with an edge longer than max_edge (long
    triangles are drawn in the wrong order by matplotlib)."""
    tri = mesh_tris(shape, lin, 0.45)
    for _ in range(12):
        if not len(tri):
            break
        edges = np.linalg.norm(tri - np.roll(tri, -1, axis=1), axis=2)
        big = edges.max(axis=1) > max_edge
        if not big.any():
            break
        t, i = tri[big], edges.argmax(axis=1)[big]
        n = np.arange(len(t))
        a, b, c = t[n, i], t[n, (i + 1) % 3], t[n, (i + 2) % 3]
        m = (a + b) / 2
        tri = np.concatenate([tri[~big], np.stack([a, m, c], axis=1), np.stack([m, b, c], axis=1)])
    return tri


def _shaded(tri, colour):
    light = np.array([0.35, -0.45, 0.82])
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    shade = 0.42 + 0.58 * np.abs(n @ light)
    colour = np.asarray(colour, dtype=float)
    base = colour[None, :] if colour.ndim == 1 else colour
    return base * shade[:, None]


def picture(panels, path, cols=2, size=(6.4, 5.6), dpi=110, note=None, plain_axes=False):
    """Write one PNG with a panel per view. panels: [(title, items, elevation,
    azimuth)]. note: text for the second title line in place of the size of
    everything drawn. plain_axes: draw the axis mark in dark grey (where red
    already means something)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    cols = min(cols, len(panels))
    rows = (len(panels) + cols - 1) // cols
    fig = plt.figure(figsize=(size[0] * cols, size[1] * rows), dpi=dpi)
    for i, (title, items, elev, azim) in enumerate(panels):
        e, a = math.radians(elev), math.radians(azim)
        eye = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
        tris, rgbs = [], []
        for item in items:
            if isinstance(item[0], str):
                tri, colour = item[1], np.asarray(item[2], dtype=float)
            else:
                tri, colour = triangles(item[0]), np.asarray(item[1], dtype=float)
            if not len(tri):
                continue
            # only what faces the eye: halves the work and stops far faces
            # showing through near ones
            n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            front = n @ eye > 0
            tri = tri[front]
            if colour.ndim == 2:
                colour = colour[front]
            if not len(tri):
                continue
            tris.append(tri)
            rgbs.append(_shaded(tri, colour))
        if not tris:
            continue
        tri, rgb = np.concatenate(tris), np.clip(np.concatenate(rgbs), 0, 1)
        ax = fig.add_subplot(rows, cols, i + 1, projection="3d")
        ax.add_collection3d(Poly3DCollection(tri, facecolors=rgb, edgecolors=rgb, linewidths=0.4))
        pts = tri.reshape(-1, 3)
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
        ax.set_box_aspect(hi - lo + 1e-6)
        ax.view_init(elev=elev, azim=azim)
        ax.set_axis_off()
        # which way is which, and how big: x red, y green, z blue, each 10 mm
        # long (or a fifth of the thing if it is small), at the low corner
        arm = min(10.0, max(hi - lo) / 5.0)
        for k, (c, lab) in enumerate((("#d62728", "x"), ("#2ca02c", "y"), ("#1f77b4", "z"))):
            c = "#333333" if plain_axes else c
            end = lo.copy()
            end[k] += arm
            ax.plot([lo[0], end[0]], [lo[1], end[1]], [lo[2], end[2]], color=c, lw=2.2, zorder=10)
            ax.text(end[0], end[1], end[2], lab, color=c, fontsize=9, zorder=11)
        size = hi - lo
        second = note if note else "%.0f x %.0f x %.0f mm" % (size[0], size[1], size[2])
        ax.set_title("%s\n%s; axes %.0f mm long" % (title, second, arm), fontsize=11)
    fig.tight_layout()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    return path


def coloured(shapes, colours, skip=(), context=()):
    """[(shape, colour)] from {name: shape}; a colour is found by the longest
    key of `colours` the name starts with. Names starting with an entry of
    `context` (a wall, the thing carried) are drawn pale, so the design
    stands out."""
    out = []
    for name, s in shapes.items():
        if any(name.startswith(k) for k in skip):
            continue
        keys = [k for k in colours if name.startswith(k)]
        c = colours[max(keys, key=len)] if keys else GREY
        if any(name.startswith(k) for k in context):
            c = tuple(0.25 * v + 0.72 for v in c[:3])
        out.append((s, c))
    return out


def cut_open(shapes, axis="x", at=0.0, keep="-"):
    """{name: shape} with one half cut away, for a look inside. keep='-'
    keeps the side below `at` on that axis."""
    big = 4000.0
    lo = at if keep == "-" else at - big
    box = dict(x=sh.box(lo, -big / 2, -big / 2, big, big, big),
               y=sh.box(-big / 2, lo, -big / 2, big, big, big),
               z=sh.box(-big / 2, -big / 2, lo, big, big, big))[axis]
    out = {}
    for name, s in shapes.items():
        rest = s.cut(box)
        if rest.Volume > 1e-6:
            out[name] = rest
    return out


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


def exploded(shapes, steps, gap=30.0):
    """{name: shape} with every assembly step's parts drawn back against the
    direction they go on in; later steps further out, and further still
    where a part would otherwise land inside another. Made from the same
    Step list as the checks."""
    from .checks import direction
    out, placed = {}, set()
    offset, moves, order = {}, {}, []
    for n, step in enumerate(steps):
        d = direction(step.along) if step.along is not None else direction("-z")
        key = (round(d.x, 3), round(d.y, 3), round(d.z, 3))
        offset[key] = offset.get(key, 0.0) + gap
        for name, s in shapes.items():
            if name in placed or not (name in step.add or base_name(name) in step.add):
                continue
            placed.add(name)
            order.append(name)
            moves[name] = (-d.x * offset[key], -d.y * offset[key], -d.z * offset[key]) if n else (0.0, 0.0, 0.0)
    for name in shapes:
        if name not in moves:
            order.insert(0, name)
            moves[name] = (0.0, 0.0, 0.0)
    moves, _, stuck = spread(shapes, moves, order)
    if stuck:
        print("NOTE: exploded view: still overlapping: " + ", ".join(sorted(stuck)))
    for name, s in shapes.items():
        out[name] = sh.moved(s, *moves[name]) if any(abs(c) > 1e-9 for c in moves[name]) else s
    return out


def print_item(shape_on_bed, overhang_deg=45.0, colour=GREY):
    """A part as it lies on the bed with its printing problems painted on:
    red needs support, amber is a flat ceiling (a bridge), blue lies on the
    bed. Returns an item for picture()."""
    tri = triangles(shape_on_bed, max_edge=4.0, lin=0.12)
    if not len(tri):
        return ("tris", tri, np.zeros((0, 3)))
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
    zmin = tri[:, :, 2].min(axis=1)
    rgb = np.tile(np.asarray(colour, dtype=float), (len(tri), 1))
    limit = -math.sin(math.radians(overhang_deg + 1.0))
    down = (n[:, 2] < limit) & (zmin > 0.05)
    flat = (n[:, 2] < -0.999) & (zmin > 0.05)
    rgb[down] = PROBLEM
    rgb[flat] = BRIDGE
    rgb[tri[:, :, 2].max(axis=1) < 0.05] = BED
    return ("tris", tri, rgb)


def standard_views(shapes, colours, path, title="", steps=None, cut_axis="x", cut_at=0.0,
                   printed=None, context=()):
    """The pictures every build makes: front and rear, cut open, exploded.
    printed: names of the printed parts; the title then gives their size and
    not that of everything drawn. context: names drawn pale (see coloured).
    cut_axis, cut_at: the plane of the cut-open view; pick one that goes
    through what matters."""
    items = coloured(shapes, colours, context=context)
    note = None
    if printed:
        own = [s for n, s in shapes.items() if base_name(n) in printed or n in printed]
        if own:
            note = "printed parts %.0f x %.0f x %.0f mm" % sh.size(sh.fuse_all(own))
    panels = [
        ((title + " " if title else "") + "from the front, above", items, 24, -60),
        ("from the rear", items, 24, 120),
        ("cut open on %s = %g" % (cut_axis, cut_at),
         coloured(cut_open(shapes, cut_axis, cut_at), colours, context=context), 14,
         {"x": -8, "y": -82, "z": -60}[cut_axis]),
    ]
    if steps:
        panels.append(("exploded, in assembly order",
                       coloured(exploded(shapes, steps), colours, context=context), 16, -60))
    else:
        panels.append(("from below", items, -35, -60))
    return picture(panels, path, note=note)


def print_views(parts, print_table, process, path, cols=4):
    """One panel per printed part as it lies on the bed, seen from below at
    an angle so the faces that matter show. Red: needs support. Amber:
    bridge. Blue: on the bed."""
    panels, seen = [], set()
    for name, shape in parts.items():
        key = base_name(name)
        if key in seen or key not in print_table:
            continue
        seen.add(key)
        lying = sh.on_bed(shape, print_table[key].get("bed_face"))
        item = [print_item(lying, process["overhang_deg"])]
        panels.append(("%s as printed, from above" % key, item, 32, -55))
        panels.append(("%s as printed, from below" % key, item, -32, -55))
    return picture(panels, path, cols=cols, size=(4.6, 4.2), plain_axes=True)


# --- files ---------------------------------------------------------------------
def export_part(shape, out_dir, name, bed_face=None, lin=0.05):
    """STEP as assembled (for other CAD), STL as it lies on the bed (for the
    slicer: it opens the right way up). Returns the STL path."""
    os.makedirs(out_dir, exist_ok=True)
    shape.exportStep(os.path.join(out_dir, name + ".step"))
    stl = os.path.join(out_dir, name + ".stl")
    MeshPart.meshFromShape(Shape=sh.on_bed(shape, bed_face), LinearDeflection=lin,
                           AngularDeflection=0.35).write(stl)
    return stl


def save_fcstd(shapes, path, doc_name="model"):
    """A plain FreeCAD document with every shape, saved and closed."""
    import FreeCAD as App
    doc = App.newDocument(doc_name)
    for name, shape in shapes.items():
        doc.addObject("Part::Feature", name).Shape = shape
    doc.recompute()
    doc.saveAs(path)
    App.closeDocument(doc.Name)
    return path
