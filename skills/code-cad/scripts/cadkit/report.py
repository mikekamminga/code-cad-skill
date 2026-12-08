"""The build's findings: printed for people, written as JSON for tools.

Works like a linter's output. Every finding has a rule id (explained in
references/rules.md), a level, the part it is about, a number, the limit it
was held to, and where on the part it is.

    rep = Report("board case")
    rep.section("Printing")
    rep.check("P103", "body", "longest bridge", 7.2, 7.2 <= 10, limit="<= 10")
    ...
    sys.exit(rep.finish("9 parts", out_dir))

Levels: "error" fails the build, "warn" is printed and counted, "info" is a
number worth seeing. A check that fails is an error unless level says "warn".

A check that could not be run is NOT a pass. Say so with `not_checked(...)`:
the RESULT line counts these, so a reader sees what the "ok" does not cover.
"""

import json
import os
import time


class Report:
    """The findings of one build, printed as they come and summed up in one RESULT line."""
    def __init__(self, title=""):
        self.title = title
        self.rows = []
        self._section = ""
        self._t0 = time.time()

    # -- adding findings ------------------------------------------------------
    def section(self, title):
        """A heading in the output; later findings belong to it."""
        self._section = title
        print("\n== %s ==" % title)

    def check(self, rule, part, what, value, ok, unit="mm", limit="", where="",
              level="error", fix=""):
        """One finding. `ok` False makes it an error (or a warning with
        level="warn"). `fix` is one line on what to change. Returns ok."""
        ok = bool(ok)
        status = "ok" if ok else ("WARN" if level == "warn" else "FAIL")
        row = dict(rule=rule, section=self._section, part=part, what=what,
                   value=value, unit=unit, limit=limit, where=where,
                   level="info" if ok else level, ok=ok, fix=fix)
        self.rows.append(row)
        if isinstance(value, bool) or value is None:
            shown = ""
        elif isinstance(value, (int, float)):
            whole = isinstance(value, int) or (float(value).is_integer() and abs(value) >= 100)
            shown = ("%d" % value if whole else "%.2f" % value) + (" " + unit if unit else "")
        else:
            shown = str(value)
        line = "  %-5s %-4s %-18s %-46s %12s" % (status, rule, part[:18], what[:46] if ok else what, shown)
        if limit:
            line += "  (%s)" % limit
        print(line)
        if not ok:
            if where:
                print("        where: %s" % where)
            if fix:
                print("        fix:   %s" % fix)
        return ok

    def info(self, part, what, value="", unit="mm", rule="INFO"):
        """A line that only tells (a size, a count); never fails."""
        return self.check(rule, part, what, value, True, unit=unit)

    def warn(self, rule, part, what, value="", unit="", where="", fix=""):
        """A finding that does not fail the build but must be fixed or explained."""
        return self.check(rule, part, what, value, False, unit=unit, where=where,
                          level="warn", fix=fix)

    def not_checked(self, rule, part, what, why):
        """Something this build did not look at: no tool, no data, or no
        check exists for it. Counted in the RESULT line."""
        self.rows.append(dict(rule=rule, section=self._section, part=part, what=what, value=None,
                              unit="", limit="", where=why, level="skip", ok=True, fix=""))
        print("  %-5s %-4s %-18s %-46s  (%s)" % ("SKIP", rule, part[:18], what[:46], why))

    def assume(self, text):
        """An assumption the design rests on, for the list at the end."""
        self.rows.append(dict(rule="ASSUME", section=self._section, part="", what=text, value=None,
                              unit="", limit="", where="", level="assume", ok=True, fix=""))

    # -- reading them back ----------------------------------------------------
    def errors(self):
        """The failed findings."""
        return [r for r in self.rows if not r["ok"] and r["level"] == "error"]

    def warnings(self):
        """The warnings."""
        return [r for r in self.rows if not r["ok"] and r["level"] == "warn"]

    def skipped(self):
        """What was not checked."""
        return [r for r in self.rows if r["level"] == "skip"]

    def assumptions(self):
        """The assumptions, as text."""
        return [r["what"] for r in self.rows if r["level"] == "assume"]

    def ok(self):
        """True if nothing failed."""
        return not self.errors()

    def worst(self, rule, default=None, smallest=False):
        """The largest (or smallest) value reported under a rule."""
        vals = [r["value"] for r in self.rows
                if r["rule"] == rule and isinstance(r["value"], (int, float))]
        if not vals:
            return default
        return min(vals) if smallest else max(vals)

    # -- the end --------------------------------------------------------------
    def finish(self, summary, out_dir=None, name="report.json"):
        """Print the one RESULT line, write the JSON, return an exit code
        (0 ok, 1 errors). The RESULT line is what a person or an agent reads
        first; it must never say ok when a check failed."""
        errs, warns, skips = self.errors(), self.warnings(), self.skipped()
        if self.assumptions():
            print("\nAssumptions this design rests on:")
            for a in self.assumptions():
                print("  - " + a)
        if skips:
            print("\nNot checked:")
            for r in skips:
                print("  %s %s: %s (%s)" % (r["rule"], r["part"], r["what"], r["where"]))
        if warns:
            print("\nWarnings (each needs a fix or a reason in the report to the owner):")
            for r in warns:
                print("  %s %s: %s" % (r["rule"], r["part"], r["what"]))
        if errs:
            print("\nFailed checks:")
            for r in errs:
                print("  %s %s: %s%s" % (r["rule"], r["part"], r["what"],
                                         (" [" + r["where"] + "]") if r["where"] else ""))
        verdict = "ok" if not errs else "FAILED (%d)" % len(errs)
        tail = ", %d warning%s" % (len(warns), "" if len(warns) == 1 else "s") if warns else ""
        if skips:
            tail += ", %d not checked" % len(skips)
        print("\nRESULT: %s%s: %s" % (summary, tail, verdict))
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
            with open(os.path.join(out_dir, name), "w") as fh:
                json.dump(dict(title=self.title, ok=not errs, summary=summary,
                               errors=len(errs), warnings=len(warns), not_checked=len(skips),
                               assumptions=self.assumptions(),
                               seconds=round(time.time() - self._t0, 1),
                               findings=self.rows), fh, indent=1, default=str)
        return 0 if not errs else 1
