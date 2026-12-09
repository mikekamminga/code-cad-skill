"""The model: a small case for a circuit board (base and lid).

This is a starter. It is small on purpose, and it already does everything a
real project must do; replace its shapes, keep its structure:

  DEFAULTS    every design number, with one line on what it is for
  layout()    everything worked out from the numbers and the bought parts,
              once, in one place. Shapes never do arithmetic of their own
  parts       one function per printed part, drawn as assembled (z up)
  stand_ins   the bought parts as simple solids, where they sit
  hardware    screws and inserts, from the library (cadkit.hardware)
  PRINT       how each printed part lies on the bed, and in what
  steps()     the assembly order: what goes on, from where, with which tool
  contract()  what the thing must do, as checks
  TITLE, SLICER, CUT_AXIS, CONTEXT, profiles(), bom()
              what build.py needs to know about this project; build.py
              itself is the same for every project

Order of work (see the skill): fill in parts.py, write PRINT and steps()
FIRST, then draw.
"""

from cadkit import shapes as sh
from cadkit import features as ft
from cadkit import fasteners as fa
from cadkit import hardware as hw
from cadkit import process, params, checks
from cadkit.assembly import Step, driver
from cadkit.stack import Stack, lint_stack

import parts as bought

TITLE = "board case"

PROCESS = process.get("fdm_04")         # process.tuned(...) once you have measured your printer
PRINTER = process.PRINTERS["bambu_h2d"]
INSERT_BOARD = fa.insert("M2.5", "generic")
INSERT_LID = fa.insert("M3", "generic")

# The slicer's own names for this printer, process and each material used in
# PRINT (python3 <skill>/scripts/cadkit/slicer.py lists the machines; add a word such as X1C for its process and filament names). Keep in step
# with PROCESS and PRINTER.
SLICER = dict(machine="Bambu Lab H2D 0.4 nozzle", process="0.20mm Standard @BBL H2D",
              filament={"PETG": "Generic PETG @BBL H2D", "TPU": "Bambu TPU 95A HF @BBL H2D 0.4 nozzle"})

CUT_AXIS, CUT_AT = "x", 0.0     # the plane of the cut-open picture: through what matters
CONTEXT = ()                    # names of stand-ins that are surroundings (a wall, a load): drawn pale

DEFAULTS = dict(
    WALL_LINES=5,           # side walls, in printed lines
    FLOOR=1.6,              # base floor
    LID_T=3.0,              # lid plate
    R=6.0,                  # outline corner radius (upright edges are rounded, not chamfered)
    GAP=1.0,                # air between the board and the walls
    STANDOFF=6.0,           # board above the floor; holds the insert's blind hole
    AIR=1.5,                # air above the tallest part on the board
    OVER_WINDOW=2.0,        # wall left above the plug's window
    LIP_H=2.0,              # the lid's locating lip reaches this far into the base
    LIP_LINES=3,
    SCREW_LID="M3", SCREW_LID_LEN=8.0,
    SCREW_BOARD="M2.5", SCREW_BOARD_LEN=6.0,
    MAX_L=90.0,             # the case may not be longer than this (a requirement)
)

# Per printed part: the face on the bed, the material, how many. Optional:
# walls=4, infill=30 (per cent) where strength needs more than the slicer's
# standard; they are passed to the slicer and shown in the parts list.
PRINT = {
    "base": dict(bed_face="-z", material="PETG", count=1),
    "lid": dict(bed_face="+z", material="PETG", count=1),   # top face on the bed: its best face
}

COLOURS = {"base": (0.23, 0.24, 0.27), "lid": (0.78, 0.23, 0.21), "board": (0.10, 0.42, 0.24),
           "usb": (0.75, 0.76, 0.78), "screw": (0.55, 0.56, 0.60), "insert": (0.80, 0.62, 0.20)}

# pairs that are meant to share space
INTENDED = {("insert_board", "base"), ("insert_lid", "base"),
            ("screw_board", "insert_board"), ("screw_lid", "insert_lid")}


