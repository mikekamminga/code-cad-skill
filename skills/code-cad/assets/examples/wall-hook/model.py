"""An example: a wall hook for a coiled extension cable (one printed part
that carries a load, screwed to a wall).

It was designed from a six-line brief by an agent that had only this skill.
Start a copy with:  python3 cad.py new DIR wall-hook

One printed part, a J seen from the side. The wall is the plane x = 0 (the
wall itself is x < 0), the hook sticks out along +x, z is up, y is the width.

  DEFAULTS    every design number, with one line on what it is for
  layout()    everything worked out from the numbers and the bought parts
  hook()      the printed part, drawn as it hangs on the wall
  stand_ins   the wall and the coil as simple solids
  hardware    the two wood screws
  PRINT       how the hook lies on the bed, and in what
  steps()     the order: hook to the wall, screws, then the coil (daily use)
  contract()  what the thing must do, as checks
"""

import math

from cadkit import shapes as sh
from cadkit import features as ft
from cadkit import hardware as hw
from cadkit import process, params, checks, strength, fem
from cadkit.assembly import Step, driver

import parts as bought

TITLE = "cable hook"

PROCESS = process.get("fdm_04")         # process.tuned(...) once the printer is measured
PRINTER = process.PRINTERS["bambu_x1c"]  # the brief says "a 256 mm bed"; which printer is not said

SLICER = dict(machine="Bambu Lab X1 Carbon 0.4 nozzle", process="0.20mm Standard @BBL X1C",
              filament={"PETG": "Generic PETG"})

CUT_AXIS, CUT_AT = "y", 0.0     # the J is drawn in x and z: cut along the wall
CONTEXT = ("wall", "coil")      # surroundings, drawn pale

DEFAULTS = dict(
    MAX_OUT=70.0,           # requirement: no further out from the wall than this
    OPEN_AIR=0.5,           # the opening is the coil's thickness plus this (print tolerance both sides)
    WIDTH=24.0,             # along the wall (y); the height of the print
    BACK_T=8.0,             # plate against the wall
    ARM_T=8.0,              # plastic under the coil, and the thickness of the upturned tip
    TIP_UP=6.0,             # the tip ends this far above the middle of the coil
    EDGE=8.0,               # screw centre to the end of the plate
    HEAD_SLACK=0.6,         # countersink wider than the screw head, on the diameter
    HEAD_SINK=0.4,          # the head sits this far under the face, so the cable never rubs on it
    CHAMFER=1.0,            # on both flat faces: the bed rim, and a soft edge for the cable
    DRIVER_D=8.0,           # thickest part of the screwdriver's shaft or bit holder
    DRIVER_AIR=2.0,         # air between that shaft and the hook
    DRIVER_LEN=120.0,       # free length behind the screw head
    CHUCK_D=45.0,           # a cordless drill's chuck ...
    CHUCK_AT=65.0,          # ... this far behind the screw head (a 60 mm bit holder and a bit)
    LOAD_FACTOR=2.0,        # the coil is dropped on and tugged at: design for twice its weight
)

PRINT = {
    # On its side: the J lies in the bed plane, so every layer is a whole J and the
    # bending in arm and tip runs along the printed lines. Every wall is upright.
    "hook": dict(bed_face="-y", material="PETG", count=1),
}

COLOURS = {"hook": (0.85, 0.45, 0.10), "wall": (0.80, 0.80, 0.78), "coil": (0.15, 0.15, 0.17),
           "screw": (0.55, 0.56, 0.60)}

# pairs that are meant to share space: a screw is in the wall
INTENDED = {("screw", "wall")}


