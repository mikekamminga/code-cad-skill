"""Bought parts you have measured, kept in one place for every project.

A board, a fan or a connector that was measured for one project should not
be measured again for the next. Profiles are saved as small JSON files, with
the source of every number, in

    ~/.cadkit/parts/<name>.json        (or the folder in $CADKIT_PARTS)

In a project's parts.py:

    from cadkit import library
    BOARDS = {"my_board": library.part("my_board")}        # read from the library

    library.save("my_board", BOARDS["my_board"])           # after measuring, once

A project that reads from the library builds only where the library is. To
make a project stand alone, paste the profile in instead:
`python3 cad.py parts my_board` prints it as Python.

Plain Python: no FreeCAD needed.
"""

import json
import os

from .params import Dim, unverified


def folder():
    """Where the library is kept."""
    return os.environ.get("CADKIT_PARTS") or os.path.join(os.path.expanduser("~"), ".cadkit", "parts")


def _pack(v):
    if isinstance(v, Dim):
        return {"v": float(v), "src": v.src, "note": v.note}
    if isinstance(v, dict):
        return {str(k): _pack(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_pack(x) for x in v]
    return v


def _unpack(v):
    if isinstance(v, dict):
        if set(v) == {"v", "src", "note"}:
            return Dim(v["v"], v["src"], v["note"])
        return {k: _unpack(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_unpack(x) for x in v]
    return v


def path_of(name):
    """The file a profile is kept in."""
    return os.path.join(folder(), name + ".json")


def names():
    """The profiles in the library."""
    if not os.path.isdir(folder()):
        return []
    return sorted(f[:-5] for f in os.listdir(folder()) if f.endswith(".json"))


def save(name, profile, overwrite=False):
    """Keep a profile (a dict of sourced numbers) for other projects. An
    existing profile is not replaced unless overwrite is set. Returns the path."""
    path = path_of(name)
    if os.path.exists(path) and not overwrite:
        raise ValueError("%s is already in the library (%s); overwrite=True replaces it" % (name, path))
    os.makedirs(folder(), exist_ok=True)
    with open(path, "w") as fh:
        json.dump(_pack(profile), fh, indent=1, sort_keys=True)
    return path


def part(name):
    """A profile from the library, with the source of every number."""
    path = path_of(name)
    if not os.path.exists(path):
        raise KeyError("no part %r in %s (have: %s)" % (name, folder(), ", ".join(names()) or "none"))
    with open(path) as fh:
        return _unpack(json.load(fh))


def as_code(name):
    """The profile as Python to paste into parts.py."""
    lines = ['    "%s": dict(' % name]
    for key, v in part(name).items():
        if isinstance(v, Dim):
            lines.append("        %s=%s(%r%s)," % (key, v.src, float(v), ", %r" % v.note if v.note else ""))
        else:
            lines.append("        %s=%r," % (key, v))
    lines.append("    ),")
    return "\n".join(lines)


def summary():
    """[(name, label, numbers not yet measured)] for every profile."""
    out = []
    for n in names():
        p = part(n)
        out.append((n, p.get("label", "") if isinstance(p, dict) else "", len(unverified(p))))
    return out
