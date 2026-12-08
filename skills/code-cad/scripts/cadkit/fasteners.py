"""Screws, nuts, washers, heat-set inserts and bearings as data.

Where a source names a web page, the number was read from that page's copy
of the standard's table, not from the standard itself (pages and tables in
docs/research/hardware-dimensions.md). "from memory" means just that: check
a real part before a tight fit depends on it. Insert holes and walls are the
makers' figures as read from CNC Kitchen's poster and a Ruthex retailer
table (sources in docs/research/fdm-design-rules.md). Insert brands differ:
keep the brand as the key, and print the maker's hole test before a batch.

cadkit.hardware draws these parts; cadkit.features cuts their holes.
"""

from .params import standard, datasheet, assumed

SIZES = ("M2", "M2.5", "M3", "M4", "M5", "M6", "M8")

_FE = "table at fasteners.eu"
_FI = "table at fasten.it"
_T261 = "ISO 261 coarse pitch, table on Wikipedia (ISO metric screw thread)"
_T273 = "ISO 273 medium (H13), clearance chart at albanycountyfasteners.com"
_T4762 = "ISO 4762, " + _FE
_T4032 = "ISO 4032, " + _FE
_T7380 = "ISO 7380-1 (2011), " + _FE + " and fasten.it"
_T10642 = "ISO 10642 (2020), " + _FI
_T4017 = "ISO 4017, " + _FE
_T4026 = "ISO 4026, " + _FE
_T4035 = "ISO 4035, " + _FE
_T985 = "DIN 985, " + _FE
_T562 = "DIN 562, " + _FI
_T7089 = "ISO 7089, " + _FE + " (thickness: middle of min and max)"
_T9021 = "DIN 9021 (the large series of ISO 7093), " + _FE
_MEM = "not in the standard's table; from memory of sellers' drawings: measure"


def _table(cols, src, rows, kind=standard):
    return {size: {c: kind(v, src) for c, v in zip(cols, vals)} for size, vals in rows.items()}


# d: thread; pitch: coarse thread; clear: clearance hole
_THREAD = {"M2": (2.0, 0.4, 2.4), "M2.5": (2.5, 0.45, 2.9), "M3": (3.0, 0.5, 3.4), "M4": (4.0, 0.7, 4.5),
           "M5": (5.0, 0.8, 5.5), "M6": (6.0, 1.0, 6.6), "M8": (8.0, 1.25, 9.0)}

# Nuts. af: across flats; h: height.
NUTS = {
    "hex": _table(("af", "h"), _T4032, {
        "M2": (4.0, 1.6), "M2.5": (5.0, 2.0), "M3": (5.5, 2.4), "M4": (7.0, 3.2), "M5": (8.0, 4.7),
        "M6": (10.0, 5.2), "M8": (13.0, 6.8)}),
    "thin": _table(("af", "h"), _T4035, {
        "M2": (4.0, 1.2), "M2.5": (5.0, 1.6), "M3": (5.5, 1.8), "M4": (7.0, 2.2), "M5": (8.0, 2.7),
        "M6": (10.0, 3.2), "M8": (13.0, 4.0)}),
    "nyloc": dict(
        _table(("af", "h"), _MEM, {"M2": (4.0, 2.8), "M2.5": (5.0, 3.8)}, assumed),
        **_table(("af", "h"), _T985, {
            "M3": (5.5, 4.0), "M4": (7.0, 5.0), "M5": (8.0, 5.0), "M6": (10.0, 6.0), "M8": (13.0, 8.0)})),
    "square": _table(("af", "h"), _T562, {
        "M2": (4.0, 1.2), "M2.5": (5.0, 1.6), "M3": (5.5, 1.8), "M4": (7.0, 2.2), "M5": (8.0, 2.7),
        "M6": (10.0, 3.2), "M8": (13.0, 4.0)}),
}

