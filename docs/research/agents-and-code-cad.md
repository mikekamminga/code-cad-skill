# AI agents designing parts in code-first CAD: what others have learned

Research date: 2026-12-08. Web research only.

## How to read this

Every claim carries one of three labels.

- **READ**: I opened the page and it says this. URL given.
- **PREVIEW**: I only saw a search snippet or an aggregator summary. URL given. Treat as a lead, not a fact.
- **MEMORY**: no source opened. Treat as unverified background.

Pages were read through a fetch tool that summarises long pages, so exact wording and numbers in READ items should be re-checked at the URL before you quote them publicly. Star counts and "last commit" dates were mostly not visible on the fetched pages; where I give no date, I could not see one.

Things I tried and could not open are listed in section 8.

---

## 1. People using LLM agents to design CAD parts in practice (2024 to 2026)

### 1.1 What practitioners report

**The render loop is the single most repeated success factor.**

- READ. A Hacker News user (arjie) on Claude Code with OpenSCAD: the fact that it can generate preview PNGs, inspect them and cycle back "is pretty valuable"; simple parts work, slightly more complex ones are harder. Another commenter (fragmede) reports the same loop. https://hn.svelte.dev/item/46591100
- READ. arjie's own write-up: earlier attempts with plain Python mesh code gave self-intersecting meshes; OpenSCAD worked. Even with renders, Claude could not place magnet holes correctly. The fix was to have Claude calculate the ramp angle and hole positions in code instead of eyeballing them. Real losses came from things no geometry check sees: magnet polarity (three magnets and two prints lost) and glue. https://wiki.roshangeorge.dev/w/Blog/2026-01-11/Modeling_With_Claude
- READ. A Classmethod engineer with no CAD experience (Claude Code, OpenSCAD, Bambu A1 mini, PETG). The loop was: write .scad, render PNG with the CLI, Claude views it, fix, repeat. A CLAUDE.md held rules (all dimensions as parameters, a `clearance` variable, walls at least 1.6 mm, build size). What went wrong: the first design from photos and caliper numbers looked nothing like the part and was scrapped; the part was rotated 90 degrees for support-free printing, which turned the screw holes horizontal, and the clearance calibrated on vertical holes no longer fitted. Two prints failed and the holes were drilled out. Stated lessons: printed holes come out about 0.2 mm small; vertical and horizontal holes finish differently; unclear requirements make the work drift. https://dev.classmethod.jp/en/articles/summer-project-2026-claude-code-openscad-3dprint/
- READ. In the text-to-cad Hacker News thread, several users describe rendering PNGs from several angles; one (david_mchale, Opus 4.7, OpenSCAD) says the output "still needs heavy manual checking to generate anything usable" and suggests orthographic views from all sides as a smoke test. He also hit context compaction often with 10 to 40 KB model files. https://hn.svelte.dev/item/47970497

**Renders are not enough, and sometimes do not help at all.**

- READ. pedropaulovc (SolidWorks API via Claude Code): multi-view PNG feedback did not help; "Claude could not differentiate up from down, features etc." https://hn.svelte.dev/item/46591100
- READ. The build123d-mcp author lists "trusting render_view as proof of geometry" as a common mistake and says to render only after numeric checks pass. https://raw.githubusercontent.com/pzfreo/build123d-mcp/main/llms.md
- READ. The text-to-cad skill says snapshots show arrangement only; numbers come from geometry. https://raw.githubusercontent.com/earthtojake/text-to-cad/main/skills/cad/SKILL.md
- This matches the research in section 4: tests on geometry beat rendered-image feedback for meeting a written specification.

**Spatial reasoning is weak; numbers and relationships work better than free placement.**

- READ. WillNickols (author of an LLM add-in for SolidWorks): models often picked the wrong sketch plane; when scripting the API directly "probably 75% of what they wrote just failed to run". https://hn.svelte.dev/item/46591100
- READ. akiselev (PCB work with Opus 4.5): "The key is to absolutely minimize how often the LLMs think about numbers and have them think in relationships instead"; use high-level commands and relative placement rather than absolute coordinates. Same URL.
- READ. A commenter (contingencies) who uses LLMs with OpenSCAD regularly lists failure modes: axis errors after nested rotate() calls, `center=true` ignored, inconsistent naming, tolerance problems, shared faces. Suggested guardrails: every subtraction must reduce volume; no subtraction may give zero volume; no shared faces; orthographic checks for axis orientation; a semantic naming tree. https://hn.svelte.dev/item/47183039
- READ. Another commenter (nszceta): "Even the best LLMs have an extremely poor sense of geometric relationships in my testing"; recommends B-rep (build123d) over mesh tools. Same URL.
- READ. KerrickStaley built an eval and found the best models produce usable models "to some degree", but outputs were often flawed in ways the eval did not measure. Same URL.
- READ. A dev.to post names coordinate-frame confusion, losing track of solid versus void after two or three nested booleans, and local/world coordinate mixing in nested modules. It proposes a structured intermediate form plus validation. Its numbers ("catches maybe 90%", "collapses past about 20 lines") have no data behind them. Treat as anecdote. https://dev.to/alanwest/why-llms-fail-at-openscad-code-generation-and-how-to-fix-it-2bel

**Describing shape in words is the bottleneck for the human.**

- READ. alnwlsn wrote a dimension-by-dimension prompt for a finned cylinder and the result still lacked clearance for nuts: "What a nightmare to describe all this in text!". Eisenstein: simple parts work; for harder ones you need to be an expert in the field already. randusername: unworkable without "a visual dictionary of terms". https://hn.svelte.dev/item/47970497
- READ. On the OpenSCAD mailing list, David Bernat: "natural language does not encode spatial relationships"; closed-loop iteration is "the singularly most important benchmark"; the tool should keep a list of "gotchas". Torsten Paul (OpenSCAD maintainer): "I have not seen any case yet where an even slightly more complicated design actually worked." https://lists.openscad.org/empathy/thread/MMBDQ2GII35X3VXSTHQSQTERB77W3YKN
- READ. morganherlocker generated an enclosure with Opus, printed it, then found text iteration slow and went back to FreeCAD by hand. https://hn.svelte.dev/item/46591100

**Small steps, modules, and tests.**

- READ. From a later OpenSCAD thread: georgemcbay advises against asking for complex geometry in one shot; oscillonoscope says PythonSCAD was easier for LLMs and "enabled functional tests", with Claude one-shotting a multi-part assembly that pure OpenSCAD garbled; YuechenLi cites SVG section views and ray-query depth checks on STEP as diagnostics. Opinions on framework split: arjie found build123d worked in more cases than OpenSCAD with current agents; ponyous (sells an AI CAD tool) found the opposite in his tests. https://news.ycombinator.com/item?id=49984349
- READ. The text-to-cad author says a per-STEP "topology sidecar" (a listing of faces, edges and vertices the model can read without loading the STEP) "ended up working much better than I expected". This is the only first-hand report I found on naming faces for an agent. Commenters found errors in his showcase parts (missing hole positions, gussets overlapping holes, a through-hole that does not go through). https://hn.svelte.dev/item/47970497

**Hype check.**

- PREVIEW. A Lifehacker Japan piece (from MakeUseOf) says Claude Code with FreeCAD halved design-to-print time. A secondary analysis notes the claim came without the parts compared or whether failed prints were counted. No data. https://www.lifehacker.jp/article/2610-claude-code-replaced-cad-software-printing-parts-half-time/ and https://windowsforum.com/news/claude-code-speeds-freecad-workflows-not-replaces-cad.441794/
- PREVIEW. A Towards AI article "I Taught Claude to Design 3D-Printable Parts" describes a CadQuery skill with multi-view previews. The page returned 403, so I could not read it. https://pub.towardsai.net/i-taught-claude-to-design-3d-printable-parts-heres-how-675f644af78a
- READ. A HackerNoon article titled as a test of LLM CAD for manufacturability contains no results; it is a plan. Its check list is still useful (one solid, valid, positive volume, bounding box within 0.5 mm, holes within 0.1 mm, still one valid solid after a 25% change to key parameters). https://hackernoon.com/can-ai-write-cad-testing-llm-generated-3d-models-for-manufacturability

