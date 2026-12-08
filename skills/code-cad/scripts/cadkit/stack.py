"""Tolerance stack: will it still fit when every size is a little off?

    gap = Stack("lid over the board")
    gap.add("cavity height", +12.0, 0.2)        # sizes that open the gap: plus
    gap.add("standoff", -5.0, 0.2)              # sizes that close it: minus
    gap.add("board with parts", -6.2, 0.3, bias=0.0)
    gap.worst()   -> (nominal, least, most)
    gap.rss()     -> (nominal, least, most), statistically

Printed sizes are mostly off by a constant amount (holes small, outsides a
little large), not at random. Put that constant in `bias`; it adds up
directly and is not softened by the statistical sum.
"""

import math


class Stack:
    """A chain of sizes that leaves a gap: add what opens it as plus, what closes it as minus, each with its tolerance."""
    def __init__(self, what):
        self.what, self.rows = what, []

    def add(self, name, value, tol, bias=0.0):
        """value: signed size in mm. tol: plus or minus. bias: a constant
        error of this size, signed in the same sense as value."""
        self.rows.append((name, float(value), abs(float(tol)), float(bias)))
        return self

    def nominal(self):
        """The gap with every size as drawn."""
        return sum(r[1] for r in self.rows)

    def worst(self):
        """(largest, smallest) gap with every tolerance against you."""
        n = self.nominal() + sum(r[3] for r in self.rows)
        t = sum(r[2] for r in self.rows)
        return self.nominal(), n - t, n + t

    def rss(self):
        """(largest, smallest) gap by root sum of squares; only after constant offsets are taken out."""
        n = self.nominal() + sum(r[3] for r in self.rows)
        t = math.sqrt(sum(r[2] ** 2 for r in self.rows))
        return self.nominal(), n - t, n + t


def lint_stack(rep, part, stack, least=0.0, statistical=False):
    """A220: the gap of a stack stays at least `least` when sizes are off."""
    nom, lo, hi = stack.rss() if statistical else stack.worst()
    return rep.check("A220", part, "%s: least gap (nominal %.2f)" % (stack.what, nom), lo,
                     lo >= least - 1e-9, limit=">= %g, %s" % (least, "statistical" if statistical else "worst case"),
                     where="; ".join("%s %+.2f +/-%.2f" % r[:3] for r in stack.rows),
                     fix="more nominal gap, fewer sizes in the chain, or an adjustable feature (slot, shim)")
