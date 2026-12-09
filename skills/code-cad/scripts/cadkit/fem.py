"""Load cases: push on a part in a simulation and see how far it moves.

A part that carries something gets a Load in model.py's loads(): where it is held, where it is
pushed, how hard, and how far it may move. The build meshes the part, solves it with CalculiX (both
come with FreeCAD) and reports:

    S330  how far it moves at that force, against max_move
    S331  the stress, against the material's strength along the lines over a safety factor
    S332  the pull across the layers, against the (much lower) strength between layers
    S333  the force at which the first of those limits is reached
    S334  what each stiffener is worth: the same case without it
    S335  a push test on the printed part, against the simulation

What the numbers are, and are not. The simulation is linear and takes the part as one even material.
A printed part is a skin of solid walls round sparse infill, so its stiffness is brought down, and its
stress up, by a factor worked out from walls= and infill= in PRINT (printed()). That factor is an
estimate on the safe side; a push test (measured=) replaces it with what this printer made. The
simulation does not see buckling, creep, heat, fatigue or a bad layer. Peak stress at a sharp inside
corner grows as the mesh gets finer, so the limit is judged on the stress that 0.2 % of the part
exceeds, and the peak is reported with its place, as somewhere to look.
"""

import math
import os
import time

from .process import MATERIALS
from . import shapes as sh
from .checks import base_name

POISSON = 0.36
AXES = {"x": 0, "y": 1, "z": 2}


class Load:
    """One load case on one printed part.

    part       name in printed()
    what       a few words: "stone pushed sideways"
    hold       where it is fixed: side("-z"), box(...), near(...), or a list of them
    push       where the force acts, the same way
    force      (x, y, z) in newtons, as assembled
    max_move   mm the part may move anywhere at that force
    safety     strength is divided by this (3 covers print quality and time under load)
    measured   (newtons, mm) from a push test on the printed part, same hold and direction
    """

    def __init__(self, part, what, hold, push, force, max_move, safety=3.0, measured=None):
        self.part, self.what, self.hold, self.push = part, what, hold, push
        self.force, self.max_move, self.safety, self.measured = tuple(force), float(max_move), safety, measured

    @property
    def newtons(self):
        return math.sqrt(sum(f * f for f in self.force))


# --- choosing faces ----------------------------------------------------------------------------
def side(face):
    """The flat faces at one end of the part: "-z" is its underside, "+x" its far end in x."""
    axis, top = AXES[face[1]], face[0] == "+"

    def pick(f, shape):
        b, s = f.BoundBox, shape.BoundBox
        lo, hi = (b.XMin, b.YMin, b.ZMin)[axis], (b.XMax, b.YMax, b.ZMax)[axis]
        end = ((s.XMax, s.YMax, s.ZMax) if top else (s.XMin, s.YMin, s.ZMin))[axis]
        return abs(lo - end) < 0.02 and abs(hi - end) < 0.02
    return pick


def box(x0, y0, z0, x1, y1, z1):
    """Every face that lies wholly inside this box (as assembled)."""
    def pick(f, shape):
        b = f.BoundBox
        return (x0 - 0.01 <= b.XMin and b.XMax <= x1 + 0.01 and y0 - 0.01 <= b.YMin and b.YMax <= y1 + 0.01
                and z0 - 0.01 <= b.ZMin and b.ZMax <= z1 + 0.01)
    return pick


def near(point, r):
    """Every face that lies wholly within r of a point: the wall of a hole, a small pad."""
    def pick(f, shape):
        b = f.BoundBox
        return all(math.dist(point, (x, y, z)) <= r for x in (b.XMin, b.XMax) for y in (b.YMin, b.YMax)
                   for z in (b.ZMin, b.ZMax))
    return pick


def _faces(shape, pick):
    picks = pick if isinstance(pick, (list, tuple)) else [pick]
    return tuple("Face%d" % (i + 1) for i, f in enumerate(shape.Faces) if any(p(f, shape) for p in picks))


# --- a printed part is not solid ---------------------------------------------------------------
def printed(shape, row, process):
    """(stiffness factor, stress factor, words) for a part printed with the walls and infill of its PRINT
    row. The skin (walls x line width, all round) counts in full; the infill inside counts by its density
    squared for stiffness, the way open lattices behave (Gibson and Ashby), and by its density for
    carrying load. Mixing the two by volume ignores that the skin sits where bending needs it, so the
    result is on the safe side."""
    walls, infill = row.get("walls"), row.get("infill")
    guessed = walls is None or infill is None
    walls, rho = float(walls or 2), float(15.0 if infill is None else infill) / 100.0
    skin = min(1.0, shape.Area * walls * float(process["line"]) / shape.Volume)
    stiff = skin + (1.0 - skin) * rho ** 2
    carry = skin + (1.0 - skin) * rho
    words = "%g walls, %g %% infill%s: %.0f %% as stiff as solid" % (
        walls, 100 * rho, " (not in PRINT, assumed)" if guessed else "", 100 * stiff)
    return stiff, 1.0 / carry, words