### What to adopt

- Keep your loop (script, build, checks, renders, one RESULT line). It is what every working report converges on.
- Put numeric checks ahead of pictures. Use pictures to catch wrong overall shape, wrong orientation and missing features, and for the human review.
- Have the agent compute positions in code from named reference geometry and relationships. Do not let it type coordinates it worked out "by eye".
- Add cheap boolean guards: after each cut the volume must drop and must not reach zero; after each union the result must be one solid.
- Make print orientation part of the model, and tie fit clearances to hole orientation (vertical versus horizontal).
- Keep a gotchas list in the skill and add to it each time you correct the agent.
- Ask for missing dimensions before modelling; record every assumed value as a named parameter.
- Keep model files small and modular. Large single files trigger context compaction.

### What to avoid

- One-shot generation of a whole complex part.
- Treating "it rendered" or "it exported" as "it is right".
- Expecting geometry checks to catch non-geometric errors (magnet polarity, glue faces, screw access in the real assembly). These need an explicit checklist.
- Long text-only back-and-forth on shape. When the agent has failed twice on the same feature, change the approach or hand it to the human.

---

## 2. Existing agent tooling

All "stars" figures are as shown on the day I read the page.

### 2.1 Skills and plugins

| Tool | What it does | Feedback to the model | Licence | Activity |
|---|---|---|---|---|
| **earthtojake/text-to-cad** (skill `cad`, plus skills for boards, DFM, stress, drawings, slicing) | build123d models as Python functions, run through a `cad` CLI and local server with live viewer | Run output (part count, bounds, joints); `inspect` with element references and `made_by` (function, file, line that created a face); `snapshot` (views, sections, exploded, per-part colour, x-ray); `interference`; `dfm` with exit codes 0 OK, 1 FAILED, 3 NOT CHECKED, 2 refused | MIT | Skill pins `cad==0.11.23`; active |
| **flowful-ai/cad-skill** (`parametric-3d-printing`) | CadQuery scripts to STL with phased previews | `run_cadquery_model.py` returns JSON (`success`, `stderr`, `watertight`, `bboxes`, `fits_bed`); six-view PNG with dimension footer; `--strict` fails on non-watertight; `mating.py` checks no collision and that the joint locates | PolyForm Noncommercial 1.0.0 | 787 stars, 24 commits |
| **andreahaku/openscad_claude_skill** | OpenSCAD design, STL-to-SCAD reconstruction, printer calibration | Quick (1 view) and preview (4 views) PNG; STL compare with difference images and an accuracy percentage; `assert()` in models; printability analysis listed but not explained | MIT | 35 stars, 20 commits; SKILL.md is 762 lines (over the 500-line guidance) |
| **JonFermin/cadsmith** | build123d or CadQuery models, Three.js preview, mechanism analysis | Reviewer and fixer subagents; `mech check` with PASS/WARN/FAIL/INVALID and exit codes 0 to 3; pytest against closed-form results | MIT | 17 stars, 21 commits |
| **gAmUssA/cadquery-skills** | Five CadQuery skills (planner, code generation, assembly constraints, export, versioning) | Little; one smoke test | MIT | Small |
| **fingerskier/build123d-claude-plugin** | Plugin plus MCP server; execute, export, render | Model properties and multi-angle PNG/SVG | MIT | 2 stars, 16 commits |

Sources (all READ): https://raw.githubusercontent.com/earthtojake/text-to-cad/main/skills/cad/SKILL.md , https://raw.githubusercontent.com/earthtojake/text-to-cad/HEAD/README.md , https://github.com/flowful-ai/cad-skill , https://raw.githubusercontent.com/flowful-ai/cad-skill/main/SKILL.md , https://raw.githubusercontent.com/flowful-ai/cad-skill/main/design-review.md , https://github.com/andreahaku/openscad_claude_skill , https://github.com/JonFermin/cadsmith , https://raw.githubusercontent.com/gAmUssA/cadquery-skills/HEAD/README.md , https://github.com/fingerskier/build123d-claude-plugin

Details worth copying from these, all READ:

- **text-to-cad, checking rules.** Read run output first. Choose the check to fit the change. Review assemblies from the inside out (parts alone, then moving groups, then joints at both ends of travel, then the whole). "A check that fails to run has shown nothing." Test a custom check against a planted fault first. Report what the checks did not cover. Do not silently drop or shrink specified features to make a build pass. Missing or conflicting dimensions belong to the person; any value chosen in their place is an assumption to report.
- **text-to-cad, printing check** (`manufacturing-printing.md`): build volume, overhangs and bridges, walls (supported and unsupported), lying skins, knife edges, holes, pins, trapped volumes, clearances between bodies, stair-stepping, support volume, warping risk by material, printer file read from a slicer 3MF. FDM figures it uses: overhang 45 degrees, flat bridge up to 5 mm, horizontal round hole unsupported up to 10 mm, standing wall at least 0.8 mm (two beads of a 0.4 mm nozzle), holes and pins at least 1 mm. It states what it does **not** check (tree supports, lattices, tolerance stack-ups, fits made after printing) and returns "families not measured". It ranks candidate print orientations without judging them. Heat-set inserts are not covered. https://raw.githubusercontent.com/earthtojake/text-to-cad/main/skills/cad/references/manufacturing-printing.md
- **text-to-cad, placement** (`positioning.md`): prefer joints between datums over hand-solved coordinates; label every part and compound; a vendor part keeps its vendor origin, so measure its mounting features rather than assume; verify mating faces by signed gap along the normal plus parallelism angle, and note this does not prove lateral alignment and accepts a flipped part. https://raw.githubusercontent.com/earthtojake/text-to-cad/main/skills/cad/references/positioning.md
- **text-to-cad, inspection** (`inspection-and-validation.md`): elements are named by feature history, and names survive dimension edits where numbers may not; unmeasured pairs are not a pass; parts clear as built can still collide in a pose; a reversed solid can pass topology checks, so check signed volume. https://raw.githubusercontent.com/earthtojake/text-to-cad/main/skills/cad/references/inspection-and-validation.md
- **text-to-cad, snapshots** (`snapshot-review.md`): presets follow world axes, not the part's own front; cameras auto-fit, so fix the camera when comparing pictures; look straight at a section cut; faces the mesher left without triangles are drawn missing, so the picture is then not the whole model. https://raw.githubusercontent.com/earthtojake/text-to-cad/main/skills/cad/references/snapshot-review.md
- **cad-skill, workflow and pitfalls.** Three phases with a preview after each: base shape, then features, then fillets and chamfers (largest radius first). Never wrap fillets in `try/except` to shrink the radius silently. Add a small epsilon to through-cuts. Lofts are fragile. Fix non-watertight meshes at the source. Failure signatures table: feature missing means a boolean failed silently; detached standoffs mean a union with no contact; cutout in the wrong place means origin confusion. The mating check requires that a shift of clearance plus 0.1 mm along each axis causes intersection, which proves the joint actually locates.
- **cad-skill, defaults.** Wall 1.2 mm minimum and 2.0 recommended, hole clearance 0.2 to 0.3 mm, bridge under 20 mm, overhang under 45 degrees, PETG about +0.1 mm clearance. Note these differ from text-to-cad's figures (bridge 5 mm versus 20 mm; wall 0.8 versus 1.2 mm). Neither set is backed by tests on the page. Your own measured values should win.
- **openscad_claude_skill.** A calibration comb printed once feeds a printer profile; until the profile is marked measured, the skill uses defaults and says so. `fit_clearance()` presets: press 0.15, close 0.25, slide 0.30, loose 0.40 mm. Its claimed 100% pass rate on its own 20 assertions is self-reported.

### 2.2 MCP servers

