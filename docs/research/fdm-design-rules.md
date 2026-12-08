# FDM/FFF design-for-manufacturing and design-for-assembly rules: sourced findings

Research date: 2026-12-08. Units are mm unless stated. Default context for hobby/desktop numbers is a 0.4 mm nozzle and 0.2 mm layers.

## How to read the labels

| Label | Meaning |
|---|---|
| READ | The page or PDF was opened and its text says this. PDFs were converted to text locally and read in full where noted. |
| PREVIEW | Only a search-result snippet was seen. Treat as a lead, not as a fact. |
| MEMORY | General knowledge. No source was opened. |

Source keys in square brackets (for example [HUBS-FDM]) point to the source list at the end. Nothing is quoted verbatim; all wording is paraphrased.

Two general cautions that apply to every table:

- Maker and service guides give starting values. Almost every one of them says to print a test piece on the actual printer and material before relying on a fit. [PRUSA-MODEL], [MARKFORGED], [CNCK-INSERT], [BAMBU-XY] (all READ)
- Service-bureau numbers (Protolabs/Hubs, Xometry, Stratasys Direct) describe what they will promise on any machine in their fleet. They are looser than what one calibrated printer does.

---

## 0. Verdict on the existing rules

| # | Existing rule | Verdict | What the sources say | Label |
|---|---|---|---|---|
| 1 | Every part prints without support from one flat bed face | Confirmed as a goal | Avoiding support is a stated rule in the practitioner guide; makers say supported faces are rougher and less accurate. Splitting the part is the accepted way out when no orientation works. [RAHIX] R3.1-R3.3, [PRUSA-MODEL], [MARKFORGED], [STRATASYS] | READ |
| 2 | Overhangs as 45 degree cones/chamfers | Confirmed, conservative | 45 degrees from vertical is the common limit: [HUBS-FDM], [PL-POSTER], [ULTIMAKER], [UZH]. Prusa says 45 to 60 depending on nozzle and settings, up to 75 on its newest machines, and below 45 with a 0.25 nozzle. Markforged allows 40 degrees from horizontal (50 from vertical). | READ |
| 3 | Bridges at most about 10 mm | Confirmed as a middle value; sources range 5 to 30+ | Under 5 for no visible sag [HUBS-FDM]; 10 [PL-POSTER], [ULTIMAKER]; 25 with tuned cooling [ULTIMAKER]; material data sheets list 20 (TPU 95A) and 30 (PLA Basic) [BAMBU-TPU], [BAMBU-PLA]. | READ |
| 4 | One-layer sacrificial skin over upside-down counterbores | Confirmed; a no-post-processing variant exists | One-layer (0.2) sacrificial bridge, removed after printing [RAHIX] R3.4, [HACKADAY-SAC]. Alternative: stepped "counterbore trick" with two one-layer bridge cuts at right angles, no clean-up needed [RAHIX] R3.5. | READ |
| 5 | Lying round holes up to about 12 mm | Not supported by any source opened | No source gives 12. [RAHIX] R2.2 uses a teardrop for small horizontal holes (example 4) and a flat roof for larger ones (example 10). [HYDRARAPTOR] shows round horizontal holes print undersize vertically because of layer stair-stepping and roof droop of about 0.15. VDI 3405 Blatt 3.4 has a clause for the maximum support-free horizontal hole diameter, value paywalled [VDI-TOC]. | READ / gap |
| 6 | Thin features in whole multiples of a 0.42 line | Confirmed in principle; the line width is slicer-specific | Prusa lists 0.45 per perimeter and marks walls between one and two perimeters wide as not printable [PRUSA-MODEL]. Formlabs says make walls divisible by the nozzle size (0.4) [FORMLABS-WALL]. Markforged says make narrow embosses multiples of 0.4 [MARKFORGED]. 0.42 as the Bambu/Orca default for a 0.4 nozzle is MEMORY. | READ / MEMORY |
| 7 | Fit heights in whole 0.2 layers | Confirmed | Orca's documentation gives the example of a 20.1 high cube printing 20.2 at 0.2 layers unless "precise Z height" is on [ORCA-PREC]. A study on a Bambu X1C measured about +0.05 Z overshoot before calibration [EUSPEN]. | READ |
| 8 | 0.8 chamfer on bed edges for elephant's foot | Chamfer confirmed; size not sourced, and larger than the effect | Guides say add a 45 degree chamfer or radius on bed edges without giving a size [HUBS-FDM], [ULTIMAKER], [MARKFORGED]. The slicer compensation that addresses the same effect is about 0.2 for a 0.4 nozzle [PRUSA-EFC]; Orca's example uses 0.25 [ORCA-PREC]. So the effect is about 0.2 to 0.3 per side. | READ |
| 9 | Posts stand on cones | Consistent with sources; add limits | Pins under 5 diameter print as perimeters only and should get a base fillet or be replaced by a metal pin [HUBS-FDM]. Post height at most 5 times diameter; fillet the base; use metal dowels for strong posts [MARKFORGED]. Minimum printed pin 3 [PL-POSTER], [UZH]. | READ |
| 10 | Ribs wide at the root | Confirmed; note the moulding rib rule does not carry over | Injection moulding limits ribs to 40 to 60 % of the wall to avoid sink [PL-RIBS], [WIKI-PLASTIC]. Stratasys says there is no need to thin ribs, bosses or gussets in FDM and that fillets reduce stress concentration [STRATASYS]. The practitioner guide prefers thick solid sections over rib structures because infill is cheap [RAHIX] R1.5. | READ |
| 11 | Load along the printed lines, not across layers | Confirmed, with numbers (section 3) | Z strength is 30 to 90 % of in-plane strength depending on who measures and how. Design value: assume about one third to one half. | READ |
| 12 | Tongue and groove joints | Consistent | Splitting and joining with dovetails, pegs or dowel pins is recommended [RAHIX] R1.2, [PRUSA-MODEL], [MARKFORGED], [STRATASYS] (dovetails for sectioned parts). | READ |
| 13 | Heat-set inserts with at least 1.6 wall | Correct for M2.5 and M3 only | Insert-maker minimum wall: 1.3 (M2), 1.6 (M2.5, M3), 2.1 (M4), 2.6 (M5) [CNCK-POSTER], [RUTHEX-3DJ]. Stratasys asks for 2.0 beyond the insert diameter [STRATASYS]. SPIROL asks for a solid boss of 1.5 to 2 times the knurl diameter [SPIROL-3D]. | READ |
| 14 | Flexing parts in TPU | Reasonable, not the only option | Snap-fit materials named for FDM: ABS, nylon, TPU, PETG; PLA is called less suitable [HUBS-SNAP]. Flexures in rigid plastic work if strain stays elastic and they lie flat on the bed [RAHIX] R4.2-R4.5. | READ |
| 15 | One screw family | Consistent with DFA | Fasteners are the first candidates for elimination in a DFA part-count review [DFMA]; standardising what remains is general DFA practice (MEMORY). | READ / MEMORY |

---

## 1. Standards