def layout(over=None):
    """Every position and size, worked out once."""
    L = dict(DEFAULTS)
    L.update(over or {})
    chosen, keys = params.choose(bought.TABLES, bought.CHOICES)
    b = L["board"] = chosen["BOARD"]
    L["keys"] = keys
    p = L["p"] = PROCESS
    L["wall"] = process.lines(p, L["WALL_LINES"])
    L["floor"] = process.layers(p, L["FLOOR"])
    L["lid_t"] = process.layers(p, L["LID_T"])
    L["col_r"] = process.hole_d(p, float(INSERT_LID["hole"])) / 2 + float(INSERT_LID["wall"])
    L["post_r"] = process.hole_d(p, float(INSERT_BOARD["hole"])) / 2 + float(INSERT_BOARD["wall"])
    # the cavity: the board with air round it, and room for the four columns beside it
    L["in_x"] = b["l"] + 2 * L["GAP"]
    L["in_y"] = b["w"] + 2 * L["GAP"] + 4 * L["col_r"]
    L["out_x"], L["out_y"] = L["in_x"] + 2 * L["wall"], L["in_y"] + 2 * L["wall"]
    L["z_board"] = L["floor"] + L["STANDOFF"]                   # underside of the board
    L["usb_z"] = L["z_board"] + b["t"] + b["usb_h"] / 2         # centre of the socket
    # the base's rim: above the tallest part, and with a real strip of wall left
    # over the plug's window (its cut corners make it taller than the plug)
    flat = min(b["plug_w"], float(p["bridge_clean"]))
    L["window_top"] = L["usb_z"] + b["plug_h"] / 2 + (b["plug_w"] - flat) / 2
    L["z_top"] = process.layers(p, max(L["z_board"] + b["t"] + b["top_h"] + L["AIR"],
                                       L["window_top"] + L["OVER_WINDOW"]))
    L["z_lid"] = L["z_top"] + L["lid_t"]
    hx, hy = b["l"] / 2 - b["hole_inset"], b["w"] / 2 - b["hole_inset"]
    L["board_holes"] = [(sx * hx, sy * hy) for sx in (1, -1) for sy in (1, -1)]
    cx, cy = L["in_x"] / 2 - L["col_r"] + 0.6, L["in_y"] / 2 - L["col_r"] + 0.6
    L["columns"] = [(sx * cx, sy * cy) for sx in (1, -1) for sy in (1, -1)]
    return L


# --- printed parts -----------------------------------------------------------
def base(L):
    p, b = L["p"], L["board"]
    shell = sh.rbox(0, 0, 0, L["out_x"], L["out_y"], L["z_top"], L["R"],
                    chamfer=float(p["bed_chamfer"]), chamfer_top=False)
    cavity = sh.rbox(0, 0, L["floor"], L["in_x"], L["in_y"], L["z_top"], max(L["R"] - L["wall"], 0.5))
    body = sh.holed(shell, cavity, "base cavity")
    cuts = []
    for x, y in L["columns"]:           # columns the lid screws into, floor to rim
        body = sh.joined(body, sh.cyl(x, y, L["floor"] - 0.2, L["col_r"], L["z_top"] - L["floor"] + 0.2), "column")
        cuts.append(ft.insert_hole(x, y, L["z_top"], INSERT_LID, p))
    for x, y in L["board_holes"]:       # posts under the board, each on a cone
        post, hole = ft.insert_boss(x, y, L["floor"] - 0.2, L["STANDOFF"] + 0.2, INSERT_BOARD, p)
        body = sh.joined(body, post, "board post")
        # a post this near a wall leaves a crevice under half a mm wide that
        # prints badly: tie the post to the wall with a web as wide as itself
        side = 1 if x > 0 else -1
        web = sh.box(min(x, side * (L["in_x"] / 2 + 0.2)), y - L["post_r"], L["floor"] - 0.2,
                     L["in_x"] / 2 + 0.2 - abs(x), 2 * L["post_r"], L["STANDOFF"] + 0.2)
        body = sh.joined(body, web, "web from board post to wall")
        cuts.append(hole)
    # the plug's way in: a window in the +x wall with its top corners cut for printing
    cuts.append(ft.window_x(L["in_x"] / 2 - 1.0, 0, L["usb_z"] - b["plug_h"] / 2, b["plug_w"],
                            b["plug_h"], L["wall"] + 2.0, p))
    return sh.cut_all(body, cuts, must_cut=True, what="base holes")