| Server | What it does | Feedback to the model | Needs | Licence | Activity |
|---|---|---|---|---|---|
| **pzfreo/build123d-mcp** | Persistent build123d session in a sandboxed worker | `measure` (volume, area, bbox, topology, wall thickness by ray casting), `validate`, `clearance`, `interference`, `cross_sections`, `inspect_features` (holes, bosses, with face descriptors), `render_view` (PNG/SVG/DXF, clip planes, labels), `diff_step`, `design_audit` (perturbs parameters and reports fragile ones), snapshots, `last_error`, `repair_hints` | pip/uvx; Python 3.11 to 3.14 | Apache-2.0 | 192 stars, 613 commits, very active |
| **neka-nat/freecad-mcp** | Drives a running FreeCAD through an addon RPC server | Screenshots, object queries, Python execution, FEM; a text-only option exists | FreeCAD GUI open (docs mention headless scripts) | MIT | About 3.6k stars, 300 commits |
| **spkane/freecad-addon-robust-mcp-server** | 80 tools by its own tables (it advertises 150+) | `inspect_object`, console output; screenshots in GUI mode only | FreeCAD 1.0.2+; headless supports modelling but no screenshots; embedded mode crashes on macOS | Apache-2.0 | 286 stars, 170 commits |
| **openscad-mcp** (the quellant URL now shows RobertCoop/openscad-mcp) | 12 tools around the OpenSCAD CLI | `render` with modes: views, section with scale bar, parts in separate colours, before/after compare; `grounded=true` gives an orthographic view with a stated mm per pixel; `annotate=true` adds scale bar, axis triad and bounding-box dimensions; every response carries parsed errors, warnings and hints because OpenSCAD can exit 0 with a blank scene | OpenSCAD installed; BOSL2 separately | MIT | 184 stars, 47 commits |
| **KittyCAD/zoo-mcp** | KCL execution and modelling sessions on Zoo's engine | Mock preflight then real run with diagnostics by severity; snapshots | Zoo account and hosted API; no self-hosted option described | MIT | 12 stars, about 300 commits |

Sources (all READ): https://github.com/pzfreo/build123d-mcp , https://raw.githubusercontent.com/pzfreo/build123d-mcp/main/llms.md , https://raw.githubusercontent.com/pzfreo/build123d-mcp/main/research.md , https://github.com/neka-nat/freecad-mcp , https://github.com/spkane/freecad-addon-robust-mcp-server , https://github.com/quellant/openscad-mcp , https://github.com/KittyCAD/zoo-mcp

Notes:

- READ. build123d-mcp's workflow: build incrementally; after every boolean run `measure()` and check the face count, because a failed cut leaves counts unchanged; for assemblies run `clearance()`; render only after numeric checks pass and use a clip plane for bores and walls; snapshot before risky changes; `validate()` immediately before export. Its common-mistakes list: CadQuery idioms in build123d code; forgetting `.part`; butting added features exactly coplanar with the base (overlap slightly instead); placing mated parts with raw moves instead of joints; assuming a failed run left the session clean.
- READ. build123d-mcp claims that on the public CADGenBench leaderboard it raised the same model's score from 0.360 to 0.457 and validity from 88% to 100%. This is the author's own figure. A third-party snapshot of the leaderboard (section 4) is consistent with the tool mattering, but entries mix harness and model.
- READ. Both FreeCAD MCP servers and build123d-mcp warn that they execute model-written Python with your permissions. build123d-mcp adds an AST check, restricted builtins and timeouts and still says container isolation is needed for untrusted input.
- PREVIEW. Autodesk released an official local Fusion MCP server in April 2026; Onshape Labs ships a FeatureScript MCP server; hedless/onshape-mcp exposes 45 REST tools; ahujasid/blender-mcp is the most installed 3D MCP server (about 20k stars) and Blender Lab released an official one. I did not open these. Blender is mesh modelling, so it is a poor fit for dimensioned parts (one HN commenter makes the same point: meshes are not parameterised). https://chatforest.com/reviews/cad-3d-modeling-mcp-servers/ and https://snyk.io/articles/9-mcp-servers-for-computer-aided-drafting-cad-with-ai
- READ. vibe-cading (AGPLv3, CadQuery): a library of parametric generators (screws, nuts, heat-set inserts, bearings, gears, hinges) where each component has a `.to_cutter(profile=...)` method, so a screw cuts its own clearance or counterbore into the host; fit tolerances come from a per-printer profile calibrated once. The post got no visible replies. https://groups.google.com/g/cadquery/c/9R5y9g78Xc0

### What to adopt

- Exit codes that separate OK, FAILED, NOT CHECKED and refused. Your single RESULT line should say which checks could not be evaluated.
- A hand-off block: what was made, checks run and results, what no check covered, every assumption.
- Provenance from geometry back to code: when a check flags a face or a pair of parts, name the function and line that made it.
- Renders with a stated scale, an axis triad, a per-part colour mode and a section mode, from fixed cameras.
- Bought parts that carry their own cutters and mounting datums (you already have profile dictionaries; add "cut your own clearance" and "here are my mounting frames").
- A printer and material profile that is marked "default" or "measured", and say which in the result.
- A parameter-fragility audit like `design_audit`.
- A mating check that proves the joint locates, not only that it does not collide.
- Pin the library version in SKILL.md and have the skill check it before first use.

### What to avoid

- Depending on a GUI process for feedback. FreeCAD MCP screenshots need the GUI; your headless matplotlib route avoids that.
- Tools whose "printability analysis" is not explained. Ask what each check computes.
- Copying other projects' default numbers as if they were measured.
- A SKILL.md that grows past the size guidance (one of the skills above is at 762 lines).
- Silent fallbacks (retrying a fillet with a smaller radius without telling anyone). One vendor does this to cut failures; for functional parts it hides a change in the design.
- PolyForm Noncommercial and AGPL code if you want your skill to be freely reusable: read, do not copy.

---

## 3. Which code-CAD framework suits agents best

### 3.1 Evidence on model accuracy by language

- READ. **CADClamp** (one-person benchmark, 1 star, Apache-2.0, deterministic scoring, no LLM judge, FDM printability scored). Version 0.2-dev: 47 prompts, seven languages, one attempt per prompt, each cell about plus or minus 0.08.

  | Model | build123d | OpenSCAD | CadQuery | FreeCAD |
  |---|---|---|---|---|
  | claude-opus-5-5 | 0.942 | 0.997 | 0.903 | 0.947 |
  | claude-fable-5-1 | 0.927 | 0.992 | 0.943 | 0.929 |
  | gpt-6-astra | 0.936 | 0.936 | 0.946 | 0.920 |
  | gpt-5.1 | 0.043 | 0.356 | 0.208 | 0.360 |

  For frontier models the four open languages sit within the error bars of each other, with OpenSCAD slightly ahead for the Claude models. For an older model the language matters a lot (build123d collapses, mostly from invented API calls). The author's finding: when a frontier model's part builds, it prints about equally well whatever the language; rankings come from whether the code runs and meets the spec. Small benchmark, single author, single attempt: indicative only. https://github.com/ChristianNHill/cadclamp
- READ. **GrandpaCAD blog** (vendor of an AI CAD service; 19 scenarios, one run each, hand-graded). Failed builds: Gemini 3.5 Flash had 7 in OpenSCAD versus 21 to 27 in CadQuery and 28 to 30 in build123d; Claude Opus 5.5 had 7 in OpenSCAD versus 6 in build123d; GPT-6.1 Sol had 0 versus 2, with build123d graded slightly higher on quality (0.72 versus 0.66) at about 40% more cost. About a third of the cheap model's build123d errors were invented API names and another third were the kernel refusing fillet radii. A generated API reference plus a fillet helper cut failures from 28 to 12 to 15. The author calls the quality gap "a hint, not a result". https://grandpacad.com/en/blog/openscad-vs-cadquery-vs-build123d
- READ. **P3D-Bench**: validity for top models is 0.91 to 0.94 in CadQuery versus 1.000 in OpenSCAD on image-to-3D. CadQuery failures: parameter errors about 55%, kernel failures 24 to 27%, undefined references about 16%. https://arxiv.org/html/2606.11152v1
- READ. **Parametric CAD Bench v3** runs all agents in a pinned FreeCAD 1.1.0 environment and requires a native PartDesign model. Claude Code with Opus 5.5 scored 61.03% overall and 84.66% on drawing-to-CAD. So current agents can author FreeCAD Python at a useful level. 30% of all trials scored zero, 83% of those on geometry. https://arxiv.org/html/2611.02659
- READ. A 2025 paper with GPT-4 writing FreeCAD scripts (10 cases, one run each): 3 of 10 matched the prompt; the gear case called `Part.makeGear`, which does not exist; two cases never converged in 50 retries. Old model, tiny sample. https://arxiv.org/html/2508.00843v1
- READ. Research datasets are almost all CadQuery: CADPrompt, Text-to-CadQuery (about 170k pairs), CAD-Recode, CAD-Coder (163k pairs), CADTests. CadQuery therefore has the most fine-tuning data; that does not show up as an advantage for frontier general models in the two comparisons above. Sources in section 4.
- PREVIEW. One Reddit user in 2024 found generated build123d code did not run and guessed the library was unfamiliar to LLMs. Single anecdote, old models.

