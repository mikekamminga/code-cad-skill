"""How a part is made: the numbers a design is held to.

A process profile is the manufacturing counterpart of a bought part's
profile. The design never types "0.2 clearance"; it asks the profile for a
sliding fit. Change the printer, the nozzle or the material and the same
model is rebuilt and checked against the new numbers.

Where the numbers come from (docs/research/fdm-design-rules.md has the
sources): published design guides, which disagree by a factor of two to ten
on clearances and bridges. The values here are middle values for a tuned
desktop printer with a 0.4 mm nozzle. They are a starting point. The numbers
a fit depends on (CALIBRATE below) should be measured on the real printer
with the test pieces of cadkit.coupons and written into a local profile:

    PROCESS = process.tuned("fdm_04", clearance_slide=measured(0.18, "coupon, 9 Dec"))

Only FDM printing is filled in. Laser cutting and sheet metal get a profile
of their own kind, with their own checks, when they are added.
"""

from .params import Dim, measured, datasheet, assumed, standard


def guide(value, note=""):
    """From published design guides: good to design with, not yet measured
    on this printer."""
    return Dim(value, "guide", note)


# Numbers that decide whether parts fit together. Measure these.
CALIBRATE = ("clearance_snug", "clearance_slide", "clearance_loose", "hole_comp",
             "contour_comp", "bridge_max", "overhang_deg")

FDM_04 = dict(
    kind="fdm",
    label="FDM, 0.4 mm nozzle, 0.2 mm layers",
    nozzle=standard(0.4),
    line=guide(0.42, "Bambu and Orca default width for a 0.4 nozzle; Prusa uses 0.45"),
    layer=standard(0.2, "set in the slicer"),

    # --- shape rules ---------------------------------------------------------
    overhang_deg=guide(45.0, "from upright; Hubs, Protolabs, UltiMaker 45; Prusa 45 to 60"),
    bridge_max=guide(10.0, "Protolabs, UltiMaker 10; Hubs under 5 for a clean face; "
                           "filament sheets 20 to 30"),
    bridge_clean=guide(5.0, "a bridge on a visible face: Hubs"),
    lying_hole_d=assumed(6.0, "largest plain round hole lying on its side; no source gives "
                              "a number. Above it use features.teardrop()"),
    min_lines=guide(2, "a wall between one and two lines wide cannot be printed: Prusa"),
    min_wall=guide(0.84, "two lines; service guides ask 0.8 to 1.2"),
    wall=guide(1.68, "four lines: a wall that carries something"),
    min_skin=assumed(0.6, "three layers for a floor that must close"),
    min_hole_d=guide(2.0, "Protolabs, UltiMaker"),
    min_pin_d=guide(3.0, "Protolabs; under 5 a pin needs a cone or fillet at its foot: Hubs"),
    post_ratio=guide(5.0, "a post at most five diameters tall: Markforged"),
    bed_chamfer=guide(0.5, "45 degree chamfer on every rim on the bed; the squashed first "
                           "layer is 0.2 to 0.3 wide (slicer compensation values)"),
    tall_ratio=assumed(6.0, "height over the square root of the bed contact; above it a "
                            "brim or another bed face. A guess, not from a source"),
    text_stroke=guide(0.6, "engraved text: stroke 0.6, depth 0.5"),

    # --- fits: gap per side between two printed faces ------------------------
    clearance_snug=guide(0.15, "locates, pushed in by hand: 0.15 to 0.20 on tuned desktop printers"),
    clearance_slide=guide(0.25, "slides freely: 0.20 to 0.25"),
    clearance_loose=guide(0.40, "drops in: 0.30 to 0.40; service guides say 0.5"),
    clearance_in_place=guide(0.30, "parts printed together that must come apart: at least 0.3"),
    hole_comp=assumed(0.0, "added to the radius of an upright round hole; holes print small "
                           "by about 0.1 to 0.15 per side unless the slicer corrects it"),
    contour_comp=assumed(0.0, "taken off each outer face"),
    tolerance=guide(0.2, "what a dimension may be off by, each way; Prusa: 0.2"),

    # --- strength ------------------------------------------------------------
    z_strength=guide(0.4, "strength across the layers as a share of along them; tests give "
                          "0.3 to 0.67 for PLA and PETG; design on a third to a half"),
    insert_infill=guide(0.5, "infill around a heat-set insert: SPIROL"),
)

PROCESSES = {"fdm_04": FDM_04}

# Density in g/cm3; tensile strength along the lines and across the layers in
# MPa; strain a flexing arm may see once (fraction). Design values, not
# promises: a maker's sheet for the filament in use beats this table.
MATERIALS = {
    "PETG": dict(density=assumed(1.27), strength=datasheet(47.0, "Prusament PETG, lying"),
                 strength_z=datasheet(18.0, "Prusament PETG, between layers"),
                 modulus=assumed(1900.0), strain=assumed(0.03)),
    "PLA": dict(density=assumed(1.24), strength=assumed(50.0), strength_z=assumed(17.0),
                modulus=assumed(3000.0), strain=assumed(0.02)),
    "ASA": dict(density=assumed(1.07), strength=assumed(40.0), strength_z=assumed(12.0),
                modulus=assumed(2000.0), strain=assumed(0.025)),
    "TPU": dict(density=assumed(1.21), strength=datasheet(29.6, "Bambu TPU 95A"),
                strength_z=datasheet(23.2, "Bambu TPU 95A"), modulus=assumed(30.0),
                strain=assumed(0.5)),
}

# Usable bed, mm. Check against the printer or its slicer profile before a
# part comes near these sizes.
PRINTERS = {
    "bambu_h2d": dict(label="Bambu Lab H2D", bed=(assumed(325.0, "one nozzle reaches 325 of 350"),
                                                  assumed(320.0), assumed(325.0))),
    "bambu_x1c": dict(label="Bambu Lab X1 Carbon, P1S", bed=(assumed(256.0), assumed(256.0), assumed(250.0))),
    "prusa_mk4": dict(label="Prusa MK4", bed=(assumed(250.0), assumed(210.0), assumed(220.0))),
}


def get(name="fdm_04"):
    """A process profile by name."""
    return dict(PROCESSES[name])


def tuned(name="fdm_04", **changes):
    """A copy of a profile with numbers measured on your own printer."""
    p = get(name)
    for key, value in changes.items():
        if key not in p:
            raise KeyError("%s is not a number of the %s profile" % (key, name))
        p[key] = value
    return p


def uncalibrated(p):
    """The fit-deciding numbers of a profile that nobody has measured yet."""
    return [(k, float(p[k]), getattr(p[k], "src", "unlabelled")) for k in CALIBRATE
            if getattr(p[k], "src", "") != "measured"]


def clearance(p, fit):
    """Gap per side for a fit: 'snug', 'slide', 'loose' or 'in_place'."""
    return float(p["clearance_" + fit])


def lines(p, n):
    """The width of n printed lines side by side."""
    return round(n * float(p["line"]), 4)


def layers(p, height, up=True):
    """A height moved to a whole number of layers (up, or to the nearest)."""
    import math
    n = height / float(p["layer"])
    n = math.ceil(n - 1e-9) if up else round(n)
    return round(max(n, 1) * float(p["layer"]), 4)


def hole_d(p, nominal_d):
    """The diameter to draw for an upright round hole that must end up
    nominal_d: the profile's hole compensation is added."""
    return nominal_d + 2 * float(p["hole_comp"])