| Standard | What it covers | Status and access | Label |
|---|---|---|---|
| ISO/ASTM 52900:2021 | Vocabulary for additive manufacturing; defines the process categories, including material extrusion. No design rules. | Edition 2, published November 2021, confirmed 2025. Paywalled. The definition text was not seen. [ISO-52900] | READ (catalogue page) |
| ISO/ASTM 52910:2018 (= ASTM F3154-18) | General requirements, guidelines and recommendations for designing for AM, any process. The abstract states it gives general guidance and identifies issues but does not give specific design solutions or process- or material-specific data. | Edition 1, published July 2018. Paywalled. No active revision shown on the catalogue page. A search snippet suggests a second-edition project was deleted. [ISO-52910] | READ (catalogue page); deleted revision is PREVIEW |
| ISO/ASTM 52911-1:2019 | Design for laser powder bed fusion of metals. | Paywalled. [ASTM-LIST] | READ (title list) |
| ISO/ASTM 52911-2:2019 | Design for laser powder bed fusion of polymers. | Paywalled; ASTM lists it as reapproved 2025. [ASTM-LIST] | READ (title list) |
| ISO/ASTM 52911-3:2023 | Design for electron-beam powder bed fusion of metals. | Paywalled. [ASTM-LIST] | READ (title list) |
| ISO/ASTM 52911-x for material extrusion | None found. The 52911 series has no material-extrusion part in the ASTM listing. | - | READ (absence from list) |
| ASTM F3529-21 | Guide for design for material extrusion of polymers (MEX/P). Scope: describes the process features, gives detailed design recommendations, reviews existing design guidelines, and supplements ISO/ASTM 52910. This is the closest formal standard to the skill's subject. | Active, 22 pages, USD 109. Paywalled; clause content not seen. The ASTM page states that using AI on ASTM standards is prohibited, which matters if a purchased copy were to be fed to an agent. [ASTM-F3529] | READ (store page) |
| ISO/ASTM 52921:2013 (= ASTM F2921) | Terminology for machine coordinate systems, part location and orientation, and test reporting. | ISO lists the 2013 edition as withdrawn; ISO 17295:2023 (part positioning, coordinates and orientation) is its successor at EN level. ASTM still sells F2921-13(2019). Paywalled. | PREVIEW |
| VDI 3405 Blatt 3.4 (2021-12) | Design rules for part production using material extrusion with thermoplastics. Table of contents (read from VDI's own PDF): 7.1 minimum hole diameter; 7.2 maximum horizontal hole diameter without support; 7.3 minimum wall thickness; 7.4 inclined free-standing walls; 7.5 thickness steps on cylindrical parts; 7.6 minimum free-standing cylinder; 7.7 inclined free-standing cylinders; 7.8 maximum self-supporting overhang; 7.9 minimum gap; 7.10 gaps for moving parts; 8 geometric tolerances and accuracy (dimensional, form, surface); 9 post-processing. | German/English, about EUR 96.60. Paywalled. The numeric values in the clauses were not seen and are not reproduced here. [VDI-34], [VDI-TOC] | READ (catalogue page and table of contents) |
| VDI 3405 Blatt 3 (2015-12) | Design rules for laser sintering of polymers and laser beam melting of metals. Not material extrusion. Status reported inconsistently (withdrawn/inactive). | Paywalled. | PREVIEW |
| ASME Y14.46-2022 | Product definition for AM: definitions of AM-specific terms and features and how to specify them in product definition data (drawings/model-based definition). It is about documenting a design, not about what is printable. | Current edition 2022, on stabilised maintenance, PDF USD 130. Paywalled. [ASME-Y1446] | READ (catalogue page) |
| ISO/ASTM 52903-1/-2:2020, ASTM F3489-23 | Material extrusion of plastics: feedstock, process equipment, material handling and static property evaluation. Not design rules. [ASTM-LIST] | Paywalled. | READ (title list) |
| ISO 2768-1:1989 | General tolerances for linear and angular dimensions, classes f, m, c, v. Scoped to parts made by metal removal or sheet-metal forming. Table values for class m / c: 0.5-3: 0.1 / 0.2; 3-6: 0.1 / 0.3; 6-30: 0.2 / 0.5; 30-120: 0.3 / 0.8; 120-400: 0.5 / 1.2 (plus/minus). | Replaced by ISO 2768:2026 (published November 2026, sizes 0.5 to 4000). ISO 2768-2 is withdrawn and replaced by ISO 22081:2021. [WEV-2768], [AFNOR-2768] | READ (secondary article and AFNOR listing) |
| ISO 286 (IT grades, fits such as H7/g6) | System of limits and fits. Not written for printed parts. | - | MEMORY |

How ISO 2768 / ISO 286 relate to printed parts:

| Finding | Number | Source | Label |
|---|---|---|---|
| Service promise for prototyping FDM | plus/minus 0.5 %, lower limit 0.5 | [HUBS-ACC], [HUBS-STD] | READ |
| Compared with ISO 2768-1, that promise sits at or beyond class c for sizes up to 30 and near class c for 30 to 120 | derived by comparing the two tables above | - | derived |
| Uncalibrated desktop FDM is usually placed at IT11 to IT14 | plus/minus 0.1 to 0.3 | [EUSPEN] introduction | READ |
| One modern printer (Bambu X1C, PLA, thin rings 5 to 25 diameter) before calibration | XY about 0.12 undersize, spread (std) 0.03 to 0.04; Z about +0.05; 0.8 wall measured 0.75 to 0.78 | [EUSPEN] | READ |
| Same printer after offset + scale + feature corrections | IT7 reached on those rings, verified by CMM | [EUSPEN] (conference paper, one geometry, one printer) | READ |
| Ender-3 Pro, PLA, diameter 35 holes and shafts after calibration (hole horizontal expansion 0.13) | H9/h9 zones met; literature range IT9 to IT14 | [GRGIC] | READ |
| Practical consequence | The bias (about 0.1 to 0.15) is larger than the spread (about 0.03). ISO fit letters are not usable directly, but a measured per-printer offset plus an empirical clearance per fit class is. | derived from [EUSPEN] | derived |

---

## 2. Maker and service design guides: numeric rules

### 2.1 Walls and thin features

| Rule | Number or range | Source | Label |
|---|---|---|---|
| Minimum wall, supported / unsupported | 0.8 / 0.8 | [PL-POSTER] | READ |
| Minimum wall, any printer in the Protolabs network | 0.8 | [HUBS-KEY] | READ |
| Minimum wall, supported / unsupported | 1.0 / 1.0 | [UZH], [FORMLABS-WALL] | READ |
| Minimum wall | 0.5 (with 0.25 nozzle available) | [ULTIMAKER] | READ |
| Minimum wall, service | 1.2 (parts under 400), 1.5 (larger) | [XOMETRY-CAP] | READ |
| Minimum wall as a function of layer height | 4 times layer height (0.25 layers gives 1.0; 0.33 gives 1.32) | [STRATASYS] | READ |
| Perimeter width at 0.4 nozzle | 0.45; 1 line 0.45, 2 lines 0.9, 3 lines 1.35, 4 lines 1.8 | [PRUSA-MODEL] | READ |
| Walls between one and two lines wide | marked not printable | [PRUSA-MODEL] | READ |
| Make wall thickness a multiple of nozzle size | 1.2 rather than 1.0 at 0.4 nozzle | [FORMLABS-WALL] | READ |
| Minimum part dimensions (Markforged, 0.1 layers) | 1.6 in X and Y, 0.8 in Z | [MARKFORGED] | READ |
| Desktop FFF failures seen by a service | walls under 0.5, pegs under 0.75, text under 5 high | [XOMETRY-CAP] | READ |
| Minimum feature | 2.0 | [PL-POSTER], [UZH] | READ |

### 2.2 Overhangs and bridges

| Rule | Number or range | Source | Label |
|---|---|---|---|
| Overhang without support | 45 degrees | [HUBS-FDM], [HUBS-KEY], [PL-POSTER], [ULTIMAKER], [UZH] | READ |
| Overhang without support | 45 to 60 degrees depending on nozzle and settings; up to 75 on MK4S/CORE One; under 45 with 0.25 nozzle | [PRUSA-MODEL] | READ |
| Minimum unsupported angle from horizontal | 40 degrees (slicer adds support below 45) | [MARKFORGED] | READ |
| "Max overhang angle" in filament data sheets (reference direction not stated) | PLA Basic 55 degrees; TPU 95A about 70 degrees | [BAMBU-PLA], [BAMBU-TPU] | READ |
| Bridge with no sag or marks | under 5 | [HUBS-FDM] | READ |
| Bridge without support | 10 | [PL-POSTER], [ULTIMAKER] | READ |
| Bridge with active cooling and tuned settings (Tough PLA) | up to 25 | [ULTIMAKER] | READ |
| "Max bridging length" in filament data sheets | PLA Basic 30; TPU 95A 20 | [BAMBU-PLA], [BAMBU-TPU] | READ |
| Bridge length | "short bridges" print fine, no number given | [PRUSA-MODEL] | READ |
| Design fix for bridge marks on outer walls | add an inner fillet or chamfer so the bridge does not touch the outer wall | Bambu wiki layer-lines page | PREVIEW |

### 2.3 Holes

| Rule | Number or range | Source | Label |
|---|---|---|---|
| Vertical-axis holes print undersize; amount depends on printer, slicer, hole size, material; drill critical holes | no fixed value | [HUBS-FDM], [STRATASYS], [ULTIMAKER] | READ |
| Minimum hole diameter | 2 | [PL-POSTER], [UZH], [ULTIMAKER] | READ |
| Minimum hole diameter (Markforged, 0.1 layers) | 1.0 for holes in horizontal faces (vertical axis, labelled Z); 1.5 for holes in vertical faces (horizontal axis, labelled XY). The guide notes holes in horizontal faces print more precisely. | [MARKFORGED] | READ |
| Minimum hole, service | over 1.0 to stay round | Xometry mini-guide | PREVIEW |
| Holes close to nozzle size are hard to tune | under 1 | [BAMBU-XY] | READ |
| Measured hole undersize, one printer, before compensation | hole compensation of +0.15 per side in the wiki's worked example (diameter grows by twice the value) | [BAMBU-XY] | READ |
| Calibrated "hole horizontal expansion" on an Ender-3 Pro | 0.13 | [GRGIC] | READ |
| Slicer "polyholes": convert circles to polygons placed on the outer boundary so the opening matches nominal | side count about twice the diameter in mm at 0.4 nozzle | [ORCA-PREC] | READ |
| Horizontal-axis holes: use teardrop (90 degree tip) for small, flat roof for larger | examples: diameter 4 teardrop; diameter 10 with flat roof 0.4 above the circle | [RAHIX] R2.2 | READ |
| Horizontal holes print undersize vertically due to stair-stepping; fix is a truncated teardrop shifted up and down half a layer (convex hull) | tested on 1 to 6 diameter at 0.25 layers; roof droop about 0.15 | [HYDRARAPTOR] | READ |
| Rotate the part so holes are vertical to avoid support | - | [HUBS-FDM], [UF-TOL] | READ |
| Vertical holes: teardrop with 120 degree corner to give the seam a place to sit | - | [RAHIX] R2.3 | READ |
| Auto circular hole/shaft compensation in Bambu Studio | only full circles in the horizontal plane up to 50 diameter; tuned for H2D and Bambu filaments; fine-tune in 0.02 steps; uses a scarf seam on those walls | [BAMBU-AUTO], [BAMBU-SHRINK] | READ |

### 2.4 Pins, posts, text and small detail

| Rule | Number or range | Source | Label |
|---|---|---|---|
| Minimum pin diameter | 3 | [PL-POSTER], [UZH]; Formlabs "vertical wire" 3 [FORMLABS-WALL] | READ |
| Pins under 5 diameter are perimeter-only; add a base fillet or use a metal pin in a printed hole | 5 | [HUBS-FDM] | READ |
| Minimum post (Markforged) | 2.0 labelled Z, 1.6 labelled XY (by the guide's hole convention Z means standing up from a horizontal face; the guide does not spell this out for posts); height at most 5 times diameter | [MARKFORGED] | READ |
| Embossed/engraved detail | 0.6 wide and 2 high | [PL-POSTER], [FORMLABS-WALL] | READ |
| Embossed detail and font | at least 1.0 embossed; font 14 pt minimum | [UZH] | READ |
| Text | bold monospaced font, 24 pt or larger | [STRATASYS] | READ |
| Text | prefer engraving; put text on vertical faces; stroke at least 0.6, depth at least 0.5 | [RAHIX] R6.4-R6.5 | READ |
| Engraved, on top faces (0.1 layers) | 0.1 deep, 0.5 wide; embossed 0.1 high, 0.8 wide | [MARKFORGED] | READ |
| Narrow embossed features | make width a multiple of 0.4 if under 2 wide | [MARKFORGED] | READ |
| Threads (see section 4) | - | - | - |

### 2.5 Clearances and fits

| Rule | Number or range | Source | Label |
|---|---|---|---|
| Connecting/moving parts | 0.5 | [PL-POSTER], [UZH] | READ |
| Moving parts printed separately | 0.6 | [ULTIMAKER] | READ |
| Movable parts, starting value | at least 0.3 | [PRUSA-MODEL] | READ |
| Snug/locating; sliding; loose (Prusa MK4 and XL) | 0.15-0.20; 0.20-0.25; 0.30-0.40 | [UF-TOL] | READ |
| Tight; close; slide/pivot | 0.2; 0.3; 0.4 (general), plus 0.1-0.3 added for 3D printing | [FICTIV] | READ |
| Press; close; free, diametral (industrial composite printer, 0.1 layers) | 0.00-0.05; 0.05-0.10; 0.10-0.20 | [MARKFORGED] | READ |
| Clearance between mating parts built together | equal to layer thickness (0.25 clearance at 0.25 layers; the guide prints "0.13 in" for 0.013 in layers, which looks like a typo for 0.013 in) | [STRATASYS] | READ |
| Snap-fit connectors | 0.5 for FDM (0.3 for other processes) | [HUBS-SNAP] | READ |
| Nut pocket | 0.2 total (0.1 per side); more above M12 | [HUBS-FAST] | READ |
| Clearance fit rule of thumb | gap larger than twice the printer tolerance; tolerance about 0.1 per surface; seam can add up to 0.4 locally | [RAHIX] | READ |
| Print-in-place gap | at least 0.3 | [RAHIX] R4.8 | READ |
| Print-in-place gap | 0.2-0.3 on a well-tuned printer; 0.3-0.4 where parts must never fuse; some designs use 0.5; make Z gaps whole layers (0.4 at 0.2 layers); gap must exceed one layer in Z and about one line width in XY | vendor blogs (Snapmaker, Qidi, JLC3DP) | PREVIEW |
| Press fits: use hexagonal or square holes, not round; crush ribs for one-time fits (ribs 0.2 under, bore 0.4 over); grip fins for repeated fits | example values | [RAHIX] R2.8-R2.10 | READ |
| Dowel-pin fits | rarely achievable as printed; use hex holes, crush ribs or ream | [RAHIX] | READ |
| TPU 95A clearance: tight; normal; loose | 0.25; 0.40; 0.50 | [SHAPEWAYS-TPU] | READ |
| Round and square holes can need different clearance values | - | university lab wiki | PREVIEW |

Sources disagree by a factor of about ten (0.05 to 0.6). The split is explained by context: service bureaus and older guides quote 0.5 to 0.6; current well-calibrated desktop printers work at 0.15 to 0.4; Markforged's 0.05 to 0.2 is diametral and for a 0.1 layer industrial machine.

### 2.6 Tolerances to expect

| Rule | Number or range | Source | Label |
|---|---|---|---|
| Prototyping (desktop) FDM | plus/minus 0.5 %, lower limit 0.5 | [HUBS-ACC], [HUBS-STD] | READ |
| Industrial FDM | plus/minus 0.15 %, lower limit 0.2 | [HUBS-ACC] | READ |
| Industrial FDM (same company, other pages) | plus/minus 0.3 %, lower limit 0.3 | [PL-POSTER], [HUBS-STD] | READ |
| Industrial FDM (same company, blog) | plus/minus 0.25 %, lower limit 0.25 | Protolabs Network blog | PREVIEW |
| Service, US production | plus/minus one layer for the first 25.4, then plus/minus 0.05 per further 25.4 | [XOMETRY-CAP] | READ |
| Typical: industrial FDM; desktop | plus/minus 0.2; plus/minus 0.3 to 0.5 | [SPIROL-3D] | READ |
| Prusa printers | accurate to at least 0.2 | [PRUSA-MODEL] | READ |
| Per surface, tuned desktop | about plus/minus 0.1 | [RAHIX] | READ |
| TPU 95A service | plus/minus 0.5 plus 0.2 % of the longest axis | [SHAPEWAYS-TPU] | READ |
| Shrinkage | 0.2 to 1 % depending on material | [HUBS-ACC] | READ |
| Corners | every corner has a radius about equal to the nozzle size | [HUBS-FDM] | READ |

### 2.7 Elephant's foot, warping, corners, seams

| Rule | Number or range | Source | Label |
|---|---|---|---|
| Elephant's foot: 45 degree chamfer or radius on all bed edges | size not given | [HUBS-FDM], [ULTIMAKER] | READ |
| Chamfer edges on the bed: easier removal, stops first-layer splay | - | [MARKFORGED] | READ |
| Slicer elephant-foot compensation | about 0.2 at 0.4 nozzle; on by default in Prusa profiles | [PRUSA-EFC] | READ |
| Slicer compensation can be spread over several layers | example 0.25 over 1 to 5 layers | [ORCA-PREC] | READ |
| A chamfer already in the model can make slicer compensation have no visible effect | - | user comment under [PRUSA-EFC] | READ (comment, weak) |
| Bed-side edges: chamfer, not fillet (fillet starts as a near-horizontal overhang) | - | [PRUSA-MODEL], [RAHIX] R2.1 | READ |
| Vertical edges: fillet, not chamfer (smooth tool path, less ringing; also reduces warping) | - | [RAHIX] R2.1, [MARKFORGED] | READ |
| Warping: avoid large flat areas; add ribs; fillet sharp internal corners | no threshold given | [HUBS-KEY] | READ |
| Warping: add radius or brim at bed edges; ABS warps more than PLA | - | [HUBS-ACC] | READ |
| Warping: sharp corners lift; increase bed contact | - | [ULTIMAKER] | READ |
| Warping: uniform wall thickness reduces it | - | UltiMaker support article | PREVIEW |
| Warping: voluminous, rounded shapes warp least | - | [RAHIX] R2.6 | READ |
| Mouse ears: model them into the part where bed adhesion is poor | no dimensions given | [RAHIX] R3.9 | READ |
| Large TPU prints tend to warp | - | [PRUSA-TPU] | READ |
| Seam: give it a sharp concave corner or small notch to hide in on tight-tolerance faces | - | [RAHIX] R2.4 | READ |
| Seam affects hole precision | - | [BAMBU-XY] | READ |
| Holes from an FDM service may show an interior seam | - | [STRATASYS] | READ |

---

## 3. Strength

### 3.1 Anisotropy: Z (across layers) versus in-plane

| Material | Z as share of in-plane | How measured | Source | Label |
|---|---|---|---|---|
| PLA | 55 % (40 kg vs 73 kg) | printed hooks, standing vs lying, static load | [CNCK-MAT] | READ |
| PETG | 46 % (25 kg vs 55 kg) | same | [CNCK-MAT] | READ |
| ASA | 29 % (17 kg vs 57 kg); about 35 % (20 kg) in a roughly 30 C enclosure | same | [CNCK-MAT] | READ |
| PLA | 62 to 67 % at 200 to 230 C nozzle (37 to 40 MPa vs about 60 lying); 33 % when printed too cold (190 C); 53 % when too hot (270 C) | standing mini tensile bars | [CNCK-TEMP] | READ |
| PETG | 55 to 60 % at 230 to 245 C (30 to 32 MPa vs about 55); 33 % at 200 C; 44 % at 260 C | same | [CNCK-TEMP] | READ |
| PETG (Prusament v1.1) | 38 % (interlayer adhesion 18 +/- 4 MPa vs 47 +/- 2 horizontal) | maker data sheet; "vertical xz" in these sheets is an on-edge specimen (50 MPa), not the Z direction | [PRUSA-PETG] | READ |
| PETG V0 (Prusament) | 42 % (16.4 vs 39 MPa) | maker data sheet | [PRUSA-PETGV0] | READ |
| PLA (Prusament v1.1) | 33 % (17 +/- 3 vs 51 +/- 3 MPa) | maker data sheet | search snippet | PREVIEW |
| PLA Basic (Bambu) | 90 % (35 vs 39 MPa) | maker data sheet, 100 % infill specimens | [BAMBU-PLA] | READ |
| TPU 95A (Bambu) | 78 % (23.2 vs 29.6 MPa); elongation over 500 % vs over 700 % | maker data sheet; specimens annealed/dried 12 h at 70 C | [BAMBU-TPU] | READ |
| PETG HF (Bambu) | 68 % (23 vs 34 MPa) | maker data sheet, third-party mirror | search snippet | PREVIEW |
| ASA (Bambu) | 84 % (31 vs 37 MPa) | maker data sheet, third-party mirror | search snippet | PREVIEW |
| Generic rule for snap arms | in Z, elongation at break falls about 50 % and strength 20 to 30 %; halve the allowable strain | [FICTIV] | READ |
| Generic rule | about 3 times stronger in the best orientation | [RAHIX] R1.1 | READ |

Reading of the spread: independent tests and Prusa's sheets put Z at roughly one third to two thirds of in-plane strength for PLA and PETG, and lower for ASA printed without a warm chamber. Bambu's sheets report 70 to 90 %. The difference is not explained in the sources; specimen preparation and test method differ. For design rules, the lower figures are the safe ones. No peer-reviewed paper on Z/XY ratios could be opened (the PMC page blocked automated access), so the paper evidence is a gap.

### 3.2 Orientation, walls versus infill, fillets, ribs, bosses

| Rule | Number or range | Source | Label |
|---|---|---|---|
| Put tensile load and bending parallel to the bed; this matters most for clips | - | [RAHIX] R1.1, [PRUSA-MODEL], [ULTIMAKER], [MARKFORGED] | READ |
| Split the part if no single orientation suits all loads | - | [RAHIX] R1.2, [MARKFORGED] | READ |
| Critical dimensions print best in the bed plane | - | [MARKFORGED] | READ |
| Add perimeters before infill for strength (bending stress is at the surface) | - | [RAHIX] R1.3 | READ |
| Hooks: 2 perimeters about 20 kg; 4 perimeters about 33 kg; 3 at 133 % width about 37 kg; 2 at 200 % width about 39 kg | - | [CNCK-WIDTH] | READ |
| Layer adhesion improves with wider extrusion up to about 150 % of nozzle size | - | [CNCK-WIDTH] | READ |
| Insert pull-out and torque rise with wall loops and linearly with infill; use over 50 % infill around inserts; best layer height 0.16 to 0.2 | - | [SPIROL-3D] | READ |
| Fillets are not needed to print but reduce stress concentration | - | [STRATASYS] | READ |
| Fillet sharp corners in the load path; keep force paths short and direct | - | [RAHIX] R1.4 | READ |
| Root radius of a flexing arm: stress concentration falls steeply up to radius/thickness about 0.6; never under 0.38 radius | - | [BAYER] | READ |
| Injection-moulding rib rule: thickness 40 to 60 % of wall, height up to 2.5-3 times wall, base radius 0.25-0.4 times wall, spacing at least 2 times wall | exists to avoid sink marks | [WIKI-PLASTIC], [PL-RIBS] | READ |
| Injection-moulding boss rule: wall about 60 % of nominal, base radius 0.25-0.5 times wall, height under 3 times outer diameter | - | [WIKI-PLASTIC] | READ |
| FDM change: no need to thin ribs, bosses or gussets; parts can be solid; still support bosses with gussets or ribs | - | [STRATASYS] | READ |
| FDM change: prefer large solid cross-sections to I-beam cut-outs; cut-outs can add material and time because surface area dominates | - | [RAHIX] R1.5, R3.7 | READ |
| Posts: at most 5 diameters tall, fillet at the base, metal dowel for real loads | - | [MARKFORGED] | READ |
| Thread or boss wall around a screw | at least the screw diameter (M5 needs 5 around the hole) | [HUBS-FAST] | READ |

---

## 4. Fasteners in printed parts

### 4.1 Heat-set inserts: hole and wall per size

| Size (insert length) | Insert outer diameter | Hole diameter | Minimum wall around hole | Source | Label |
|---|---|---|---|---|---|
| M2 (3.0) | 3.6 | 3.2 | 1.3 | [CNCK-POSTER] | READ |
| M2 (4.0) | 3.6 | 3.2 (column D3) | 1.3 | [RUTHEX-3DJ] retailer table; column headings not explained on the page; the Ruthex drill set confirms 3.2 [RUTHEX-DRILL] | READ |
| M2.5 (4.0) | 4.6 | 4.0 | 1.6 | [CNCK-POSTER]; Ruthex drill 4.0 [RUTHEX-DRILL] | READ |
| M3 (5.7 or 3.0) | 4.6 | 4.0 | 1.6 | [CNCK-POSTER], [RUTHEX-3DJ], [RUTHEX-DRILL] | READ |
| M3 Voron type (4.0 long, 5.0 diameter) | 5.0 | 4.4 | 1.6 | [CNCK-POSTER] | READ |
| M4 (8.1 or 4.0) | 6.3 | 5.7 (CNC Kitchen) / 5.6 (Ruthex) | 2.1 | [CNCK-POSTER], [RUTHEX-3DJ], [RUTHEX-DRILL] | READ |
| M5 (9.5 or 5.8) | 7.1 | 6.5 (CNC Kitchen) / 6.4 (Ruthex) | 2.6 | [CNCK-POSTER], [RUTHEX-3DJ] | READ |
| M6 (12.7) | 8.7 | 8.1 (CNC Kitchen) / 8.0 (Ruthex drill) | 3.3 | [CNCK-POSTER], [RUTHEX-DRILL] | READ |

Ruthex's own data sheet was not found; the Ruthex figures come from a retailer's product pages. McMaster and Tappex figures were not obtained.

| Rule | Number or range | Source | Label |
|---|---|---|---|
| Blind hole depth | insert length + 1 | [CNCK-POSTER], [CNCK-INSERT] | READ |
| Blind hole depth | insert length + 2 thread pitches | [SPIROL-HOLE] | READ |
| Hole shape | straight, no taper, normally no chamfer | [CNCK-INSERT] | READ |
| Hole taper (moulded parts) | at most 1 degree for straight-hole inserts; 8 degrees for tapered inserts | [SPIROL-HOLE] | READ |
| Printed holes come out small; print a hole-size test in the same orientation and settings; adjust in 0.1 steps | CNC Kitchen's M3 test piece spans 4.0 to 4.4 | [CNCK-INSERT] | READ |
| Catalogue hole tolerance is +0.08, which printing does not hold (desktop plus/minus 0.3-0.5) | - | [SPIROL-3D] | READ |
| Wall beyond insert outer diameter | at least 2.0 (0.080 in) | [STRATASYS] | READ |
| Solid boss around insert | at least 1.5 times knurl diameter; full performance at 2 times | [SPIROL-3D] | READ |
| Boss in moulded parts | 2 to 3 times insert diameter | [SPIROL-HOLE] | READ |
| Infill around insert | over 50 % | [SPIROL-3D] | READ |
| Installed height | flush; at most 0.13 proud | [SPIROL-HOLE] | READ |
| Iron temperature | 10 to 20 C above print temperature (about 225 PLA, 245 PETG, 265 ABS); press 90 % in with the iron, finish flush with a flat tool | [CNCK-INSERT] | READ |
| Iron temperature (industrial advice) | heat deflection temperature + 65 C as a floor; typical iron setting 343-399 C | [SPIROL-3D] | READ |
| Heat-installed inserts outperform press-in inserts in FDM parts | charts only, numbers are in figures | [SPIROL-3D] | READ |
| Use Helicoils where the insert wall cannot be met | - | [STRATASYS] | READ |

Pull-out and torque-out figures:

| Finding | Number | Source | Label |
|---|---|---|---|
| Press-in M6 insert in clear resin | 7 N m, 40 N (as tabulated) | [SPIROL-3D] | READ |
| M6 heat-set in FDM: figures exist but only as bar charts | not extractable | [SPIROL-3D] | READ |
| M3 in PLA: screw direct in plastic, heat-set insert and Helicoil all failed near 120 kg; in torque tests the M3 screw failed before the insert | - | Hackaday summaries of CNC Kitchen tests | PREVIEW |
| CNC Kitchen's own pull-out article | not opened | - | gap |

### 4.2 Screws direct into plastic, nuts, printed threads

| Rule | Number or range | Source | Label |
|---|---|---|---|
| Self-tapping screws: use the screw maker's pilot size; otherwise aim for 75 to 80 % thread engagement; one-time assembly only | - | [HUBS-FAST] | READ |
| Thread-forming screw boss (EJOT Delta PT): hole 0.8 times screw diameter (up to 0.88 for stiff or filled plastic), boss outer diameter 2 times, counterbore 1.05 times; engagement about 2 times diameter | - | EJOT flyers (maker's page refused automated access) | PREVIEW |
| M3 dimensions measured from Prusa printer parts: through hole 3.29; self-threading hole 2.79; hex nut pocket 5.46 across flats and 2.4 deep; square nut slot 5.6 by 2.15 | forum post, author says measured from Prusa-designed parts | [PRUSA-FORUM] | READ (forum, weak) |
| Nut pocket clearance | 0.2 total; depth just below flush | [HUBS-FAST] | READ |
| Captive nuts: side slot for square nuts, hex pocket at the screw exit; hardware can also be embedded mid-print (then only removable destructively) | - | [RAHIX] R5.6-R5.7 | READ |
| Lock nuts, embedded nuts and metal inserts are all stronger than threads printed or cut in the plastic | - | [STRATASYS] | READ |
| Tapped threads: acceptable for low-reuse joints | - | [RAHIX] R5.3, [HUBS-FAST] | READ |
| Printed threads: not below M5 | - | [HUBS-FAST] | READ |
| Printed threads: avoid threaded holes under 3.8 and posts under 2.0; use a rounded (ACME-like) profile with root radius and a 1.0 lead-in ("dog point") | - | [STRATASYS] | READ |
| Printed M5 judged too small to be robust by one lab | - | [LBL] | READ |
| Make screwed joints long (keeps the joint in compression, less overtightening risk); lock dynamically loaded screws | - | [RAHIX] R5.1-R5.2 | READ |
| Insert outer diameter is about twice the screw diameter, which raises joint load capacity about four times over a screw alone | - | [SPIROL-HOLE] | READ |

---

## 5. Snap fits, living hinges, TPU

### 5.1 Cantilever snap fits

| Rule | Number or formula | Source | Label |
|---|---|---|---|
| Permissible deflection, rectangular arm tapered in thickness from h at root to h/2 at tip | y = 1.09 * eps * L^2 / h | [BAYER] worked example (table itself is an image) | READ |
| Same, constant cross-section | y = 0.67 * eps * L^2 / h | not legible in the PDF text; consistent with the guide's statement that the taper allows over 60 % more deflection | MEMORY |
| Deflection force, rectangular section | P = (b * h^2 / 6) * (Es * eps / L), Es = secant modulus at that strain | [BAYER] | READ |
| Mating force | W = P * (mu + tan a) / (1 - mu * tan a), a = lead-in angle | [BAYER] | READ |
| Preferred arm shape | taper thickness to half, or width to a quarter, toward the tip; untapered arm uses 17 % more material and sees 46 % more strain | [BAYER] | READ |
| Strain check with stress-concentration factor | eps = 1.5 * t * Y / (L^2 * Q); Q = 1 for a simple case | [FICTIV]; the Q factor method is BASF's [BASF-UL] | READ |
| Allowable short-term strain, one-time assembly (moulded grades) | PC 4 %; PC/ABS 2.5 %; PC blends 3.5 %; glass-filled PC 2.0-2.2 % | [BAYER] | READ |
| Frequent assembly | use about 60 % of the one-time value | [BAYER] | READ |
| General limits | semi-crystalline plastics almost to yield strain; amorphous to about 70 % of yield strain; glass-filled to about half the elongation at break | [BAYER] | READ |
| Allowable strain quoted for printing materials | ABS 7 %; PLA 4-8 %; nylon 4-15 % | [FICTIV] (no test basis given; the PLA range looks optimistic against the moulded-plastic limits above) | READ |
| Arms built up in Z | halve the allowable strain; better, do not build them in Z | [FICTIV], [HUBS-SNAP], [RAHIX] R4.5 | READ |
| Root fillet | at least 0.5 times root thickness | [HUBS-SNAP] | READ |
| Root fillet | radius/thickness up to about 0.6 helps; at least 0.38 radius | [BAYER] | READ |
| Arm width | at least 5 | [HUBS-SNAP] | READ |
| Clearance | 0.5 for FDM | [HUBS-SNAP] | READ |
| Friction coefficients on steel (multiply for same-on-same plastic) | ABS 0.50-0.65 (x1.2); PC 0.45-0.55 (x1.2); PA 0.30-0.40 (x1.5) | [BAYER] | READ |
| Clip design habits | small travel and higher force rather than long travel; add a hard stop; give tool access to release | [RAHIX] R4.3-R4.6 | READ |
| Add locating lugs so the clip does not carry shear | - | [HUBS-SNAP] | READ |
| Materials for FDM clips | ABS, nylon, TPU, PETG; PLA less suitable | [HUBS-SNAP] | READ |
| BASF snap-fit manual (allowable strain table for eight materials, Q-factor charts) | not opened; only an article about it | [BASF-UL] | gap |

### 5.2 Living hinges

| Rule | Number or range | Source | Label |
|---|---|---|---|
| FDM hinge thickness | 0.4 to 0.6, at least two layers | [HUBS-HINGE] | READ |
| Print the hinge as one continuous strand running across the hinge | - | [HUBS-HINGE] | READ |
| Lay the hinge flat on the bed | - | [RAHIX] | READ |
| Cycle life | example FDM hinge failed at 25 cycles; "a small number of cycles" | [HUBS-HINGE], [STRATASYS] | READ |
| Cycle life PETG | under 900 cycles in one university test | search snippet | PREVIEW |
| Materials | nylon 12 single-material; TPU hinge with rigid body on multi-material printers | [HUBS-HINGE] | READ |
| Orientation advice conflicts between sources | - | search snippets | PREVIEW |

### 5.3 TPU

| Rule | Number or range | Source | Label |
|---|---|---|---|
| Minimum wall (FDM TPU 95A service) | 0.8 supported, 1.0 unsupported; wires 1.5 | [SHAPEWAYS-TPU] | READ |
| Minimum wall rule of thumb | about 1.5; 3 or more for a firm part | vendor blog | PREVIEW |
| Clearance | 0.25 tight, 0.40 normal, 0.50 loose | [SHAPEWAYS-TPU] | READ |
| Accuracy | plus/minus 0.5 plus 0.2 % | [SHAPEWAYS-TPU] | READ |
| Overhang / bridge (data sheet) | about 70 degrees / 20 | [BAMBU-TPU] | READ |
| Print speed | under 80 mm/s | [BAMBU-TPU] | READ |
| Hardness | 95A nominal, about 93A measured on prints | [PRUSA-TPU] | READ |
| Stiffness is set by wall thickness and infill as much as by Shore grade (thin and sparse is soft, thick and solid is very tough) | - | [PRUSA-TPU] | READ |
| Z strength | 78 % of in-plane | [BAMBU-TPU] | READ |
| Large TPU prints warp; TPU bonds very strongly to smooth PEI | - | [PRUSA-TPU] | READ |

---

## 6. Support-free tricks used by practitioners

| Trick | Detail | Source | Label |
|---|---|---|---|
| Teardrop for horizontal holes | 90 degree tip for small holes; flat roof for larger | [RAHIX] R2.2 | READ |
| Truncated teardrop with half-layer compensation | hull of the teardrop shifted up and down by half a layer height; shape is specific to the layer height | [HYDRARAPTOR] | READ |
| Teardrop came from the RepRap community | history not verified | forum posts | PREVIEW |
| Sacrificial one-layer bridge | print a solid one-layer (0.2) skin where a hole would start in mid-air; drill or punch it out afterwards | [RAHIX] R3.4, [HACKADAY-SAC] | READ |
| Counterbore trick (sequential bridging) | above the counterbore: one layer with two straight bridge strips, next layer a square cut at right angles, then the round bore; no clean-up | [RAHIX] R3.5 | READ |
| Bridges on bridges | build further bridges on a first bridge, ideally after a few solid layers | [RAHIX] R3.6 | READ |
| Chamfer instead of fillet on the bed side | - | [PRUSA-MODEL], [RAHIX] R2.1 | READ |
| Tilt the part (about 45 degrees) to remove supports | - | [RAHIX] R3.2 | READ |
| Split and join | dovetails, pegs, dowel pins; sand and glue flat faces | [RAHIX] R3.3, [PRUSA-MODEL], [MARKFORGED], [STRATASYS] | READ |
| Mouse ears | modelled into the part | [RAHIX] R3.9 | READ |
| Break-away surfaces and at least 0.3 gaps for print-in-place | - | [RAHIX] R4.7-R4.8 | READ |
| Seam notch | sharp concave corner for the seam | [RAHIX] R2.4 | READ |
| Shadow line at part joints | controlled gap with a hidden lip hides mismatch | [RAHIX] R6.2 | READ |
| Adjustability instead of accuracy | slots, opposing screws, shims where a dimension cannot be printed accurately | [RAHIX] R2.7 | READ |
| Lead-in chamfers on holes, pegs and tabs | absorb small errors and edge interference | [UF-TOL], [MARKFORGED], [PRUSA-MODEL] | READ |
| Unit tests | print only the critical feature in a few variants (under an hour), pick the fit, then update the model | [MARKFORGED] | READ |

---

## 7. Design for assembly

| Principle | Detail | Source | Label |
|---|---|---|---|
| Boothroyd Dewhurst minimum-part test | A part must be separate only if (1) it moves relative to parts already assembled (motion a living hinge could give does not count), or (2) it must be a different material or be isolated, or (3) it must be separate so other parts can be assembled. Otherwise it is a candidate to merge. | [DFMA] | READ |
| Fasteners and connectors are merge candidates by definition | - | [DFMA] | READ |
| Service needs are not part of the test; weigh them afterwards | - | [DFMA] | READ |
| Fewer parts also means less tolerance stack-up and fewer failure modes | - | [DFMA] | READ |
| Top-down assembly, self-locating parts | listed as standard DFA guidelines | lecture notes in search results | PREVIEW |
| Self-fixturing parts instead of jigs | - | [MD-POKA] | READ |
| Mistake-proofing: avoid symmetry where orientation matters (unequal hole patterns); or make the part fully symmetric where it does not | - | [MD-POKA] | READ |
| Mistake-proofing: do not rely on subtle differences, especially on dark parts | - | [MD-POKA] | READ |
| Mistake-proofing: mark by shape in the part, not by sticker; colour coding fails for about one person in ten | - | [MD-POKA] | READ |
| Mistake-proofing: different connectors for different mates (3, 4, 5 pin) | - | [MD-POKA] | READ |
| Avoid steps that need several parts placed at once | - | [MD-POKA] | READ |
| Chamfers on mating edges ease assembly | - | [PRUSA-MODEL], [MARKFORGED] | READ |
| Alignment with dowel pins or shoulder bolts before screwing or gluing | - | [MARKFORGED] | READ |
| Wear and precision surfaces from bought parts (pins, bushings) | - | [MARKFORGED] | READ |
| Wire routing: printed zip-tie channels; keep perimeters bridging the channel | - | [RAHIX] R4.1 | READ |
| Serviceability: heat-set inserts where screws are removed often; self-tapping only for one-time assembly; clips need a release | - | [RAHIX] R5.5, R4.6, [HUBS-FAST] | READ |
| Fastener standardisation | general DFA practice | - | MEMORY |
| Tolerance stack, worst case | sum of the tolerances; use for 3-4 contributors or critical fits | [WEV-STACK] | READ |
| Tolerance stack, statistical (RSS) | square root of the sum of squares; assumes centred, independent, normal variation | [WEV-STACK] | READ |
| RSS caveat that matters for printing | a systematic offset (mean shift) adds directly and must be removed first. Printed parts have exactly this: a consistent undersize of about 0.1 with small spread. | [WEV-STACK] plus [EUSPEN] | READ / derived |

---

## 8. Calibration: test models and how results become parameters

| Method | Procedure | Resulting parameter | Source | Label |
|---|---|---|---|---|
| Filament shrinkage | print a 20 or 100 cube, measure; shrinkage % = measured / designed * 100; enter per filament | scale factor in X and Y for outer dimensions only (holes are not corrected by it) | [BAMBU-SHRINK] | READ |
| Hole compensation | print a test piece with stepped holes; find the hole a known screw fits without wobble (M6 preferred; real M6 is about 5.9); enter that step | X-Y hole compensation, per side (diameter changes by twice the value); per filament and process | [BAMBU-XY] | READ |
| Contour compensation | measure an outer diameter; (nominal - measured) / 2 | X-Y contour compensation, per side | [BAMBU-XY] | READ |
| Order of work | first rule out shrinkage, elephant's foot, wet filament, flow; then tune compensation | - | [BAMBU-XY] | READ |
| Limits | hole compensation only acts on closed loops in a layer; side openings break it | - | [BAMBU-XY] | READ |
| Orca tolerance test | base with six hexagonal holes at 0.0, 0.05, 0.1, 0.2, 0.3, 0.4 clearance and a hex plug (or a 6 mm hex key); the tightest hole that fits gives the needed clearance | clearance value; then adjust hole/contour compensation | [ORCA-TOL] | READ |
| Deviation halving | nominal - actual = deviation; half goes into each compensation field | - | MakerWorld tool description | PREVIEW |
| Hybrid model | constant offset per side (about +0.05 to +0.064 on an X1C with PLA) + XY scale (about +0.09 %) + Z scale (about -1 %) + thin-wall flow (+2-3 %); a constant offset alone over-corrects small features | per-printer, per-material compensation set | [EUSPEN] | READ |
| Measurement | callipers show trends (uncertainty about 0.014); tight claims need better metrology | - | [EUSPEN] | READ |
| Insert hole test | print the maker's hole-size test in the same orientation and settings; pick the diameter | hole diameter per insert size | [CNCK-INSERT] | READ |
| Unit test per feature | print the critical feature alone in variants | design dimension | [MARKFORGED] | READ |
| Fit classes | no source derives fit classes from a formula; all give empirical clearance tables (section 2.5) | - | - | - |
| Califlower / other calibration prints | not verified | - | - | gap |

Design-side implication: keep nominal dimensions in the model and hold compensation (hole offset, contour offset, clearance per fit class, line width, layer height) as named parameters per printer-and-material profile, filled from these tests. This is a derived recommendation, not a quoted one.

---

## 9. Not verified

| Item | Why |
|---|---|
| Numeric limits in VDI 3405 Blatt 3.4 and ASTM F3529-21 | paywalled; only table of contents and scope read |
| ISO page details for 52921, 17295, ISO 2768 replacement | iso.org refused automated access; status taken from snippets, AFNOR and a secondary article |
| Maximum support-free horizontal round hole (the "12" in the existing rules) | no source gives a number |
| Size of the bed-edge chamfer (the "0.8") | sources give the 45 degree chamfer but no size |
| BASF snap-fit manual tables | only a BASF article about the method was read |
| Constant-section cantilever constant 0.67 | table is an image in the Bayer PDF |
| Ruthex's own data sheet; McMaster; Tappex | Ruthex numbers are from a retailer; the others were not obtained |
| CNC Kitchen pull-out/torque tests and "walls versus infill" video | only second-hand summaries seen |
| Peer-reviewed Z/XY strength ratios | the paper page blocked access |
| Bambu PETG HF and ASA data sheets, Prusament PLA sheet | snippets only |
| EJOT boss design | maker's PDF refused access |
| Xometry's full FDM design guide; Xometry EU page | gated or refused |
| Formlabs FDM clearance figure (0.5) | appeared in a snippet only |
| A Bambu Lab wiki page of general model-design rules | none found; the wiki pages read cover compensation and shrinkage |
| UltiMaker and Prusa numbers for text size and threads | not present on the pages read |
| Mouse-ear dimensions; print-in-place gaps beyond [RAHIX] | vendor blogs in snippets only |

---

## Source list

### READ

| Key | Source | URL |
|---|---|---|
| HUBS-FDM | Hubs (Protolabs Network), how to design parts for FDM | https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/ |
| HUBS-KEY | Hubs, key design considerations for 3D printing | https://www.hubs.com/knowledge-base/key-design-considerations-3d-printing/ |
| PL-POSTER | Protolabs Network, design rules for 3D printing poster (PDF, dated 2023) | https://www.protolabs.com/media/viknghfd/pl_3dp_design_rules_en.pdf |
| HUBS-ACC | Hubs, dimensional accuracy of 3D printed parts | https://www.hubs.com/knowledge-base/dimensional-accuracy-3d-printed-parts/ |
| HUBS-STD | Protolabs Network manufacturing standards | https://www.hubs.com/manufacturing-standards/ |
| HUBS-SNAP | Hubs, snap-fit joints for 3D printing | https://hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing |
| HUBS-FAST | Hubs, assembling printed parts with threaded fasteners | https://www.hubs.com/blog/knowledge-base/how-assemble-3d-printed-parts-threaded-fasteners |
| HUBS-HINGE | Hubs, living hinges for 3D printing | https://www.hubs.com/knowledge-base/how-design-living-hinges-3d-printing/ |
| PRUSA-MODEL | Prusa knowledge base, modeling with 3D printing in mind | https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135 |
| PRUSA-EFC | Prusa knowledge base, elephant foot compensation | https://help.prusa3d.com/article/elephant-foot-compensation_114487 |
| PRUSA-TPU | Prusa blog, Prusament TPU 95A | https://blog.prusa3d.com/prusament-tpu-95a-now-thats-a-flex_115316/ |
| PRUSA-PETGV0 | Prusament PETG V0 technical data sheet v1.0 (PDF) | https://cdn.shopify.com/s/files/1/1745/6181/files/prusament-petg-v0-technical-data-sheet.pdf |
| PRUSA-PETG | Prusament PETG technical data sheet v1.1 (PDF, reseller mirror) | https://www.3dprintergear.com.au/assets/files/technical-data-sheet%20(1).pdf |
| PRUSA-FORUM | Prusa forum post, M3 screw hole and nut pocket dimensions | https://forum.prusa3d.com/forum/english-forum-general-discussion-announcements-and-releases/designers-and-engineers-here-are-the-precise-dimensions-of-screw-holes-and-nut-pockets |
| ULTIMAKER | UltiMaker, design for FFF 3D printing | https://ultimaker.com/learn/design-for-fff-3d-printing-maximize-your-success/ |
| STRATASYS | Stratasys Direct, FDM design guide (PDF, 2025) | https://www.stratasys.com/siteassets/sdm/content---website-storage/design-guides/dg_sdm_fdm_0725a.pdf |
| MARKFORGED | Markforged composites design guide v1.2 (PDF, university mirror) | https://ase.au.dk/fileadmin/www.ase.au.dk/Filer/Laboratorier_og_vaerksteder/Komposit-lab/3D_Print/Composites_Design_Guide_V1-2.pdf |
| FORMLABS-WALL | Formlabs, minimum wall thickness for 3D printing (FDM column) | https://formlabs.com/blog/minimum-wall-thickness-3d-printing/ |
| XOMETRY-CAP | Xometry, FDM service capabilities | https://www.xometry.com/capabilities/3d-printing-service/fused-deposition-modeling/ |
| UZH | University of Zurich, design guideline FDM (PDF, one page) | https://www.amf.uzh.ch/dam/jcr:fd1ee024-1a98-488b-89ec-ffd85befa786/Design-Guideline-FDM.pdf |
| UF-TOL | University of Florida makerspace, tolerances on MK4 and XL | https://makerspace.uflib.ufl.edu/services/3dprocess/recommended-software-for-3d-printing/designing-for-3d-printing-tolerances-on-the-mk4-and-xl/ |
| LBL | Berkeley Lab 3D printing knowledge base, part interfaces | https://3dprinting.lbl.gov/3d-printing-knowledge-base/part-interfaces |
| RAHIX | Rahix, design for 3D printing (practitioner rule set) | https://blog.rahix.de/design-for-3d-printing/ |
| HYDRARAPTOR | HydraRaptor blog, horiholes (horizontal hole compensation) | https://hydraraptor.blogspot.com/2020/07/horiholes_36.html |
| HACKADAY-SAC | Hackaday, sacrificial bridge avoids supports | https://hackaday.com/2017/10/17/sacrificial-bridge-avoids-3d-printed-supports |
| CNCK-MAT | CNC Kitchen, comparing PLA, PETG and ASA | https://www.cnckitchen.com/blog/comparing-pla-petg-amp-asa-feat-prusament |
| CNCK-TEMP | CNC Kitchen, extrusion temperature and layer adhesion | https://www.cnckitchen.com/blog/the-influence-of-extrusion-temperature-on-layer-adhesion |
| CNCK-WIDTH | CNC Kitchen, extrusion width and strength | https://www.cnckitchen.com/blog/the-effect-of-extrusion-width-on-strength-and-quality-of-3d-prints |
| CNCK-INSERT | CNC Kitchen, tips for heat-set inserts | https://www.cnckitchen.com/blog/tipps-amp-tricks-fr-gewindeeinstze-im-3d-druck-3awey |
| CNCK-POSTER | CNC Kitchen, heat-set insert dimensions and design guidelines (PDF) | https://www.cnckitchen.com/s/CNCKitchen_Heat-Set-Insert-Dimensions-and-Design-Guidelines.pdf |
| RUTHEX-3DJ | 3DJake, Ruthex insert assortment, dimension table | https://www.3djake.ch/de-CH/ruthex/m2-m3-m4-m5-gewindeeinsatz-sortimentskasten |
| RUTHEX-DRILL | 3DJake, Ruthex drill set for inserts | https://www.3djake.ch/de-CH/ruthex/hss-bohrerset-fuer-gewindeeinsaetze |
| SPIROL-3D | SPIROL white paper, threaded inserts for 3D printed assemblies (PDF) | https://www.spirol.com/assets/files/inserts-for-3d-printed-assemblies-us.pdf |
| SPIROL-HOLE | SPIROL white paper, hole design for heat/ultrasonic inserts | https://www.spirol.com/resources/white-papers/how-to-design-the-proper-hole-for-heat-ultrasonic-inserts/ |
| BAYER | Bayer, snap-fit joints for plastics, a design guide (PDF, course mirror) | https://fab.cba.mit.edu/classes/S62.12/people/vernelle.noel/Plastic_Snap_fit_design.pdf |
| BASF-UL | BASF article on improved cantilever snap-fit design (UL Prospector) | https://ulprospector.ul.com/1248/snapfit-3/ |
| FICTIV | Fictiv, snap-fit design article | https://fictiv.com/?p=1238 |
| BAMBU-PLA | Bambu PLA Basic technical data sheet v2.0 (PDF) | https://cdn.shopify.com/s/files/1/0380/5149/files/Bambu_PLA_Basic_Technical_Data_Sheet.pdf |
| BAMBU-TPU | Bambu TPU 95A technical data sheet v3.0 (PDF) | https://cdn.shopify.com/s/files/1/0645/5876/0155/files/Bambu_TPU_95A_Technical_Data_Sheet.pdf |
| BAMBU-XY | Bambu Lab wiki, XY hole / contour compensation | https://wiki.bambulab.com/en/software/bambu-studio/xy-hole-contour-compensation |
| BAMBU-SHRINK | Bambu Lab wiki, 3D prints shrinkage | https://wiki.bambulab.com/en/knowledge-sharing/3d-prints-shrinkage |
| BAMBU-AUTO | Bambu Lab wiki, auto circle holes-contour compensation | https://wiki.bambulab.com/en/software/bambu-studio/manual/auto-circle-contour-compensation |
| SHAPEWAYS-TPU | Shapeways, TPU 95A (FDM) design guidelines | https://www.shapeways.com/materials/tpu95a |
| ORCA-TOL | OrcaSlicer wiki, tolerance calibration | https://www.orcaslicer.com/wiki/calibration/tolerance_calib.html |
| ORCA-PREC | OrcaSlicer wiki, precision settings | https://www.orcaslicer.com/wiki/print%5Fsettings/quality/quality_settings_precision.html |
| EUSPEN | Byczuk et al., dimensional accuracy and IT7 fits in FDM-printed PLA, euspen conference 2026 (PDF) | https://www.euspen.eu/knowledge-base/ICE26126.pdf |
| GRGIC | Grgic et al., accuracy of FDM PLA based on tolerance fields, Processes 11(10) 2810, 2023 | https://mdpi.com/2227-9717/11/10/2810 |
| DFMA | Boothroyd Dewhurst (dfma.com), part consolidation | https://www.dfma.com/resources/part-consolidation.asp |
| MD-POKA | Machine Design, poka-yoke designs make assemblies mistake-proof | https://www.machinedesign.com/archive/article/21818661/pokayoke-designs-make-assemblies-mistakeproof |
| WEV-STACK | Wevolver, tolerance stack-up: worst case vs RSS | https://www.wevolver.com/article/tolerance-stack-up-analysis-worst-case-vs-rss-methods |
| WEV-2768 | Wevolver, ISO 2768 tables, classes and status | https://www.wevolver.com/article/iso-2768-general-tolerances-tables-classes-current-status |
| AFNOR-2768 | AFNOR listing, ISO 2768:2026 | https://www.boutique.afnor.org/en-gb/standard/iso-27682026/geometrical-product-specifications-gps-dimensional-tolerancing-tolerance-li/xs147778/607253 |
| PL-RIBS | Protolabs design tip, stronger moulded parts | https://www.protolabs.com/resources/design-tips/design-stronger-molded-parts/ |
| WIKI-PLASTIC | Wikipedia, design of plastic components | https://en.wikipedia.org/wiki/Design_of_plastic_components |
| VDI-34 | VDI catalogue page, VDI 3405 Blatt 3.4 | https://vdi.de/en/home/vdi-standards/details/vdi-3405-blatt-34-additive-manufacturing-processes-design-rules-for-part-production-using-material-extrusion-processes |
| VDI-TOC | VDI 3405 Blatt 3.4 table of contents and scope (PDF) | https://www.vdi.de/fileadmin/pages/vdi_de/redakteure/richtlinien/inhaltsverzeichnisse/3264075.pdf |
| ASTM-LIST | ASTM additive manufacturing standards list | https://store.astm.org/products-services/standards-and-publications/standards/additive-manufacturing-standards.html |
| ASTM-F3529 | ASTM F3529-21 store page | https://store.astm.org/f3529-21.html |
| ASME-Y1446 | ASME Y14.46 catalogue page | https://www.asme.org/codes-standards/find-codes-standards/y14-46-product-definition-additive-manufacturing |
| ISO-52900 | ISO committee catalogue page, ISO/ASTM 52900:2021 | https://committee.iso.org/standard/74514.html |
| ISO-52910 | ISO committee catalogue page, ISO/ASTM 52910:2018 | https://committee.iso.org/standard/67289.html?browse=ics |

### PREVIEW (search snippet only)

| Topic | URL |
|---|---|
| ISO/ASTM 52921:2013 status (withdrawn) | https://www.iso.org/standard/62794.html |
| ISO 17295:2023 | https://www.iso.org/standard/76471.html |
| ASTM F2921-13(2019) | https://store.astm.org/f2921-13r19.html |
| VDI 3405 Blatt 3 (2015) | https://webstore.ansi.org/standards/din/vdi3405blatt2015-1672776 |
| Prusament PLA data sheet figures | https://cdn.shopify.com/s/files/1/1745/6181/files/PRUSA_PLA_TechSheet_ENG.pdf |
| Bambu PETG HF data sheet (mirror) | https://device.report/m/786f742fa054b8cdfea6c523800949d26b5fa3639447ef2cc6199ea0b27ad72e.pdf |
| Bambu ASA data sheet (mirror) | https://dwn.alza.cz/manual/161245 |
| EJOT Delta PT flyer | https://www.ejot.de/medias/sys_master/Industry_Flyer/Industry_Flyer/h11/hc7/9331662782494/EJOT-DELTA-PT-Flyer-08.23-en.pdf |
| Hackaday on CNC Kitchen insert tests | https://hackaday.com/2019/12/12/are-you-getting-your-moneys-worth-from-threaded-inserts/ |
| Xometry FDM mini-guide | https://www.xometry.com/resources/3d-printing/mini-guide-fdm-3d-printing/ |
| Print-in-place clearance (vendor blogs) | https://www.snapmaker.com/blog/3d-printed-hinges/ ; https://jlc3dp.com/blog/print-in-place-hinge |
| Bambu wiki, layer-line artefacts (bridge design fix) | https://wiki.bambulab.com/en/filament-acc/filament/print-quality/severe-layer-artifacts |
| University lab wiki on clearance per printer | https://wiki.cci.arts.ac.uk/books/digital-fabrication-lab/page/design-the-clearance-and-tolerance |
| PETG living hinge cycle test | https://utw10945.utweb.utexas.edu/sites/default/files/2016/188-Balderrama-Armendariz.pdf |
| X-Y compensation tool (deviation / 2) | https://makerworld.com/es/models/129893-x-y-compensation-tool |
