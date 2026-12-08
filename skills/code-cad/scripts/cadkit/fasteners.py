"""Screws, nuts and heat-set inserts as data.

Metric sizes are from the ISO tables as remembered (cap head screws ISO 4762,
nuts ISO 4032, clearance holes ISO 273 medium); check a real screw before a
tight fit depends on one. Insert holes and walls are the makers' figures as
read from CNC Kitchen's poster and a Ruthex retailer table (sources in
docs/research/fdm-design-rules.md). Insert brands differ: keep the brand as
the key, and print the maker's hole test before a batch.
"""

from .params import standard, datasheet, assumed

_N = "ISO, from memory"

# clear: clearance hole; head_d, head_h: cap head; key: hex key; nut_af:
# across flats; nut_h: nut height; pitch: coarse thread
SCREWS = {
    "M2":   dict(d=standard(2.0), clear=standard(2.4, _N), head_d=standard(3.8, _N), head_h=standard(2.0, _N),
                 key=standard(1.5, _N), nut_af=standard(4.0, _N), nut_h=standard(1.6, _N), pitch=standard(0.4)),
    "M2.5": dict(d=standard(2.5), clear=standard(2.9, _N), head_d=standard(4.5, _N), head_h=standard(2.5, _N),
                 key=standard(2.0, _N), nut_af=standard(5.0, _N), nut_h=standard(2.0, _N), pitch=standard(0.45)),
    "M3":   dict(d=standard(3.0), clear=standard(3.4, _N), head_d=standard(5.5, _N), head_h=standard(3.0, _N),
                 key=standard(2.5, _N), nut_af=standard(5.5, _N), nut_h=standard(2.4, _N), pitch=standard(0.5)),
    "M4":   dict(d=standard(4.0), clear=standard(4.5, _N), head_d=standard(7.0, _N), head_h=standard(4.0, _N),
                 key=standard(3.0, _N), nut_af=standard(7.0, _N), nut_h=standard(3.2, _N), pitch=standard(0.7)),
    "M5":   dict(d=standard(5.0), clear=standard(5.5, _N), head_d=standard(8.5, _N), head_h=standard(5.0, _N),
                 key=standard(4.0, _N), nut_af=standard(8.0, _N), nut_h=standard(4.7, _N), pitch=standard(0.8)),
    "M6":   dict(d=standard(6.0), clear=standard(6.6, _N), head_d=standard(10.0, _N), head_h=standard(6.0, _N),
                 key=standard(5.0, _N), nut_af=standard(10.0, _N), nut_h=standard(5.2, _N), pitch=standard(1.0)),
}

# od: knurl diameter; hole: printed hole; wall: least plastic around the hole;
# lengths: common lengths. Blind hole depth = insert length + 1.
_CK, _RX = "CNC Kitchen poster", "Ruthex, retailer table"
INSERTS = {
    "cnc_kitchen": {
        "M2":   dict(od=datasheet(3.6, _CK), hole=datasheet(3.2, _CK), wall=datasheet(1.3, _CK), lengths=(3.0,)),
        "M2.5": dict(od=datasheet(4.6, _CK), hole=datasheet(4.0, _CK), wall=datasheet(1.6, _CK), lengths=(4.0,)),
        "M3":   dict(od=datasheet(4.6, _CK), hole=datasheet(4.0, _CK), wall=datasheet(1.6, _CK), lengths=(5.7, 3.0)),
        "M3v":  dict(od=datasheet(5.0, _CK), hole=datasheet(4.4, _CK), wall=datasheet(1.6, _CK), lengths=(4.0,)),
        "M4":   dict(od=datasheet(6.3, _CK), hole=datasheet(5.7, _CK), wall=datasheet(2.1, _CK), lengths=(8.1, 4.0)),
        "M5":   dict(od=datasheet(7.1, _CK), hole=datasheet(6.5, _CK), wall=datasheet(2.6, _CK), lengths=(9.5, 5.8)),
        "M6":   dict(od=datasheet(8.7, _CK), hole=datasheet(8.1, _CK), wall=datasheet(3.3, _CK), lengths=(12.7,)),
    },
    "ruthex": {
        "M2":   dict(od=datasheet(3.6, _RX), hole=datasheet(3.2, _RX), wall=datasheet(1.3, _RX), lengths=(4.0,)),
        "M2.5": dict(od=datasheet(4.6, _RX), hole=datasheet(4.0, _RX), wall=datasheet(1.6, _RX), lengths=(5.7,)),
        "M3":   dict(od=datasheet(4.6, _RX), hole=datasheet(4.0, _RX), wall=datasheet(1.6, _RX), lengths=(5.7,)),
        "M4":   dict(od=datasheet(6.3, _RX), hole=datasheet(5.6, _RX), wall=datasheet(2.1, _RX), lengths=(8.1,)),
        "M5":   dict(od=datasheet(7.1, _RX), hole=datasheet(6.4, _RX), wall=datasheet(2.6, _RX), lengths=(9.5,)),
    },
    # An assortment box with no maker's sheet: MEASURE one and use measured().
    "generic": {
        "M2":   dict(od=assumed(3.5), hole=assumed(3.2), wall=assumed(1.3), lengths=(3.0,)),
        "M2.5": dict(od=assumed(4.0), hole=assumed(3.7), wall=assumed(1.6), lengths=(4.0,)),
        "M3":   dict(od=assumed(4.6), hole=assumed(4.0), wall=assumed(1.6), lengths=(5.0,)),
        "M4":   dict(od=assumed(6.0), hole=assumed(5.3), wall=assumed(2.1), lengths=(6.0,)),
        "M5":   dict(od=assumed(7.1), hole=assumed(6.4), wall=assumed(2.6), lengths=(8.0,)),
    },
}


# Countersunk wood (chipboard) screws. From memory of common screws, not from
# a standard that was read: put a caliper on the screws in hand.
WOOD_SCREWS = {
    size: dict(d=standard(d), clear=assumed(d + 0.5, "hole the thread passes freely"),
               head_d=assumed(2.0 * d, "countersunk head, about twice the thread; measure"),
               head_angle=assumed(90.0, "countersink angle; measure or try"))
    for size, d in (("3", 3.0), ("3.5", 3.5), ("4", 4.0), ("4.5", 4.5), ("5", 5.0), ("6", 6.0))
}


def wood_screw(size):
    """A countersunk wood screw by its diameter ('4', '4.5'): d, clear,
    head_d, head_angle. All but d are assumed: measure your screws."""
    return dict(WOOD_SCREWS[str(size)])


def screw(size):
    """The sizes of a metric cap screw: d, clear (hole it passes), head_d, head_h, key, nut_af, nut_h, pitch."""
    return SCREWS[size]


def insert(size, brand="generic", length=None):
    """An insert's numbers, with `length` and `depth` (the blind hole:
    length + 1) filled in."""
    row = dict(INSERTS[brand][size])
    row["length"] = length if length is not None else row["lengths"][0]
    row["depth"] = row["length"] + 1.0
    row["size"], row["brand"] = size, brand
    return row
