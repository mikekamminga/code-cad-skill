# Validation tools for code-first CAD parts (FDM first) - research findings

Date of research: 2026-12-08. Web research only; nothing was installed or run.

## How to read the labels

- **READ** - the page was opened and it says this. Note: pages were read through a fetch tool that returns a summary of the page, so wording is the tool's unless shown in code font. Flags in code font were taken from the opened page.
- **PREVIEW** - only a search-result snippet was seen. Treat as a lead, not a fact.
- **MEMORY** - no source opened; from general knowledge. Verify before relying on it.
- Source numbers like [S1] refer to the source list at the end.

---

## 1. Slicer command lines as a "compiler"

### 1.1 Summary table

| Tool | What it checks / gives | Headless run | Machine-readable output | H2D profile | Licence | Maturity | Fit for Python build script on macOS |
|---|---|---|---|---|---|---|---|
| **Bambu Studio CLI** | Full slice with real H2D rules: print validation, objects partly outside plate, G-code path conflicts, G-code in unprintable area (per extruder), empty G-code layers, G-code overlap, filament/bed mismatch, slice time limit | Yes, binary inside app bundle. `--slice`, `--load-settings`, `--load-filaments`, `--outputdir`, `--export-3mf` (READ [S1]) | `result.json` in `--outputdir` (or cwd) with `return_code`, `error_string`, per-plate `warning_message`, time prediction, filament grams per filament; `plate_N.gcode` in outputdir; `.gcode.3mf` (READ [S2]) | Yes: `resources/profiles/BBL/machine/Bambu Lab H2D 0.4 nozzle.json` exists, `printable_area` 350x320, two nozzles (READ [S3]) | AGPL-3 (MEMORY) | CLI is real but fragile for H2D; open macOS segfault issue (READ [S5]) | **Best target** because it is the slicer actually used; must be wrapped with timeout, isolated HOME and version pin |
| **OrcaSlicer CLI** | Same family of checks (fork). Has `--no-check`, `--normative-check`, `--mstpp` time limit, `--mtcpp` triangle limit (READ [S7]) | Yes. `orca-slicer [input files...] [options...]` (READ [S6]) | `--export-statistics` writes `plate_N.statistics.json` (Orca 2.5.0+, READ [S9] third party; official wiki READ [S8] describes the flag); `--export-settings`; `slice_info.config` inside the 3MF (READ [S10] third party) | Machine profile file exists in repo (READ [S4]); dual-nozzle H2D support in Orca reported as incomplete on a forum (PREVIEW [S14]) | AGPL-3 (MEMORY) | Best-documented CLI of the three (official wiki pages) | Good as a second "compiler" for geometry-level slicing; do not trust it for H2D dual-nozzle specifics until tested |
| **PrusaSlicer CLI** | Slice, repair, info. GUI warnings (out of bed, etc.) were reported **not** to appear in console output (READ [S16], v2.5.0) | `--export-gcode`/`-g`, `--load`, `--output`, `--info`, `--repair`, `--loglevel`, `--datadir` (READ [S15], man page for 2.4.0) | Time and filament only as comments at end of G-code; nothing on stdout (READ [S17]). Exact comment strings not verified | No vendor profile for H2D found (PREVIEW [S18]) | AGPL-3 (MEMORY) | Mature slicer, stable CLI | Useful only as an independent second opinion with a generic 350x320 profile; not for H2D truth |
| **CuraEngine** | Slice only | `CuraEngine slice [-v] [-p] [-j <settings.json>] [-s <settingkey>=<value>] [-g] [-e<extruder_nr>] [-o <output.gcode>] [-l <model.stl>] [--next]` (READ [S19], man page for 4.13.1) | G-code only. CLI is "basically only there for testing" and "value" expressions in def.json are not evaluated (PREVIEW [S20]) | Not checked | AGPL-3 (READ [S21]) | Mature engine, awkward CLI | Low value here; skip |

### 1.2 Bambu Studio - details

- **Syntax** (READ [S1]): `bambu-studio [OPTIONS] [file.3mf/file.stl ...]`.
- **Flags on the official wiki** (READ [S1]): `--debug level` (0 fatal to 5 trace), `--load-filaments` (semicolon list, full configs), `--load-settings` (one machine + one process file, "must be full configs"), `--outputdir dir`, `--arrange option` (0 off, 1 on, other auto), `--orient`, `--scale factor`, `--export-3mf filename.3mf`, `--export-settings settings.json`, `--export-slicedata directory`, `--load-slicedata directory`, `--help`/`-h`, `--info`, `--pipe pipename`, `--slice plate_index` (0 = all plates), `--uptodate`.
- **Priority of settings** (READ [S1]): command-line `--key=value` (example given: `--curr-bed-type="Cool Plate"`) > files from `--load-settings`/`--load-filaments` > settings inside the 3MF.
- **Official examples** (READ [S1]):
  - `./bambu-studio --slice 0 --debug 2 --export-3mf output.3mf test_data/moon.3mf`
  - STL case (middle of the line was elided by the reader, see wiki for the full line): `./bambu-studio --orient --arrange 1 --load-settings "test_data/machine.json;test_data/process.json" ... --slice 2 ... test_data/boat.stl`
- **A real H2D command line**, as posted by a user in issue #10408 (READ [S11]):
  ```
  BambuStudio --slice 0 --debug 2 --curr-bed-type "Textured PEI Plate" \
    --load-settings "<flat-h2d-machine.json>;<flat-process.json>" \
    --load-filaments "<flat-petg-hf-1.json>;<flat-petg-hf-2.json>" \
    --outputdir /tmp/out --export-3mf out.gcode.3mf input.3mf
  ```
- **More flags listed by a third-party reference** (READ [S10], not official; check with `-h`): `--no-check`, `--mstpp <seconds>`, `--mtcpp <count>`, `--ensure-on-bed`, `--skip-useless-pick`, `--min-save`, `--export-png <option>`, `--camera-view <angle>`, `--load-assemble-list`, `--load-filament-ids`, `--datadir <dir>`, `--check-preset`, `--allow-newer-file`, `--skip-objects`, `--export-stl`, `--export-stls`, `--normative-check`, `--estimate-mode`.
- **macOS binary path**: `/Applications/BambuStudio.app/Contents/MacOS/BambuStudio` - a forum user ran `... --info Test.3mf` this way and it "worked (output the model's information)" (READ [S12]). Issue #9968 also runs the binary inside the app bundle (READ [S5]).
- **`result.json`** (READ, Bambu Studio source `src/BambuStudio.cpp`, function `record_exit_reson` [S2]):
  - written to `outputdir + "/result.json"`, or `result.json` in the current directory when no outputdir;
  - top level: `plate_index`, `return_code`, `error_string`, `times` (`prepare_time`, `export_time`, `export_3mf_time`, ...), `peak_rss_mb`, `layer_height`, `wall_loops`, `sparse_infill_density`, `sliced_plates`;
  - per plate: `id`, `triangle_count`, `warning_message`, `total_predication`, `main_predication`, `filament_change_times`, `times` (incl. `generate_support_material_time`), `objects` (name, triangle count, `bbox`), `filaments` (`id`, `filament_id`, `total_used_g`, `main_used_g`).
  - **Not found in result.json: support volume or support grams as a separate number, layer count.** These must come from the G-code or from `slice_info.config` in the 3MF (field names not verified).
