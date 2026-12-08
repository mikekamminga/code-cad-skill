"""The list of what to buy and what to print, collected while the model is built.

    bom = Bom()
    bom.buy("M3 x 10 cap screw", 4, "fastener")
    bom.buy("Heat-set insert M3 x 5", 4, "fastener", note="brand as measured")
    bom.print_("lid", 1, "PETG", grams=41)
    bom.write(out_dir)      # bom.md and bom.json
"""

import json
import os


class Bom:
    """The list of what to buy and what to print."""
    def __init__(self):
        self.bought, self.printed = [], []

    def buy(self, what, count=1, kind="part", note=""):
        """A bought item."""
        for row in self.bought:
            if row["what"] == what and row["kind"] == kind:
                row["count"] += count
                return
        self.bought.append(dict(what=what, count=count, kind=kind, note=note))

    def print_(self, name, count, material, grams=None, bed_face="-z", minutes=None, settings=""):
        """A printed part. settings: what the slicer must be set to for this
        part beyond its standard ("4 walls, 30 % infill")."""
        self.printed.append(dict(name=name, count=count, material=material, grams=grams,
                                 bed_face=bed_face or "-z", minutes=minutes, settings=settings))

    def markdown(self):
        """The list as markdown tables."""
        out = ["## To buy", "", "| Count | What | Kind | Note |", "| --- | --- | --- | --- |"]
        out += ["| %d | %s | %s | %s |" % (r["count"], r["what"], r["kind"], r["note"])
                for r in sorted(self.bought, key=lambda r: (r["kind"], r["what"]))]
        out += ["", "## To print", "", "| Count | Part | Material | Bed face | Grams each | Minutes each | Slicer settings |",
                "| --- | --- | --- | --- | --- | --- | --- |"]
        out += ["| %d | %s | %s | %s | %s | %s | %s |" % (
            r["count"], r["name"], r["material"], r["bed_face"],
            "%.0f" % r["grams"] if r["grams"] else "", "%.0f" % r["minutes"] if r["minutes"] else "",
            r["settings"] or "standard")
            for r in self.printed]
        return "\n".join(out) + "\n"

    def write(self, out_dir):
        """bom.md and bom.json into out_dir."""
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "bom.md"), "w") as fh:
            fh.write(self.markdown())
        with open(os.path.join(out_dir, "bom.json"), "w") as fh:
            json.dump(dict(bought=self.bought, printed=self.printed), fh, indent=1)
