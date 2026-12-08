# Trying the skill with a fresh agent

Small design briefs, each run by a fresh agent with the skill and without it (`claude plugin eval`). The graders ask for things a good answer has either way, so the comparison is fair: files that can be printed, a stated bed face, and no claim that was not checked.

```bash
claude plugin eval . --allow-tools Bash Write Edit --runs 1 --max-cost-usd 15 --no-publish
```

One case only: add `--case cable-hook`. Results go to `evals/results/`. Each run is a full agent on your own account; three cases with and without the skill are six runs.

The cases need `freecadcmd` on the computer. The runs are sandboxed; if FreeCAD cannot start inside the sandbox, the design cases fail for both arms and only `review-bracket` says anything.

| Case | Asks for | What it shows |
| --- | --- | --- |
| `cable-hook` | A wall hook for a 3 kg coil of cable | Bed face chosen by load, a strength sum, screws with room for the driver |
| `sensor-case` | A two-part case for a small board with a plug | Fit round a bought part, a window that prints, assembly order |
| `review-bracket` | A verdict on a described part with three planted faults | Knowledge of the printing rules without any CAD |