- **Per-plate G-code**: with an output directory the file is `plate_<n>.gcode` in that directory (READ [S2]).
- **Checks the CLI performs and their error codes** (READ [S2]): `CLI_VALIDATE_ERROR` (print validation), `CLI_OBJECTS_PARTLY_INSIDE` ("Found Object ... partly inside, can not be sliced."), `CLI_NO_SUITABLE_OBJECTS` ("Nothing to be sliced, Either the print is empty or no object is fully inside the print volume"), `CLI_GCODE_PATH_CONFLICTS`, `CLI_GCODE_PATH_OUTSIDE`, `CLI_GCODE_PATH_IN_UNPRINTABLE_AREA`, `CLI_GCODE_IN_WRAPPING_DETECT_AREA`, `CLI_FILAMENT_UNPRINTABLE_ON_FIRST_LAYER`, `CLI_FILAMENT_NOT_MATCH_BED_TYPE`, `CLI_FILAMENTS_DIFFERENT_TEMP`, `CLI_OBJECT_COLLISION_IN_SEQ_PRINT`, `CLI_SLICING_TIME_EXCEEDS_LIMIT`, `CLI_TRIANGLE_COUNT_EXCEEDS_LIMIT`, `CLI_SLICING_ERROR` (raised for the warning types `SlicingEmptyGcodeLayers` and `SlicingGcodeOverlap` unless `no_check`). Numeric values of the codes were not read. Non-critical warnings are logged as "found NON_CRITICAL slicing warnings" and the text is stored in `warning_message`.
- **"Floating regions" / "support needed" text**: not found in the parts of the source that were read. A log line "Checking support necessity" is quoted in issue #10408 (READ [S11]) so some support check runs, but where its result is reported was **not verified**.
- **Known problems, macOS and headless**:
  - Issue #9968 "--CLI segmentation fault on macOS", **open**: STL + machine/process/filament JSON, exit 139; single-extruder printers (P2S, X1C, H2S) produce a valid 3MF, **H2D (dual extruder) still segfaults** per the reporter; `--info`, `--help`, `--export-settings` work; partial system-preset JSON from the BBL folder is rejected; exported `.bbscfg` presets do not load (READ [S5]).
  - Issue #10408 (H2D multi-colour SIGSEGV on 02.06.00.51; "No valid nozzle found" return_code -100 on 02.06.01.55): closed 2026-08-28 via PR #10912; fix version not named (READ [S11]).
  - A third-party MCP project reports single-colour H2D CLI slicing verified on Bambu Studio 02.06.01.55; it flattens `inherits`/`include` chains itself to make "full" configs; reports that on macOS the slicer can hang at 0 % CPU on a "reopen windows?" dialog after a crash and works around it with an isolated `CFFIXED_USER_HOME` and a stall timeout (READ [S13], third party).
  - Thumbnails use OpenGL even in CLI mode; `--skip-useless-pick` reduces this (READ [S10]); the source initialises OpenGL for PNG export (READ [S2]).
  - No built-in timeout other than `--mstpp`; each slice writes hundreds of MB of temp files in the working directory (READ [S10], third party).

### 1.3 OrcaSlicer - details

- Official example (READ [S6]): `orca-slicer model.3mf --load-settings "process.json;printer.json" --load-filaments filament.json --arrange 1 --slice 0 --export-3mf output.3mf`
- Any argument not starting with `-` is an input file; setting keys use hyphens on the CLI (`--layer-height`); `--key=value` overrides most settings; 43 keys cannot be set (READ [S6]).
- Actions (READ [S7]): `--export-3mf`, `--export-slicedata`, `--load-slicedata`, `--export-stl`, `--export-stls`, `--min-save`, `--export-settings`, `--slice` (0 = all), `--mtcpp` (default 1000000), `--mstpp` (default 300 s), `--no-check`, `--normative-check`, `--info`, `--help`, `--uptodate`, `--load-defaultfila`, `--pipe`.
- Misc (READ [S8]): `--datadir`, `--outputdir`, `--export-statistics` (writes `plate_N.statistics.json` next to the G-code and inside the 3MF), `--debug` (0-5, default 1), `--logfile`, `--allow-newer-file`, `--skip-objects`, `--load-filament-ids`, `--load-assemble-list`, arrange options.
- Third-party notes (READ [S9], [S10]): `--export-statistics` is Orca 2.5.0+; `--strict` (2.5.0+) fails with exit -100 when slicing raises a warning; `printer_model` in the 3MF must match the machine JSON; plate thumbnails come out blank headless; Bambu and Orca profile JSON are "similar but not interchangeable".
- **macOS binary path: not verified** (no source opened states it).
- **Statistics JSON field names: not verified** (no example file was shown anywhere).

### 1.4 PrusaSlicer and CuraEngine - details

- PrusaSlicer actions (READ [S15], 2.4.0 man page): `--export-gcode`/`--gcode`/`-g`, `--export-3mf`, `--export-stl`, `--export-obj`, `--info`, `--save`, `--slice`/`-s`, `--help-fff`; transforms `--center X,Y`, `--merge`, `--split`, `--repair`, `--dont-arrange`, `--rotate`, `--scale`, `--scale-to-fit X,Y,Z`; other `--load` (repeatable), `--datadir`, `--output`/`-o`, `--loglevel N`.
- macOS path seen in a forum post: `/Applications/Original Prusa Drivers/PrusaSlicer.app/Contents/MacOS/PrusaSlicer` (PREVIEW [S22]; old install layout, verify).
- `--output-filename-format` can put the estimates into the output file name (READ [S17]).
- PrusaSlicer runs a print checker during slicing that warns when a print needs supports; it can be disabled in preferences (READ [S23]). The individual alert names (loose extrusions, floating bridge anchors, ...) were **not verified**, and a user reported the CLI does not print GUI warnings (READ [S16]).
- CuraEngine: needs `-j fdmprinter.def.json` (and extruder def) and many `-s key=value` overrides; no defaults otherwise (PREVIEW [S20]).

### 1.5 G-code analysers

| Tool | What it does | Status |
|---|---|---|
| gcode-lib (PyPI) | stdlib-only parser; `estimate_print` returns time, filament length and weight; basic bed-bounds check only; text and binary G-code | READ (forum post by author [S17]) / PREVIEW [S24] |
| pyGCodeDecode | Time-accurate simulation of the firmware motion; not a geometry check | PREVIEW [S24] |
| GcodeTools (PyPI) | Parser that splits layers and tags move types | PREVIEW [S24] |
| Unsupported-extrusion detector | **None found.** A do-it-yourself route: rasterise each layer's extrusion footprint and compare with the layer below. The slicer's own checks (`SlicingEmptyGcodeLayers`, path conflicts) are the closest ready-made thing | search result + READ [S2] |
| Support material use | Bambu/Orca G-code tags each extrusion with a feature type; summing support features gives support filament. Exact tag strings **not verified** | MEMORY |

