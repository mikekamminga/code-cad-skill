"""Quick strength sums for printed arms, clips and posts.

Hand formulas, not simulation: good for "is this arm three times too thin",
not for the last 20 %. A printed part is much weaker across its layers than
along them, so every sum asks which way the load runs:

    along=True    the stress runs along the printed lines (the part lies
                  on the bed so that the arm is drawn in one layer)
    along=False   the stress pulls the layers apart (an arm that stands up)

Material numbers come from process.MATERIALS and are design values.
"""

from .process import MATERIALS


def allowed_stress(material, along=True, safety=3.0):
    """MPa a part may see. safety 3 covers print quality, notches and time
    under load; use more for something that hurts when it breaks."""
    m = MATERIALS[material]
    return float(m["strength"] if along else m["strength_z"]) / safety


def beam_stress(force_n, length, width, thickness, shell=None):
    """Largest bending stress (MPa) in a flat arm held at one end with the
    load at the other. thickness is the size in the direction of the load.
    shell: count only an outer skin this thick (mm), as if the inside were
    empty: the honest sum for a part printed with a few walls and thin infill."""
    if shell is None or 2 * shell >= min(width, thickness):
        return 6.0 * force_n * length / (width * thickness ** 2)
    inertia = (width * thickness ** 3 - (width - 2 * shell) * (thickness - 2 * shell) ** 3) / 12.0
    return force_n * length * (thickness / 2.0) / inertia


def beam_deflection(force_n, length, width, thickness, material):
    """How far the end of that arm moves, mm."""
    e = float(MATERIALS[material]["modulus"])
    return 4.0 * force_n * length ** 3 / (e * width * thickness ** 3)


def snap_strain(deflection, length, thickness, tapered=False):
    """Strain at the root of a snap arm bent by `deflection` at its tip
    (a fraction: 0.02 is 2 %). tapered: thickness falls to half at the tip,
    which lets the arm bend 60 % further for the same strain."""
    k = 1.09 if tapered else 0.67
    return deflection * thickness / (k * length ** 2)


def allowed_strain(material, along=True, repeated=True):
    """Strain a flexing arm may see. Halved across the layers; 60 % of the
    one-time value for a clip that is used again and again."""
    s = float(MATERIALS[material]["strain"])
    if not along:
        s *= 0.5
    if repeated:
        s *= 0.6
    return s


def lint_beam(rep, part, what, force_n, length, width, thickness, material, along=True, safety=3.0,
              shell=None, rule="S310"):
    """S310: bending stress in an arm against the material's design value.
    Without `shell` the section is taken as solid: then print it solid there
    (walls and infill in PRINT), or give shell= the wall thickness you print."""
    stress, limit = beam_stress(force_n, length, width, thickness, shell), allowed_stress(material, along, safety)
    what = "%s (%s)" % (what, "solid section" if shell is None else "skin of %.2f mm only" % shell)
    return rep.check(rule, part, "%s: bending stress at %.0f N" % (what, force_n), stress,
                     stress <= limit, unit="MPa", limit="<= %.1f (%s, %s the layers, safety %g)"
                     % (limit, material, "along" if along else "ACROSS", safety),
                     fix="thicker at the root (stress falls with the square), shorter, or lay it "
                         "down so the load runs along the lines")


def lint_snap(rep, part, what, deflection, length, thickness, material, along=True, tapered=False,
              repeated=True, rule="S311"):
    """S311: strain in a snap arm against what the material takes."""
    strain, limit = snap_strain(deflection, length, thickness, tapered), allowed_strain(material, along, repeated)
    return rep.check(rule, part, "%s: strain at %.1f mm travel" % (what, deflection), 100 * strain,
                     strain <= limit, unit="%", limit="<= %.1f" % (100 * limit),
                     fix="longer or thinner arm, less travel, taper it, or print the clip in TPU")
