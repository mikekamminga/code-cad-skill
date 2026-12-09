#!/usr/bin/env python3
"""Write skills/code-cad/references/cadkit-api.md from the library's own
docstrings, so the page cannot drift from the code.

    python3 tools/make_api.py
"""

import ast
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KIT = os.path.join(ROOT, "skills", "code-cad", "scripts", "cadkit")
OUT = os.path.join(ROOT, "skills", "code-cad", "references", "cadkit-api.md")
ORDER = ["shapes", "features", "fasteners", "hardware", "process", "params", "library", "assembly", "checks", "strength", "fem",
         "stack", "report", "baseline", "render", "review", "slicer", "bom", "coupons"]
IMPORT = dict(shapes="from cadkit import shapes as sh", features="from cadkit import features as ft",
              fasteners="from cadkit import fasteners as fa", hardware="from cadkit import hardware as hw")


def first(doc):
    """First paragraph of a docstring on one line."""
    if not doc:
        return ""
    return " ".join(l.strip() for l in doc.strip().split("\n\n")[0].splitlines())


def signature(node):
    args = node.args
    names = [a.arg for a in args.args]
    defaults = [None] * (len(names) - len(args.defaults)) + list(args.defaults)
    out = []
    for n, d in zip(names, defaults):
        if n == "self":
            continue
        out.append(n if d is None else "%s=%s" % (n, ast.unparse(d)))
    if args.vararg:
        out.append("*" + args.vararg.arg)
    if args.kwarg:
        out.append("**" + args.kwarg.arg)
    return "(%s)" % ", ".join(out)


def main():
    lines = ["# cadkit: every function", "",
             "Read when: before writing or changing shapes, checks or the build script.", "",
             "Written by `tools/make_api.py` from the docstrings; do not edit by hand. Lengths are mm, "
             "angles degrees. Shapes are FreeCAD `Part` shapes drawn as assembled, z up.", ""]
    for mod in ORDER:
        path = os.path.join(KIT, mod + ".py")
        tree = ast.parse(open(path).read())
        lines += ["## %s" % mod, "", "`%s`" % IMPORT.get(mod, "from cadkit import %s" % mod), "",
                  first(ast.get_docstring(tree)), ""]
        for n in tree.body:
            if not isinstance(n, ast.Assign):
                continue
            for t in n.targets:
                if not (isinstance(t, ast.Name) and t.id.isupper() and not t.id.startswith("_")):
                    continue
                v, shown = n.value, ""
                if isinstance(v, ast.Call) and getattr(v.func, "id", "") == "dict":
                    shown = "keys: " + ", ".join(k.arg for k in v.keywords if k.arg)
                elif isinstance(v, ast.Dict):
                    keys = [ast.literal_eval(k) for k in v.keys if isinstance(k, ast.Constant)]
                    shown = "keys: " + ", ".join(str(k) for k in keys)
                elif isinstance(v, (ast.Tuple, ast.List)) and all(isinstance(e, ast.Constant) for e in v.elts):
                    shown = ", ".join(str(e.value) for e in v.elts)
                elif isinstance(v, ast.Constant) and not isinstance(v.value, str):
                    shown = str(v.value)
                lines.append("- table `%s`%s" % (t.id, ": " + shown if shown else ""))
        if lines[-1].startswith("- table"):
            lines.append("")
        for n in tree.body:
            if isinstance(n, ast.FunctionDef) and not n.name.startswith("_"):
                lines.append("- `%s%s` %s" % (n.name, signature(n), first(ast.get_docstring(n))))
            elif isinstance(n, ast.ClassDef) and not n.name.startswith("_"):
                init = next((m for m in n.body if isinstance(m, ast.FunctionDef) and m.name == "__init__"), None)
                lines.append("- class `%s%s` %s" % (n.name, signature(init) if init else "",
                                                    first(ast.get_docstring(n))))
                for m in n.body:
                    if isinstance(m, ast.FunctionDef) and not m.name.startswith("_"):
                        lines.append("  - `.%s%s` %s" % (m.name, signature(m), first(ast.get_docstring(m))))
        lines.append("")
    with open(OUT, "w") as fh:
        fh.write("\n".join(lines))
    print("%s: %d lines" % (os.path.relpath(OUT, ROOT), len(lines)))


if __name__ == "__main__":
    main()