# Heads. head_d, head_h: the head; key: hex key; key_t: least depth of its socket.
HEADS = {
    "cap": _table(("head_d", "head_h", "key", "key_t"), _T4762, {
        "M2": (3.8, 2.0, 1.5, 1.0), "M2.5": (4.5, 2.5, 2.0, 1.1), "M3": (5.5, 3.0, 2.5, 1.3),
        "M4": (7.0, 4.0, 3.0, 2.0), "M5": (8.5, 5.0, 4.0, 2.5), "M6": (10.0, 6.0, 5.0, 3.0),
        "M8": (13.0, 8.0, 6.0, 4.0)}),
    "button": dict(
        _table(("head_d", "head_h", "key", "key_t"), _MEM, {
            "M2": (3.5, 1.3, 1.3, 0.6), "M2.5": (4.7, 1.5, 1.5, 0.8)}, assumed),
        **_table(("head_d", "head_h", "key", "key_t"), _T7380, {
            "M3": (5.7, 1.65, 2.0, 1.04), "M4": (7.6, 2.2, 2.5, 1.3), "M5": (9.5, 2.75, 3.0, 1.56),
            "M6": (10.5, 3.3, 4.0, 2.08), "M8": (14.0, 4.4, 5.0, 2.6)})),
    # head_d is the sharp-cornered (theoretical) diameter, the largest the head
    # can be; head_d_min the smallest a real head may be. The head is 90 degrees.
    "countersunk": _table(("head_d", "head_d_min", "head_h", "key", "key_t", "head_angle"), _T10642, {
        "M2": (4.7, 3.7, 1.35, 1.3, 0.75, 90.0), "M2.5": (5.88, 4.8, 1.69, 1.5, 1.0, 90.0),
        "M3": (6.72, 5.54, 1.86, 2.0, 1.1, 90.0), "M4": (8.96, 7.53, 2.48, 2.5, 1.4, 90.0),
        "M5": (11.2, 9.43, 3.1, 3.0, 1.75, 90.0), "M6": (13.44, 11.34, 3.72, 4.0, 2.2, 90.0),
        "M8": (17.92, 15.24, 4.96, 5.0, 2.9, 90.0)}),
    # af: across flats; head_d: across corners (least, product grade A)
    "hex": _table(("af", "head_h", "head_d"), _T4017, {
        "M2": (4.0, 1.4, 4.32), "M2.5": (5.0, 1.7, 5.45), "M3": (5.5, 2.0, 6.01), "M4": (7.0, 2.8, 7.66),
        "M5": (8.0, 3.5, 8.79), "M6": (10.0, 4.0, 11.05), "M8": (13.0, 5.3, 14.38)}),
    # a set screw (grub screw) has no head: key_t is the shallower of the
    # page's two socket depths, the one for short screws
    "set": _table(("key", "key_t"), _T4026, {
        "M2": (0.9, 0.8), "M2.5": (1.3, 1.2), "M3": (1.5, 1.2), "M4": (2.0, 1.5), "M5": (2.5, 2.0),
        "M6": (3.0, 2.0), "M8": (4.0, 3.0)}),
}

# The cap screw with its thread and its nut: d, clear (clearance hole),
# head_d, head_h, key, key_t, nut_af, nut_h, pitch (coarse thread)
SCREWS = {
    size: dict(HEADS["cap"][size], d=standard(d), pitch=standard(pitch, _T261), clear=standard(clear, _T273),
               nut_af=NUTS["hex"][size]["af"], nut_h=NUTS["hex"][size]["h"])
    for size, (d, pitch, clear) in _THREAD.items()
}

# Washers. d_in: hole; d_out: outside; t: thickness.
WASHERS = {
    "plain": _table(("d_in", "d_out", "t"), _T7089, {
        "M2": (2.2, 5.0, 0.3), "M2.5": (2.7, 6.0, 0.5), "M3": (3.2, 7.0, 0.5), "M4": (4.3, 9.0, 0.8),
        "M5": (5.3, 10.0, 1.0), "M6": (6.4, 12.0, 1.6), "M8": (8.4, 16.0, 1.6)}),
    "large": dict(
        _table(("d_in", "d_out", "t"), _MEM, {"M2": (2.2, 6.0, 0.5)}, assumed),
        **_table(("d_in", "d_out", "t"), _T9021, {
            "M2.5": (2.7, 8.0, 0.8), "M3": (3.2, 9.0, 0.8), "M4": (4.3, 12.0, 1.0), "M5": (5.3, 15.0, 1.2),
            "M6": (6.4, 18.0, 1.6), "M8": (8.4, 24.0, 2.0)})),
}