**Reading of the accuracy evidence.** No source shows build123d or CadQuery making a frontier model more accurate than FreeCAD's Part API. The only head-to-head that includes FreeCAD puts it level. OpenSCAD is the most forgiving language (it has no fillet operation that can fail), and weaker models do clearly better in it.

### 3.2 Evidence on everything else

| Criterion | FreeCAD Python (Part API) | build123d | CadQuery | OpenSCAD | Others |
|---|---|---|---|---|---|
| Install | App install; I found no pip route (MEMORY: usually an app bundle, AppImage or conda) | READ: `pip install build123d`, Python 3.11 to 3.14 | READ: pip, `requires-python >=3.11`; the PyPI text still says 3.9 to 3.12 | App or CLI binary | KCL needs Zoo's hosted engine (READ); Replicad and JSCAD are JavaScript (MEMORY) |
| Kernel wheels | Bundled in the app | READ: `cadquery-ocp` 8.0.1.1.0 has wheels for CPython 3.11 to 3.14 on Windows x86-64, Linux x86-64 and ARM64, macOS x86-64 and ARM64; each 48 to 68 MB | Same OCP wheels | n/a | |
| Geometry | B-rep (OpenCascade) | B-rep (same kernel; READ: "the same kernel behind FreeCAD") | B-rep (same kernel) | Mesh/CSG; READ (HN): mesh-only export, no fillet operation | KCL: B-rep on Zoo's own engine (MEMORY) |
| STEP export, fillets, face queries | Yes | Yes; READ: selectors are Python (`filter_by`, `sort_by`); example selects a concave edge and fillets it | Yes; string selectors (MEMORY) | No STEP (MEMORY); fillets via BOSL2 or built from solids | |
| Assemblies | Assembly workbench; via script it is mostly manual placement (MEMORY) | READ: joints (Rigid, Revolute, Linear, Cylindrical, Ball), labelled compounds | READ (via a skill): `cq.Assembly` with constraint-based mates | Modules and transforms | |
| Parts libraries | Your own profile dictionaries; a parts library exists in the FreeCAD ecosystem (MEMORY) | READ: `bd_warehouse`, Apache-2.0, pip, 119 stars; contents not shown on the page I read (MEMORY: fasteners with clearance, tap and insert holes, bearings, threads, gears) | `cq_warehouse` (MEMORY: same author, older) | READ: NopSCADlib "vitamins" with BOM and assembly-view automation; BOSL2 | |
| Release pace | n/a | READ: 0.14.0 on 2026-12-04; five releases in 2026; pre-1.0 API | READ: 2.8.0 on 2026-06-21; two releases yanked in 2025 | Slow; nightly builds with Manifold are much faster (READ, HN) | |
| Speed | Not measured in any source | READ: one comparison found it about 25% slower and 40% dearer per model than OpenSCAD | READ (HN): one user reports 30+ second renders | Fast with Manifold | |
| Agent ecosystem | Two MCP servers; one benchmark built on it | Default of the CADGenBench baseline; build123d-mcp; text-to-cad; most leaderboard entries | Most research datasets; two skills | Many hobby reports; several MCP servers; one skill | |
| Headless feedback | Needs GUI for screenshots (READ); you render with matplotlib instead | PNG via VTK/PyVista in-process, SVG with hidden-line removal (READ) | Same family | CLI PNG render | |

Sources (READ unless marked): https://pypi.org/project/build123d/ , https://pypi.org/project/cadquery/ , https://pypi.org/project/cadquery-ocp/ , https://build123d.readthedocs.io/en/latest/ , https://build123d.readthedocs.io/en/latest/explanation/introduction.html , https://build123d.readthedocs.io/en/latest/explanation/openscad.html , https://github.com/gumyr/bd_warehouse , https://raw.githubusercontent.com/nophead/NopSCADlib/master/docs/usage.md , https://news.ycombinator.com/item?id=49984349

Two caveats on libraries:

- PREVIEW. Installing CadQuery and build123d in one environment can break because each pins its own `cadquery-ocp` version; separate environments are recommended. https://takuto-na.github.io/step-standards-explained/implementation/build123d-basics
- READ. An older note in build123d-mcp's own research file said Python 3.13+ was unsupported because VTK and OCP lacked wheels. PyPI now shows 3.11 to 3.14 for both build123d and OCP. The cad-skill still tells users CadQuery needs Python 3.10 to 3.12. Pin and test the Python version; do not trust any one page.

### 3.3 Answer to "stay kernel-agnostic, or rebase on build123d/CadQuery?"

Evidence-based view, with the inference marked:

1. **Accuracy is not a reason to switch.** The only comparison that includes FreeCAD shows frontier models scoring the same in FreeCAD, build123d and CadQuery, and a whole benchmark runs agents in FreeCAD successfully. (READ, sources above.)
2. **Distribution is a real reason to offer build123d.** Every other published skill and MCP server for B-rep CAD installs with pip or uv. FreeCAD needs an app install, and its agent tooling leans on a GUI. If the skill is to be shared and run in CI or in sandboxes, a pip-installable kernel removes the largest setup step. (READ for the facts; the conclusion is my inference.)
3. **build123d over CadQuery if you add one.** Same kernel and wheels; build123d has the joints model, Python-native selectors, a release this month, and it is where the agent tooling and the public leaderboard have settled. CadQuery's advantage is training data in research sets, which matters for fine-tuned small models, not for you. (Inference from READ facts.)
4. **So: keep the check layer framework-neutral, and name exactly one default authoring framework in SKILL.md.** Anthropic's own guidance is to give a default, not a menu (section 6). The checks (overlaps, support-free printing, bridges, walls around inserts) operate on shapes, so they can take STEP or BREP in and stay independent of who wrote the model. Because FreeCAD and build123d share OpenCascade, a check core written against OCP would serve both; that is a port of your existing Part-API checks, not a free lunch. (Inference.)
5. **Decide the default with your own eval, not with taste.** Take five to ten of your real parts, have the agent build each in FreeCAD Part API and in build123d under the same skill, run three times each, and compare pass rates on your own checks plus tokens and time. The published comparisons are too small and too confounded to settle it for your parts.

What I would not do: rebase onto OpenSCAD (no STEP, no real fillets, no face queries), KCL (cloud dependency), or a JavaScript framework (your checks and renders are Python).

### What to adopt

- Framework-neutral checks that accept STEP/BREP; one default authoring framework; a second one only as a separate reference file.
- A generated API cheat sheet for whichever framework is default, plus a "repair hints" table mapping common error strings to fixes. Invented API calls are the top failure in every source.
- A fillet rule: fillets last, largest first, and a failed fillet is reported, not silently reduced.
- Bought parts with datums and cutters (the bd_warehouse and NopSCADlib idea), feeding a BOM.

### What to avoid

- Mixing CadQuery idioms into build123d code (listed as a common model mistake).
- Promising multi-framework support in the first version. Every extra path doubles what you must test.
- Assuming pre-1.0 APIs are stable; pin versions.