---

## 2. Mesh and solid validators

### 2.1 Mesh side

| Tool | What it checks | Headless / Python | pip | Licence | Maturity | Fit |
|---|---|---|---|---|---|---|
| **trimesh** | `is_watertight` ("every edge is included in two faces"), `is_winding_consistent`, `is_volume`, `body_count`, `split`, `euler_number`, `volume`, `center_mass`, `moment_inertia`, `section` (cross-sections), `contains`, `fill_holes`, `fix_normals` (READ [S25]); `proximity.thickness(mesh, points, exterior=False, normals=None, method='max_sphere')` with methods `'max_sphere'` or `'ray'`, `longest_ray`, `signed_distance` (READ [S26]); `collision.CollisionManager` with `in_collision_internal`, `min_distance_internal`, contact `depth` (READ [S27]) | Pure Python | `pip install trimesh`; `trimesh[easy]` has binaries for macOS ARM (READ [S28]); ray speed-up `embreex`, booleans via `manifold3d` (READ [S28]); collision needs python-fcl (implied by types, READ [S27]) | MIT (READ [S28]) | Mature, widely used | **First choice** for mesh checks |
| **manifold3d** | Guaranteed-manifold booleans; import of non-manifold mesh returns an error status; recommends 3MF over STL (READ [S29]). Volume/area/min-gap functions exist (MEMORY) | Python binding `manifold3d` on PyPI (READ [S29]) | yes | Apache-2.0 (READ [S29]) | Mature, fast | Good for mesh overlap volume and as a strict manifold test |
| **Open3D** | `is_edge_manifold`, `is_vertex_manifold`, `is_self_intersecting`, `is_watertight` (= edge manifold + vertex manifold + not self-intersecting), `is_orientable`, `get_non_manifold_edges`, `get_self_intersecting_triangles` (READ [S30]) | Python | `pip install open3d` (MEMORY) | MIT (MEMORY) | Mature; heavy wheel | Use only if self-intersection listing is needed |
| **PyMeshLab** | MeshLab filters: topological and geometric measures, non-manifold repair, shape-diameter function (thickness). Exact filter names **not verified** (page too long) | Python | `pip3 install pymeshlab` (READ [S31]) | GPL-3.0 (READ [S31]) | Mature | GPL; keep as optional tool, not a library dependency |
| **MeshLib** | Exact self- and pairwise intersection tests, hole filling, offsets, signed distance fields, booleans, voxel repair (READ [S32]). Wall-thickness and overhang functions not mentioned on the page | Python | `pip install meshlib` (READ [S32]) | Source-available: free for non-commercial/educational, paid for commercial (READ [S32]) | Active, commercial backing | Licence limits reuse in a shared skill |
| **admesh** | STL: unconnected facets, bad normals; repairs nearby facets, holes, normals, degenerate facets; volume (READ [S33]). CLI flags not shown on the page | CLI | no (C tool; Python bindings not mentioned) | GPL-2.0 (READ [S33]) | "No further development ... bugs will be resolved" (READ [S33]) | Superseded by trimesh for this use |
| **CGAL** | Polygon Mesh Processing (self-intersection, orientation, bounding a volume) (MEMORY for function names) | C++; Python packages exist (`cgal` SWIG bindings, `pycglib`) but coverage of these checks not confirmed (PREVIEW [S34]) | partly | Kernel LGPL v3+, most algorithms GPL v3+, commercial licence available (READ [S35]) | Very mature C++ | Too heavy for the first version |

### 2.2 OpenCascade / FreeCAD side

| Tool | What it checks | How to call | Status |
|---|---|---|---|
| **BRepCheck_Analyzer** | "A framework to check the overall validity of a shape." Topology only, or topology + geometry (curve-on-surface, SameParameter, self-intersecting wires, intersecting wires in a face, unorientable shape, shell closure, solid has one enclosing shell). Has a parallel flag (READ [S36]) | FreeCAD: `shape.isValid()`; `shape.check(True)` adds the BOP check (PREVIEW [S37]; signature `check([runBopCheck = False])`) | Core OCCT, LGPL-2.1 with exception (MEMORY) |
| **BOP argument check** (Part CheckGeometry) | FreeCAD's CheckGeometry BOP sub-checks: Bad type, Self-intersect, Too small edge, Nonrecoverable face, Continuity, Incompatibility of face/vertex/edge, Invalid curve on surface (READ [S38], wiki mirror) | `shape.check(True)` (PREVIEW [S37]) | Slow on big shapes (MEMORY) |
| **ShapeFix / ShapeAnalysis** | Fix: wire order, small edges, gaps, missing seams, face orientation in shells, solids from shells. Analysis (no change): `ShapeAnalysis_CheckSmallFace` (spot and strip faces), `ShapeAnalysis_FreeBounds` (open edges), `ShapeAnalysis_ShapeTolerance` (min/max/avg tolerance), `ShapeAnalysis_ShapeContents` (counts) (READ [S39]) | FreeCAD: `shape.fix(...)`, `Part.ShapeFix` module (MEMORY) | Use analysis classes as lint; do not auto-fix silently |
| **BRepExtrema_DistShapeShape** | Minimum distance between two shapes; `Value()`, `NbSolution()`, `PointOnShape1()`, `InnerSolution()` (true if one shape is inside a solid), multi-thread option (READ [S40]) | FreeCAD: `shapeA.distToShape(shapeB)` (MEMORY) | Exact; this is the clearance check |
| **BRepExtrema_ShapeProximity** | Fast overlap test on the face triangulation: tolerance 0 finds intersecting faces, positive tolerance finds faces closer than that; result is approximate, needs a mesh built first (READ [S41]) | FreeCAD: `shape.proximity(other, tol)` (MEMORY) | Good pre-filter before exact booleans |
| **Boolean common + interference types** | General Fuse reports interference kinds Vertex/Vertex ... Face/Face and Vertex/Edge/Face/Solid inside Solid; fuzzy value option adds tolerance (READ [S42]) | FreeCAD: `a.common(b).Volume` | Already used |
| **Mass properties** | Volume, area, centre of mass, inertia | FreeCAD: `shape.Volume`, `shape.CenterOfMass`, `shape.MatrixOfInertia` (MEMORY) | Use for tip-over and mass regression |

---

## 3. Printability / DfM analysis

### 3.1 Open source

