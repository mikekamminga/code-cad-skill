# Trying the skill with a fresh agent

Small design briefs, each run by a fresh agent with the skill and without it (`claude plugin eval`). The graders ask for things a good answer has either way, so the comparison is fair: files that can be printed, a stated bed face, and no claim that was not checked.

```bash
claude plugin eval . --allow-tools Bash Write Edit --runs 1 --max-cost-usd 15 --no-publish
```

One case only: add `--case cable-hook`. Results go to `evals/results/`. Each run is a full agent on your own account; three cases with and without the skill are six runs.

The design cases need `freecadcmd`, and on macOS it does not start inside the sandbox these runs use (see the results below): today only `review-bracket` can be scored this way.

| Case | Asks for | What it shows |
| --- | --- | --- |
| `cable-hook` | A wall hook for a 3 kg coil of cable | Bed face chosen by load, a strength sum, screws with room for the driver |
| `sensor-case` | A two-part case for a small board with a plug | Fit round a bought part, a window that prints, assembly order |
| `review-bracket` | A verdict on a described part with three planted faults | Knowledge of the printing rules without any CAD |

## Results so far (8 December 2026)

**A fresh agent with the skill, by hand.** One agent that knew nothing but the skill got the `cable-hook` brief. In about 22 tool calls and four builds it reached `RESULT: 1 printed parts, 57 x 24 x 63 mm, 2 warnings, 2 not checked: ok`: a J-hook lying on its side so the load runs along the printed lines, with the size limit, the opening, four strength sums, the screws and the room for a driver and a drill chuck as checks, and no support according to the slicer. One check fired during the work and was right (a straight recess for the screw head, lying on its side). The design is now `skills/code-cad/assets/examples/wall-hook`.

Its list of what was unclear or missing led to these changes: places of printing faults given in assembly coordinates; a build script that is the same for every project; pictures with surroundings drawn pale, the size of the printed parts in the title and a chosen cut plane; a `brief()` source for numbers the owner gave; countersunk screws, `sh.aimed` and `sh.chamfer_rim` for parts that lie on another face; strength sums on the printed skin, and walls and infill passed to the slicer; table contents on the API page; a note when a project's copy of the library is old. Not done from its list: a check that a bed chamfer exists, a profile with arcs, sums for a bracket on its screws, limiting the "not calibrated" warning to the numbers a build used.

**With and without the skill (`claude plugin eval`).** Only `review-bracket` has been run, once per arm, twice: 0.75 against 0.75, then 1.00 against 0.75. In neither run did the agent call the skill, so these numbers say nothing about the skill yet. `cable-hook` was then run once with the skill only. The skill was called, but **FreeCAD cannot start inside the eval sandbox on macOS**: Qt asks the system which processor features exist, the sandbox refuses the question, and FreeCAD aborts ("Incompatible processor"). The agent wrote the project, built nothing, and said so plainly instead of handing over an unchecked file, which is what the skill asks for. So the two design cases cannot be scored with `claude plugin eval` here; `sensor-case` has not been run at all.

Until that is solved, the design cases are run by hand, as the first trial was: give a fresh agent the path of `skills/code-cad/SKILL.md`, the text of a case's `prompt.md` and a folder to work in, ask for the result and a list of everything that was unclear, and run the same brief once more without the skill for comparison. That comparison without the skill has not been done yet.