def lid(L):
    p = L["p"]
    plate = sh.rbox(0, 0, L["z_top"], L["out_x"], L["out_y"], L["lid_t"], L["R"],
                    chamfer=float(p["bed_chamfer"]), chamfer_bottom=False)
    c, t = process.clearance(p, "snug"), process.lines(p, L["LIP_LINES"])
    lip_h = process.layers(p, L["LIP_H"])
    r = max(L["R"] - L["wall"] - c, 0.5)
    lip = sh.rbox(0, 0, L["z_top"] - lip_h, L["in_x"] - 2 * c, L["in_y"] - 2 * c, lip_h + 0.2, r).cut(
        sh.rbox(0, 0, L["z_top"] - lip_h - 1, L["in_x"] - 2 * c - 2 * t, L["in_y"] - 2 * c - 2 * t,
                lip_h + 2, max(r - t, 0.3)))
    lip = sh.cut_all(lip, [sh.cyl(x, y, 0, L["col_r"] + c, L["z_lid"]) for x, y in L["columns"]])
    body = sh.fuse_all([plate, lip], one_piece=True, what="lid lip")
    holes = [ft.screw_hole(x, y, L["z_top"] - 1, L["lid_t"] + 2, L["SCREW_LID"], p) for x, y in L["columns"]]
    return sh.cut_all(body, holes, must_cut=True, what="lid screw holes")


def printed(L):
    return {"base": base(L), "lid": lid(L)}


# --- bought parts as simple solids; hardware from the library -----------------
def stand_ins(L):
    b = L["board"]
    board = sh.cbox(0, 0, L["z_board"], b["l"], b["w"], b["t"])
    board = sh.cut_all(board, [sh.cyl(x, y, L["z_board"] - 1, b["hole_d"] / 2, b["t"] + 2)
                               for x, y in L["board_holes"]])
    usb = sh.box(b["l"] / 2 - 7.0, -b["usb_w"] / 2, L["z_board"] + b["t"], 7.0 + b["usb_over"],
                 b["usb_w"], b["usb_h"])
    return {"board": board, "usb": usb}


def hardware(L):
    """Screws and inserts are not drawn here: cadkit.hardware has them. Each
    comes upright on the origin (a screw's head faces +z, z = 0 under the
    head; an insert hangs below z = 0) and is put in place with sh.moved,
    or sh.aimed when it points another way."""
    out = {}
    zb = L["z_board"] + L["board"]["t"]
    for i, (x, y) in enumerate(L["board_holes"], 1):
        out["insert_board_%d" % i] = sh.moved(hw.heat_insert(INSERT_BOARD), x, y, L["z_board"])
        out["screw_board_%d" % i] = sh.moved(hw.cap_screw(L["SCREW_BOARD"], L["SCREW_BOARD_LEN"]), x, y, zb)
    for i, (x, y) in enumerate(L["columns"], 1):
        out["insert_lid_%d" % i] = sh.moved(hw.heat_insert(INSERT_LID), x, y, L["z_top"])
        out["screw_lid_%d" % i] = sh.moved(hw.cap_screw(L["SCREW_LID"], L["SCREW_LID_LEN"]), x, y, L["z_lid"])
    return out


# --- the assembly order --------------------------------------------------------
def steps(L):
    sb, sl = fa.screw(L["SCREW_BOARD"]), fa.screw(L["SCREW_LID"])
    zb = L["z_board"] + L["board"]["t"] + sb["head_h"]
    zl = L["z_lid"] + sl["head_h"]
    return [
        Step("Base", ["base"], along="-z", text="Set the base on the bench.", hold="lies there"),
        Step("Inserts", ["insert_board", "insert_lid"], along="-z", travel=15,
             text="Melt four M2.5 inserts into the posts and four M3 inserts into the columns, flush.",
             hold="melted in"),
        Step("Board", ["board", "usb"], along="-z", travel=25,
             text="Lower the board onto its four posts, socket towards the window.",
             hold="lies on the posts"),
        Step("Board screws", ["screw_board"], along="-z", travel=25,
             tools=[driver("a %g mm hex key" % sb["key"], [(x, y, zb) for x, y in L["board_holes"]], "+z", d=5.0)],
             text="Four M2.5 x %g screws." % L["SCREW_BOARD_LEN"], hold="screwed"),
        Step("Lid", ["lid"], along="-z", travel=20, text="Set the lid on; its lip finds the base.",
             hold="the lip"),
        Step("Lid screws", ["screw_lid"], along="-z", travel=20,
             tools=[driver("a %g mm hex key" % sl["key"], [(x, y, zl) for x, y in L["columns"]], "+z", d=6.0)],
             text="Four M3 x %g screws." % L["SCREW_LID_LEN"], hold="screwed"),
    ]