def layout(over=None):
    """Every position and size, worked out once."""
    L = dict(DEFAULTS)
    L.update(over or {})
    chosen, keys = params.choose(bought.TABLES, bought.CHOICES)
    s = L["screw"] = chosen["SCREW"]
    c = L["coil"] = chosen["COIL"]
    L["keys"] = keys
    L["p"] = PROCESS
    L["material"] = PRINT["hook"]["material"]

    L["open"] = c["thick"] + L["OPEN_AIR"]                  # between plate and tip
    L["r"] = L["open"] / 2                                  # the saddle is a half circle
    L["x_face"] = L["BACK_T"]                               # front of the plate
    L["xc"] = L["x_face"] + L["r"]                          # middle of the saddle
    L["x_tip_in"] = L["x_face"] + L["open"]                 # inner face of the tip
    L["x_out"] = L["x_tip_in"] + L["ARM_T"]                 # furthest point from the wall
    L["r_out"] = L["r"] + L["ARM_T"]                        # outside of the bend

    # heights, from the bottom of the plate up
    reach = L["DRIVER_D"] / 2 + L["DRIVER_AIR"]             # a screw's axis to the nearest plastic
    L["z_lo"] = L["EDGE"]                                   # lower screw, under the arm
    L["z_arm"] = L["z_lo"] + reach                          # underside of the arm
    L["z_saddle"] = L["z_arm"] + L["ARM_T"]                 # where the coil lies
    L["zc"] = L["z_saddle"] + L["r"]                        # middle of the half circle
    L["z_tip"] = L["zc"] + L["TIP_UP"]                      # top of the tip
    L["z_hi"] = L["z_tip"] + reach                          # upper screw: the driver passes over the tip
    L["z_top"] = float(math.ceil(L["z_hi"] + L["EDGE"]))    # top of the plate
    L["screws_z"] = [L["z_lo"], L["z_hi"]]

    # the screw's seat
    L["head_clear"] = s["head_d"] + L["HEAD_SLACK"]
    half = math.radians(s["head_angle"] / 2)
    L["tan_half"] = math.tan(half)
    # one cone from the hole to the face, HEAD_SINK deeper than the head needs. (A straight
    # recess above the cone would be a lying cylinder 8.6 wide: its roof hangs, P101.)
    L["sink_h"] = (L["head_clear"] - s["clear"]) / 2 / L["tan_half"] + L["HEAD_SINK"]
    L["mouth_d"] = L["head_clear"] + 2 * L["HEAD_SINK"] * L["tan_half"]  # the cone at the face
    L["head_h"] = (s["head_d"] - s["d"]) / 2 / math.tan(half)           # the head as a plain cone
    L["x_head"] = L["x_face"] - L["HEAD_SINK"]                          # top of the screw head
    L["under_head"] = L["BACK_T"] - L["sink_h"]                         # plastic the cone presses on

    # the load
    L["force"] = c["mass"] * 9.81 * L["LOAD_FACTOR"]
    return L


# --- the printed part ---------------------------------------------------------
def _screw_cutter(L, z):
    """Hole and countersink for one screw, through the plate at height z, head towards +x."""
    s = L["screw"]
    hole = ft.countersink(s["clear"], L["head_clear"], L["BACK_T"] + 1.0, s["head_angle"], sink=L["HEAD_SINK"])
    return sh.aimed(hole, "+x", at=(L["x_face"], 0.0, z))


def hook(L):
    w, y0 = L["WIDTH"], -L["WIDTH"] / 2
    plate = sh.box(0, y0, 0, L["BACK_T"], w, L["z_top"])
    # the arm and the tip as one block, then the coil's place cut out of it
    tip_r = L["ARM_T"] / 2
    block = sh.box(0, y0, L["z_arm"], L["x_out"], w, L["z_tip"] - tip_r - L["z_arm"])
    body = sh.joined(plate, block, "arm block")
    body = sh.joined(body, sh.cyl_y(L["x_tip_in"] + tip_r, y0, L["z_tip"] - tip_r, tip_r, w), "round tip")
    saddle = sh.fuse_all([sh.cyl_y(L["xc"], y0 - 1, L["zc"], L["r"], w + 2),
                          sh.box(L["x_face"], y0 - 1, L["zc"], L["open"], w + 2, L["z_top"])])
    body = sh.holed(body, saddle, "the coil's place")
    # the outside of the bend follows the inside, ARM_T away
    corner = sh.box(L["xc"], y0 - 1, L["z_arm"] - 1, L["r_out"] + 1, w + 2, L["zc"] - L["z_arm"] + 1).cut(
        sh.cyl_y(L["xc"], y0 - 2, L["zc"], L["r_out"], w + 4))
    body = sh.holed(body, corner, "outside of the bend")
    # both flat faces: the rim on the bed, and a soft edge for the cable
    body = sh.chamfer_rim(sh.chamfer_rim(body, "-y", L["CHAMFER"], "hook"), "+y", L["CHAMFER"], "hook")
    return sh.cut_all(body, [_screw_cutter(L, z) for z in L["screws_z"]], must_cut=True, what="screw holes")


def printed(L):
    return {"hook": hook(L)}


# --- the wall and the coil, as simple solids ------------------------------------
def stand_ins(L):
    c = L["coil"]
    wall = sh.box(-45.0, -60.0, -30.0, 45.0, 120.0, L["z_top"] + 60.0)
    rc = c["thick"] / 2
    # the piece of the bundle that lies in the hook: round below, 40 thick, wider than the hook
    wide = L["WIDTH"] + 16.0
    coil = sh.fuse_all([sh.cyl_y(L["xc"], -wide / 2, L["z_saddle"] + rc, rc, wide),
                        sh.box(L["xc"] - rc, -wide / 2, L["z_saddle"] + rc, c["thick"], wide, 25.0)])
    return {"wall": wall, "coil": coil}


