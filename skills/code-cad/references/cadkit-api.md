# cadkit: every function

Read when: before writing or changing shapes, checks or the build script.

Written by `tools/make_api.py` from the docstrings; do not edit by hand. Lengths are mm, angles degrees. Shapes are FreeCAD `Part` shapes drawn as assembled, z up.

## shapes

`from cadkit import shapes as sh`

Solid shapes and moves, on FreeCAD's Part module.

- table `EPS`: 1e-06
- table `PENDING`
- table `JOINTS`: keys: 
- table `BED_FACES`: keys: None, , -z, +z, flip, -y, +y, -x, +x

- `box(x0, y0, z0, dx, dy, dz)` Box from its lowest corner.
- `cbox(cx, cy, z0, dx, dy, dz)` Box centred on (cx, cy), standing on z0.
- `cyl(x, y, z0, r, h)` Upright cylinder standing on z0.
- `cyl_x(x0, y, z, r, length)` Cylinder along +x, starting at x0.
- `cyl_y(x, y0, z, r, length)` Cylinder along +y, starting at y0.
- `cone(x, y, z0, r0, r1, h)` Upright cone or frustum: radius r0 at z0, r1 at z0 + h.
- `hexagon(x, y, z0, across_flats, h)` Upright hexagonal prism (a nut, a nut trap). Two flats face +y and -y.
- `rbox(cx, cy, z0, dx, dy, dz, r, chamfer=0.0, bottom_fillet=0.0, chamfer_top=True, chamfer_bottom=True)` Box with rounded upright edges.
- `prism(points_xy, z0, h)` Upright prism on a closed polygon given in (x, y).
- `prism_x(points_yz, x0, dx)` Prism along +x on a closed polygon given in (y, z).
- `prism_y(points_xz, y0, dy)` Prism along +y on a closed polygon given in (x, z).
- `revolve(points_rz, x=0.0, y=0.0)` Solid of revolution about an upright axis through (x, y), from a closed polygon given in (radius, z).
- `fin(points_rz, thickness, angle_deg)` A flat plate standing on edge: polygon in (radius, z), `thickness` wide, turned about the z axis by angle_deg.
- `tube(points, r)` A round rod along a path of straight pieces: a wire, a cable, the room a tool needs. points: (x, y, z) tuples.
- `path_length(points)` Length of a line through the points.
- `on_circle(r, angle_deg)` (x, y) of the point at angle_deg on a circle of radius r.
- `ring(r_out, r_in, z0, h, x=0.0, y=0.0)` A flat ring (a tube with a rectangular wall), standing on z0.
- `arc_band(r_mid, width, a0, a1, z0, h)` Part of a flat ring about the z axis between the angles a0 < a1 (degrees, less than 180 apart).
- `arc_slot(r_mid, width, a0, a1, z0, h)` arc_band with round ends.
- class `ShapeError` A boolean did not do what the model meant.
- `fuse_all(shapes, one_piece=False, what='')` One solid from many. Seams between them are removed. With one_piece, a result in several pieces is an error: something was meant to be joined on and is floating beside the body.
- `cut_all(shape, cutters, must_cut=False, what='')` Cut every cutter out of the shape. With must_cut, a cut that removes nothing is an error: the cutter is in the wrong place (a hole that misses its wall is the commonest silent mistake in code CAD).
- `joined(body, feature, what='')` Add a feature to a body and make sure it is really attached.
- `holed(body, cutter, what='')` Cut one opening and make sure it really removed something.
- `stiffened(body, ribs, what, least=0.6)` Join ribs, fins or gussets to a body, and remember where they touch it.
- `settle(shape, part='')` Measure every joint made with stiffened() against the finished shape. Returns the shape.
- `part(fn)` Put above a part function: joints made with stiffened() inside it are measured when it returns.
- `moved(shape, dx=0.0, dy=0.0, dz=0.0)` A copy of the shape, moved.
- `rotated(shape, axis, angle_deg, about=(0, 0, 0))` axis: 'x', 'y', 'z' or a vector.
- `mirrored(shape, plane='x')` Mirror in the plane x = 0 ('x'), y = 0 ('y') or z = 0 ('z').
- `on_bed(shape, bed_face=None, centre=True)` The part the way it lies on the print bed: the face that points in the direction `bed_face` in the assembly ('-z', '+z', '-x', '+x', '-y', '+y') is turned down and set on z = 0. With centre, x and y are centred too.
- `from_bed(shape, bed_face=None, centre=True)` A function that takes a point (x, y, z) on the part as it lies on the bed (see on_bed) back to where that point is in the assembly.
- `aimed(shape, to='+x', at=(0, 0, 0))` A shape drawn standing on the origin (pointing +z) turned to point along `to` ('+x', '-x', '+y', '-y', '+z', '-z') and moved to `at`. For features that the library draws upright: a screw hole into a side wall.
- `chamfer_rim(shape, face='-z', size=0.5, what='')` Chamfer every edge that lies in the outermost flat side of the shape in the direction `face`: the rim on the bed, for a part of any outline (rbox has its own). Raises ShapeError if FreeCAD cannot do it.
- `tight_box(shape)` Bounding box that follows the shape. The plain BoundBox can be several mm too large around cones, fillets and turned parts.
- `size(shape)` (x, y, z) of the tight box round the shape.