---

## 4. Research papers and benchmarks

### 4.1 Feedback loops

- READ. **CADCodeVerify / CADPrompt** (ICLR 2025). 200 prompts with expert CadQuery code. The model writes 2 to 5 yes/no questions about the target, answers them from four rendered views (0, 90, 180, 270 degrees), and uses the "no" and "unclear" answers to revise. GPT-4 few-shot: point-cloud distance 0.155 generated, 0.137 with 3D-Premise (plain image feedback), 0.127 with CADCodeVerify, 0.103 with a solver that knows the ground truth. Compile rate 96.0% to 96.5%; plain image feedback lowered it to 91.0%. Removing the images raised the distance from 0.126 to 0.153. Refinement beyond two iterations gave no benefit. Human feedback was only slightly better (0.120 versus 0.137 on 50 samples). The model's own yes/no answers were right 87.5 to 91% of the time, but only about 65 to 68% once "unclear" is counted. Error analysis: structural configuration errors 48%, logical errors 18%. https://arxiv.org/html/2410.05340v2
- READ. **CADTests / CADTestBench** (May 2026). Executable property tests in CadQuery (validity, topology counts, geometry types, dimensions and ratios, volumes, spatial arrangement), about 15 tests per sample, kept only if they pass on the reference and reject at least one deliberately wrong "mutant". With Claude Sonnet 4.6 on abstract prompts, pass rate was 0.715 with error-only feedback (ReAct), 0.765 with test feedback, and 0.810 with tests plus logs that print intermediate geometry. **Adding rendered images to ReAct did not help** (GPT-5.2: 0.485 versus 0.480 on detailed prompts, identical on abstract) and cost many more tokens. Test verdicts agreed with human judges 93.8% of the time; an image-based LLM judge agreed 47.4%. A skill file raised GPT-4.1's valid-test rate from 54.0% to 86.6%. Hardest categories: topology, dimensions, volumes, spatial arrangement. The tests and mutants were made with the same model families that score best, a possible bias. https://arxiv.org/html/2605.07807v1
- READ. **P3D-Bench.** A ten-turn loop showing reference image, code and multi-view renders improved Gemini 3.1 Pro (0.715 to 0.745) and left GPT-5.5 unchanged because it stopped after one turn in 62% of runs. The strongest model scores about 0.8 on "looks right" and about 0.35 on geometric judgement. Predicted part counts often do not match the specification. https://arxiv.org/html/2606.11152v1
- READ. **CADClamp repair round.** Sending the error text back fixed all 23 crashed samples. A four-view render with overall size raised one model's Rhino score from 0.761 to 0.953. An L-bracket that was valid and watertight scored 0.176 on printability (thin walls, tipping). Two grader bugs are documented: a ball-joint socket with no socket scored 1.00 until feature probes were added, and sphere-pole slivers failed correct parts. https://github.com/ChristianNHill/cadclamp
- READ. **Text-to-CadQuery.** Feeding execution errors back raised execution success from 53% to 85% during data generation. Kernel failures cluster at degenerate geometry, such as a three-point arc with nearly collinear points at small scale. The headline "69.3% exact match" is in fact an LLM judge's visual-similarity score. https://arxiv.org/html/2505.06507v1
- READ. **CADGenBench** (Hugging Face). Tasks: drawing to part, and edit an existing STEP. Scored on validity (a gate that zeroes the rest), surface-distance F1 and volume IoU, interface match (keep-in and keep-out volumes on mating features), and topology (Betti numbers). The reference baseline is an agent that writes build123d, renders the STEP with PyVista and revises. https://github.com/huggingface/cadgenbench
- READ, third-party snapshot dated 2026-12-06. Top entries are agent harnesses, not bare models: 91.7%, 90.2%, then build123d-mcp with Opus 5.5 at 86.9%. Bare-model entries sit at 21 to 37%. An entry labelled "Opus 4.8, Claude Code + text-to-cad skill" is at 28.0% against the bare Opus 4.8 at 27.4%. Harness and model are confounded and run counts are unknown, but the spread says tooling matters more than the model, and that a skill does not automatically help. https://benchlm.ai/md/benchmarks/cadgenbenchgeneration.md
- READ. **Parametric CAD Bench v3.** 100 tasks in FreeCAD; "producing an executable CAD script is not enough". Confidence intervals overlap for most adjacent ranks. Create-and-edit is the hardest workflow (41.5% of trials score zero). https://arxiv.org/html/2611.02659
- READ (abstract). **CADEngBench.** "A CAD model is not engineering-grade merely because it looks correct." It scores B-rep validity, DFM checks, behaviour when parameters are perturbed, functional editing and matched FEA. Editing supplied CAD is easier than generating from scratch; assembly predictions often find the right region but not the right mating face or edge. https://arxiv.org/abs/2608.09296
- READ (abstract). **Text2CAD-Bench.** 600 curated examples in four levels; models do reasonably on basic geometry and "degrade substantially on complex topology and advanced features". https://arxiv.org/abs/2605.18430
- READ. **CADBench.** Single-shot image-to-CadQuery with no feedback: Claude Opus 4.7 reached IoU 0.412 with 79.8% valid shapes; specialised mesh-conditioned models reach 0.67 to 0.86 but are brittle when the input changes. Quality drops as face count rises. https://arxiv.org/html/2605.10873
- READ (abstracts). **CAD-Recode** maps point clouds to Python CAD code with a small LLM trained on a million procedural sequences. **CAD-Coder** (image to CadQuery, 163k pairs) reports 100% valid syntax. Both are fine-tuned reverse-engineering models, not design agents. https://arxiv.org/abs/2412.14042 and https://arxiv.org/abs/2505.14646

### 4.2 Spatial reasoning studies

- PREVIEW (search summaries of several 2025 to 2026 preprints; I opened none). Vision-language models that do well on general spatial benchmarks stay near chance on object orientation (DORI); performance drops sharply from 2D to 3D tasks and chain-of-thought can make it worse (SpatialViz-Bench); one study reports 26.1% on isolated mental rotation. Leads: https://arxiv.org/html/2603.11410 , https://arxiv.org/pdf/2507.07610 , https://arxiv.org/html/2503.19707v1

### 4.3 What the research adds up to

1. Error text from the kernel fixes nearly all "does not run" failures. That part is solved.
2. For "runs but wrong", **explicit tests on geometry are the strongest signal** and agree best with human judgement. Logs of intermediate geometry add a little more.
3. Rendered images help with gross shape and when there is nothing numeric to test against. They do not reliably help with meeting a written specification, they cost tokens, and plain image feedback can make things worse. Structured looking (specific questions per view) beats "here is a picture, improve it".
4. Two refinement rounds capture most of the gain. Loops need a stop rule.
5. Valid and watertight is far from printable or functional. Checks can themselves be wrong; test them with planted faults.
6. The hard categories are counts, dimensions, spatial arrangement, and mating features in assemblies.

### What to adopt

- A per-part **contract**: a short list of assertions derived from the requirements before modelling (bounding box, hole count and positions, wall minimum, through versus blind, symmetry, mating datum positions). Run it every build.
- Print intermediate geometry facts in the build log (volume and face count after each stage, bounding box per part). The agent reads these more reliably than images.
- When the agent looks at renders, give it specific questions per view ("is the boss on the +X face?", "does the slot reach the edge?") and allow "unclear" as an answer that triggers a measurement.
- A planted-fault suite for your checks: for each check, one model that must fail it.
- A stop rule: after two failed fix attempts on the same finding, stop and report.

### What to avoid

- An LLM judge of images as the pass/fail authority.
- Point-cloud or IoU similarity as your own acceptance metric; it needs a reference model you do not have, and it misses structural faults.
- Reading benchmark rankings as a model comparison. The entries are whole systems.

---

## 5. Testing practices borrowed from software