# --- the solver --------------------------------------------------------------------------------
def available():
    """None if a simulation can run here, or the reason it cannot."""
    if os.environ.get("NO_FEM"):
        return "NO_FEM is set"
    try:
        import ObjectsFem                                   # noqa: F401
        from femmesh.gmshtools import GmshTools             # noqa: F401
        from femtools import ccxtools                       # noqa: F401
    except Exception as e:
        return "FreeCAD's FEM workbench did not load (%s)" % e
    return None


def solve(shape, hold, push, force, modulus, size=None):
    """Solve one case. Returns dict(move, at, stress, stress_typ, peak_at, pull, nodes, seconds); the
    stresses are for the even material the solver sees. `pull` is the largest tension on each axis."""
    import FreeCAD as App
    import ObjectsFem
    from femmesh.gmshtools import GmshTools
    from femtools import ccxtools
    t0 = time.time()
    held, pushed = _faces(shape, hold), _faces(shape, push)
    if not held or not pushed:
        raise ValueError("no face matches %s" % ("hold" if not held else "push"))
    if set(held) & set(pushed):
        raise ValueError("hold and push choose the same face")
    doc = App.newDocument("cadkit_fem")
    was = {}
    for kind in ("Msg", "Log", "Wrn"):                      # the mesher and solver narrate every step
        for obs in ("Console", "Log"):
            try:
                on = App.Console.GetStatus(obs, kind)
                if isinstance(on, bool):
                    was[(obs, kind)] = on
                    App.Console.SetStatus(obs, kind, False)
            except Exception:
                pass
    try:
        o = doc.addObject("Part::Feature", "Part")
        o.Shape = shape
        an = ObjectsFem.makeAnalysis(doc, "Analysis")
        sol = ObjectsFem.makeSolverCalculiXCcxTools(doc, "Solver")
        mat = ObjectsFem.makeMaterialSolid(doc, "Material")
        mat.Material = {"Name": "printed", "YoungsModulus": "%.1f MPa" % modulus, "PoissonRatio": "%g" % POISSON,
                        "Density": "1240 kg/m^3"}
        fix = ObjectsFem.makeConstraintFixed(doc, "Hold")
        fix.References = [(o, held)]
        n = math.sqrt(sum(f * f for f in force))
        line = doc.addObject("Part::Line", "Direction")
        line.X1 = line.Y1 = line.Z1 = 0
        line.X2, line.Y2, line.Z2 = (f / n for f in force)
        doc.recompute()
        frc = ObjectsFem.makeConstraintForce(doc, "Push")
        frc.References = [(o, pushed)]
        frc.Force = "%.4f N" % n
        frc.Direction = (line, ["Edge1"])
        frc.Reversed = False
        mesh = ObjectsFem.makeMeshGmsh(doc, "Mesh")
        mesh.Shape = o
        size = size or min(6.0, max(1.5, shape.BoundBox.DiagonalLength / 70.0))
        mesh.CharacteristicLengthMax, mesh.CharacteristicLengthMin, mesh.ElementOrder = size, size / 4.0, "2nd"
        for x in (sol, mat, fix, frc, mesh):
            an.addObject(x)
        doc.recompute()
        GmshTools(mesh).create_mesh()
        if not mesh.FemMesh.VolumeCount:
            raise RuntimeError("the mesher made no elements")
        fea = ccxtools.FemToolsCcx(an, sol)
        fea.update_objects()
        fea.setup_working_dir()
        fea.setup_ccx()
        msg = fea.check_prerequisites()
        if msg:
            raise RuntimeError(msg.strip())
        fea.purge_results()
        fea.write_inp_file()
        fea.ccx_run()
        fea.load_results()
        res = [x for x in doc.Objects if x.isDerivedFrom("Fem::FemResultObject")]
        if not res:
            raise RuntimeError("the solver gave no result")
        res = res[0]
        nodes = mesh.FemMesh.Nodes
        ids, moves, vm = list(res.NodeNumbers), list(res.DisplacementLengths), list(res.vonMises)
        i, k = moves.index(max(moves)), vm.index(max(vm))
        ranked = sorted(vm)
        typ = ranked[min(len(ranked) - 1, int(0.998 * len(ranked)))]
        pull = []
        for name in ("NodeStressXX", "NodeStressYY", "NodeStressZZ"):
            v = sorted(getattr(res, name, None) or [0.0])
            pull.append(max(0.0, v[min(len(v) - 1, int(0.998 * len(v)))]))
        pt = lambda j: tuple(round(c, 1) for c in (nodes[ids[j]].x, nodes[ids[j]].y, nodes[ids[j]].z))
        return dict(move=moves[i], at=pt(i), stress=vm[k], stress_typ=typ, peak_at=pt(k), pull=pull,
                    nodes=len(ids), seconds=time.time() - t0)
    finally:
        App.closeDocument(doc.Name)
        for (obs, kind), on in was.items():
            App.Console.SetStatus(obs, kind, on)