# Deep groove ball bearings. d: bore; od: outside; w: width; r: corner radius.
BEARINGS = _table(("d", "od", "w", "r"), "DIN 625-1, table at boltsparts.github.io (igus's table agrees)", {
    "608": (8.0, 22.0, 7.0, 0.5), "625": (5.0, 16.0, 5.0, 0.5), "623": (3.0, 10.0, 4.0, 0.3)})

# Dowel pins: the length of the chamfer at each end, by pin diameter.
DOWEL_CHAMFERS = {d: standard(c, "ISO 2338:1997 table 1 (about), the standard's preview") for d, c in
                  ((2.0, 0.35), (3.0, 0.5), (4.0, 0.63), (5.0, 0.8), (6.0, 1.2), (8.0, 1.6))}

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


# Pan-head screws that cut their own thread in plastic, by thread diameter.
# No table was read: proportions from memory of ISO 7049 and sellers'
# drawings; the pilot hole is the 0.8 d of thread-forming screws (see
# docs/research/fdm-design-rules.md). Measure the screws in hand.
PLASTIC_SCREWS = {
    size: dict(d=standard(d), clear=assumed(d + 0.4, "hole the thread passes freely"),
               pilot=assumed(round(0.8 * d, 2), "hole the thread cuts into, 0.8 d; try it in your plastic"),
               head_d=assumed(round(1.9 * d, 1), "pan head, about 1.9 d; measure"),
               head_h=assumed(round(0.75 * d, 2), "pan head, about 0.75 d; measure"))
    for size, d in (("2", 2.0), ("2.2", 2.2), ("2.6", 2.6), ("2.9", 2.9), ("3", 3.0), ("3.5", 3.5), ("4", 4.0))
}


def plastic_screw(size):
    """A pan-head self-tapping screw for plastic by its diameter ('2.2',
    '3'): d, clear, pilot (the hole it cuts its thread in), head_d, head_h.
    All but d are assumed: measure your screws."""
    return dict(PLASTIC_SCREWS[str(size)], head="pan")


def screw(size, head="cap"):
    """The sizes of a metric screw ('M2' to 'M8'): d, clear (hole it passes),
    pitch, nut_af, nut_h, and its head: head_d, head_h, key, key_t (depth of
    the socket). head: 'cap' (ISO 4762), 'button' (ISO 7380), 'countersunk'
    (ISO 10642; also head_d_min, head_angle), 'hex' (ISO 4017; af and no
    key), 'set' (ISO 4026, no head)."""
    if head == "cap":
        return SCREWS[size]
    row = {k: v for k, v in SCREWS[size].items() if k in ("d", "clear", "pitch", "nut_af", "nut_h")}
    row.update(HEADS[head][size])
    row["head"] = head
    return row


def nut(size, kind="hex"):
    """A nut's numbers: d (thread), af (across flats), h (height). kind:
    'hex' (ISO 4032), 'thin' (ISO 4035), 'nyloc' (DIN 985), 'square' (DIN 562)."""
    return dict(NUTS[kind][size], d=SCREWS[size]["d"], kind=kind)


def washer(size, kind="plain"):
    """A washer's numbers: d_in, d_out, t. kind: 'plain' (ISO 7089) or
    'large' (DIN 9021, a penny washer)."""
    return dict(WASHERS[kind][size], kind=kind)


def bearing(name):
    """A ball bearing's numbers by its name ('608', '625', '623'): d (bore),
    od, w (width), r (corner radius)."""
    return dict(BEARINGS[str(name)])


def insert(size, brand="generic", length=None):
    """An insert's numbers, with `length` and `depth` (the blind hole:
    length + 1) filled in."""
    row = dict(INSERTS[brand][size])
    row["length"] = length if length is not None else row["lengths"][0]
    row["depth"] = row["length"] + 1.0
    row["size"], row["brand"] = size, brand
    return row