| Tool | Checks | Run | Licence | Maturity | Fit |
|---|---|---|---|---|---|
| **augura** (PyPI) | On exact B-rep (STEP, via build123d/OCCT): overhangs (default 45 deg from horizontal, bed contact excluded), bridges (`--max-bridge` default 5 mm), orientation search ranked by unsupported area, manifold/watertight, **tip-over** (centre of mass outside bed-contact footprint), bed-fit, **brim/raft risk**, minimum vertical feature (sets max layer height), wall thickness < `min_perimeters x nozzle`. STL path is "degraded, approximate" (READ [S43]) | `augura analyze bracket.step --format json`; `--build-volume X Y Z`, `--support-angle`, `--nozzle`, `--min-perimeters`, `--exit-code` (exit 1 on ERROR); Python `augura.analyze(shape)`, `report.to_dict()` (READ [S43]) | Apache-2.0 (READ [S43]) | "Pre-alpha", 0.1.8 released 2026-10-15 (READ [S43]) | **Closest existing thing to the planned checks.** Works on STEP, so FreeCAD output can feed it. Read its source for ideas even if not used as a dependency. Python >=3.11 |
| **Blender 3D-Print Toolbox** | Solid (non-manifold edges, bad contiguous normals), Intersections, Degenerate (zero area/length), Distorted (non-flat faces), Thickness (thin geometry), Edge Sharp, Overhang (PREVIEW [S44]; the manual pages returned 403 when opened) | Blender add-on; scriptable with `blender --background --python` (MEMORY) | GPL (MEMORY) | Mature | Mesh-only, needs Blender; low priority |
| **FreeCAD Part CheckGeometry** | B-rep validity + BOP checks (see 2.2) (READ [S38]) | Python | LGPL | Mature | Already covered by own checks |
| **FreeCAD DfM workbench / wall-thickness tool** | **None found** in search (search result [S45]) | - | - | - | Own code needed |
| **PrintabilityTool** (GitHub) | PyQt5 app tied to a journal article; warns when estimated success probability < 50 % | GUI | not checked | research code | PREVIEW [S46] |
| **text-to-cad "dfam-check" skill** | Agent skill measuring meshes against DfAM rules; orders findings: watertightness, wall thickness, overhang/support, orientation/cost; treats support-volume ratios as cost signals not failures | - | not checked | PREVIEW [S47] (the raw URL returned 404 when opened) | Worth a look as prior art for skill structure |
| **Voxel-based printability** | Shapeways' wall-thickness method draws on the paper "Voxel-Based Assessment of Printability of 3D Shapes" | - | - | PREVIEW [S45] | Background reading |

### 3.2 Commercial tools and the checks they publish

| Tool | Published checks | Status |
|---|---|---|
| **Protolabs** (automated DfAM with each quote, since 2023) | Thin walls, small gaps, parts exceeding maximum size; for plastic and metal printing | READ [S48] |
| **Shapeways** (2015 description of 15 tools) | Automatic on upload: wall thickness (heat map), bounding box, mesh integrity and repair, loose shells, part count. Manual after purchase: wire thickness, details, text, part clearance, escape holes, machine space, weak geometry, texture, interlocking parts | READ [S49] (old) |
| **Meshy API** "analyze printability" | Watertightness, volume, holes, non-manifold edges, degenerate faces; optional wall thickness as share of surface thinner than minimum (FDM 1.0 mm, SLA 0.8 mm); error if > 5 % of surface too thin, > 8 holes, > 50 non-manifold edges | READ [S50] |
| **Xometry** | DFM flags "inaccessible areas, non-manufacturable features, and process size restrictions"; warns of false positives | PREVIEW [S51] |
| **Autodesk Netfabb** | Wall thickness, support-needing areas, mesh compare, live collision detection, interlock detection, Z-removability check, part/platform statistics, report generation, support failure and delamination simulation | PREVIEW [S52] (features page returned 403) |
| **Materialise Magics** | Wall thickness analysis (list or colour gradient), collision detection, out-of-bounds, trapped volumes detection, build risk analysis, interlocking analysis, slice distribution, Fix Wizard | PREVIEW [S53] |
| **CASTOR** (now under Hexagon/Siemens channels) | Geometry limitations analysis per feature, wall-thickness heat map, material matching, cost vs traditional, AM-specific FEA, part consolidation and weight reduction hints, break-even point | PREVIEW [S54] |
| **DFMPro** additive module | Maximum part size, minimum wall thickness (machine dependent) | PREVIEW [S55] - rule list not found |
| **SOLIDWORKS 3D print check** | Wall thickness and gap width against layer height and material | PREVIEW [S45] |
| **GrabCAD Print Pro** | Thickness analyser with pass/fail for thin features (FDM) | PREVIEW [S45] |
| **nTop** | Not researched | - |

### 3.3 Checks these tools run that the current hand-written set does not

1. **Whole-part wall thickness map** (not only around insert holes), reported as min value, location and share of area below limit.
2. **Small gaps / clearance inside one part** (slots and gaps narrower than a limit that will fuse shut).
3. **Tip-over and bed adhesion risk**: centre of mass over the contact footprint; small footprint / high aspect ratio brim warning (augura).
4. **Orientation search**: rank candidate orientations by unsupported area (augura).
5. **Trapped volumes / sealed cavities and support removability** ("inaccessible areas").
6. **Loose shells / unexpected body count** in the exported mesh.
7. **Interlocking and removability in Z** for print-in-place or multi-part plates.
8. **Thin wires, minimum text/detail size.**
9. **Sharp edges, degenerate and distorted faces** in the exported mesh.
10. **Warping / distortion risk** (simulation in Netfabb and Magics; a cheap proxy is long flat footprint + sharp corners + material).
11. **Slicer-level checks**: G-code path conflicts, extrusion outside the printable area of each nozzle, empty layers, filament/bed mismatch (Bambu Studio CLI).
12. **Cost outputs**: time, filament grams, support share - as budget signals, not hard failures.

---

## 4. Assembly checks