def hardware(L):
    """The two wood screws, from the library: drawn from the measured
    numbers in parts.py, heads towards +x, their tops just under the face."""
    s = L["screw"]
    return {"screw_%d" % i: sh.aimed(hw.wood_screw(s, s["length"]), "+x", at=(L["x_head"], 0.0, z))
            for i, z in enumerate(L["screws_z"], 1)}


# --- the order of assembly ------------------------------------------------------
def steps(L):
    heads = [(L["x_head"], 0.0, z) for z in L["screws_z"]]
    return [
        Step("Wall", ["wall"], along="-x", travel=5, text="Drill two holes %.1f mm apart, one above "
             "the other, and set the plugs." % (L["z_hi"] - L["z_lo"]), hold="it is the wall"),
        Step("Hook", ["hook"], along="-x", travel=40, text="Hold the hook flat on the wall, tip up.",
             hold="a hand, until the first screw bites (one part on a wall: accepted)"),
        Step("Screws", ["screw"], along="-x", travel=70,
             tools=[driver("a PZ2 screwdriver or bit holder", heads, "+x", d=L["DRIVER_D"],
                           length=L["DRIVER_LEN"])],
             text="Upper screw first, then the lower one under the arm. Heads end just under the face.",
             hold="screwed into the wall"),
        Step("Coil", ["coil"], along="-z", travel=60, text="Daily use: lower the coil into the hook.",
             hold="lies in the half circle, behind the tip"),
    ]


