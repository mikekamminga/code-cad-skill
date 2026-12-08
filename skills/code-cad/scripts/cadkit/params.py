"""Numbers that know where they came from, and choosing between profiles.

A design stands on sizes of bought parts. A size read from a listing is not
a size measured with a caliper, and a design that mixes them without saying
so fails at the first print. So every such number carries its source:

    from cadkit.params import measured, datasheet, listing, assumed

    OLED = dict(
        pcb_l=listing(38.0),            # from the shop page
        pcb_t=assumed(1.2),             # from memory: MEASURE
        hole_pitch=measured(33.0, "caliper, 8 Dec"),
    )

The values behave as plain floats. `unverified(...)` lists every number that
is not yet measured or from a datasheet; the build prints that list as the
caliper list.
"""

import os

# Strongest first. "standard" is a number fixed by a standard (a 2.54 mm pin
# pitch, an M3 thread); "derived" is worked out from others.
# "guide" is a number from published design guides (process profiles).
SOURCES = ("measured", "datasheet", "standard", "derived", "brief", "guide", "listing", "assumed")
TRUSTED = ("measured", "datasheet", "standard", "derived", "brief")


class Dim(float):
    """A float with a source and an optional note."""

    def __new__(cls, value, src="assumed", note=""):
        if src not in SOURCES:
            raise ValueError("source %r: use one of %s" % (src, ", ".join(SOURCES)))
        obj = float.__new__(cls, value)
        obj.src = src
        obj.note = note
        return obj

    def __repr__(self):
        return "%s(%s)" % (self.src, float.__repr__(self))


def measured(value, note=""):
    """Measured on the real part (say with what, and when, in the note)."""
    return Dim(value, "measured", note)


def datasheet(value, note=""):
    """From the maker's drawing or datasheet (name it in the note)."""
    return Dim(value, "datasheet", note)


def standard(value, note=""):
    """Fixed by a standard."""
    return Dim(value, "standard", note)


def brief(value, note=""):
    """Fixed by the brief: the owner asked for this number (a load, a size
    limit, an opening). Nothing to measure; it is theirs to change."""
    return Dim(value, "brief", note)


def listing(value, note=""):
    """From a shop listing or its picture. Often rounded or wrong."""
    return Dim(value, "listing", note)


def assumed(value, note=""):
    """From memory or a guess. Measure before printing what depends on it."""
    return Dim(value, "assumed", note)


def source_of(value):
    """Where a number comes from ('measured', ..., or 'unlabelled')."""
    return getattr(value, "src", None)


def unverified(tree, path=""):
    """Every number in a nested dict of profiles that is not trusted.
    Returns [(path, value, source, note)]. Plain floats and ints count as
    'unlabelled': they should get a source."""
    out = []
    if isinstance(tree, dict):
        for key, val in tree.items():
            out += unverified(val, "%s.%s" % (path, key) if path else str(key))
    elif isinstance(tree, (list, tuple)):
        for i, val in enumerate(tree):
            out += unverified(val, "%s[%d]" % (path, i))
    elif isinstance(tree, Dim):
        if tree.src not in TRUSTED:
            out.append((path, float(tree), tree.src, tree.note))
    elif isinstance(tree, (int, float)) and not isinstance(tree, bool):
        out.append((path, float(tree), "unlabelled", ""))
    return out


# --- choosing profiles and changing design numbers from the command line -----
def choose(tables, defaults, env=None):
    """Pick one profile per kind of part.

    tables    {"FAN": {"p12": {...}, "s12038": {...}}, ...}
    defaults  {"FAN": "p12", ...}
    An environment variable with the kind's name picks another profile:
        FAN=s12038 freecadcmd build.py
    Returns (chosen profiles by kind, chosen keys by kind).
    """
    env = os.environ if env is None else env
    keys, chosen = {}, {}
    for kind, table in tables.items():
        key = env.get(kind, defaults[kind])
        if key not in table:
            raise SystemExit("%s=%s is not known; choose from: %s"
                             % (kind, key, ", ".join(sorted(table))))
        keys[kind], chosen[kind] = key, table[key]
    return chosen, keys


def overrides(defaults, env=None, var="SET"):
    """Design numbers changed from the command line:
        SET="WALL=2.4,ARM_L=60" freecadcmd build.py
    Only names that exist in `defaults` are accepted, so a typing error stops
    the build. Returns {name: value}."""
    env = os.environ if env is None else env
    text = env.get(var, "").strip()
    out = {}
    if not text:
        return out
    for item in text.split(","):
        if not item.strip():
            continue
        if "=" not in item:
            raise SystemExit('%s: "%s" is not NAME=value' % (var, item))
        name, value = [s.strip() for s in item.split("=", 1)]
        if name not in defaults:
            raise SystemExit("%s: %s is not a design number of this model" % (var, name))
        old = defaults[name]
        out[name] = type(old)(value) if isinstance(old, (int, str)) and not isinstance(old, bool) \
            else float(value)
    return out


def variant_name(keys, defaults, over):
    """A folder name for a build that differs from the default, '' for the
    default. A variant never overwrites the default design's files."""
    bits = ["%s-%s" % (k.lower(), v) for k, v in sorted(keys.items()) if v != defaults[k]]
    bits += ["%s-%g" % (k.lower(), v) if isinstance(v, float) else "%s-%s" % (k.lower(), v)
             for k, v in sorted(over.items())]
    return "_".join(bits)
