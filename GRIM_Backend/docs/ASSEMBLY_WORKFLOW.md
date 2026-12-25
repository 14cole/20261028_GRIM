# Vehicle assembly

The Assembly tab adds up the responses of a vehicle's parts, with their phase, to
estimate the whole vehicle. The parts are a body, wings and fins, small features
at points (fasteners, antennas) and features along lines (gaps, seams).

**Add the parts → follow the message → Build vehicle.**

## Main layout

- **The parts list** holds the whole vehicle, one row per part: its color in the
  3-D view, how many are placed, its response file, and ✓ or ● when something is
  still missing. Rest the pointer on ● to read what. Untick **Use** to leave a
  part out.
- **Click a part**, in the list or in the 3-D view, to see only its settings below
  the list. **Remove** is there too. **More options** holds what most vehicles
  never need.
- **+ Add part** adds a body, a wing or fin, or the points or lines of a CSV.
  **Points by hand** and **Line by hand** are for a few placements without a CSV.
- **The message** above **Save as** says how many things are left and names the
  next one. **Show me** goes there.
- **Build vehicle** checks everything, adds the parts and saves the result. It
  stays in the same place whichever part is open.
- **Units**, at the top, are those of every position on the vehicle: point and
  line CSVs and wing roots and tips. There is no guessed default. The 3-D view
  uses the same units until you pick others under **Display**.
- **File** starts, opens and saves vehicles. **New vehicle** empties the tab.
  Source files and saved results are kept, and unsaved work is kept as a draft
  that **File → Resume a draft** brings back.
- **Checks and options** holds the placement results, what can change the
  result, a smaller set of frequencies and angles, single placements, and
  tolerances.