# --- what it must do ------------------------------------------------------------
def contract(rep, L, P, S):
    """The requirements from the brief, as checks."""
    h, s, c, w = P["hook"], L["screw"], L["coil"], L["WIDTH"]
    mat, F = L["material"], L["force"]
    tol = float(L["p"]["tolerance"])

    # R001 size: measured on the solid, from the wall face
    box = sh.tight_box(h)
    rep.check("R001", "hook", "sticks out from the wall", box.XMax, box.XMax <= L["MAX_OUT"] - tol,
              limit="<= %g less %g print tolerance" % (L["MAX_OUT"], tol))

    # R002 opening: a thin slice at the level of the tip's last straight piece; the gap
    # between the plate's piece and the tip's piece is the opening the coil passes
    z_cut = L["z_tip"] - L["ARM_T"] / 2 - 1.0
    pieces = h.common(sh.box(-1, -w, z_cut, L["x_out"] + 2, 2 * w, 0.5)).Solids
    if len(pieces) == 2:
        g = checks.gap(pieces[0], pieces[1])
        rep.check("R002", "hook", "opening between plate and tip", g, g >= c["thick"] + tol,
                  limit=">= %g coil plus %g print tolerance" % (c["thick"], tol))
    else:
        rep.check("R002", "hook", "opening between plate and tip: slice gave %d pieces, not 2" % len(pieces),
                  len(pieces), False, unit="")
    seat = checks.gap(S["coil"], h)
    rep.check("R003", "coil", "the coil lies on the saddle (gap to the hook)", seat, seat <= 0.05,
              limit="<= 0.05")

    # R010.. the load. All bending runs in the bed plane: along the printed lines.
    rep.info("hook", "design load: %.1f kg x 9.81 x %g" % (c["mass"], L["LOAD_FACTOR"]), F, unit="N")
    arm = L["r"] + L["ARM_T"] / 2
    strength.lint_beam(rep, "hook", "arm at its thinnest, whole load on the tip", F,
                       arm, w, L["ARM_T"], mat, along=True, rule="R010")
    # the same section as the slicer's standard settings print it: only a skin of
    # two lines carries, the infill is counted as nothing
    strength.lint_beam(rep, "hook", "arm at its thinnest, whole load on the tip", F,
                       arm, w, L["ARM_T"], mat, along=True, rule="R010", shell=process.lines(L["p"], 2))
    lim = strength.allowed_stress(mat, True)
    strength.lint_beam(rep, "hook", "tip pushed outward at its top by the whole load", F,
                       L["TIP_UP"], w, L["ARM_T"], mat, along=True, rule="R011")
    # the load at the far end turns the hook about the plate's bottom edge; the upper screw holds it
    pull = F * L["x_out"] / L["z_hi"]
    rep.check("R012", "screw_2", "pull on the upper screw", pull, pull <= s["pull_out"], unit="N",
              limit="<= %g (assumed for the wall)" % s["pull_out"], fix="taller plate, or a better fixing")
    strength.lint_beam(rep, "hook", "plate between the upper screw and the arm", pull,
                       L["z_hi"] - L["zc"], w, L["BACK_T"], mat, along=True, rule="R013")
    # a sideways tug (along the wall) with the coil's own weight at the tip: the plate
    # tips over its long edge and both screws hold it
    side_pull = c["mass"] * 9.81 * L["x_out"] / (w / 2) / len(L["screws_z"])
    rep.check("R015", "screw", "pull on each screw from a sideways tug of %.0f N at the tip" % (c["mass"] * 9.81),
              side_pull, side_pull <= s["pull_out"], unit="N", limit="<= %g (assumed for the wall)" % s["pull_out"],
              fix="wider plate")
    seat_mm2 = math.pi / 4 * (s["head_d"] ** 2 - s["clear"] ** 2)
    press = pull / seat_mm2
    rep.check("R014", "hook", "pressure under the upper screw's head", press, press <= lim, unit="MPa",
              limit="<= %.1f" % lim, fix="washer head screw or thicker plate")
    shear = F / 2 / (math.pi / 4 * s["d"] ** 2)
    rep.info("screw", "shear in each screw's shank (steel: no concern)", shear, unit="MPa")

    # R020.. the screws
    rep.check("R020", "hook", "plastic under the countersink", L["under_head"], L["under_head"] >= 3.0,
              limit=">= 3", fix="thicker plate")
    side = w / 2 - L["CHAMFER"] - L["mouth_d"] / 2
    rep.check("R021", "hook", "plastic beside the countersink (to the chamfer)", side, side >= s["d"],
              limit=">= %g (one screw diameter)" % s["d"], fix="wider hook")
    end = L["EDGE"] - L["mouth_d"] / 2
    rep.check("R022", "hook", "plastic between countersink and the plate's end", end, end >= 3.0,
              limit=">= 3", fix="larger EDGE")
    for i, z in enumerate(L["screws_z"], 1):
        hits = checks.tool_hits((L["x_head"] + L["CHUCK_AT"], 0.0, z), "+x", L["CHUCK_D"], 120.0,
                                {"hook": h})
        rep.check("R023", "screw_%d" % i, "a drill chuck %g mm thick, %g mm behind the head, clears the hook"
                  % (L["CHUCK_D"], L["CHUCK_AT"]), sum(v for _, v in hits), not hits, unit="mm3",
                  limit="= 0", fix="use a longer bit holder")

    rep.assume("Load: %.1f kg doubled for being dropped on and tugged; safety 3 on top in every sum."
               % c["mass"])
    rep.assume("Indoors or a shed, out of the sun and under 40 C: PETG softens and creeps when warm.")
    rep.assume("The wall takes %g N pull on one 4 mm screw (solid wall with plugs, or wood). "
               "Plasterboard needs its own fixing." % s["pull_out"])
    rep.assume("The printer is one with a 256 mm bed (profile: X1 Carbon / P1S); the brief names none.")
    rep.assume("The strength sums take the section as solid; R010 repeats the weakest one as a skin of "
               "two lines, as the slicer's standard settings print it. Four walls add margin.")
    rep.not_checked("S320", "hook", "creep under a load that hangs for months",
                    "no check exists; the steady stress is about a sixth of the design value")
    rep.not_checked("R030", "wall", "what the wall and its plugs really hold",
                    "not known here; R012 compares with an assumed 250 N")


def loads(L, P):
    """What the part carries, for the simulation: held by its back on the wall, the coil's weight in the saddle."""
    w = L["WIDTH"]
    return [fem.Load("hook", "coil in the saddle", hold=fem.side("-x"),
                     push=fem.box(L["x_face"] - 0.1, -w, L["z_saddle"] - 0.1, L["x_tip_in"] + 0.1, w, L["zc"] + 0.1),
                     force=(0, 0, -L["force"]), max_move=1.0)]


def thin_features(L):
    """Widths and heights that must be whole lines or layers."""
    return [("hook", "width (the height of the print)", L["WIDTH"], "layer")]


def profiles(L):
    """The bought-part profiles this build uses, for the list of what is not yet measured."""
    return {"SCREW." + L["keys"]["SCREW"]: L["screw"], "COIL." + L["keys"]["COIL"]: L["coil"]}


def bom(L, b):
    """What to buy."""
    b.buy(L["screw"]["label"], 2, "fastener")
    b.buy("Wall plug 6 mm, to suit the wall", 2, "fastener")
