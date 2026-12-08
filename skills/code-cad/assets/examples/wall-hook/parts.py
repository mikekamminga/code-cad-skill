"""Sizes of the bought parts and of the thing the hook carries.

Every number says where it comes from: measured(), datasheet(), standard(),
listing(), assumed(). The build lists what is not yet measured; measure those
before printing anything that depends on them.
"""

from cadkit.params import measured, datasheet, standard, listing, assumed, brief

# A 4 mm countersunk wood screw (chipboard screw). Head sizes are from memory
# of DIN 7997 / usual chipboard screws: put a caliper on the screws in hand.
SCREWS = {
    "wood_4x40": dict(
        label="Countersunk wood screw 4 x 40 mm, PZ2",
        d=standard(4.0, "nominal thread diameter, from the brief"),
        length=assumed(40.0, "overall, head included; 32 mm goes into the wall"),
        head_d=assumed(8.0, "countersunk head diameter, from memory; measure"),
        head_angle=assumed(90.0, "countersink angle of a wood screw head, from memory"),
        clear=assumed(4.5, "hole the thread passes without cutting"),
        pull_out=assumed(250.0, "N, working pull-out load in a 6 mm nylon plug in masonry; "
                                "depends wholly on the wall"),
    ),
}

# What hangs on the hook.
COILS = {
    "extension_cable": dict(
        label="Coiled extension cable, about 3 kg",
        thick=brief(40.0, "thickness of the bundle; measure the coil if you can"),
        mass=brief(3.0, "kg, 'about'"),
    ),
}

TABLES = dict(SCREW=SCREWS, COIL=COILS)
CHOICES = dict(SCREW="wood_4x40", COIL="extension_cable")