- READ. **Property tests on B-rep** (CADTests): validity, counts, geometry types, dimensions and ratios, volumes, spatial arrangement; tests are made pose- and scale-invariant by also running them on moved, rotated and scaled copies of the reference; mutation testing checks that each test can actually fail. https://arxiv.org/html/2605.07807v1
- READ. **Asserts inside the model** (text-to-cad): dimension asserts go in the model body on the shape about to be returned; longer checks live in check scripts that call the model, kept in `checks/` if worth keeping. Volume-based asserts need a tolerance because integration on lofted or spline solids can be off by a fraction of a percent. OpenSCAD skills use `assert()` the same way. https://raw.githubusercontent.com/earthtojake/text-to-cad/main/skills/cad/references/inspection-and-validation.md and https://github.com/andreahaku/openscad_claude_skill
- READ. **pytest-style gates on STEP assemblies** (CADCLAW, vendor-authored, MIT): a dimensional gate that sorts each part's bounding box and checks the thinnest axis (catches swapped arguments such as box(80, 90, 4) versus box(80, 4, 90)); pairwise interference with a bounding-box prefilter and a suggested shift to clear; adjacency (flags floating parts); inventory counts; BOM audit against the model; a parity gate comparing two STEP exports. CI example: trigger on changes to STEP files, CAD scripts or BOM data; run an environment "doctor" step first because version skew is the common CI failure; upload the report even on failure; exit codes 0 pass, 1 fail, 2 warn-only, 3 internal error. Their field test produced false positives that needed tuning. "A geometric finding is a review input, not proof." https://cadclaw.pages.dev/ci-for-cad/
- READ. **Golden images** (NopSCADlib): every test renders a PNG; PNGs are compared with the previous version, updated only when they change, and a difference image is produced for review; render times are logged against the previous run and flagged when they change a lot. PREVIEW: the author compares with ImageMagick using a lossy compare, as OpenSCAD's own tests do. https://raw.githubusercontent.com/nophead/NopSCADlib/master/docs/usage.md and https://github.com/openscad/openscad/issues/3884
- READ. **Golden geometry rather than golden files**: build123d-mcp has `diff_step` (features added, removed, changed) and `diff_snapshot` (metrics); its own tests are "outcome-focused, checking geometry values rather than just absence of exceptions". I found no authoritative method for comparing STEP files byte-for-byte, and exporters vary in entity order, so compare measured properties instead. https://raw.githubusercontent.com/pzfreo/build123d-mcp/main/research.md
- READ. **Parameter sweeps**: `design_audit` perturbs each top-level numeric parameter by a small amount, rebuilds, and classifies fragile parameters; the HackerNoon plan changes key parameters by 25% and requires one valid solid with dependent features following; CADEngBench scores behaviour under parameter-family perturbations. I found **no** source using Hypothesis-style property-based testing on CAD parameters; that would be your own contribution. Sources above and https://hackernoon.com/can-ai-write-cad-testing-llm-generated-3d-models-for-manufacturability
- READ. **Conventions that make automation possible** (NopSCADlib): fixed names (`_stl`, `_dxf`, `_assembly` suffixes, a parameterless `main_assembly()`), each bought part reports itself to the BOM with a "module call : description" string written so similar parts sort together, `$explode` drives exploded views, assembly instructions are comments in front of each assembly module, and one `make_all` produces STLs, assembled and exploded views, flat and hierarchical BOMs and the manual. https://raw.githubusercontent.com/nophead/NopSCADlib/master/docs/usage.md
- READ. **Mechanism checks** (cadsmith): loop closure, clearance and interference sweeps over the motion, results checked against hand calculations. text-to-cad: interference is only checked at the poses you give; say so. https://github.com/JonFermin/cadsmith
- READ. **Deterministic printability scoring** (CADClamp): gates for a valid solid cross-checked with two libraries (trimesh and manifold3d); minimum wall of two line widths with a hard fail under one perimeter; overhang pass under 45 degrees, warn to 60, fail beyond; a stability (tipping) check; slicing with OrcaSlicer on five printer profiles as an advisory check. When their engine failed an overhang, the slicer added support 98% of the time, which is a way to validate a geometric check against a slicer. https://github.com/ChristianNHill/cadclamp

### What to adopt

- Three layers: asserts in the model for stated dimensions; a contract or check script per part; assembly gates (overlap, floating parts, inventory, BOM audit).
- Regression on **measured properties** per part (volume, bounding box, face count, centre of mass, hole list), stored as a small JSON "golden" and diffed, with a tolerance. Golden PNGs only as a review aid with a difference image.
- A sweep target in the build script: each key parameter at minus, nominal, plus; all checks must still pass. Report fragile parameters.
- A planted-fault test per check, run in the library's own test suite.
- Validate geometric print checks against a real slicer on a sample of parts (does the slicer add support where you say none is needed?).
- BOM generated from the model, and audited against it.
- A "doctor" command that verifies the environment before any build.
- Naming conventions fixed by the project template so the build script can find parts, assemblies and views without configuration.

### What to avoid

- Byte-comparing STEP or STL files.
- Pixel-exact image comparison as a pass/fail gate.
- Tests that only assert "no exception".
- Volume asserts with zero tolerance.
- Treating a check finding as proof of a real-world failure, or the absence of findings as proof of fitness.

---

## 6. Anthropic guidance on writing skills, for a skill that bundles a Python library and a project template

Sources (all READ): https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices.md , https://code.claude.com/docs/en/skills , https://agentskills.io/specification , https://agentskills.io/skill-creation/best-practices.md , https://agentskills.io/skill-creation/evaluating-skills , https://agentskills.io/skill-creation/optimizing-descriptions , https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills , https://github.com/anthropics/skills , https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/SKILL.md , https://raw.githubusercontent.com/anthropics/skills/main/.claude-plugin/marketplace.json , https://code.claude.com/docs/en/plugins , https://code.claude.com/docs/en/plugins/create.md , https://code.claude.com/docs/en/plugins/manifest-reference.md , https://code.claude.com/docs/en/plugin-marketplaces , https://code.claude.com/docs/en/plugins/publish.md , https://code.claude.com/docs/en/plugin-evals.md

### 6.1 SKILL.md format and limits

- A skill is a directory with `SKILL.md`; optional `scripts/` (code to run), `references/` (docs to read when needed), `assets/` (templates and data). Your project template belongs in `assets/`.
- Frontmatter `name`: at most 64 characters, lowercase letters, digits and hyphens, no leading, trailing or double hyphens, must match the directory name, must not contain "anthropic" or "claude".
- Frontmatter `description`: non-empty, at most 1,024 characters, says what the skill does **and** when to use it. In Claude Code, `description` plus `when_to_use` is cut at 1,536 characters in the listing, and the whole listing has a budget of 1% of the context window, so put the key use case first.
- Outside Claude Code (claude.ai upload, the Skills API) only `name`, `description`, `license`, `compatibility`, `metadata` and `allowed-tools` are accepted; other keys are a hard error. Keep the frontmatter to these if you want the skill portable.
- `compatibility` (at most 500 characters) is the place to say "requires FreeCAD 1.1 on PATH" or "requires Python 3.12 and uv".
- Body: under 500 lines, and the open spec adds under about 5,000 tokens. After context compaction Claude Code keeps only the first 5,000 tokens of an invoked skill, so the most important rules go at the top.
- References one level deep from SKILL.md. A reference file over 100 lines gets a table of contents at the top (skill-creator says 300). Tell the agent **when** to read each file ("read `references/printing.md` before modelling a printed part"), not just that it exists.
- Forward slashes in paths. No time-sensitive statements. One term per concept throughout.

### 6.2 Writing the description

- The platform docs say write in third person ("Designs and validates..."). The open spec says use imperative phrasing ("Use this skill when..."). Both agree on: state what and when, include the words users actually say, be specific, and lean towards "pushy" because models under-trigger skills. A form that satisfies both: one sentence of what it does, then "Use when ...".
- Say what the skill is not for, to stop false triggers (the cad-skill description excludes rendering, game assets, sculpting and editing existing STLs).
- Test triggering: about 20 realistic queries, 8 to 10 that should trigger and 8 to 10 near-misses that should not; run each 3 times; pass threshold 0.5; split 60/40 into train and validation so you do not overfit the wording; about five iterations is usually enough.