- **The 3-D view** redraws after each change, and says what it is waiting for
  when it is empty. **Results** and **Interference** fill in after a build. See
  [3-D view](#3-d-view).
- **Results** draws the vehicle's RCS along azimuth, and lists the peak, average
  and median of the vehicle and of each part over the angles you choose. See
  [Results](#results).

CAD axes are +x right, +y nose, +z up.

## 3-D view

| Do this | To |
| --- | --- |
| Click a part | Select it in the parts list and see its settings |
| Double-click a part | Also zoom to it: one point, one line, or the wing on that side |
| Rest the pointer on a part | Read its name, and which point or line it is |
| Drag, or drag with the right button | Rotate, or zoom |
| Scroll | Zoom about the pointer |
| **Fit**, or double-click the body | See the whole vehicle again |

The selected part has an outline: white on a dark theme, dark on a light one. The
body has none. Points and lines are drawn over surfaces and wings over the body,
also when they are behind it, and a click selects what is drawn on top. A zoomed
view stays as it is while you change the vehicle. A fitted one keeps fitting.

## Body

Choose the clean body's `.grim` file or an already loaded, saved response. Its
frequencies and angles are the ones the vehicle gets.

| Input | What happens |
| --- | --- |
| BoR response with an embedded profile | Uses the embedded geometry for preview and placement checks. No separate mesh selection is required. |
| Normal coherent 3-D GRIM response | Uses its existing frequency and angle grid. Choose the matching surface mesh when there are points or lines to check against the skin, or when the body should hide parts behind it. |
| No response yet, but a surface mesh | **Estimate from mesh** makes one; see below. |
| Body without other parts | Builds the body alone, as a baseline. |
| No body, only wings | Enter the frequencies and angles under **Checks and options**. |

**Nose azimuth** is the azimuth in the body file at which the radar sees the
nose (CAD +y). It places point, line, and wing features at the right azimuth and
does not change the body data. Azimuth must increase from the nose toward the
left side.

| Body data | Nose azimuth |
| --- | --- |
| BoR response with an embedded profile | Leave blank; the file records it. |
| Azimuth 0 is at the nose (GRIM and GHOST grids) | 0, or blank |
| SENTRi, CST, or another theta/phi solver run in the CAD axes | 90, because phi starts at CAD +x |

The body may number azimuth over any one turn, such as 0 to 360 or -180 to 180,
and may repeat its first look at the end. The result keeps the body's numbering.
Study azimuths can be entered in either numbering.

When the field is blank and the file does not record the value, Assembly uses 0
and lists that among the things to check. Entering 0 confirms it.

Files store V in one of two opposite directions: GHOST, SENTRi, and Assembly
point it down, and GRIM's conic conversion points it up. A body that declares the
conic basis is converted when features are added, and Field + inputs that declare
opposite directions are matched before they are added. VH and HV change sign; VV
and HH do not. A file that declares no basis is used as stored. A body with VV and
HH only can take wings; points and lines need VH or HV as well.

A surface mesh can be an STL file, a facet file (`.facet`, `.fac`) or an Exodus file
(`.exo`, `.e`, `.g`, `.gen`), such as Coreform Cubit exports. **Estimate from mesh** below
says how to export one with a material for each block.

Mesh units are independent of placement units. A surface mesh supplies geometry;
it is not a replacement for the body's electromagnetic response. Existing
metadata, registration, and optional strict-library validation remain active.

Pieces of the mesh that are drawn inside out, such as a mirrored wing in a CAD export,
are turned the right way for the checks, and a note for the record says so. Only a mesh
with holes cannot tell which side is out: if a build refuses its normals, turn on **Flip
mesh normals** under **More options**.

**The body hides parts behind it** leaves out a point, line or wing where the body
blocks the view. It is switched on when a mesh or a BoR body is chosen.

### Estimate from mesh

**Estimate from mesh** makes a body response from the surface mesh alone, for a
first look at a shape that no solver has run yet. Choose the mesh, its units, the
frequencies and angles, and where to save. The finished file becomes the body's
response, with the nose at azimuth 0 and the same mesh for placing parts. It is
marked as an estimate in the parts list, in the results, and in every vehicle built
from it.

It counts what the metal skin reflects, what bounces between its surfaces, such as wing
and fuselage, which parts of the body hide others, and sharp edges. An edge is where the
skin turns by more than 30 degrees, or by more than 10 where it does not go on turning
beside it. Up to six bounces are followed. Against exact solutions of bare metal bodies
the average level differs by:

| Look | Average difference |
| --- | --- |
| Round body: side and flat tail | Up to about 0.5 dB |
| Round body: between nose and side | Up to about 1.5 dB |
| Round body: between side and tail | Up to about 2.5 dB |
| Round body: within 30 degrees of a conical nose | Up to about 2 dB |
| Round body: within 30 degrees of a pointed, curved nose | 3 to 10 dB too low |
| The same, body pointed at both ends | Up to 30 dB too low |
| Into a corner, such as wing and fuselage | Up to about 4 dB |
| Into a hollow tail, 2 to 4 wavelengths wide and about as deep | Up to about 5 dB |
| Into a duct 2.5 to 5 times as deep as wide | 4 to 13 dB too low |

Single looks differ more, above all in the dips between peaks. The cross-polarized
return (VH, HV) of a small aircraft shape came out 5 to 15 dB low, so do not rely on it.

**Coating** takes the surface impedance of a coating on metal, the nominal IBC file that
FREDDY exports for a material stack. GHOST reads the same file. Leave it blank for bare
metal. The mesh is the outer side of the coating, not the metal under it. The file must cover
the frequencies of the estimate. The same impedance counts at every angle, as in GHOST;
FREDDY's **Check GHOST coating approximation** says how much that changes your stack.

**Coated area** appears once you choose a coating. Leave it blank to coat the whole body. To
coat a part of it, such as the nose or the leading edges:

1. Split the skin along the border of that part in CAD.
2. Export the body's mesh.
3. Export the coated skin alone as a second mesh, in the same units and at the same place. If
   several places have the coating, put them all into this one file.

The rest of the body is bare metal. The window says how much of the skin the area covers, so
that a wrong file shows at once. It also warns when the border crosses triangles of the
body's mesh: only whole triangles are coated, so step 1 matters most on large flat faces.

**Blocks** appears in place of these two rows when the mesh holds two blocks or more. It lists
each block with its share of the skin. Choose the material of each: **Metal (PEC)**, or
**Material file…** for the impedance file of its coating. A file that you chose for one block is
offered for the others. From Coreform Cubit:

1. Imprint and merge the geometry, so that the mesh has no gaps where blocks meet, and mesh
   the outer surfaces with triangles or quads.
2. Put the outer surfaces of each material into a block of their own, and name the block:
   `block 1 add surface 1 to 6`, then `block 1 name "nose"`. Once there is a block, Cubit
   exports only what is in one, so every outer surface needs a block. Keep the element types
   that Cubit chooses. With the types `TRI` and `QUAD` it writes a flat mesh without heights.
3. Give the command `set exodus netcdf4 off`, then `export mesh "body.exo" overwrite`. A file
   in Cubit's other form, which is HDF5, opens too once the Python package `h5py` is installed.
   GRIM shows the command if a file needs it.
4. Choose the units in GRIM. The file does not hold them.

Cubit writes a block that has both triangles and quads as two blocks. Give both the same
material.

Blocks of solid elements work as well: their outer sides are the skin. A surface block on a
solid gives that skin its material, and surfaces between two solids do not count. The estimate
does not look inside a solid: a block of radome or foam is metal behind its impedance too. Side
sets, node sets and results in the file are not read. The facet files that Cubit exports hold no
blocks. A facet file of the kind that starts with a title and lists a material number for each
facet does, and its material numbers become the blocks.

Against exact solutions of coated round bodies the average level differs by up to about 1 dB
at every look, corners included, and by up to about 4 dB into a hollow tail. Near the nose
and tail of pointed bodies it came out up to 11 dB too low, as for bare metal. A real absorber
layer 1.6 mm thick on a body 12 cm wide also came out within 1 dB, and one 6 mm thick within
about 3 dB. Bare metal would have read 4 to 21 dB too high. Round bodies with a coating on a
part only came out within about 1 dB, and within 30 degrees of the nose within about 4 dB. With
two or three coatings on one body the differences were the same.

These are left out, so the real return is higher where they matter:

- Grooves and gaps narrower than about a wavelength. Add those as line features, which
  use their own 2-D solution.
- Waves that creep or travel along the skin. They matter for bodies shorter than about
  5 wavelengths, and near the nose and tail of slender, pointed ones, where they are most
  of the return. Do not judge the nose-on level of such a body by its estimate. A coating
  that absorbs little holds such a wave too: nose-on looks came out 4 to 25 dB low. The tab
  says so when your coating does.
- Anything without metal behind it, such as a radome that the radar looks through.

The mesh must be the whole outer skin, closed, and fine enough that flat triangles
follow the curved skin. The tab says up to which frequency it is, and whether it has
holes, under the response file. A fin without thickness needs both of its sides drawn.
Solids that stand on each other or are mirrored halves may share a face: what lies inside
the body is left out. Both must have the same triangles there, as in a mesh of joined
solids. Join parts that overlap in a flat outer face into one solid before the export: skin
that lies in one plane twice counts twice, up to 6 dB for that face.

The window reads the mesh while you fill in the rest, and helps with two things:

- **How fine the azimuth steps must be.** A wide body at a high frequency has narrow
  lobes: at 3 GHz, one 6 m across needs steps of 0.4°. Coarser steps miss peaks, and from
  about one and a half times the width of a lobe, averages over angle go wrong too, by
  several dB. **Use 0.4°** enters the step and keeps your range. If you estimate with steps
  that are too coarse, the response file says so. A few single looks need no step. With this
  step averages are right, but the highest peak can still read up to 4 dB low, when it lies
  between two looks. Half the step brings that to 1 dB.
- **How long it takes.** It tries some looks on your computer, level with bare metal. For
  such an estimate its time is usually good to a fifth. Looks from above or below can take
  twice as long, and a coating with many frequencies up to five times. Following the
  bounces takes most of it. Wings that are drawn as long thin triangles from root to tip
  take 5 to 16 times as long as the same skin in short triangles. While the estimate runs,
  the bar shows the time that is left.

A wing, fin or store that the mesh contains is part of the estimate. Adding that wing
as a part as well would count it twice, so the build stops and says so. To use its 2-D
sections instead, estimate the body from a mesh without the wing.

## Wings and fins

**+ Add part → Wing or fin** asks for the wing's 2-D cross-section, a `.geo`
drawing as used by the 2-D solver. Several files make a wing of several sections,
for example where its shape changes. For each section enter:

- **Root** and **Tip**: where it starts and ends, in the vehicle's units.
- **Faces**: the way the top of the drawing points, such as up for a wing or right
  for a fin, or three numbers. The line below says where the drawing's right side
  then faces, so you can check that the leading edge is at the right end.

Draw the section with its origin on the line from root to tip. The section files
have their own units. **Also on the other side** adds the mirror image, x → −x.

Building solves each section in 2-D and stretches it in a straight line from root
to tip. One bounce is counted. Wing tips and the join with the body are left out,
and wings do not hide other parts. Seen exactly along its span, a wing can stand out
from the looks beside it by many dB. That look is weak, and the real tip, which is
left out, decides it.

Aircraft meshes often hold the wings already. A wing part placed there is not hidden
by its own surface in the mesh, while the fuselage and the tail still hide it. The
build lists such a wing among the things to check, because it counts twice if the body
response was solved with the wing on.

There is no angle step to choose. A section's response can only turn so fast with
angle, by its size and the frequency, so Assembly solves just enough looks to
follow it everywhere. A step stored in an older vehicle file is not used.

Under **More options**:

- **Correct slanted looks** is for bare-metal sections, as for line features.
- **Corner estimates** add the double bounce between wing and body, from physical
  optics. Both faces are taken as flat bare metal, so a curved body returns less.
  They are good to about 3 dB for a corner near square. The wider the faces, the
  closer to square it must be: within 5 degrees for faces 6 wavelengths wide, 2
  degrees for 15. The build warns beyond that.

Solved sections are kept while GRIM is open, so building again is quicker.

## Points and lines on both sides

Place the points or lines of one side, then tick **Also on the other side** on the
part's page. Each gets its mirror image, x → −x, and the list and the 3-D view show
both. The response is mirrored as well: a feature that opens forward and to the right
opens forward and to the left on the other side.

Nothing counts twice. A feature on the center line is its own mirror image and stays
one, and so does a hatch that is the same on both sides of it. Where the CSV already
holds the other side, nothing is added.

- The body must be the same on both sides: a mirror image is checked like any other
  placement, so the build stops if it is off the skin.
- Leaving out a placement leaves out its mirror image too.
- A line that crosses the center line without being the same on both sides would lie
  over its own mirror image. The build stops and names it. Split it at the center.
- A feature less than 5 mm from the center line, but not on it, counts on each side.
  The build asks about it.

## Point features

**+ Add part → Points from CSV** reads positions and directions from the vehicle's
placement CSV. One CSV can hold many kinds of feature: each `dataset_id` becomes one
part, and repeated fasteners share one `dataset_id` and one response file.

A blank response is filled in when exactly one `.grim` file is named after the
`dataset_id`, beside the CSV or among the loaded datasets. The tab names the files
it filled in, so check them.

When the vehicle already has points, GRIM asks whether to add the new ones to them
or use them instead. Adding keeps the responses and choices already made, treats
a `dataset_id` used by both files as one part, and renames a placement ID that is
already taken. Neither CSV is changed. Lines work the same way.

The point CSV header is:

```csv
placement_id,dataset_id,x,y,z,nx,ny,nz,roll_x,roll_y,roll_z
```

**+ Add part → Points by hand** opens a dialog containing:

1. A naming shortcut: Fastener, Inlet, Antenna, or Other point feature.
2. A descriptive group name and a response file, optionally reused from an
   existing feature group.
3. Position X/Y/Z, outward normal, and roll reference.
4. A count and X/Y/Z step for a straight row of identical features.

Selecting a type does not invent a response or change the physics. The response
file provides the coherent installed-feature-minus-clean-skin delta with the
required polarization channels. Position is the phase location. The normal
defines local +Z, and the projected roll reference defines local +X.

**Add to vehicle** validates the geometry syntax, assigns unique stable IDs,
preserves existing features, and maps the selected response automatically.
Repeating a name creates a separate group without overwriting the earlier one.

A one-sided feature contributes only to looks above its own skin. A look exactly
edge-on to it counts as not lit, so a feature facing straight up adds nothing to a
cut at elevation 0; use a small positive elevation there.

Between stored angles the response is interpolated linearly, so its
azimuth and elevation steps must follow its lobes and phase. Validation estimates
the worst error from the stored samples, over the elevations the placements use,
and warns above 5% of the peak with the step sizes to aim for. A response whose
steps are far too coarse can still look smooth in its samples, so confirm new
responses against a finer solve.

For example, one fastener response can be placed 20 times along a straight row
by entering its first position, count 20, and the spacing vector. Rings,
distribution along a path, and surface projection remain available in
the placement table, opened by **Edit…** on the part.

## Line features

**+ Add part → Lines from CSV** reads the paths, their segment ends and outward
normals. Each `dataset_id` becomes one part with one line response.

The line CSV guide and template are under **More options** of any line. Rows for
each `line_id` stay together, with `segment_index` beginning at 1 and consecutive
segments meeting head-to-tail. A closed perimeter is represented by its final
segment ending at the first segment's start.

**+ Add part → Line by hand** pairs a response with vertices entered in a table.
Its **Close loop** option adds the final segment back to the first vertex.

The line response supplies coherent feature-minus-skin TE/TM coefficients. Its
expansion follows the entered path; choosing a full-body or point response does
not make it a valid line response. Backend validation still checks compatibility.

A line response is solved for looks square to the line. For a look slanted along
the line, a small feature returns less than that: a gap much narrower than a
wavelength reads about 2.5 dB too strong at 30 degrees of slant and 12 dB at 60.
**Correct slanted looks**, behind the **Response model** button, reads the response at
frequency × cos(slant) instead.

- Use it for bare-metal features, where it is exact for a long line. Leave it off
  for coated, filled, or dielectric features.
- The response file needs lower frequencies: half the look frequency covers slants
  to 60 degrees. The build warns when the file runs out.
- It is off by default, because response files do not say whether a feature is bare
  metal. The build warns when it would matter and estimates the error.

A line response counts in full at every angle above the skin. Behind **Response model**,
**Fade toward edge-on** weakens it when it is seen less than that angle above the skin.
It is 0, meaning none, unless you set it: exact solutions of grooves keep their
strength down to a few degrees. Earlier versions faded over 10 degrees without saying
so, which made such grooves 10 to 18 dB too weak. A vehicle saved then keeps its fade,
and the build says where it matters. Set it to 0 to use the response as supplied.

Between stored cut angles a line response is interpolated linearly too. Validation
makes the same check as for point responses, over the cut angles the lines use, and
warns above 5% of the peak with the step to aim for. Solve the feature at the 2-D
origin: an offset turns the phase faster with angle and needs a finer step. The
same limit applies, that steps far too coarse can look smooth in the samples.

Vertex positions use the vehicle's shared placement units. Normal vectors are
unitless. Duplicate consecutive vertices, invalid directions, and degenerate
frames are rejected before the feature is added. Curved surfaces need enough
vertices and appropriate normals to represent the skin within the existing
placement tolerances.

## Managing the vehicle

- **Use** leaves a part out of the vehicle without removing it. **Choose which…**
  on a point or line part does the same for single placements.
- **Edit…** opens the table of placements, with patterns, surface helpers and undo.
- Double-click a part to choose its file.
- **Remove** takes the part out of the vehicle. Its files are kept.

**Combine datasets → Show** affects display only. It never silently removes a
response from the vehicle. Any change to a part or a setting clears the previous
check.

## Building

**Build vehicle** checks the placements against the body, then writes the result
and a second file, `…_features_only.grim`, that holds everything added to the body.
Canceling keeps the existing file.

What the build has to say comes in two groups, both under **Checks and options**
and both saved with the result:

- **Things that can change the result**, such as an assumed nose direction or a
  response stored too coarsely. The bar at the bottom turns amber and counts them,
  and **Show me** opens the list. The result is saved all the same. Each message
  says what would settle it.
- **Notes for the record**, such as a response without a library record. They need
  nothing from you and stay folded.

Two cases ask you to accept the list before building: a very large build, and the
strict profiles.

**Checks and options** also has:

- the result of each placement check. Click a row to find it in the view;
- **Frequencies and angles**: blank uses everything in the body file. Enter stored
  values as a list (`1, 2, 3`) or as `start:stop:step` to use less. Nothing is
  interpolated;
- **Redraw** and **Check placements**, which repeat one step without building.

This is an approximation assembled from independent responses. It does not add
a full-vehicle solver for mutual coupling, multiple scattering, diffraction, or
creeping waves.

## Results

The page opens after each build. It shows one frequency, elevation and
polarization at a time.

- **Angles** sets what the table counts: all angles, 45 degrees either side of the
  nose, a side or the tail, or a range you type. A range may run through 0. The
  plot shades it.
- **The table** has the whole vehicle first, then its parts from the highest average
  to the lowest. Tick a part to draw it, in the color it has in the parts list.
- **If removed** says how many dB the vehicle's average changes when that part is
  left out, and is what a build without it would give. Parts add up as waves and can
  cancel each other, so a plus sign is possible: the vehicle returns more without
  that part.
- **Show the change from the body alone** draws how much the added parts raise or
  lower the RCS at each angle.
- **Compare with a saved result** adds another vehicle's file to the plot and table.
- Point at the plot to read every curve at one angle.

Averages and medians are taken in m², then written in dBsm. Only the angles in the
result count, so a narrow peak between two of them is missed, and a stretch without
stored angles has no weight. The body is listed at the angles the vehicle was built
at, also when its own file holds more. With all angles, a compared file that has every
angle of the vehicle counts at just those, and any other file counts wherever the
vehicle's angles reach. "none" means that the part returns nothing at
those angles, for example because the body hides it.

## Files and repeatability

**File → Save** writes the vehicle as an `.assembly.json` recipe: its parts, wings
included, files, choices and settings. Recipes from earlier versions still open.
**Save a variant** starts a copy under another name, and **Name and file changes**
sets the names and lists input files that changed since the recipe was saved.

Authored features are stored in managed placement CSVs using the same schemas
as imported and headless workflows. Each add/remove operation stages a new
file, runs the authoritative parser, and adopts the result only on success.
Imported CSVs are never rewritten by those operations. Adding or removing
groups preserves other groups' mappings and included/excluded membership.

Saving a recipe copies managed placement files beside the recipe so it can
survive removal of transient drafts. Input response and imported placement files
remain referenced sources; copy those referenced files too when moving the
assembly to another machine. Distinct saved variants keep independent placement
copies and output names.

A saved recipe also runs without the GUI, with the same checks:

```powershell
python -m GRIM_Backend.assembly.headless validate vehicle.assembly.json
python -m GRIM_Backend.assembly.headless run vehicle.assembly.json
```