# --- what it must do -----------------------------------------------------------
def contract(rep, L, P, S):
    """The requirements as checks. Write these from the brief BEFORE drawing;
    a design that passes every printing check and misses a requirement is
    still wrong."""
    b, p = L["board"], L["p"]
    rep.check("R001", "base", "length of the case", L["out_x"], L["out_x"] <= L["MAX_L"],
              limit="<= %g" % L["MAX_L"])
    g = checks.gap(S["board"], P["base"].cut(sh.cbox(0, 0, 0, 400, 400, L["z_board"] + 0.01)))
    rep.check("R002", "board", "air between the board and the walls", g,
              g >= process.clearance(p, "loose"), limit=">= %g" % process.clearance(p, "loose"))
    clear, total = checks.straight_through(
        P["base"], -b["plug_w"] / 2, b["plug_w"] / 2, L["usb_z"] - b["plug_h"] / 2,
        L["usb_z"] + b["plug_h"] / 2, along="x", beyond=L["in_x"] / 2 - 0.5)
    rep.check("R003", "base", "the plug's way to the socket is open", 100.0 * clear / total,
              clear == total, unit="%", limit="= 100")
    over = Stack("lid over the tallest part")
    over.add("rim above the floor", L["z_top"] - L["floor"], p["tolerance"])
    over.add("post", -L["STANDOFF"], p["tolerance"])
    over.add("board", -b["t"], 0.15)
    over.add("tallest part", -b["top_h"], 0.5)
    lint_stack(rep, "lid", over, least=0.3)
    rep.assume("The lid's screws are taken out now and then: inserts, not screws into plastic.")
    rep.assume("Used indoors; nothing here is sealed.")


def loads(L, P):
    """One fem.Load per thing a part carries: where it is held, where it is pushed, how hard, how far it
    may move. The build simulates each one. A case that carries nothing returns []."""
    return []


def thin_features(L):
    """Widths and heights that must be whole lines or layers."""
    p = L["p"]
    return [("base", "side wall", L["wall"], "line"),
            ("lid", "locating lip", process.lines(p, L["LIP_LINES"]), "line"),
            ("base", "floor", L["floor"], "layer"),
            ("lid", "plate", L["lid_t"], "layer"),
            ("lid", "lip height", process.layers(p, L["LIP_H"]), "layer")]


def insert_holes(L):
    """(part, [(x, y, z, hole diameter)], least wall) for every insert."""
    p = L["p"]
    dl, db = process.hole_d(p, float(INSERT_LID["hole"])), process.hole_d(p, float(INSERT_BOARD["hole"]))
    return [("base", [(x, y, L["z_top"] - 2.0, dl) for x, y in L["columns"]], float(INSERT_LID["wall"])),
            ("base", [(x, y, L["z_board"] - 2.0, db) for x, y in L["board_holes"]], float(INSERT_BOARD["wall"]))]


def profiles(L):
    """The bought-part profiles this build uses, for the list of what is not
    yet measured: {name: profile}."""
    return {"BOARD." + L["keys"]["BOARD"]: L["board"]}


def bom(L, b):
    """What to buy. Printed parts are added by the build."""
    b.buy("Heat-set insert M2.5", 4, "fastener")
    b.buy("Heat-set insert M3", 4, "fastener")
    b.buy("%s x %g cap screw" % (L["SCREW_BOARD"], L["SCREW_BOARD_LEN"]), 4, "fastener")
    b.buy("%s x %g cap screw" % (L["SCREW_LID"], L["SCREW_LID_LEN"]), 4, "fastener")
    b.buy(L["board"]["label"], 1, "part")