### 6.3 Content rules that matter for this skill

- "Claude is already very smart": only add what the model would get wrong without it. For you that is your conventions, your check semantics, your library's API, the gotchas list and the printing rules, not an explanation of what a fillet is.
- Match freedom to fragility. Low freedom (exact command, do not modify) for build, check and export. High freedom for the design itself.
- Give a default, not a menu ("use X; for case Y use Z").
- Workflows as numbered steps with a checklist the agent copies and ticks off. Validation loops: run validator, fix, repeat, "only proceed when validation passes".
- Plan, validate, execute: have the agent write a structured plan (for you: the parameter table and the part contract), validate it with a script, then build.
- Validator messages should be specific and name the alternatives, so the agent can self-correct.
- A gotchas section in SKILL.md itself is "the highest-value content in many skills". Add each correction you make.
- Explain why rather than shouting. skill-creator calls heavy capitalised MUSTs a warning sign.
- Rules that must hold every time belong in a hook, not in skill text. Skill content is added once and not re-read on later turns.
- Scripts: "solve, don't punt" (handle errors in the script), no unexplained constants, list required packages, and state for each script whether to **run** it or **read** it. Bundled scripts cost no context until run; only their output does.
- "Use visual analysis" when outputs can be rendered, and "create verifiable intermediate outputs". Both match your existing design.
- If the skill names MCP tools, use fully qualified names (`ServerName:tool_name`).

### 6.4 Bundling a Python library

The docs do not prescribe how to ship a library. What they do say:

- Reference bundled files with `${CLAUDE_SKILL_DIR}` (the folder holding SKILL.md). In a plugin, `${CLAUDE_PLUGIN_ROOT}` is the plugin's install folder and `${CLAUDE_PLUGIN_DATA}` is a per-plugin folder kept across updates, meant for "installed dependencies ... generated code, and caches".
- These variables are **not** in the environment of commands Claude runs through the Bash tool. Write them in the SKILL.md body, where Claude Code substitutes the path when it loads the skill.
- `${CLAUDE_PLUGIN_ROOT}` changes on every update; do not write state there. Installed plugins are copied into a cache, and component paths may not leave the plugin root (no `..`).
- Files in a plugin's `bin/` are on the Bash tool's PATH while the plugin is enabled. But claude.ai and Cowork will not install a plugin that has a `bin/` directory.
- A `CLAUDE.md` at the plugin root is not loaded. Instructions must live in a skill.
- `allowed-tools` can pre-approve a bundled script, for example `Bash("${CLAUDE_SKILL_DIR}/scripts/build.sh" *)`.
- On the Claude API there is no network and no package install at run time. A skill that needs FreeCAD or OCP wheels will only work where those are already present; say so in `compatibility`.

Two patterns seen in the field (READ): text-to-cad ships its library as a separately versioned CLI, pins the version in SKILL.md and makes the skill check it before first use; cad-skill vendors helper modules that are copied next to generated scripts. The first keeps the skill small and the library testable on its own.

### 6.5 Sharing through your own git repo

- A plugin is a directory with `.claude-plugin/plugin.json` (only that file goes in `.claude-plugin/`) and `skills/<name>/SKILL.md` at the plugin root. Plugin skills are invoked as `/plugin-name:skill-name`.
- `plugin.json`: `name` is required (kebab-case, permanent; names starting `claude-` or `anthropic-` are rejected). Add `description`, `author`, `homepage`, `repository`, `license`.
- Versioning: if you set `version`, you must bump it on every release or users stay on the old copy. Or omit it and Claude Code uses the commit SHA.
- To make the same repo a marketplace, add `.claude-plugin/marketplace.json` beside `plugin.json` with `name`, `owner` and one plugin entry whose `source` is `"./"` and whose `name` matches `plugin.json`. Pick a marketplace name others are unlikely to use.
- Users then run `claude plugin marketplace add owner/repo` and `claude plugin install name@marketplace`. Auto-update is off by default for third-party marketplaces.
- Without a marketplace: clone and `claude --plugin-dir ./path`, or put the folder (with its `plugin.json`) under `~/.claude/skills/`.
- Validate with `claude plugin validate --strict .` (drop `--strict` if you omit `version`). Test locally with `--plugin-dir` and `/reload-plugins`.
- The anthropics/skills repo itself is laid out this way: `skills/`, `spec/`, `template/`, and a marketplace file listing plugins with `"source": "./"` and explicit skill folders.

### 6.6 Testing the skill

- Build evaluations **before** writing much documentation: run the agent on representative tasks without the skill, note the failures, write three scenarios that test those gaps, measure the baseline, then write the minimum that passes.
- skill-creator format: `evals/evals.json` in the skill folder with `prompt`, `expected_output`, optional `files`, and later `assertions`. Each case runs with and without the skill (or old versus new version) in a clean context; results go in `<skill>-workspace/iteration-N/` with `grading.json`, `timing.json`, `benchmark.json`. Start with 2 or 3 cases.
- Claude Code plugins: `claude plugin eval` runs cases under `evals/` (each a folder with `prompt.md` and `graders/*.md`), three runs with the plugin and three without, in an isolated session. Grader types are `regex`, `tool_used`, `tool_order`, `file_exists` (free) and `llm`, `baseline` (cost a judge call). There are no custom-code graders. To check that a build passed, have the prompt ask Claude to run it and write the outcome to a file, then grade the file. Your one RESULT line is exactly what a `regex` grader can read. Use `--threshold` and the exit code to gate CI. Every run is a real model call on your account. The two eval formats are not interchangeable.
- Remove assertions that pass with and without the skill; they measure nothing. If pass rates plateau as you add rules, try removing rules.
- Test with every model you intend to support. Develop with one Claude instance writing the skill and a fresh one using it, and watch which files the fresh one actually reads.
- Security: a skill can run code with the user's permissions. Say plainly what your scripts do, and keep dependencies few; the Anthropic post tells users to audit bundled code before trusting a skill.

### What to adopt

- Layout: `.claude-plugin/plugin.json` and `marketplace.json`; `skills/<skill>/SKILL.md` under 500 lines with the workflow, the hard rules and the gotchas at the top; `references/` per topic (framework API, printing rules, checks reference, review document) each with a "read when" line; `scripts/` for build, check, render and doctor; `assets/` for the project template; `evals/`.
- A description in the form "does what. Use when ..." with user words (3D print, bracket, enclosure, STEP, STL, FreeCAD), plus what it is not for; tested with 20 queries.
- The library as its own installable package with its own tests, version pinned and checked by the skill.
- An eval suite of real parts with deterministic graders on the RESULT line, run with and without the skill, before each release.
- `compatibility` stating the external requirements.

### What to avoid

- Instructions in a root CLAUDE.md of the plugin (not loaded).
- Skill folders or scripts inside `.claude-plugin/`.
- Relying on environment variables for paths inside Bash commands.
- A `bin/` folder if you ever want the plugin on claude.ai or Cowork.
- Setting `version` and forgetting to bump it.
- Claude-Code-only frontmatter keys if you want portability.
- Nested references, long explanations of general knowledge, menus of options, capitalised absolutes without reasons.
- Shipping without a no-skill baseline. One public leaderboard row shows a CAD skill scoring about the same as the bare model.

---

## 7. The ten lessons most worth building in