## features

`from cadkit import features as ft`

Ready-made features that are already drawn for printing.

- `boss(x, y, z0, d, h, root=1.5)` SOLID. A post with a 45 degree cone at its foot. A plain post meets the floor in one layer line and breaks there; the cone spreads the joint and prints without support. Prints standing up (foot down).
- `insert_boss(x, y, z0, h, ins, p, root=1.5)` (SOLID, CUTTER). A boss for a heat-set insert melted in from the top: wide enough for the maker's minimum wall, on a cone. ins: fasteners.insert().
- `insert_hole(x, y, z_open, ins, p, down=True)` CUTTER. The blind hole for a heat-set insert, straight and without a chamfer, one mm deeper than the insert. z_open is the face the insert is melted in from; down=True means the hole runs downward from it.
- `countersink(d, head_d, length, head_angle=90.0, sink=0.4)` CUTTER, drawn on the origin: the hole for a countersunk screw whose head faces +z. One cone, `sink` deeper than the head needs (so the head ends up just under the face; a straight recess instead would be a roof in the air when the hole lies on its side), and the hole for the thread down to z = -length. Turn it and put it in place with sh.aimed(cutter, to, at): `to` is the side the head faces, `at` the point where the hole meets the face. A 90 degree cone lying on its side is a 45 degree roof and prints without support.
- `screw_hole(x, y, z0, h, size, p)` CUTTER. A clearance hole for a screw, upright.
- `screw_cut(size, length, p, head='cap', pocket=0.0, slack=0.7, sink=0.4)` CUTTER, drawn on the origin like the screw itself (cadkit.hardware): head towards +z, thread down to z = -length; turn and place both with sh.aimed(shape, to, at). size: 'M3', or a dict of the screw's numbers. head 'cap', 'button', 'hex', 'pan': the clearance hole below z = 0, where the head bears, and with `pocket` a well that deep above it for the head (head_d + slack wide; a hex head gets a round well, add room for a socket spanner yourself). A well that opens downward needs counterbore_below instead. head 'countersunk', 'wood': features.countersink; z = 0 is the face and the head ends `sink` under it, so place the screw at -sink. head 'set': the hole alone.
- `counterbore_above(x, y, z_top, size, depth, through, p, slack=0.7, head='cap')` CUTTER. A well for a screw's head that opens UPWARD, with the clearance hole below it. Prints as it is. head: 'cap', 'button', 'hex', 'pan' (fasteners.screw).
- `counterbore_below(x, y, z_bottom, size, depth, through, p, slack=0.7, head='cap')` CUTTER. A well for a screw's head that opens DOWNWARD (the screw goes in from below). Its ceiling would be a ring hanging in the air, so one layer of plastic is left across the screw hole: the ceiling is then a plain bridge, and the screw pushes through the skin the first time.
- `nut_trap(x, y, z0, size, p, depth=None, fit='snug', kind='hex')` CUTTER. A pocket that holds a nut against turning, opening upward from z0 - depth to z0: a hexagon with two flats facing +y and -y, or a square for kind='square'. kind: 'hex', 'thin', 'nyloc', 'square' (fasteners.nut); depth defaults to the nut's height and one layer.
- `nut_slot(x, y, z0, size, p, reach, kind='square', fit='snug', to='+x')` CUTTER. A slot a nut is slid into from the side and then cannot turn: the nut ends up centred on (x, y) with its underside on z0, and the slot runs on `reach` from there to the side `to` ('+x', '-x', '+y', '-y'), where it must break out of the part. As wide as the nut's flats and the fit; as high as the nut, the fit and up to a layer (its ceiling is a bridge as wide as the nut). A hex nut lies with its flats along the slot. Add the screw's hole yourself (screw_hole).
- `magnet_pocket(x, y, z_open, d, h, p, fit='snug', down=True, extra=0.2)` CUTTER. A blind pocket for a disc magnet d across and h thick, pressed or glued in from the face at z_open; `extra` deeper than the magnet so that it ends under the face.
- `teardrop_y(x, y0, z, d, length, flat=None)` CUTTER. A hole of diameter d along +y that prints without support: a circle with a 45 degree roof. flat=True cuts the tip off at the height of the circle (a short bridge, 0.41 d wide); the default does that from d = 6 up. The tip points to +z: the part must be printed that way up.
- `teardrop_x(x0, y, z, d, length, flat=None)` CUTTER. As teardrop_y, along +x.
- `arch_y(x, y0, z0, w, h, length)` CUTTER. A window along +y with upright sides and a 45 degree pointed roof: for a wide opening in an upright wall (a plain rectangle's top would be a bridge as long as the window is wide). w wide, h high at the sides.
- `window_x(x0, y, z0, w, h, length, p, visible=True)` CUTTER. An opening through an upright wall, along +x: a clear rectangle w wide and h high (a plug, a display) with its top corners cut at 45 degrees, so the flat top that must be bridged is only as long as the profile allows (bridge_clean on a visible face, else bridge_max). The opening is taller than h by the height of the cut corners.
- `window_y(x, y0, z0, w, h, length, p, visible=True)` CUTTER. As window_x, along +y.
- `rim_tongue(cx, cy, z0, dx, dy, r, inset, p, h=1.4, n_lines=3)` SOLID. A tongue standing on the rim of a rounded-rectangle shell (outline dx by dy, corner radius r), set `inset` in from the outside. Its top is narrowed so it finds the groove. Takes the side load between two shells and lines them up; the screws then only clamp.
- `rim_groove(cx, cy, z0, dx, dy, r, inset, p, h=1.4, n_lines=3, fit='snug', extra=0.3)` CUTTER. The groove for rim_tongue in the shell that sits on top, cut upward from z0. Wider than the tongue by the fit's clearance each side and deeper by `extra`, so the shells close on their rims, not on the tongue.
- `tie_bridge(x, y, z0, p, w=6.0, h=2.2, along='x', foot=2.4, t=1.2)` SOLID. A small bridge on a floor to pass a cable tie under: two feet and a flat top, the opening w wide and h high. The top is a printed bridge w long. along: the direction the tie runs under it ('x' or 'y').

## fasteners

`from cadkit import fasteners as fa`

Screws, nuts, washers, heat-set inserts and bearings as data.

- table `SIZES`: M2, M2.5, M3, M4, M5, M6, M8
- table `NUTS`: keys: hex, thin, nyloc, square
- table `HEADS`: keys: cap, button, countersunk, hex, set
- table `SCREWS`
- table `WASHERS`: keys: plain, large
- table `BEARINGS`
- table `DOWEL_CHAMFERS`
- table `INSERTS`: keys: cnc_kitchen, ruthex, generic
- table `WOOD_SCREWS`
- table `PLASTIC_SCREWS`

- `wood_screw(size)` A countersunk wood screw by its diameter ('4', '4.5'): d, clear, head_d, head_angle. All but d are assumed: measure your screws.
- `plastic_screw(size)` A pan-head self-tapping screw for plastic by its diameter ('2.2', '3'): d, clear, pilot (the hole it cuts its thread in), head_d, head_h. All but d are assumed: measure your screws.
- `screw(size, head='cap')` The sizes of a metric screw ('M2' to 'M8'): d, clear (hole it passes), pitch, nut_af, nut_h, and its head: head_d, head_h, key, key_t (depth of the socket). head: 'cap' (ISO 4762), 'button' (ISO 7380), 'countersunk' (ISO 10642; also head_d_min, head_angle), 'hex' (ISO 4017; af and no key), 'set' (ISO 4026, no head).
- `nut(size, kind='hex')` A nut's numbers: d (thread), af (across flats), h (height). kind: 'hex' (ISO 4032), 'thin' (ISO 4035), 'nyloc' (DIN 985), 'square' (DIN 562).
- `washer(size, kind='plain')` A washer's numbers: d_in, d_out, t. kind: 'plain' (ISO 7089) or 'large' (DIN 9021, a penny washer).
- `bearing(name)` A ball bearing's numbers by its name ('608', '625', '623'): d (bore), od, w (width), r (corner radius).
- `insert(size, brand='generic', length=None)` An insert's numbers, with `length` and `depth` (the blind hole: length + 1) filled in.

## hardware

`from cadkit import hardware as hw`

Bought hardware as shapes: screws, nuts, washers, heat-set inserts, bearings, magnets, springs, pins and feet, from the numbers in cadkit.fasteners, so that nobody draws an M3 screw again. Each function returns one solid, upright on the origin: a screw's head faces +z and its thread runs down -z from z = 0, a nut or washer stands on z = 0, an insert hangs below it. Turn and place one with sh.aimed(shape, to, at). DETAIL chooses between "check" (the default: plain solids, the true envelope, for the checks) and "render" (sockets, chamfers, knurls, for pictures); set CADKIT_DETAIL=render, or hardware.DETAIL, or pass detail= to one call.

- table `DETAIL`
- table `LEVELS`: check, render
- table `SCREWS`: keys: cap, button, countersunk, hex, set, pan, wood
- table `NUTS`: keys: hex, thin, nyloc, square

- `cap_screw(size, length, detail=None)` Socket head cap screw (ISO 4762). z = 0 under the head; `length` of thread below it.
- `button_screw(size, length, detail=None)` Button head socket screw (ISO 7380). z = 0 under the head.
- `countersunk_screw(size, length, detail=None)` Countersunk socket screw (ISO 10642). z = 0 is the TOP of the head, which lies flush; `length` is measured from there, as these are sold. In a features.countersink hole the head sits `sink` below the face.
- `hex_screw(size, length, detail=None)` Hexagon head screw (ISO 4017). z = 0 under the head; two flats face +y and -y.
- `set_screw(size, length, detail=None)` Set screw, or grub screw (ISO 4026, flat point). No head: z = 0 is the end with the socket, and the screw runs down to -length.
- `pan_screw(size, length, detail=None)` Pan head self-tapping screw for plastic, by its diameter ('3', '2.2'; fasteners.plastic_screw). z = 0 under the head. Its numbers are assumed: measure the screws.
- `wood_screw(size, length, detail=None)` Countersunk wood screw, by its diameter ('4', '4.5'; fasteners.wood_screw). z = 0 is the top of the head; `length` from there. Its head is assumed: measure the screws.
- `screw(size, length, head='cap', detail=None)` Any of the screws by the name of its head: 'cap', 'button', 'countersunk', 'hex', 'set', 'pan', 'wood'.
- `hex_nut(size, detail=None, kind='hex')` Hexagon nut (ISO 4032). Stands on z = 0; two flats face +y and -y.
- `thin_nut(size, detail=None)` Thin hexagon nut, a jam nut (ISO 4035).
- `nyloc_nut(size, detail=None)` Self-locking nut with a nylon ring (DIN 985). The round collar with the ring is at the top (+z); the screw enters from below.
- `square_nut(size, detail=None)` Thin square nut (DIN 562), the one that slides into a printed slot. Sides face x and y.
- `nut(size, kind='hex', detail=None)` Any of the nuts by its kind: 'hex', 'thin', 'nyloc', 'square'.
- `washer(size, kind='plain', detail=None)` Plain washer (ISO 7089), or kind='large' (see large_washer). Stands on z = 0.
- `large_washer(size, detail=None)` Large washer, a penny washer (DIN 9021, the large series of ISO 7093): spreads a screw's load over soft plastic.
- `heat_insert(size, brand='generic', length=None, detail=None)` Heat-set insert. size: 'M3' with a brand of fasteners.INSERTS, or the dict fasteners.insert() gave. Hangs below z = 0, the face it is melted in from (features.insert_hole's z_open). The look ("render") has two knurled bands, a groove and the narrow end that finds the hole; only the largest diameter and the length are the maker's numbers.
- `magnet(d, h, detail=None)` Disc magnet, d across and h thick. Stands on z = 0.
- `bearing(name, detail=None)` Deep groove ball bearing by its name ('608', '625', '623'; fasteners.BEARINGS) or a dict of d, od, w. Lies on z = 0, axis along z.
- `spring(od, length, wire=None, coils=None, detail=None)` Compression spring, od across and `length` long as it sits. "check" is the tube it fills (the room to leave for it); "render" is the coiled wire inside that tube. wire: its thickness (default od / 8).
- `dowel_pin(d, length, detail=None)` Parallel dowel pin (ISO 2338), d across. Stands on z = 0.
- `rubber_foot(d, h, detail=None)` Stick-on rubber foot, d across and h high. z = 0 is the sticky face; turn it over (sh.aimed(foot, "-z", at)) to put it under a part.
- `every(sizes=None)` [(name, function of detail)] for every part in every size, for the tests and the picture of the library (tests/test_hardware.py).
- `sheet(path, size='M5', cols=6)` Write a picture with one of each part at "render" detail (screws and nuts in `size`), to see that the library draws what it says.

## process

`from cadkit import process`

How a part is made: the numbers a design is held to.

- table `CALIBRATE`: clearance_snug, clearance_slide, clearance_loose, hole_comp, contour_comp, bridge_max, overhang_deg
- table `FDM_04`: keys: kind, label, nozzle, line, layer, overhang_deg, bridge_max, bridge_clean, lying_hole_d, min_lines, min_wall, wall, min_skin, min_hole_d, min_pin_d, post_ratio, bed_chamfer, tall_ratio, text_stroke, clearance_snug, clearance_slide, clearance_loose, clearance_in_place, hole_comp, contour_comp, tolerance, z_strength, insert_infill
- table `PROCESSES`: keys: fdm_04
- table `MATERIALS`: keys: PETG, PLA, ASA, TPU
- table `PRINTERS`: keys: bambu_h2d, bambu_x1c, prusa_mk4

- `guide(value, note='')` From published design guides: good to design with, not yet measured on this printer.
- `get(name='fdm_04')` A process profile by name.
- `tuned(name='fdm_04', **changes)` A copy of a profile with numbers measured on your own printer.
- `uncalibrated(p)` The fit-deciding numbers of a profile that nobody has measured yet.
- `clearance(p, fit)` Gap per side for a fit: 'snug', 'slide', 'loose' or 'in_place'.
- `lines(p, n)` The width of n printed lines side by side.
- `layers(p, height, up=True)` A height moved to a whole number of layers (up, or to the nearest).
- `hole_d(p, nominal_d)` The diameter to draw for an upright round hole that must end up nominal_d: the profile's hole compensation is added.

## params

`from cadkit import params`

Numbers that know where they came from, and choosing between profiles.

- table `SOURCES`: measured, datasheet, standard, derived, brief, guide, listing, assumed
- table `TRUSTED`: measured, datasheet, standard, derived, brief

- class `Dim` A float with a source and an optional note.
- `measured(value, note='')` Measured on the real part (say with what, and when, in the note).
- `datasheet(value, note='')` From the maker's drawing or datasheet (name it in the note).
- `standard(value, note='')` Fixed by a standard.
- `brief(value, note='')` Fixed by the brief: the owner asked for this number (a load, a size limit, an opening). Nothing to measure; it is theirs to change.
- `listing(value, note='')` From a shop listing or its picture. Often rounded or wrong.
- `assumed(value, note='')` From memory or a guess. Measure before printing what depends on it.
- `source_of(value)` Where a number comes from ('measured', ..., or 'unlabelled').
- `unverified(tree, path='')` Every number in a nested dict of profiles that is not trusted. Returns [(path, value, source, note)]. Plain floats and ints count as 'unlabelled': they should get a source.
- `choose(tables, defaults, env=None)` Pick one profile per kind of part.
- `overrides(defaults, env=None, var='SET')` Design numbers changed from the command line: SET="WALL=2.4,ARM_L=60" freecadcmd build.py Only names that exist in `defaults` are accepted, so a typing error stops the build. Returns {name: value}.
- `variant_name(keys, defaults, over)` A folder name for a build that differs from the default, '' for the default. A variant never overwrites the default design's files.

## library

`from cadkit import library`

Bought parts you have measured, kept in one place for every project.

- `folder()` Where the library is kept.
- `path_of(name)` The file a profile is kept in.
- `names()` The profiles in the library.
- `save(name, profile, overwrite=False)` Keep a profile (a dict of sourced numbers) for other projects. An existing profile is not replaced unless overwrite is set. Returns the path.
- `part(name)` A profile from the library, with the source of every number.
- `as_code(name)` The profile as Python to paste into parts.py.
- `summary()` [(name, label, numbers not yet measured)] for every profile.

## assembly

`from cadkit import assembly`

The assembly order, written once and used three times.

- table `DEFAULT_TRAVEL`: 40.0

- class `Step(title, add, along='-z', travel=DEFAULT_TRAVEL, tools=(), text='', why='', hold='')` One step of the assembly.
- `driver(name, at, from_dir, d=6.0, length=60.0, ignore=())` A tool entry for Step(tools=[...]).
- `steps_markdown(steps)` The steps as a numbered list for a docs page.

## checks

`from cadkit import checks`

Measuring a design: does it fit together, and can it be printed?

- table `TINY`: 0.001
- table `DIRECTIONS`: keys: +x, -x, +y, -y, +z, -z

- `base_name(name)` 'screw_tray_3' -> 'screw_tray': the part a numbered copy belongs to.
- `boxes_apart(a, b, gap=0.0)` True if the bounding boxes are further apart than gap: a cheap test before an exact one.
- `overlap(a, b)` Volume two solids share, mm3.
- `gap(a, b)` Smallest distance between two shapes, mm (0 if they touch or overlap).
- `wall_around(part, x, y, z, r, most=8.0)` Thinnest plastic around an upright hole of radius r at (x, y), at height z: the widest ring around the hole that is plastic all the way round, found by halving. Returns at most `most`.
- `mass(shape, density, fill=1.0, shell=0.0)` Grams. density in g/cm3. With fill < 1, `shell` is the solid skin's thickness in mm and the rest is filled to `fill` (a rough estimate; the slicer's number is the real one).
- `tip_angle(cog, feet_xy)` How far (degrees) a thing standing on `feet_xy` can lean before it falls over, in its weakest direction. cog: (x, y, z) above the floor. feet_xy: the corners it stands on, in order round the outline.
- `mesh_tris(shape, lin=0.1, ang=0.35)` The shape as an array of triangles, shape (n, 3, 3).
- `thickness(shape, samples=1500, most=8.0, lin=0.08)` Wall thickness where two faces lie back to back, found with rays.
- `straight_through(shape, u0, u1, v0, v1, du=0.2, dv=0.1, along='z', beyond=None)` How many straight rays cross a window without touching `shape`: is a lens's view, an air path or a light path really open?
- `print_report(shape, overhang_deg=45.0, lying_hole_d=12.0, back=None)` How a part prints as it lies (z = 0 on the bed), from its faces.
- `direction(d)` A unit vector from '+x' ... '-z' or from an (x, y, z).
- `insertion_hits(shape, along, travel, placed, start=0.4)` Can a part reach its place? It is drawn back against its direction of travel and brought in again; on the way it must touch nothing that is already there.
- `tool_hits(point, towards, tool_d, length, solids)` Room for a tool: a rod of diameter tool_d from `point` (the screw head, the button, the plug) out in the direction `towards` (where the hand or the driver comes from). Returns [(name, mm3)] of what it hits.
- `lint_solids(rep, parts, pieces=None)` G001 valid solid, G002 one piece. pieces: {name: n} for a part that is meant to be more than one solid.
- `lint_overlaps(rep, shapes, intended=())` A201: no two things share space, except pairs that are meant to (a soft part squeezed, a screw in its thread). intended: pairs of base names, e.g. {("foot", "base_tray")}.
- `bed_faces(shape, process)` How the part would print on each of its six sides, best first: [(bed_face, support_mm2, bridge_mm, height_mm, contact_mm2)]. Support is overhang plus ceilings in the air. Only flat sides with real contact are listed. A help for choosing, not a verdict: it knows nothing of loads.
- `lint_printing(rep, name, shape, process, bed_face=None, bed=None, level='error')` P101 overhang, P102 floating ceiling, P103 bridge, P104 bed contact, P107 ceiling with a hole through it, P120 bed size. Returns the print_report dict.
- `lint_thickness(rep, name, shape, process, level='warn')` P105 thin wall, P106 thin skin, P108 narrow slot, measured with rays (see thickness).
- `lint_multiples(rep, items, process)` P110 widths in whole lines, P111 heights in whole layers. items: [(part, what, value, "line" | "layer")].
- `lint_inserts(rep, name, shape, holes, min_wall)` S301: plastic around every heat-set insert or screw hole. holes: [(x, y, z, hole_d)] as assembled, z a height inside the hole.
- `lint_joints(rep, parts)` S320: how much of each stiffener's joint is left in the finished part. Stiffeners are the ribs, fins and gussets added with shapes.stiffened().
- `lint_unverified(rep, profiles, level='warn', show=12)` M401: sizes of bought parts that nobody has measured yet.
- `lint_assembly(rep, steps, shapes, intended=())` A210 every part can reach its place, A211 every tool has room.

## strength

`from cadkit import strength`

Quick strength sums for printed arms, clips and posts.

- `allowed_stress(material, along=True, safety=3.0)` MPa a part may see. safety 3 covers print quality, notches and time under load; use more for something that hurts when it breaks.
- `beam_stress(force_n, length, width, thickness, shell=None)` Largest bending stress (MPa) in a flat arm held at one end with the load at the other. thickness is the size in the direction of the load. shell: count only an outer skin this thick (mm), as if the inside were empty: the honest sum for a part printed with a few walls and thin infill.
- `beam_deflection(force_n, length, width, thickness, material)` How far the end of that arm moves, mm.
- `snap_strain(deflection, length, thickness, tapered=False)` Strain at the root of a snap arm bent by `deflection` at its tip (a fraction: 0.02 is 2 %). tapered: thickness falls to half at the tip, which lets the arm bend 60 % further for the same strain.
- `allowed_strain(material, along=True, repeated=True)` Strain a flexing arm may see. Halved across the layers; 60 % of the one-time value for a clip that is used again and again.
- `lint_beam(rep, part, what, force_n, length, width, thickness, material, along=True, safety=3.0, shell=None, rule='S310')` S310: bending stress in an arm against the material's design value. Without `shell` the section is taken as solid: then print it solid there (walls and infill in PRINT), or give shell= the wall thickness you print.
- `lint_snap(rep, part, what, deflection, length, thickness, material, along=True, tapered=False, repeated=True, rule='S311')` S311: strain in a snap arm against what the material takes.

## fem

`from cadkit import fem`

Load cases: push on a part in a simulation and see how far it moves.

- table `POISSON`: 0.36
- table `AXES`: keys: x, y, z

- class `Load(part, what, hold, push, force, max_move, safety=3.0, measured=None)` One load case on one printed part.
  - `.newtons()` 
- `side(face)` The flat faces at one end of the part: "-z" is its underside, "+x" its far end in x.
- `box(x0, y0, z0, x1, y1, z1)` Every face that lies wholly inside this box (as assembled).
- `near(point, r)` Every face that lies wholly within r of a point: the wall of a hole, a small pad.
- `printed(shape, row, process)` (stiffness factor, stress factor, words) for a part printed with the walls and infill of its PRINT row. The skin (walls x line width, all round) counts in full; the infill inside counts by its density squared for stiffness, the way open lattices behave (Gibson and Ashby), and by its density for carrying load. Mixing the two by volume ignores that the skin sits where bending needs it, so the result is on the safe side.
- `available()` None if a simulation can run here, or the reason it cannot.
- `solve(shape, hold, push, force, modulus, size=None)` Solve one case. Returns dict(move, at, stress, stress_typ, peak_at, pull, nodes, seconds); the stresses are for the even material the solver sees. `pull` is the largest tension on each axis.
- `lint_loads(rep, loads, parts, print_rows, process)` Run every load case and report S330 to S335. Returns the results by (part, what).

## stack

`from cadkit import stack`

Tolerance stack: will it still fit when every size is a little off?

- class `Stack(what)` A chain of sizes that leaves a gap: add what opens it as plus, what closes it as minus, each with its tolerance.
  - `.add(name, value, tol, bias=0.0)` value: signed size in mm. tol: plus or minus. bias: a constant error of this size, signed in the same sense as value.
  - `.nominal()` The gap with every size as drawn.
  - `.worst()` (largest, smallest) gap with every tolerance against you.
  - `.rss()` (largest, smallest) gap by root sum of squares; only after constant offsets are taken out.
- `lint_stack(rep, part, stack, least=0.0, statistical=False)` A220: the gap of a stack stays at least `least` when sizes are off.

## report

`from cadkit import report`

The build's findings: printed for people, written as JSON for tools.

- class `Report(title='')` The findings of one build, printed as they come and summed up in one RESULT line.
  - `.section(title)` A heading in the output; later findings belong to it.
  - `.check(rule, part, what, value, ok, unit='mm', limit='', where='', level='error', fix='')` One finding. `ok` False makes it an error (or a warning with level="warn"). `fix` is one line on what to change. Returns ok.
  - `.info(part, what, value='', unit='mm', rule='INFO')` A line that only tells (a size, a count); never fails.
  - `.warn(rule, part, what, value='', unit='', where='', fix='')` A finding that does not fail the build but must be fixed or explained.
  - `.not_checked(rule, part, what, why)` Something this build did not look at: no tool, no data, or no check exists for it. Counted in the RESULT line.
  - `.assume(text)` An assumption the design rests on, for the list at the end.
  - `.errors()` The failed findings.
  - `.warnings()` The warnings.
  - `.skipped()` What was not checked.
  - `.assumptions()` The assumptions, as text.
  - `.ok()` True if nothing failed.
  - `.worst(rule, default=None, smallest=False)` The largest (or smallest) value reported under a rule.
  - `.finish(summary, out_dir=None, name='report.json')` Print the one RESULT line, write the JSON, return an exit code (0 ok, 1 errors). The RESULT line is what a person or an agent reads first; it must never say ok when a check failed.

## baseline

`from cadkit import baseline`

What changed since the build you last accepted.

- `measure(shapes)` {name: volume, size, faces, centre} for each shape.
- `lint_baseline(rep, shapes, path, accept=None)` B601: a part differs from the accepted build (a warning: say that you meant it by accepting). B602: a part appeared or went.

## render

`from cadkit import render`

Pictures without a window (matplotlib inside freecadcmd), and files.

- table `GREY`: 0.62, 0.63, 0.66
- table `PROBLEM`: 0.9, 0.16, 0.13
- table `BRIDGE`: 0.98, 0.66, 0.1
- table `BED`: 0.25, 0.55, 0.85

- `triangles(shape, max_edge=6.0, lin=0.2)` Triangles of a shape, none with an edge longer than max_edge (long triangles are drawn in the wrong order by matplotlib).
- `picture(panels, path, cols=2, size=(6.4, 5.6), dpi=110, note=None, plain_axes=False)` Write one PNG with a panel per view. panels: [(title, items, elevation, azimuth)]. note: text for the second title line in place of the size of everything drawn. plain_axes: draw the axis mark in dark grey (where red already means something).
- `coloured(shapes, colours, skip=(), context=())` [(shape, colour)] from {name: shape}; a colour is found by the longest key of `colours` the name starts with. Names starting with an entry of `context` (a wall, the thing carried) are drawn pale, so the design stands out.
- `cut_open(shapes, axis='x', at=0.0, keep='-')` {name: shape} with one half cut away, for a look inside. keep='-' keeps the side below `at` on that axis.
- `spread(shapes, moves, order, tries=60)` Lengthen the moves of an exploded view until no moved part shares space with another.
- `exploded(shapes, steps, gap=30.0)` {name: shape} with every assembly step's parts drawn back against the direction they go on in; later steps further out, and further still where a part would otherwise land inside another. Made from the same Step list as the checks.
- `print_item(shape_on_bed, overhang_deg=45.0, colour=GREY)` A part as it lies on the bed with its printing problems painted on: red needs support, amber is a flat ceiling (a bridge), blue lies on the bed. Returns an item for picture().
- `standard_views(shapes, colours, path, title='', steps=None, cut_axis='x', cut_at=0.0, printed=None, context=())` The pictures every build makes: front and rear, cut open, exploded. printed: names of the printed parts; the title then gives their size and not that of everything drawn. context: names drawn pale (see coloured). cut_axis, cut_at: the plane of the cut-open view; pick one that goes through what matters.
- `print_views(parts, print_table, process, path, cols=4)` One panel per printed part as it lies on the bed, seen from below at an angle so the faces that matter show. Red: needs support. Amber: bridge. Blue: on the bed.
- `export_part(shape, out_dir, name, bed_face=None, lin=0.05)` STEP as assembled (for other CAD), STL as it lies on the bed (for the slicer: it opens the right way up). Returns the STL path.
- `save_fcstd(shapes, path, doc_name='model')` A plain FreeCAD document with every shape, saved and closed.

## review

`from cadkit import review`

A FreeCAD document for a person to look at: assembled, exploded, cut open, one view per assembly step, and every part as it lies on the print bed.

- table `NEW`: 1.0, 0.5, 0.05
- table `NEW_FASTENER`: 0.1, 0.4, 0.95
- table `EARLIER`: 0.8, 0.81, 0.83
- table `FASTENERS`: screw, insert, nut, washer, bolt

- class `Board(doc)` Adds shapes to a document in groups, with colour where there is a window.
  - `.group(label, parent=None)` A folder in the document tree.
  - `.add(group, label, shape, colour, at=(0, 0, 0), see_through=0)` One shape into a group, with its colour and place.
  - `.label(group, lines, at)` A text label in the 3D view.
- `build(doc_name, shapes, colours, steps, print_table, out_dir, printed=None, bed=None, extra=(), cut_axis='x', step_lift=30.0)` Build and save the review document. Returns its path.

## slicer

`from cadkit import slicer`

The slicer as a second opinion.

- table `APPS`: /Applications/BambuStudio.app/Contents/MacOS/BambuStudio, /Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer
- table `SUPPORT_FEATURES`: Support, Support interface, Support transition
- table `RISK_FEATURES`: Bridge, Overhang wall, Floating vertical shell

- `find_app(path=None)` Path of the slicer binary: the argument, $SLICER, or a known install place.
- `available(path=None)` True if a slicer was found.
- `profile_dir(app)` Where the slicer keeps its own (system) profiles.
- `list_profiles(kind, contains='', app=None)` Names of system profiles. kind: machine, process or filament.
- `flatten(kind, name, app=None, _root=None)` A system profile with everything it inherits written out. The command line wants such 'full' profiles; the files in the app are layered.
- `slice_stl(stl, out_dir, machine, process, filament, filaments=1, app=None, timeout=300, extra=(), support=True, bed_type='Textured PEI Plate', bridge_max=10.0, settings=None)` Slice one STL (already lying the way it prints) and report.
- `lint_slice(rep, name, result, minutes_max=None)` X501 slices, X502 the slicer adds no support, X503 slicer warnings, and the time and weight as numbers. `result` is what slice_stl returned.

## bom

`from cadkit import bom`

The list of what to buy and what to print, collected while the model is built.

- class `Bom()` The list of what to buy and what to print.
  - `.buy(what, count=1, kind='part', note='')` A bought item.
  - `.print_(name, count, material, grams=None, bed_face='-z', minutes=None, settings='')` A printed part. settings: what the slicer must be set to for this part beyond its standard ("4 walls, 30 % infill").
  - `.markdown()` The list as markdown tables.
  - `.write(out_dir)` bom.md and bom.json into out_dir.

## coupons

`from cadkit import coupons`

Small test prints: they turn the process profile from a guess into fact.

- table `CLEARANCES`: 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4
- table `BRIDGES`: 5.0, 10.0, 15.0, 20.0, 30.0
- table `OVERHANGS`: 30, 40, 45, 50, 60, 70
- table `HOLES`: 2.0, 3.0, 3.4, 4.0, 5.0, 6.0, 8.0
- table `PINS`: 3.0, 4.0, 5.0, 6.0, 8.0
- table `SHEET`

- `piece(shape, x0, y0, z0, dx, dy, dz)` A box-shaped cut-out of a part, for printing one feature by itself.
- `fit_comb(p, key_t=3.0, slot_l=12.0, plate_t=5.0)` Plate with slots key_t + 2 x clearance wide, clearance rising from the end with the cut corner. Returns (comb, key).
- `hole_plate(p, plate_t=4.0)` Plate with upright round holes and upright pins of nominal sizes.
- `bridge_wall(p, t=3.0, window_h=5.0)` An upright wall with windows of rising width: each window's top is a bridge.
- `overhang_fan(p, t=2.0, w=10.0, h=14.0)` Fins leaning further and further from upright, on a common foot.
- `insert_bar(p, ins, h=None)` A bar of bosses with insert holes from 0.2 under to 0.2 over the drawn size, smallest at the cut corner. ins: fasteners.insert().
- `calibration_set(p, ins=None)` {name: (shape, bed_face)}. All lie as drawn (bed_face None).