# --- the checks --------------------------------------------------------------------------------
def lint_loads(rep, loads, parts, print_rows, process):
    """Run every load case and report S330 to S335. Returns the results by (part, what)."""
    why = available()
    out = {}
    for j in sh.JOINTS.values():
        j.pop("gains", None)
    if why:
        for ld in loads:
            rep.not_checked("S330", ld.part, "%s at %.0f N" % (ld.what, ld.newtons), why)
        return out
    for ld in loads:
        shape, row = parts[ld.part], print_rows[base_name(ld.part)]
        m = MATERIALS[row["material"]]
        stiff, raise_, words = printed(shape, row, process)
        modulus = float(m["modulus"]) * stiff
        try:
            r = solve(shape, ld.hold, ld.push, ld.force, modulus)
        except Exception as e:
            rep.not_checked("S330", ld.part, "%s at %.0f N" % (ld.what, ld.newtons), "simulation failed: %s" % e)
            continue
        out[(ld.part, ld.what)] = r
        move, label = r["move"], "simulated, %s" % words
        if ld.measured:
            f_m, mm_m = ld.measured
            sim = r["move"] * f_m / ld.newtons
            rep.check("S335", ld.part, "%s: push test, %.1f mm at %.0f N; simulated" % (ld.what, mm_m, f_m), sim,
                      0.5 <= mm_m / sim <= 2.0, level="warn", limit="within a factor 2 of the print",
                      fix="the simulation and the print disagree: check the hold, the walls and infill "
                          "printed, and the material's modulus")
            move, label = r["move"] * mm_m / sim, "printed and measured, scaled to this force"
        rep.check("S330", ld.part, "%s: moves at %.0f N" % (ld.what, ld.newtons), move, move <= ld.max_move,
                  limit="<= %g (%s)" % (ld.max_move, label), where="most at x %.0f y %.0f z %.0f" % r["at"],
                  fix="deeper section in the direction of the push (stiffness grows with the cube), a brace "
                      "to the foot, or more walls")
        s_lim = float(m["strength"]) / ld.safety
        s_typ, s_peak = r["stress_typ"] * raise_, r["stress"] * raise_
        ok = rep.check("S331", ld.part, "%s: stress" % ld.what, s_typ, s_typ <= s_lim, unit="MPa",
                       limit="<= %.1f (%s, safety %g)" % (s_lim, row["material"], ld.safety),
                       where="peak %.1f MPa at x %.0f y %.0f z %.0f" % ((s_peak,) + r["peak_at"]),
                       fix="more plastic where the peak is, a fillet in the corner there, or more walls")
        if ok and s_peak > s_lim:
            rep.warn("S331", ld.part, "%s: local peak above the limit" % ld.what, s_peak, "MPa",
                     where="x %.0f y %.0f z %.0f" % r["peak_at"],
                     fix="look there: a sharp inside corner (fillet it) or a thin link carrying the load")
        up = row["bed_face"][1] if len(row.get("bed_face", "")) == 2 and row["bed_face"][1] in AXES else None
        hold_f = ld.newtons * min(ld.max_move / move, s_lim / max(s_typ, 1e-9))
        first = "bends too far" if ld.max_move / move < s_lim / max(s_typ, 1e-9) else "stress"
        if up is None:
            rep.not_checked("S332", ld.part, "%s: pull across the layers" % ld.what, "bed face is not along an axis")
        else:
            z_lim = float(m["strength_z"]) / ld.safety
            z = r["pull"][AXES[up]] * raise_
            rep.check("S332", ld.part, "%s: pull across the layers" % ld.what, z, z <= z_lim, unit="MPa",
                      limit="<= %.1f (between layers, safety %g)" % (z_lim, ld.safety),
                      fix="turn the part so this pull runs along the lines, or add plastic there")
            if z_lim / max(z, 1e-9) < hold_f / ld.newtons:
                hold_f, first = ld.newtons * z_lim / max(z, 1e-9), "layers pull apart"
        rep.check("S333", ld.part, "%s: reaches its first limit (%s) at" % (ld.what, first), hold_f, True, unit="N")
        for what, j in sh.JOINTS.items():
            if j["part"] != ld.part or j["volume"] < 1e-3:
                continue
            try:
                bare = shape.cut(j["ribs"])
                if len(bare.Solids) != 1:
                    raise RuntimeError("the part falls apart without it")
                b = solve(bare, ld.hold, ld.push, ld.force, modulus)
            except Exception as e:
                rep.not_checked("S334", ld.part, "%s: what %s is worth" % (ld.what, what), str(e))
                continue
            gain, share = b["move"] / r["move"], j["volume"] / shape.Volume
            j.setdefault("gains", []).append(gain)
            rep.check("S334", ld.part, "%s: %s (%.0f %% of the plastic) makes it stiffer by" % (ld.what, what, 100 * share),
                      gain, True, unit="x")
    for what, j in sh.JOINTS.items():
        gains = j.get("gains")
        part = j["part"]
        if gains and part in parts and max(gains) < 1.15 and j["volume"] / parts[part].Volume > 0.05:
            rep.warn("S334", part, "%s costs plastic and stiffens no load case" % what, max(gains), "x",
                     fix="take it out, or give the load case it is there for")
    return out