1. **Numbers before pictures.** Assertions on geometry are the strongest feedback and the best match to human judgement; images are for gross shape, orientation and the human review. (CADTests; build123d-mcp; text-to-cad.)
2. **A written contract per part before modelling**, checked on every build, plus logs of intermediate geometry.
3. **Guided looking.** Fixed cameras, world-axis triad, stated scale, per-part colours, sections; specific questions per view; "unclear" triggers a measurement. (CADCodeVerify; openscad-mcp.)
4. **Small steps with a guard after every boolean** (volume must change, one solid, face count moves). Silent boolean failure is the classic fault.
5. **Relationships, not coordinates.** Datums, joints, bought parts that cut their own clearance; the agent computes positions in code.
6. **Honest results.** Separate FAILED from NOT CHECKED; list what no check covered and every assumption; never shrink or drop a feature silently.
7. **Checks are code and need tests.** One planted fault per check; validate print checks against a slicer; expect grader bugs.
8. **Printability is its own gate.** Valid and watertight says little. Orientation is part of the model; fit clearance depends on hole orientation; printer profile is "default" or "measured".
9. **Parameter robustness.** Sweep key parameters and report fragile ones; regress on measured properties, not on files or pixels.
10. **Ground the API and bound the loop.** A generated cheat sheet and a gotchas list (invented API calls are the top failure everywhere); stop after two failed fixes and hand over.

---

## 8. What I could not verify

- Reddit (r/3Dprinting, r/cad, r/ClaudeAI, r/openscad): the search tool cannot access reddit.com. No Reddit thread was read. One Reddit comment appears only as a search snippet.
- The Towards AI article on a CadQuery skill returned 403.
- The FreeCAD wiki page on headless use was blocked by bot protection. Statements about how FreeCAD is installed are MEMORY.
- Fusion 360, Onshape and Blender MCP servers: aggregator previews only.
- Last-commit dates for almost every repository; the pages I fetched did not show them.
- The CADGenBench leaderboard itself. I read the scoring repository and a third-party snapshot (BenchLM), not the Hugging Face Space. The snapshot's "creator" labels are unreliable.
- build123d-mcp's own benchmark claim (0.360 to 0.457) is self-reported.
- Contents of `bd_warehouse` and anything about `cq_warehouse`, SolidPython, JSCAD, Replicad and KCL's kernel: MEMORY.
- The spatial-reasoning papers: search summaries only.
- Conference talks: I found none worth reporting.
- No source measures FreeCAD Part API against build123d on **agentic** (multi-step, with feedback) part design. CADClamp is single-shot and tiny. Your own eval is the only way to settle question 3 for your parts.
- Printing rule numbers differ between projects (bridge 5 mm versus 20 mm, wall 0.8 versus 1.2 mm) and none of the pages show test data behind them.

---

## 9. Source list

### Practice reports and discussions
- https://hn.svelte.dev/item/47970497 (HN: Text-to-CAD) READ
- https://hn.svelte.dev/item/46591100 (HN: AI in SolidWorks) READ
- https://hn.svelte.dev/item/47183039 (HN: Vibe Code your 3D Models) READ
- https://news.ycombinator.com/item?id=49984349 (HN: OpenSCAD) READ
- https://wiki.roshangeorge.dev/w/Blog/2026-01-11/Modeling_With_Claude READ
- https://dev.classmethod.jp/en/articles/summer-project-2026-claude-code-openscad-3dprint/ READ
- https://lists.openscad.org/empathy/thread/MMBDQ2GII35X3VXSTHQSQTERB77W3YKN READ (first 100k characters)
- https://dev.to/alanwest/why-llms-fail-at-openscad-code-generation-and-how-to-fix-it-2bel READ
- https://groups.google.com/g/cadquery/c/9R5y9g78Xc0 READ
- https://hackernoon.com/can-ai-write-cad-testing-llm-generated-3d-models-for-manufacturability READ
- https://grandpacad.com/en/blog/openscad-vs-cadquery-vs-build123d READ
- https://pub.towardsai.net/i-taught-claude-to-design-3d-printable-parts-heres-how-675f644af78a PREVIEW (403)
- https://www.lifehacker.jp/article/2610-claude-code-replaced-cad-software-printing-parts-half-time/ PREVIEW
- https://windowsforum.com/news/claude-code-speeds-freecad-workflows-not-replaces-cad.441794/ PREVIEW

### Tools
- https://github.com/earthtojake/text-to-cad and the raw files under `skills/cad/` listed in section 2 READ
- https://github.com/flowful-ai/cad-skill , its SKILL.md and design-review.md READ
- https://github.com/andreahaku/openscad_claude_skill READ
- https://github.com/JonFermin/cadsmith READ
- https://raw.githubusercontent.com/gAmUssA/cadquery-skills/HEAD/README.md READ
- https://github.com/fingerskier/build123d-claude-plugin READ
- https://github.com/pzfreo/build123d-mcp , llms.md, research.md READ
- https://github.com/neka-nat/freecad-mcp READ
- https://github.com/spkane/freecad-addon-robust-mcp-server READ
- https://github.com/quellant/openscad-mcp (shows RobertCoop/openscad-mcp) READ
- https://github.com/KittyCAD/zoo-mcp READ
- https://github.com/ChristianNHill/cadclamp READ
- https://cadclaw.pages.dev/ci-for-cad/ READ
- https://chatforest.com/reviews/cad-3d-modeling-mcp-servers/ PREVIEW
- https://snyk.io/articles/9-mcp-servers-for-computer-aided-drafting-cad-with-ai PREVIEW

### Frameworks and libraries
- https://pypi.org/project/build123d/ READ
- https://pypi.org/project/cadquery/ READ
- https://pypi.org/project/cadquery-ocp/ READ
- https://build123d.readthedocs.io/en/latest/ READ
- https://build123d.readthedocs.io/en/latest/explanation/introduction.html READ
- https://build123d.readthedocs.io/en/latest/explanation/openscad.html READ
- https://github.com/gumyr/bd_warehouse READ
- https://raw.githubusercontent.com/nophead/NopSCADlib/master/docs/usage.md READ
- https://github.com/openscad/openscad/issues/3884 PREVIEW
- https://takuto-na.github.io/step-standards-explained/implementation/build123d-basics PREVIEW
- https://wiki.freecad.org/Headless_FreeCAD not readable (blocked)

### Papers and benchmarks
- https://arxiv.org/html/2410.05340v2 (CADCodeVerify, CADPrompt) READ
- https://arxiv.org/html/2605.07807v1 (CADTests) READ
- https://arxiv.org/html/2606.11152v1 (P3D-Bench) READ (first 100k characters)
- https://arxiv.org/html/2611.02659 (Parametric CAD Bench v3) READ
- https://arxiv.org/html/2605.10873 (CADBench) READ (first 100k characters)
- https://arxiv.org/html/2505.06507v1 (Text-to-CadQuery) READ
- https://arxiv.org/html/2508.00843v1 (LLM-generated FreeCAD scripts) READ
- https://arxiv.org/abs/2605.18430 (Text2CAD-Bench) READ, abstract only
- https://arxiv.org/abs/2608.09296 (CADEngBench) READ, abstract only
- https://arxiv.org/abs/2412.14042 (CAD-Recode) READ, abstract only
- https://arxiv.org/abs/2505.14646 (CAD-Coder) READ, abstract only
- https://github.com/huggingface/cadgenbench READ
- https://benchlm.ai/md/benchmarks/cadgenbenchgeneration.md READ (third-party snapshot)
- https://arxiv.org/html/2603.11410 , https://arxiv.org/pdf/2507.07610 , https://arxiv.org/html/2503.19707v1 (spatial reasoning) PREVIEW

### Skill authoring
- https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices.md READ
- https://code.claude.com/docs/en/skills READ
- https://agentskills.io/specification READ
- https://agentskills.io/skill-creation/best-practices.md READ
- https://agentskills.io/skill-creation/evaluating-skills READ
- https://agentskills.io/skill-creation/optimizing-descriptions READ
- https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills READ
- https://github.com/anthropics/skills READ
- https://raw.githubusercontent.com/anthropics/skills/main/skills/skill-creator/SKILL.md READ
- https://raw.githubusercontent.com/anthropics/skills/main/.claude-plugin/marketplace.json READ
- https://code.claude.com/docs/en/plugins READ
- https://code.claude.com/docs/en/plugins/create.md READ
- https://code.claude.com/docs/en/plugins/manifest-reference.md READ
- https://code.claude.com/docs/en/plugin-marketplaces READ
- https://code.claude.com/docs/en/plugins/publish.md READ
- https://code.claude.com/docs/en/plugin-evals.md READ (headings and key passages)