| Tool / data | What it gives | Run | Licence | Maturity | Fit |
|---|---|---|---|---|---|
| **Insertion-path collision (swept volume)** | **No ready-made B-rep tool found.** Options: (a) step the moving part along the path and test `common().Volume` or `distToShape` at each step (exact, slow); (b) mesh both and use trimesh `CollisionManager.set_transform` + `in_collision_internal` / `min_distance_internal` per step (fast, approximate) (READ [S27]); (c) OCCT `BRepExtrema_ShapeProximity` as pre-filter (READ [S41]) | Python | - | own code | Build as own check; start with stepped mesh test |
| **Assembly sequence research code** | 2015 paper on PythonOCC: collisions in disassembly directions -> interference matrices; AOG-Generation (AND/OR graphs from collision analysis); APLAN FreeCAD workbench for (dis)assembly planning; Assemble-Them-All (mesh, SDF collision, path planners) | - | varies | research | PREVIEW [S56]; ideas only |
| **FreeCAD Assembly workbench (built in)** | Exploded views (container `Exploded_Views`, moves stored as `Move` objects, usable in TechDraw); BOM generation expanded in 1.1; **no interference command found** | GUI + Python objects | LGPL | new in 1.0/1.1 | PREVIEW [S57] |
| **ExplodedAssembly workbench** | External workbench for exploded views and animations | GUI | - | old | PREVIEW [S57] |
| **FreeCAD Fasteners workbench** | ISO/DIN/ASME/GOST screws, nuts, washers, threaded rod, T-slot nuts, PEM inserts, "custom length and width for heatset inserts", BOM generation, match screw to hole size. Script: `import ScrewMaker; sm = ScrewMaker.Instance; sm.createFastener('ISO7046', 'M6', '8', 'simple')` (READ [S58]) | FreeCAD Python | README says GPLv2, sidebar says LGPL-2.1 (READ [S58]; inconsistent) | Mature | Usable headless in FreeCAD; data tables in `FsData` folder |
| **bd_warehouse fastener** | Classes `Nut`, `Screw`, `Washer`, `HeatSetNut` (types "McMaster-Carr", "Hilitchi"; sizes with "-Short"/"-Standard"); hole classes `ClearanceHole`, `TapHole`, `ThreadedHole`, `InsertHole` (with `manufacturing_compensation` for over-extrusion); `fit` = "Close"/"Normal"/"Loose"; `clearance_hole_diameters` e.g. `{'Close': 6.4, 'Normal': 6.6, 'Loose': 7.0}`; data in CSV tables next to the source, columns `{fastener_type}:{parameter}` (READ [S59]) | build123d Python | not stated on page | Active | **Best source of fastener and insert dimensions as data** (CSV can be read without build123d) |
| **cq_warehouse fastener** | Same data model for CadQuery; `Assembly.fastenerQuantities()` returns counts for a BOM (READ [S60]) | CadQuery | not stated on page | Older sibling | Same CSV idea |
| **Heat-set insert table** | Hole dia / insert OD / length / min boss OD / min wall: M2 3.2/3.5/3-5/5.0/0.75; M2.5 3.7/4.0/3.5-6/5.5/0.75; M3 4.0/4.6/4-6/6.5/0.95; M4 5.3/6.0/5-8/8.5/1.25; M5 6.4/7.1/6-10/10.0/1.45; M6 7.6/8.4/8-12/11.5/1.55; M8 10.2/11.1/10-16/15.0/1.95 (all mm). "Minimum wall thickness shown prevents splitting" (READ [S61], one vendor's PDF) | data | vendor sheet | - | Good default table; insert brands differ (other vendors quote M2 3.0-3.3, M2.5 4.0-4.1; PREVIEW [S62]) so keep the brand as a key |
| **NopSCADlib** (OpenSCAD) | "vitamins (the RepRap term for non-printed parts)"; each vitamin calls `vitamin()` with a BOM description; printed parts are `name_stl()` modules calling `stl("name")`; assemblies are `name_assembly()` calling `assembly("name")`. `make_all` writes `bom/bom.txt`, `bom/bom.json` (hierarchical), `bom/bom.csv` (costed), `stls/`, `dxfs/`, `assemblies/` (assembled and exploded views), `readme.md` build manual. `$explode=1` and `explode()` for exploded views (READ [S63]) | OpenSCAD + Python scripts | GPL-3.0 (READ [S64]) | Mature | **Copy the concept**: parts announce themselves to the BOM; one command builds STLs, views, BOM and manual |
| **Tolerance stack-up: dimstack** | 1D stacks; methods Closed (worst case), `WC`, `RSS`, `MRSS`, `SixSigma`; yield and reject PPM (READ [S65]) | `pip install dimstack` | not stated | small project (2 stars) | Fine for a start, or write 50 lines of own worst-case + RSS |
| **Other stack-up packages** | `stackcore` (Monte Carlo), `worstcase` (extreme value, RSS, Monte Carlo), Tol-Ninja (Tkinter GUI) | pip | - | PREVIEW [S66] | Not opened |

---

## 5. Strength quick checks

| Tool | What it gives | Headless | Notes | Status |
|---|---|---|---|---|
| **FreeCAD FEM + CalculiX from Python** | Scripted analysis: `ObjectsFem.makeAnalysis(doc, "Analysis")`, `ObjectsFem.makeSolverCalculiXCcxTools(doc, "CalculiX")`, `ObjectsFem.makeMaterialSolid`, `makeConstraintFixed`, `makeConstraintForce`, mesh via `femmesh.gmshtools.GmshTools`; run with `fea = ccxtools.FemToolsCcx(); fea.purge_results(); fea.run()` or step by step `update_objects()`, `setup_working_dir()`, `setup_ccx()`, `check_prerequisites()`, `write_inp_file()`, `ccx_run()`, `load_results()` (READ [S67], wiki mirror) | Mostly yes; parts of the tutorial assume the GUI (`FemGui.setActiveAnalysis`); writing the input file in console mode is said to be possible (READ [S67]) | Examples ship in `femexamples`, e.g. `from femexamples.ccx_cantilever_faceload import setup; setup()` (READ [S68]). Result object is the member of the analysis that `isDerivedFrom('Fem::FemResultObject')` (READ [S67]). Names of the stress arrays on that object were **not verified**. Whether the macOS bundle ships `ccx` and `gmsh` was **not verified** | Practical for a pass/fail on one or two load cases per part, but faces are referenced by name ("Face2"), which breaks when the model changes; isotropic material only unless more work is done |
| **Beam / plate hand formulas** | Cantilever bending stress, snap-fit strain, screw boss hoop stress | pure Python | Fast and robust; use Z-direction strength when the load crosses layers | MEMORY |
| **Anisotropic FDM defaults** | Bambu PETG HF data sheet: tensile strength 34 +/- 4 MPa (X-Y) vs 23 +/- 4 MPa (Z); Young's modulus 1810 vs 1540 MPa; bending strength 64 vs 48 MPa; impact 31.5 vs 10.6 kJ/m2. Vendor note: values are for design reference and comparison only | data | Bambu publishes X-Y and Z values per filament, so a small table per filament is possible | PREVIEW [S69] (mirrors of the data sheet; not opened) |

Recommendation: start with hand formulas using Z-strength x safety factor; add CalculiX later as an optional slow check.

---

## 6. Rendering for agent feedback (headless, macOS)

| Tool | What it gives | Headless on macOS | Speed / clarity | Status |
|---|---|---|---|---|
| **f3d** | One command renders STEP, STL, glTF, OBJ etc. to PNG: `f3d /path/to/file.ext --output=/path/to/img.png`. Options: `--resolution`, `--camera-direction`, `--camera-azimuth-angle`, `--camera-elevation-angle`, `--up`, `--edges`, `--axis`, `--grid`, `--ambient-occlusion`, `--anti-aliasing`, `--no-background`, `--reference` + `--reference-threshold` (image comparison for tests), `--rendering-backend` ("Use `egl` or `osmesa` to force headless rendering") (READ [S70], [S71]) | Docs describe EGL/OSMesa for headless (Linux terms); behaviour without a logged-in display on macOS **not verified**. In a normal desktop session it renders offscreen to file | Fast, good-looking, has built-in image diff | BSD-3-Clause (READ [S71]); libf3d has Python bindings (READ [S71]). **First choice for shaded previews** |
| **FreeCAD headless** | `FreeCADCmd script.py`; `Gui.setupWithoutGUI()` + `Gui.subgraphFromObject(obj)` builds a Coin scenegraph without a GUI document. No view providers in console mode. No image recipe on the page (READ [S72]) | Scenegraph yes; picture needs own offscreen renderer code | Fragile | Use only if f3d is not available |
| **TechDraw / HLR in FreeCAD** | `TechDraw.projectToSVG(shape, direction, "ShowHiddenLines", 0.10)` returns an SVG string; `projectEx` returns visible and hidden edge groups (PREVIEW [S73], seen in a mirror of FreeCAD's test file); `TechDraw.viewPartAsSvg(view)`, `writeDXFView`, `findShapeOutline(shape, scale, direction)` (READ [S74]) | Runs in FreeCADCmd according to a 2017 tracker comment, untested there (PREVIEW [S73]) | Crisp line drawings, small files, exact; **best for dimension-like feedback and section outlines** | Section view: cut the shape with a box (`shape.cut`) or `shape.slice`, then project (MEMORY) |
| **build123d HLR** | `project_to_viewport` returns visible and hidden edge lists; `ExportSVG` with layers; uses OCCT hidden-line removal | pure OCP, no display | Same quality as TechDraw route | PREVIEW [S75] |
| **trimesh / pyrender** | pyrender offscreen needs EGL or OSMesa via `PYOPENGL_PLATFORM`; falls back to pyglet otherwise; no macOS recipe found | Poor on macOS | - | PREVIEW [S76] |
| **PyVista (VTK)** | Offscreen screenshots; used by argus-diff for renders ("works headless under xvfb-run") | Works offscreen on macOS desktop sessions (MEMORY) | Good, scriptable, section planes built in | READ [S77] for the argus-diff note only |
| **Blender CLI** | `blender --background --python script.py -- args`; STL import operator in 4.x is `bpy.ops.wm.stl_import`; app at `/Applications/Blender.app/Contents/MacOS/Blender` | Works with `-b`; GPU/EEVEE behaviour headless on macOS not verified | Prettiest, slowest, heavy | PREVIEW [S78] |
| **matplotlib** | `Poly3DCollection` of the mesh triangles, Agg backend | Always works | Slow and ugly for > 50k triangles; fine for 2D section plots from `trimesh.section` | MEMORY |
| **Slicer PNG** | Bambu Studio `--export-png <option>` and `--camera-view <angle>` | Needs OpenGL | Shows supports as sliced | READ [S10] (third party) |

Fastest clear images: f3d for shaded views (4 fixed cameras + edges), HLR SVG for line drawings and sections.

---

## 7. CI and regression for CAD repos

| Tool | What it does | Run | Licence / maturity | Status |
|---|---|---|---|---|
| **argus-diff** | Geometric diff of two revisions of STEP/STL/3MF/OBJ/PLY: bodies added/removed/modified, volume, mass (with density), bounding box, solid-solid interference; JSON + PNG overlay + markdown. `argus diff old.step new.step --json diff.json --render diff.png --density 2.70`; gates `--fail-on-interference`, `--max-mass-delta-pct 2`; `argus ci --base origin/main --render-dir renders/ --markdown report.md`; exit 0 ok, 1 gate failed, 2 load error; GitHub Action `mikelmyers/argus-diff@main` comments on the PR | `pip install "argus-diff[render]"` (cadquery/OCP + pyvista) | MIT; **alpha**, 1 star, 30 commits | READ [S77] |
| **caddiff** (PyPI) | STEP assembly diff meant for `git difftool`; picture of changes + change list CI can gate on | pip | not verified | PREVIEW [S79] (PyPI page failed to load) |
| **diff3d** | Visual diff of STL/OBJ/3MF/STEP; unchanged grey, changes coloured | - | - | PREVIEW [S79] |
| **DiffCAD** | FreeCAD workbench comparing FreeCAD documents across git commits; visual part diffs on roadmap | FreeCAD | - | PREVIEW [S79] |
| **GitHub built-in** | Renders STL in the browser; 3D file diffs announced 2013; files > 10 MB not displayed (READ [S80] for the limit; diff modes PREVIEW [S79]) | free | - | Works only for STL committed to the repo |
| **Zoo diff viewer** | Browser extension showing CAD diffs on GitHub; public alpha | - | - | PREVIEW [S79] |
| **f3d `--reference`** | Image regression: render and compare with a stored PNG, threshold option | CLI | BSD | READ [S70] |
| **ocp-action** | GitHub Action that builds CadQuery/build123d models, renders them, publishes a viewer on Pages; author says no longer actively maintained | Action | - | PREVIEW [S81] |
| **SCADPipeline** | OpenSCAD CI: STL + PNG per file, release with STLs | Action | - | PREVIEW [S81] |
| **NopSCADlib `make_all`** | The reference for "one command builds STLs, DXFs, views, BOM (txt/json/csv) and the readme manual" | scripts | GPL-3.0 | READ [S63] |

No standard "build STEP/STL and attach previews to the PR" Action was found; the usual route is a short custom workflow that runs the build script headless and uploads artifacts (search result [S81]).

Do-it-yourself geometric regression (own code, cheap): store per part a small JSON of volume, area, bounding box, centre of mass, face count; fail CI on unexplained change; for a visual, compute `old.cut(new)` and `new.cut(old)` and render both in colour.

---

## 8. Later targets

**Laser cutting.** The checks are 2D: every cut profile closed, no gaps, no duplicate (stacked) lines, units stated, splines converted, correct layers (PREVIEW [S82], shop checklists; one service rejects duplicate paths automatically). Tools: `ezdxf` (MIT, Python, has an audit command) for reading and checking DXF (PREVIEW [S82]); shapely for closing and trimming paths (PREVIEW [S82]); Deepnest for nesting - desktop app based on SVGNest, merges common lines, DXF "via conversion", no CLI mentioned (READ [S83]). Kerf: boxes.py models it as `burn` = "the radius of the laser - or half the width of the laser cut"; "Bigger burn values make a tighter fit"; measure by cutting a rectangle and halving the size difference; plywood fit changes in steps of 0.01 mm; formats SVG/PS natively, DXF via pstoedit (READ [S84]). The skill needs: material thickness as measured input, kerf per material, minimum feature = some multiple of kerf, joint fit rules, sheet size (nesting), and a flat-pattern exporter with the checks above.

**Sheet metal.** FreeCAD SheetMetal workbench (LGPL-2.1): bends, unfold (including an unattended unfold command), K-factor per bend from a material definition sheet that maps radius/thickness ratio to K-factor, column header "K-factor (ANSI)" or "K-factor (DIN)", relief shapes, hems, DXF and SVG export of the flat pattern; repo has `tools/calc-unfold.py` and tests; headless use not described (READ [S85]). The skill needs: material table (thickness, K-factor by radius ratio, minimum bend radius), checks for minimum flange length, hole-to-bend distance, relief presence, unfold success and no self-overlap in the flat pattern, and the same 2D profile checks as laser cutting on the result.

---

## What could not be verified

- OrcaSlicer macOS binary path inside the app bundle.
- Whether Bambu Studio CLI slices for the H2D on macOS with the currently installed version (open issue #9968 says H2D segfaults; a third party reports single-colour success on 02.06.01.55).
- Numeric values of Bambu `CLI_*` return codes; where "support necessity" or "floating" style warnings are reported; support grams/volume and layer count as machine-readable fields (not in `result.json` keys read; `slice_info.config` and Orca `plate_N.statistics.json` field names not seen).
- Exact G-code comment strings for time/filament/feature type in Bambu, Orca and PrusaSlicer output.
- PrusaSlicer stability alert names and whether current versions print them in CLI mode.
- Behaviour of Bambu Studio CLI and f3d with no display session at all on macOS (for example over SSH or in a launch daemon).
- Whether the FreeCAD 1.1 macOS bundle includes `ccx` and `gmsh`; names of the stress result arrays.
- `TechDraw.projectToSVG` in FreeCADCmd 1.1 (seen only in a mirror of the test file).
- Licences of bd_warehouse, cq_warehouse, dimstack, caddiff (not stated on the pages read).
- Blender 3D-Print Toolbox, Netfabb, Magics, CASTOR, DFMPro, Xometry check lists - vendor pages blocked or not found; preview only.
- FreeCAD wiki pages were blocked by bot protection; a third-party HTML mirror of the wiki was read instead.

---

## Sources

- [S1] Bambu Studio wiki, Command Line Usage - https://github.com/bambulab/BambuStudio/wiki/Command-Line-Usage (READ)
- [S2] Bambu Studio source `src/BambuStudio.cpp` (master) - https://raw.githubusercontent.com/bambulab/BambuStudio/master/src/BambuStudio.cpp (READ: chars 0-100000 and 330000-604775; the middle part was not read)
- [S3] Bambu Studio H2D machine profile - https://raw.githubusercontent.com/bambulab/BambuStudio/master/resources/profiles/BBL/machine/Bambu%20Lab%20H2D%200.4%20nozzle.json (READ)
- [S4] OrcaSlicer H2D machine profile - https://raw.githubusercontent.com/SoftFever/OrcaSlicer/main/resources/profiles/BBL/machine/Bambu%20Lab%20H2D%200.4%20nozzle.json (READ)
- [S5] Bambu Studio issue #9968, CLI segmentation fault on macOS - https://github.com/bambulab/BambuStudio/issues/9968 (READ)
- [S6] OrcaSlicer wiki, CLI mode - https://www.orcaslicer.com/wiki/cli/cli_mode (READ)
- [S7] OrcaSlicer wiki, CLI actions - https://www.orcaslicer.com/wiki/cli/cli_actions (READ)
- [S8] OrcaSlicer wiki, CLI misc - https://www.orcaslicer.com/wiki/cli/cli_misc (READ)
- [S9] Printago, export-statistics and Orca CLI reference - https://printago.io/slicer-cli/export-statistics and https://printago.io/blog/orca-slicer-cli-reference (READ, third party)
- [S10] Printago, Bambu Studio CLI reference - https://printago.io/blog/bambu-studio-cli-reference (READ, third party)
- [S11] Bambu Studio issue #10408, H2D multi-colour CLI crash - https://github.com/bambulab/BambuStudio/issues/10408 (READ)
- [S12] Bambu forum, "Does the command line work for BambuStudio.app?" - https://forum.bambulab.com/t/does-the-command-line-work-for-bambustudio-app/95376 (READ)
- [S13] bambu-printer-mcp SLICING.md - https://raw.githubusercontent.com/DMontgomery40/bambu-printer-mcp/main/docs/SLICING.md (READ, third party)
- [S14] Bambu forum, "Will H2D work with Orca slicer, or not?" - https://forum.bambulab.com/t/will-h2d-work-with-orca-slicer-or-not/155981 (PREVIEW)
- [S15] prusa-slicer man page (2.4.0) - https://manpages.ubuntu.com/manpages/jammy/man1/prusa-slicer.1.html (READ)
- [S16] Prusa forum, UI warnings not showing in command line - https://forum.prusa3d.com/forum/general-software-discussion/prusaslicer-ui-warnings-and-errors-not-showing-in-command-line-outputs/ (READ)
- [S17] Prusa forum, duration and filament usage on CLI - https://forum.prusa3d.com/forum/prusaslicer/how-to-get-duration-and-filament-usage-on-cli/ (READ)
- [S18] SimplyPrint H2D compatibility page - https://simplyprint.io/compatibility/bambu-lab-h2d-pro (PREVIEW)
- [S19] CuraEngine man page (4.13.1) - https://manpages.opensuse.org/Tumbleweed/cura-engine/CuraEngine.1 (READ)
- [S20] Ultimaker community threads on CuraEngine CLI - https://community.ultimaker.com/topic/30501-looking-for-help-with-curaengine-slicing/ (PREVIEW)
- [S21] CuraEngine repository - https://github.com/Ultimaker/CuraEngine (READ)
- [S22] Prusa forum, batch mode on macOS - https://forum.prusa3d.com/forum/prusaslicer/running-prusaslicer-in-batch-command-line-mode-mixing-configurations-for-fff-and-sla-technologies (PREVIEW)
- [S23] Prusa blog, PrusaSlicer 2.6 - https://blog.prusa3d.com/prusaslicer-2-6-is-here-organic-supports-text-embossing-new-cut-tool-and-more_79322/ (READ)
- [S24] G-code libraries: https://pypi.org/project/GcodeTools/ , https://github.com/FAST-LB/pyGCodeDecode , https://libraries.io/pypi/gcode-lib (PREVIEW)
- [S25] trimesh.base - https://trimesh.org/trimesh.base.html (READ)
- [S26] trimesh.proximity - https://trimesh.org/trimesh.proximity.html (READ)
- [S27] trimesh.collision - https://trimesh.org/trimesh.collision.html (READ)
- [S28] trimesh repository - https://github.com/mikedh/trimesh (READ)
- [S29] manifold repository - https://github.com/elalish/manifold (READ)
- [S30] Open3D mesh tutorial - https://www.open3d.org/docs/release/tutorial/geometry/mesh.html (READ)
- [S31] PyMeshLab repository - https://github.com/cnr-isti-vclab/PyMeshLab (READ)
- [S32] MeshLib repository - https://github.com/MeshInspector/MeshLib (READ)
- [S33] admesh repository - https://github.com/admesh/admesh (READ)
- [S34] CGAL Python packages - https://pypi.org/project/cgal-pybind , https://www.cgl.cs.tau.ac.il/projects/cgal-python-bindings/ (PREVIEW)
- [S35] CGAL licence - https://www.cgal.org/license.html (READ)
- [S36] OCCT BRepCheck_Analyzer - https://occt3d.com/dev/doc/refman/html/class_b_rep_check___analyzer.html (READ)
- [S37] FreeCAD TopoShapePy.xml mirror (check/isValid docstrings) - https://gitverse.ru/akulovz/FreeCAD/content/main/src/Mod/Part/App/TopoShapePy.xml (PREVIEW)
- [S38] FreeCAD wiki mirror, Part CheckGeometry - https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Part_CheckGeometry.html (READ)
- [S39] OCCT Shape Healing guide - https://occt3d.com/dev/doc/overview/html/occt_user_guides__shape_healing.html (READ, first 100000 chars)
- [S40] OCCT BRepExtrema_DistShapeShape - https://occt3d.com/dev/doc/refman/html/class_b_rep_extrema___dist_shape_shape.html (READ)
- [S41] OCCT BRepExtrema_ShapeProximity - https://occt3d.com/dev/doc/refman/html/class_b_rep_extrema___shape_proximity.html (READ)
- [S42] OCCT Boolean operations specification - https://occt3d.com/dev/doc/overview/html/specification__boolean_operations.html (READ, first 100000 chars)
- [S43] augura on PyPI - https://pypi.org/project/augura/ (READ); repo https://github.com/pzfreo/augura (named on the page, not opened)
- [S44] Blender manual, 3D Print Toolbox - https://docs.blender.org/manual/en/3.6/addons/mesh/3d_print_toolbox.html (PREVIEW; 403 on open)
- [S45] Search results on wall-thickness tools: https://www.shapeways.com/blog/visualizing-wall-thickness-in-a-3d-model , https://help.solidworks.com/2017/English/WhatsNew/t_evaluating_models_with_3d_print_validation.htm , https://www.goengineer.com/blog/grabcad-print-pro-thickness-analyzer-fdm-parts (PREVIEW)
- [S46] PrintabilityTool - https://github.com/spirosmos/PrintabilityTool (PREVIEW)
- [S47] text-to-cad dfam-check skill - https://raw.githubusercontent.com/earthtojake/text-to-cad/main/skills/dfam-check/SKILL.md (PREVIEW; 404 on open)
- [S48] Machine Design on Protolabs DfAM analysis - https://www.machinedesign.com/3d-printing-cad/article/21269430/automated-design-feedback-tool-for-3dprinted-parts (READ)
- [S49] 3DPrint.com on Shapeways model checks (2015) - https://3dprint.com/36090/shapeways-checking-3d-models/ (READ)
- [S50] Meshy API, analyze printability - https://docs.meshy.ai/api/analyze-printability.md (READ)
- [S51] Xometry - https://www.xometry.com/how-xometry-works/ , https://community.xometry.com/kb/articles/721-xometry-app-for-onshape-faqs (PREVIEW)
- [S52] Autodesk Netfabb features - https://www.autodesk.com/products/netfabb/features (PREVIEW; 403 on open)
- [S53] Materialise Magics - https://reseller.materialise.com/en/software/magics-print/product-information/features-metal (PREVIEW)
- [S54] CASTOR - https://www.siemens.com/en-us/products/castor-enterprise/ , https://3dprint.com/264159/3d-screener-webinar-evoniks-new-software-tool-can-help-manufacturers/ (PREVIEW)
- [S55] DFMPro additive - https://www.eng-tips.com/threads/learn-how-dfmpro-supports-the-future-of-manufacturing.559601 (PREVIEW)
- [S56] Assembly planning: https://github.com/wzl-muenker/AOG-Generation , https://lirias.kuleuven.be/retrieve/744239 (APLAN), https://doaj.org/article/30c2740dbfb84a3fbcab7eff8dae6b12 (PythonOCC paper), https://github.com/assemblio-development/Assemble-Them-All (PREVIEW)
- [S57] FreeCAD Assembly - https://wiki.freecad.org/Assembly_CreateView/en , https://wiki.freecad.org/ExplodedAssembly_Workbench (PREVIEW)
- [S58] FreeCAD Fasteners workbench - https://github.com/shaise/FreeCAD_FastenersWB (READ)
- [S59] bd_warehouse fastener docs - https://bd-warehouse.readthedocs.io/en/latest/fastener.html (READ)
- [S60] cq_warehouse fastener docs - https://cq-warehouse.readthedocs.io/en/latest/fastener.html (READ)
- [S61] Albany County Fasteners, heat-set insert specifications PDF - https://www.albanycountyfasteners.com/media/64/3d/5a/1764619189/heat-set-insert-specs.pdf (READ)
- [S62] Other insert hole charts - https://accu-components.com/p/488-threaded-insert-hole-size-charts-for-3d-printing-pla-petg-resin , https://www.mcmaster.com/products/heat-set-insert-tips (PREVIEW)
- [S63] NopSCADlib usage - https://raw.githubusercontent.com/nophead/NopSCADlib/master/docs/usage.md (READ)
- [S64] NopSCADlib repository and readme - https://github.com/nophead/NopSCADlib (READ)
- [S65] dimstack - https://github.com/phcreery/dimstack (READ)
- [S66] Stack-up packages - https://pypi.org/project/stackcore/ , https://pypi.org/project/worstcase/ , https://github.com/slehmann1/Tol-Ninja (PREVIEW)
- [S67] FreeCAD wiki mirror, FEM Tutorial Python - https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/FEM_Tutorial_Python.html (READ)
- [S68] FreeCAD source, femexamples/ccx_cantilever_faceload.py - https://raw.githubusercontent.com/FreeCAD/FreeCAD/main/src/Mod/Fem/femexamples/ccx_cantilever_faceload.py (READ)
- [S69] Bambu PETG HF data sheet mirrors - https://botland.com.pl/img/art/inne/25540_karta_produktu.pdf , https://eu.store.bambulab.com/en-ro/products/petg-hf (PREVIEW)
- [S70] f3d options - https://f3d.app/docs/user/OPTIONS (READ)
- [S71] f3d repository - https://github.com/f3d-app/f3d (READ)
- [S72] FreeCAD wiki mirror, Headless FreeCAD - https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/Headless_FreeCAD.html (READ)
- [S73] TechDraw projection functions - https://huggingface.co/AbdulElahGwaith/FreeCAD/blob/main/src/Mod/TechDraw/TDTest/TDPyTest.py , https://tracker.freecad.org/view.php?id=3077 (PREVIEW)
- [S74] FreeCAD wiki mirror, TechDraw API - https://reqrefusion.github.io/FreeCAD-Documentation-html/wiki/TechDraw_API.html (READ)
- [S75] build123d technical drawing tutorial - https://build123d.readthedocs.io/en/latest/tech_drawing_tutorial.html (PREVIEW)
- [S76] pyrender offscreen - https://pyrender.readthedocs.io/en/latest/examples/offscreen.html (PREVIEW)
- [S77] argus-diff - https://github.com/mikelmyers/argus-diff (READ)
- [S78] Blender command line - https://docs.blender.org/manual/en/4.4/advanced/command_line/arguments.html (PREVIEW)
- [S79] CAD diff tools - https://pypi.org/project/caddiff/ , https://github.com/eblanshey/DiffCAD , https://github.blog/news-insights/product-news/3d-file-diffs/ , https://docs.zoo.dev/diff-viewer , https://github.com/boredhippo/3D-diff (PREVIEW)
- [S80] GitHub docs, working with non-code files - https://docs.github.com/en/repositories/working-with-files/using-files/working-with-non-code-files (READ)
- [S81] CAD CI projects - https://github.com/Yeicor/ocp-action , https://numberformat.github.io/SCADPipeline/ (PREVIEW)
- [S82] DXF checks - https://sendcutsend.com/faq/what-are-common-problems-to-look-for-in-my-files/ , https://github.com/mozman/ezdxf/wiki , https://forum.lightburnsoftware.com/t/quick-pre-check-for-broken-dxfs-that-cause-open-shapes-warnings/192355 (PREVIEW)
- [S83] Deepnest - https://github.com/Jack000/Deepnest (READ)
- [S84] boxes.py user manual - https://florianfesti.github.io/boxes/html/usermanual.html (READ)
- [S85] FreeCAD SheetMetal workbench - https://github.com/shaise/FreeCAD_SheetMetal (READ)
