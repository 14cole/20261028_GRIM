# Vehicle assembly

The Assembly tab adds up the responses of a vehicle's parts, with their phase, to
estimate the whole vehicle. The parts are a body with its wings and fins, 3-D parts such as
inlets, antennas, latches and fasteners, and lines such as gaps, seams and doors.

**Drop the files on the tab, or add the parts → follow the message → Build vehicle.**

To try it, take the files in [`GRIM_Backend/assembly/example`](../assembly/example/README.md): a rocket with
fasteners and seams, for the tab and for a script.

## Main layout

- **The parts list** holds the whole vehicle, one row per part: its color in the
  3-D view, how many are placed, its response file, and ✓ or ● when something is
  still missing. Rest the pointer on ● to read what. A file that is back, such as
  on a network drive, or a response that was saved again is noticed when you return
  to GRIM's window. Uncheck **Use** to leave a part out. The eye only [hides it in the 3-D view](#hiding-parts).
- **Click a part**, in the list or in the 3-D view, to see only its settings below
  the list. **Remove** is there too. **More options** holds what most vehicles
  never need.
- **+ Add part** adds a body, a [3-D part](#3-d-parts), a
  [line expansion](#line-expansions) (gap, seam, door), or a [folder](#folders) for parts.
- **Drop files** anywhere on the tab, one or all of them at once. See
  [Dropping files](#dropping-files).
- **The message** above **Save as** says how many things are left and names the
  next one. **Show me** goes there. **Find files…** is beside it when
  [files were moved](#files-that-were-moved).
- **Build vehicle** checks everything, adds the parts, and saves the result and the
  vehicle. It stays in the same place whichever part is open.
- **Units**, at the top, are those of the points in the CSVs. They start at inches.
  The 3-D view uses the same units until you pick others under **Display**.
- **File** starts, opens and [saves vehicles](#saving-and-opening), also with all their files. Its
  **Recent** list also has the ones that you left without saving.
- **Checks and options** shows what can change the result, and takes a smaller set
  of frequencies and angles. The rest is under **Advanced**. **Back**, or the
  button again, returns to the part.
- **The 3-D view** redraws after each change, and says what it is waiting for
  when it is empty. **Results** and **Interference** fill in after a build. See
  [3-D view](#3-d-view).
- **Results** draws the vehicle's RCS along azimuth, and lists the peak, average
  and median of the vehicle and of each part over the angles you choose. See
  [Results](#results).

Everything is in the axes of the mesh, with +z up. Which side of the vehicle is toward +x or +y
depends on how the mesh is drawn.

## 3-D view

| Do this | To |
| --- | --- |
| Click a part | Select it in the parts list and see its settings |
| Double-click a part | Also zoom to it: one point, one line, or one gap |
| Rest the pointer on a part | Read its name, and which point or line it is |
| Drag, or drag with the right button | Rotate, or zoom |
| Scroll | Zoom about the pointer |
| **Fit**, or double-click the body | See the whole vehicle again |

The selected part has an outline: white on a dark theme, dark on a light one. The
body has none. Points and lines on the far side of it stay visible, but faint. A click
selects what is in front. Many points are drawn as small dots, so that the body stays visible
between them. At the points of a 3-D part, arrows show which way each copy is
turned: along the +X of the solved model. A part with more than 100 points has none. A zoomed
view stays as it is while you change the vehicle. A fitted one keeps fitting.

A message stands at the top left only when points or lines are not on the surface, or when the
drawing is out of date.

**Display** has the camera, the units, how the body is drawn, and **Arrows**:

| Color | Direction |
| --- | --- |
| Magenta | Outward, at a point or an end of a line |
| Lavender | The turn of a point's copy (its roll reference) |
| Cyan, +t | Along a line, in the order of its points in the CSV |
| Blue, +b | Across a line: +t × +n, with n the outward direction |

### Hiding parts

Click the eye of a part in the parts list to hide it in the 3-D view, and again to show it. It
still counts in the vehicle. The eye in the header hides all parts but the body. While anything is
hidden, it shows everything again. To see one group alone, such as the fasteners, click the eye in
the header and then the one of that part. Hide the body to see the features on its far side.

What is hidden stays hidden while you work on the vehicle, and it is not saved with it. A part
that is not drawn has no eye: one that is left out, and a 3-D part that stays where it was solved.

## Dropping files

| File | What it becomes |
| --- | --- |
| `.grim` | The response of the part it is dropped on in the parts list, or of the part with the same name as the file. Any other becomes the response of the selected part, or else the body. A result of the PO Solver is always the body. |
| 3-D `.grim` that is one response less another | A [3-D part](#3-d-parts) that stays where it was solved, such as an inlet |
| CSV of points and a 3-D `.grim` | A [3-D part](#3-d-parts) with a copy at each point, such as latches |
| CSV of points and a 2-D `.grim` | A [line expansion](#line-expansions), such as a gap, a seam or a door |
| 2-D `.grim` alone | The same, unless a line waits for its response. GRIM asks for the CSV. |
| Two 3-D `.grim` of a round body, with a gap around it and without it | A [gap all the way around](#gaps-all-the-way-around) |
| Mesh (`.stl`, `.facet`, `.exo`, `.e` …) | The body's surface mesh |
| CSV of points, on a part in the list | The new points of that part |
| `.assembly.json` | The vehicle that is open; files dropped with it are left out |

You can drop the files of a whole vehicle at once. Several CSVs are matched with their responses by
file name: `latches.csv` goes with `latches.grim`, or else with `latch.grim`. A 3-D difference that
no CSV wants stays where it was solved. If GRIM can't tell which files belong together, it leaves
those out and the message at the end says which. A CSV alone is asked about when it does not tell
whether its points are a line or copies. One that a part already uses is read again, alone or with the
response of that part. The part keeps its settings.

As long as there is no body, a 3-D response becomes the body, unless it is a difference.
GRIM asks before another body, or other points, replace the ones you have. It also asks
whether a file is the whole body or a part when the file does not tell. Your files stay where
they are.

## Body

Choose the clean body's `.grim` file or an already loaded, saved response. Its
frequencies and angles are the ones the vehicle gets. **Choose…** lists the loaded
datasets, with **Browse…** for a file below them. With nothing loaded it opens the
file dialog at once.

| Input | What happens |
| --- | --- |
| BoR response with an embedded profile | Uses the embedded geometry for preview and placement checks. No separate mesh selection is required. |
| Normal coherent 3-D GRIM response | Uses its existing frequency and angle grid. Choose the matching surface mesh when there are points or lines to check against the skin, or when the body should hide parts behind it. |
| No response yet, but a surface mesh | The [PO Solver tab](PO_SOLVER.md) or the [Full Wave tab](FULL_WAVE.md) makes one; see below. |
| Body without other parts | Builds the body alone, as a baseline. |

The body file and the mesh are taken to have the same axes: azimuth 0 is the mesh's +x and
90 is its +y, as phi in SENTRi. That holds whenever both come from one model, whichever way
the vehicle points in it, and there is nothing to enter.

If the model was turned before it was solved, enter by how much under **More options →
Turned from mesh**, in degrees, counterclockwise seen from above. It places the points,
lines and gaps, and does not change the body data. Azimuth must increase
counterclockwise seen from above, as phi does.

| Body data | Turned from mesh |
| --- | --- |
| Solved from the same model as the mesh, such as by SENTRi or CST | Leave blank. |
| BoR response, result of the PO Solver or Full Wave tab, or a finished vehicle | Leave blank; the file records it. |
| The model was turned by 30 degrees counterclockwise before the solve | 30 |
| Azimuth 0 of the file is at the mesh's +y axis | -90 |

The body may number azimuth over any one turn, such as 0 to 360 or -180 to 180,
and may repeat its first look at the end. The result keeps the body's numbering.
Study azimuths can be entered in either numbering.

When nothing is entered and the file does not record its axes, the build says that it took
them to be those of the mesh. That is a note for a SENTRi file, and one of the things to
check for a file that does not say how it counts azimuth. Entering 0 confirms it. An entered
turn stays when you choose another body file, and the build names it.

Files store V in one of two opposite directions: GHOST, SENTRi, and Assembly
point it down, and GRIM's conic conversion points it up. A body that declares the
conic basis is converted when features are added. VH and HV change sign; VV
and HH do not. A file that declares no basis is used as stored. A body with VV and
HH only can take 3-D parts that stay in place; copies at points, and lines, need VH or HV as well.

A surface mesh can be an STL file, a facet file (`.facet`, `.fac`) or an Exodus file
(`.exo`, `.e`, `.g`, `.gen`), such as Coreform Cubit exports. The
[PO solver guide](PO_SOLVER.md) says how to export one.

Mesh units are independent of placement units and start at inches too. **Mesh size**
shows whether they are right. For a body from the PO Solver or Full Wave tab, GRIM fills in the mesh and its
units when the mesh is in the same folder and has not changed since.

A surface mesh supplies geometry; it is not a replacement for the body's electromagnetic
response.

Pieces of the mesh that are drawn inside out, such as a mirrored wing in a CAD export,
are turned the right way for the checks, and a note for the record says so. Only a mesh
with holes cannot tell which side is out. **More options → Show mesh normals** shows it in the
3-D view: a side that the normals point away from is blue, with arrows, and its back is red. The
body should be blue all around. If it is red, check **Flip mesh normals**. For a closed mesh there
is nothing to flip. A fin without thickness can be red on one side: both of its sides count.

**Shadowing** leaves out a point or line at the angles where the body blocks the view of it. It is on by
default. A vehicle that was saved without it stays without it.

### A body from the PO Solver or Full Wave tab

Assembly puts files together; it solves nothing itself. When no solver has run the body yet,
the [PO Solver tab](PO_SOLVER.md) or the [Full Wave tab](FULL_WAVE.md) makes its response from
the surface mesh. **Use as the body in Assembly** there brings the response, the mesh and its
units here at once, and so does choosing or dropping its file while the mesh is beside it. The
body is marked as an estimate in the parts list, in the results, and in every vehicle built
from it.

Wings, fins and stores belong in the body's mesh, so its response holds them. Assembly has no
part of its own for a wing.

## 3-D parts

A 3-D part is anything a 3-D solver can run: an inlet, a pod, an antenna, a latch, a fastener. It
comes in as **one file**: the response with the part, less the one without it.

1. Solve with the part and without it, at the same frequencies and angles.
2. Subtract the two in Plotting with **Coherent -**, and save the result.
3. Drop that file on the tab, or use **+ Add part → 3-D part…**.

The window asks for the **3-D response** and a **Points CSV**. The CSV decides where the part is:

| Points CSV | The part | Solve it |
| --- | --- | --- |
| Empty | Stays where it was solved, such as an inlet | On the vehicle, or on a piece of it |
| Chosen | Has a copy at each point, such as latches | Once, on a flat piece of skin |

### A part that stays where it was solved

There is nothing to place: the part was solved in the axes of the vehicle, about the same
origin. A short piece of the body around an inlet can stand in for the whole one in both solves, as
long as it stays where it is on the vehicle and is the same in both.

- The body's own response and surface mesh must not include the part. It would count twice.
- The file must hold every frequency and angle of the body. If it does not, its row says what
  is missing. Solve it again at the body's, or enter the ones that both have under
  **Checks and options → Frequencies and angles**.
- A file that records its axes is turned to fit the body, and so is one from SENTRi, which is
  taken to have the axes of the mesh. If the body came from SENTRi too, both are taken to come
  from one model, turned or not. Any other file is taken to count azimuth as the body's does.
- A response that was subtracted outside GRIM does not say so. GRIM then asks once whether it is
  the whole body or a part, and the build warns if it looks much like the body itself.

### A part with a copy at each point

Solve the part once, on a small flat piece of skin: the outer face of the skin at z = 0, the outside
toward +z, and the part centered at x = 0, y = 0. Give a part that is not round its length along +x.
Solve all azimuths and the elevations from 0 to 90 degrees, with VV, HH and VH. Solve the same piece of
skin without the part, about the same origin and with the same mesh around it. The part's file is the
first less the second.

For a round part, such as a fastener, GHOST does all of this and removes the effect of the skin's edges:

1. Draw half of its outline on GHOST's Geometry page, from the axis outward, with the outer end up and
   the outer face of the skin at Y = 0. End it on the skin. A coating of the skin belongs to the drawing.
2. On the Solver page choose **BoR**, and **Fastener in a flat skin** under **Outline**.
3. Use the saved file with the CSV of points as it is. It stands out of the skin already.

For any other part the edges of the piece matter, though they are the same in both solves. They
weaken the waves that run along the skin and return those that the part sends to them. A small metal
dome on a metal plate that reaches 2 to 2.75 wavelengths past it shows how much:

| Seen from | One plate | Average of four plates |
| --- | --- | --- |
| Straight above | up to 6 dB off | within 0.1 dB |
| 20 to 80 degrees above the skin | up to 9 dB off, usually 3 | within 2.7 dB |
| 5 to 15 degrees above the skin, VV | 3 to 9 dB too low | 2 to 8 dB too low |
| 5 to 15 degrees above the skin, HH | up to 11 dB too high | up to 10 dB too high |

So solve four pieces of skin. Each reaches a quarter of a wavelength farther than the one before on every
side. Take the four differences, add them with **Coherent +** in Plotting, and lower the sum with
**Offset** by -12.04 dB. For a band of frequencies, use the wavelength in its middle.

The origin of the solve goes on each point of the CSV, so it sets the phase of every copy. With the
skin at z = 0.1 in, the phase at 10 GHz is off by up to 61 degrees, and the build cannot tell. If the
part was solved elsewhere, select the subtracted file in Plotting, choose **Phase Center…**, and enter
where the middle of the part meets the outer skin in that solve, such as 0, 0, 0.1 in. Save the new
dataset and use that file. The build says how far it was moved.

If you solved the round plates yourself, as whole bodies in GHOST at elevation 0, the axis of the part
lies flat, while on the vehicle it has to point out of the skin. GRIM says "GHOST solved this part
lying on its side." and never turns it by itself: check **Stand it up** next to the message. The top of the
drawing, azimuth 0 in GHOST, then points outward, and one sweep over azimuths 0 to 90 degrees gives all
looks. The box is on the part's page too. Leave it unchecked if you turned the part already. If the skin is
not at z = 0 in the drawing, move the subtracted file with **Phase Center…** along x, as the axis of the
part lies there.

The CSV has one row per copy, in the vehicle's units and the axes of the mesh:

```
x,y,z,angle
3.1734,17.5,2.4350,90
3.1734,4.5,2.4350,90
1.6269,11,3.6542,0
3.6252,11,1.6905,0
```

- For a round part, such as a fastener, `x,y,z` is all it needs.
- **`angle`** is for a part that is not round. It says where the +X of the solved model points on
  the vehicle, in degrees as seen from above, counted like the azimuth: 0 is +x and
  90 is +y. Without it +X points toward +y. These four are latches around a door: two lie along y
  and two across it.
- The outward direction comes from the surface: on round skin that of the round shape, not that of
  the flat triangle, and at the tip of a pointed nose or tail straight ahead. Columns `nx, ny, nz` give
  it where the body has no mesh, and decide at a thin edge and on which side of a fin without
  thickness the part is.
- On a vertical wall an angle seen from above does not tell up from down, and where the
  surface faces straight along y there is no way toward +y. GRIM says so. Give the direction of +X
  there with the columns `roll_x, roll_y, roll_z`.
- A `name` column names the copies. Several may have the same name. Other columns are left out.
- The response must hold every frequency of the body. If it does not, its row says which to add.

One CSV belongs to one part. For latches and fasteners, make one for each. For a single copy the CSV has
one row. The points are checked against the surface, as those of a line are: see
[On the surface or floating](#on-the-surface-or-floating). In the 3-D view the arrows of the
selected part show how each copy is turned.

A copy adds to the looks above its own skin only. When it is seen edge-on, GRIM uses the cut of its
response at elevation 0: for a latch on a straight tube seen from its end, and for one on top of a
wing in a whole cut at elevation 0. Up to 0.25 degrees below its skin counts as edge-on, because the
directions that a mesh gives are a little off. **Seen from → Every direction in the file** on the
part's page also uses the looks from below its skin, if the file has them.

Between stored angles the response is interpolated linearly, so its azimuth and elevation steps
must follow its lobes and phase. The build estimates the worst error from the stored samples, over the
elevations that the copies use, and warns above 5% of the peak with the step sizes to aim
for. A response whose steps are far too coarse can still look smooth in its samples, so confirm a
new one against a finer solve.

A copy does not know what is around it: nothing bounces between the part and the vehicle. For a large
part, or one beside a wing, solve it where it is.

### On a curved skin

Low above a curved skin the field is weaker or stronger than above a flat one, depending on the polarization
and the coating. The build corrects parts from GHOST's **Fastener in a flat skin** for this. It measures on
the body's mesh, or on the outline of a GHOST body, how the skin falls away around each point toward the radar,
and **Notes for the record** names the files. Looks from high above and copies on wide flat skin stay as they are.
Every other part is placed as it was solved, because its file does not say on what skin that was.

The files hold what this takes since GHOST saves the skin with the fastener. An older file is placed as it is until the
fastener is solved again. Solve all frequencies in one run: a file that Datasets joined or subtracted is not corrected.

A button head 0.375 in wide and 0.1 in high, in the middle of a round metal nose at 10 GHz, against a GHOST solve of
nose and head together. The numbers are the largest differences from straight above down to 1 degree above the skin:

| Width of the nose | Stronger polarization, as solved | Corrected | Weaker polarization, as solved | Corrected |
| --- | --- | --- | --- | --- |
| 12 in | 6.2 dB | 0.9 dB | 38 dB | 0.4 dB |
| 6 in | 6.2 dB | 1.4 dB | 44 dB | 1.1 dB |
| 3 in | 6.6 dB | 2.8 dB | 50 dB | 3.9 dB |
| 1.5 in | 6.3 dB | 4.3 dB | 58 dB | 7.3 dB |
| 1 in | 6.9 dB | 6.4 dB | 62 dB | 9.1 dB |

On the small noses the rest is the head's own: it was solved in a flat skin, and on one that bends within its own width
it answers differently. If such a fastener matters, solve nose and head together in GHOST.

Looks from the nose along a slim nose and the tube behind it need less correction than others, and get it: the skin
ahead bends across the way, so the wave closes in from the sides. That holds for bare metal, paint and coatings.

Close to a sharp edge the correction halves the difference, but does not remove it: with the head on a flat round
end, 0.6 to 2.4 in from its edge, up to 5.5 dB are left. Below its own horizon a copy still adds nothing,
though a curved skin carries some of the wave around.

Seen along a wide flat skin, HH of such a fastener is zero, and VV too if the skin is coated: the wave has
faded out on its way.

## Line expansions

A gap, a seam, the outline of a door or panel, a step: anything long and thin is one kind of
part. It is a **CSV of points**, which says where the line runs, and a **2-D response** from
GHOST, which GRIM expands along it. Drop the two files together, or use
**+ Add part → Line expansion…**.

### The CSV

One row per point, in the order of the line, in the vehicle's units and the axes of the mesh:

```
line,x,y,z
door,3.864,6,1.035
door,2,6,3.464
door,2,16,3.464
door,3.864,16,1.035
door,3.864,6,1.035
seam,0,-20,-4
seam,0,10,-4
```

- `line` is a name for each line. Leave the column out if there is only one.
- A line that ends at its first point is a closed loop, as the door above.
- Between two points GRIM bends the line with the surface. A door needs its four corners and the
  first one again, no matter how round the body is. A curve within a flat panel, such as a round
  hatch, needs more: the straight pieces should stay within 1/100 of a wavelength of the curve.
- The outward direction comes from the surface: on round skin that of the round shape, not that of
  the flat triangle. Columns `nx, ny, nz` give it where the body has no mesh, and decide at a thin
  edge and on which side of a fin without thickness the line is.
- Other columns are left out. A file with three numbers per row needs no names.
- A line that is on the vehicle already with the same response is not added again, as it would
  count twice. Nor may two lines with the same response share a stretch: the build stops and says
  where. If two doors share an edge, draw it in one of them only.

Export the points from CAD, or save them from a spreadsheet as CSV. If the file is changed later,
the part says so and **Read it again** takes the new points. A saved vehicle keeps the points
themselves, so it can be built without the CSV.

### The 2-D response

Solve the skin across the gap twice on GHOST's 2-D page, with the gap and without it, with all other
settings the same. The first less the second is what the gap adds. Use that difference, made
in Plotting with **Coherent -**. Or choose the one with the gap: GRIM then asks for the
other, subtracts them, and saves the difference beside the first one as
`<with>_minus_<without>.grim`.

In the drawing without the gap, keep the two points where the gap's walls meet the skin. Both runs then
have the same panels on each side of it, and their errors cancel.

With **Mesh** on **Automatic**, what a narrow gap adds can be several dB off if it lies about 80 dB or
more below the return of the panel itself. Then solve both with **Fixed, not checked** and P3, as in
[GHOST's guide](../../tools/GHOST/RUN_PROFILES.md#the-mesh-in-the-gui).

The origin of the drawing runs along the line and sets the phase. Draw the outer face of the skin at
y = 0, the outside toward +y, and the middle of the gap at x = 0, or move the difference there with
**Phase Center…**, as for [a part with a copy at each point](#a-part-with-a-copy-at-each-point). Two
files that are still to be subtracted must be moved alike. If only one was moved, GRIM refuses them.

The solve covers every direction square to the line. The skin in it should reach a few
wavelengths to each side and look the same in both files, so that all but the gap cancels. All
lines of one part have the same gap. For edges that differ, add a part for each. What the
corners of a door return by themselves is left out.

A file straight from a solve holds the whole skin and not only the gap, so its line reads
far too strong. The window does not take it alone, also after Phase Center, Crop or Offset in Plotting,
and the build lists it among the things to check when it was chosen for a line in another way.

### On the surface or floating

GRIM measures how far each point is from the surface, and each line between its points, as soon as the CSV is
chosen. The window says "All 5 points are on the surface", or which point is off and by how
much, and later the part's page does so too. In the 3-D view a red dot marks each place that is off,
and "NOT ALL ON THE SURFACE" stands at the top left. The allowed
distance is the one of the build, 1 mm or less: at a high frequency a smaller distance matters.
The vehicle is not built while a part floats.

- **Move onto the surface** moves the points to the nearest places on it. It is offered
  up to 2% of the body's size.
- If the points would fit in other units, GRIM says so.
- "Between points 3 and 4 the line is … below the surface" means that the way between them is
  not clear, as on opposite sides of the body. Add a point there.

The points of a 3-D part are checked in the same way, and so are mirror images.

### Which side is which

The two sides of a gap often differ, so the 2-D drawing must lie across the line the right way
around. Seen from outside, and going from the start to the end, the drawing's right side is
on your right. The window and the part's page list it:

| Line | Start (in) | End (in) | Right side of drawing | Off the surface (in) |
| --- | --- | --- | --- | --- |
| door | 3.864, 6, 1.035 | back at the start | inside the loop | 0.01 |
| seam | 0, -20, -4 | 0, 10, -4 | −x | 0 |

In the 3-D view the selected part has an arrowhead at the end of each line and violet marks on the
drawing's right side. Check **Flip the 2-D drawing** if the drawing has left and right the other way
around. Writing the points in the other order does the same. Mirror images from
**Mirror** are not listed: they have their two sides mirrored too.

## Gaps all the way around

A line can't do a gap that goes around a round body, such as the joint of a nose cone: its response
is for a straight gap, and off broadside the parts of a ring add up differently. GHOST's round-body solution
holds the whole ring. Solve the whole body on the Body of Revolution page with the gap and without
it, at the angles of the vehicle's body.

Drop the two files together, or choose both under **+ Add part → 3-D part…**. GRIM
adds their difference as it is; there is nothing to place. The two files must hold the vehicle's
own round body, with the same size and origin. The build checks that the gap lies on the skin
of the body, and stops if the body's own GHOST file already has the gap. A single file that is the
difference already is added as a 3-D part, without these checks. Use the body's file as it was solved:
to have the vehicle about another origin, move the finished one with **Phase Center…**.

## Points and lines on both sides

Give the points or lines of one side, then check **Mirror** in the window or on the part's page,
and choose the axis. It depends on how the body lies in its mesh: x → −x goes from right to left
if the body points along y, y → −y if it points along x, and z → −z goes from top to bottom.
Each point or line gets its mirror image, and the list and the 3-D view show both. The response is
mirrored as well: a feature that opens forward and to the right opens forward and to the left on the
other side. A part that stays where it was solved is not mirrored: solve it with both sides.

Nothing counts twice. A feature on the plane between, such as x = 0, is its own mirror image and
stays one, and so does a hatch that is the same on both sides of it. Where the CSV already holds the
other side, nothing is added. A fin at x = 0 that the mesh has as a sheet without thickness has two
sides there: the image of what is on one side goes on the other.

- The body must be the same on both sides, with its middle at 0: a mirror image is checked like any
  other placement, so the build stops if it is off the skin.
- Leaving out a placement leaves out its mirror image too.
- A line that crosses the plane without being the same on both sides would lie over its own mirror
  image. The build stops and names it. Split it there.
- A feature less than 5 mm from the plane, but not on it, counts on each side. The build asks
  about it.
- If the CSV holds both sides, but a mirror image misses its partner by up to 10 mm, both
  count. The build asks about it. Uncheck **Mirror** if both sides are there.

### How a mirror image counts

The image of a line runs the other way with mirrored normals, so its 2-D cut is the mirror image
of the drawn one and the same coefficients apply. The image of a point has a
mirrored normal and roll reference, so its local y axis is the opposite of the
mirrored one: its VV and HH at local azimuth a are those of the feature at -a, and
its cross-pol there has the opposite sign. A test compares the added field with
the mirrored field of the originals, for a feature without a symmetry plane.

An image is left out where the CSV already has the same feature: a point within
1/10,000 of the largest coordinate, or a line that runs along it for its whole
length. Two polygons for the same curve may differ by the height of their
segments' arcs.

## Line features

[Line expansions](#line-expansions) tells how to add one from a CSV and a 2-D response.

The line response supplies coherent feature-minus-skin TE/TM coefficients. Its
expansion follows the points of the CSV; choosing a full-body or point response does
not make it a valid line response. Backend validation still checks compatibility.
A line response is solved for looks square to the line. For a look slanted along
the line, a gap returns less than that in TE, which is VV of the 2-D run, with the electric field
across the gap: it reads about 2.5 dB too strong at 30 degrees of slant and 12 dB at 60.
**Gap: correct slanted looks**, in the window that adds a line and on its page, reads TE
at frequency × cos(slant) instead. TM, which is HH of the 2-D run, stays as it is. For an empty
gap it is too weak by 2 dB at 30 degrees, 3.5 dB at 45 and 5 dB at 60. Most filled gaps come closer.

- Check it for gaps, empty or filled, up to a tenth of a wavelength wide (3 mm at 10 GHz) and a sixth of a
  wavelength deep, measured in the filling: 5 mm for air at 10 GHz, 2.7 mm for a resin of permittivity 3.4. TE is
  then typically within 1 dB up to 45 degrees of slant and 2 dB at 60, and in nine of ten cases within 3.5 and
  4.5 dB, compared with exact solutions of gaps 60 to 120 mm long.
- A gap twice as wide is off by 4 to 8 dB in TE at 60 degrees. No setting is right for TE of deeper gaps, which
  carry waves along their length. Expect 10 dB or more there, at levels 20 to 40 dB below those square to the line.
- Leave it off for coatings and raised parts. A line response of a coating that isn't magnetic is far too weak in
  TM at a slant, by 17 dB at 30 degrees for 1 mm of that resin at 10 GHz. This return is about 30 dB below the
  strongest one of the coating.
- A flat metal strip wider than about a wavelength reads too strong in TM at a slant, by 3 dB at 45 degrees and
  6 dB at 60, with or without the check box.
- The response file needs lower frequencies: half the look frequency covers slants
  to 60 degrees. The build warns when the file runs out. It says nothing of looks more than
  60 degrees off, which only matter for lines shorter than about a wavelength.
- It is off by default, because response files do not say whether a feature is a gap.
  The build warns when it would matter and estimates the error.

Under **Advanced**, **TM phase** and **TE phase** turn the response of a 2-D solver into
that of a 3-D one: 180° and 0° for GHOST. Enter 0° for both if the file was converted already.

A line adds to the looks above its own skin. Seen edge-on, such as a seam on a flat top in a cut at
elevation 0 or a gap around a straight tube seen from its end, it uses its response along the skin, at
0 or 180 degrees. As for a 3-D part, up to 0.25 degrees below its skin counts as edge-on. So solve the
whole range from 0 to 180 degrees. A look exactly along the line, such as nose-on for a seam that runs
straight along the body, gets nothing from it, as the 2-D response has no single value there.

A line response counts in full at every angle above the skin. Under **Advanced**,
**Fade toward edge-on** weakens it when it is seen less than that angle above the skin:
by 6 dB halfway and 20 dB at a fifth. It is 0, meaning none, unless you set it: exact
solutions of grooves keep their strength down to a few degrees, and a fade over 10 degrees
makes such grooves 10 to 18 dB too weak. The build says where it matters.

Between stored cut angles a line response is interpolated linearly too. Validation
makes the same check as for point responses, over the cut angles the lines use, and
warns above 5% of the peak with the step to aim for. Solve the feature at the 2-D
origin: an offset turns the phase faster with angle and needs a finer step. The
same limit applies, that steps far too coarse can look smooth in the samples.

## Managing the vehicle

- **Use** leaves a part out of the vehicle without removing it. **Choose which…**
  on a point or line part does the same for single placements.
- To move, add or remove copies or lines, change the CSV and save it. The part then says so, and
  **Read it again** takes the new points. A copy or line that was left out stays left out if it is
  still at its place. A part that was left out as a whole stays left out in any case.
- **Points CSV** on the page of a part that stays in place gives it a copy at each point.
- Double-click a part to choose its file.
- **Remove** takes the part out of the vehicle. Its files are kept.

Any change to a part or a setting clears the previous check. Hiding a part or moving it to a folder
does not.

### Folders

Folders sort a long list, such as `Fasteners` with `Size one` and `Size two` in it, and `Upper lines`.
They change nothing in the result.

- **+ Add part → Folder** makes one, in the selected folder if there is one. Type its name.
- Drag parts onto a folder, or right-click them and choose **Move to**. Ctrl and Shift select
  several parts. **Move to → New folder** puts them in a new one. Drop a part on the body, or
  choose **No folder**, to take it out.
- A folder can hold other folders. Drag one onto another, or right-click it for
  **New folder in it**.
- Click its arrow to close it, or double-click it. **Use** and the eye of a folder are those of
  all parts in it.
- A new part goes into the selected folder. Files that you drop on a folder go into that one.
- **Remove folder** keeps its parts.

## Building

**Build vehicle** checks the placements against the body, then writes two files:
`…_vehicle.grim` is the whole vehicle, and `…_parts.grim` is everything that was added to
the body. The first name can be changed under **Save as**.
Canceling keeps the existing file.

The vehicle itself is saved too, so that every result can be opened, changed and built again: in
the file that it has, or in a new one beside the result, such as `…_vehicle.assembly.json`. With
another name for the result, the vehicle of the first one stays as it was.

What the build has to say comes in two groups, both under **Checks and options**
and both saved with the result:

- **Things that can change the result**, such as an assumed azimuth direction or a
  response stored too coarsely. The bar at the bottom turns amber and counts them,
  and **Show me** opens the list. The result is saved all the same. Each message
  says what would settle it.
- **Notes for the record**, such as pieces of the mesh that GRIM turned outward. They
  need nothing from you and are under **Advanced**.

Only a very large build asks you to accept the list first.

**Checks and options** also has:

- a table of the placements that no angle sees, when there are any. Click a row to
  find it in the view;
- **Frequencies and angles**: an empty box uses everything in the body file. Enter
  stored values as a list (`1, 2, 3`) or as `start:stop:step` to use less. Nothing is
  interpolated;
- **Advanced**: **Check placements** without building, single points and lines to
  leave out, placement tolerances, and the result of every placement check.

This is an approximation assembled from independent responses. It does not add
a full-vehicle solver for mutual coupling, multiple scattering, diffraction, or
creeping waves.

## Results

The page opens after each build, with one frequency and elevation. Choose **All** in
either list to take them together: the table then counts every one of them, and the plot
shows their average at each azimuth. That takes a few seconds the first time.

- **Angles** sets what the table counts: all angles, 45 degrees either side of
  +x, +y, −x or −y of the mesh, or a range you type. A range may run through 0. The
  plot shades it, and names the four directions along its top.
- **The table** has the whole vehicle first, then its parts from the highest average
  to the lowest. Check a part to draw it, in the color it has in the parts list.
- **If removed** says how many dB the vehicle's average changes when that part is
  left out, and is what a build without it would give. Parts add up as waves and can
  cancel each other, so a plus sign is possible: the vehicle returns more without
  that part.
- **Show the change from the body alone** draws how much the added parts raise or
  lower the RCS at each angle.
- **Compare with a saved result** adds another vehicle's file to the plot and table. Files of the
  same name are listed with their folders.
- **Save table** writes the table to a CSV file, with the frequency, elevation,
  polarization and angles that it is about.
- Point at the plot to read every curve at one angle. Click it to see under
  [Interference](#interference) how the parts add up there.

Averages and medians are taken in m², then written in dBsm. With All, each stored
frequency and elevation counts the same. Only the angles in the result count, so a
narrow peak between two of them is missed, and a stretch without stored angles has no
weight. The body is listed at the angles the vehicle was built
at, also when its own file holds more. With all angles, a compared file that has every
angle of the vehicle counts at just those, and any other file counts wherever the
vehicle's angles reach. "none" means that the part returns nothing at
those angles, for example because the body hides it.

**The vehicle has changed since this build** stands above the plot while the vehicle, or one of its
files, is no longer as it was built, so that a new build could give another result.

## Interference

Parts add up as waves, so they can strengthen or cancel each other. This page shows it at
one angle: the one you click in the plot under **Results**, or at first the vehicle's peak.
**Azimuth** goes to another angle of the result. With All under Results, it is the frequency
and elevation where the vehicle returns the most at that angle.

- **Alone** is the RCS that the part has on its own.
- **Phase to the rest** says how its wave meets that of everything else: at 0 it adds
  fully, at ±180 it works against it.
- **If removed** says how many dB the vehicle changes at this angle without the part.
- **The arrows** are the waves, laid tip to tail: the length is the strength, and 20 dB
  less is a tenth of it. The thick one is the whole vehicle.

**Single points and lines** opens a table of every placement at this angle. There you can
try another strength or phase for one of them. It changes nothing in the vehicle.

## Saving and opening

A vehicle is one file, `NAME.assembly.json`, with its parts, settings and the places of their
files. Its points and lines are beside it, in `NAME.assembly.points.csv` and
`NAME.assembly.lines.csv`. [Build vehicle](#building) saves it, and so does **File → Save** at any
time. The title of the tab is its name. No two vehicles share these files. If one of them is deleted
while the vehicle is open, saving writes it again. If the points or lines were gone when the vehicle
was opened, GRIM says so and saves nothing.

- **Save as…** gives the vehicle a new name, such as to try another response and keep the first
  vehicle. The result then gets the same name, unless you chose one for it yourself.
- **Save copy with files…** keeps the vehicle with [everything it needs](#a-copy-with-all-files).
- **Recent** has the vehicles that you saved or opened last. Those that you left without saving
  are there too, with the name of the body and the time.
- **New** and **Open…** ask first when a saved vehicle has changes that are not saved.
- When a response or the mesh was changed since the vehicle was saved, GRIM says which one as it
  opens the vehicle.

GRIM opens the vehicles that the same version of the format saved. One from another version is
refused with a message, and the vehicle has to be put together again.

### A copy with all files

**File → Save copy with files…** makes a new folder with the vehicle and a copy of each of its files,
sorted as in the parts list:

```
rocket_vehicle files/
    rocket_vehicle.assembly.json     open this one, or drop it on the tab
    rocket_vehicle.grim              the result, with rocket_parts.grim
    Body/                            response and mesh
    Fasteners/Size one/              response and CSV of each part in this folder
    Upper lines/
    Parts/                           the parts that are in no folder
```

The copy needs none of the first files. It can be moved, zipped or handed on, and it opens with the
same folders. The result is in it only when it was built from the vehicle and its files as they are now.
A file that several parts use is there once, with the first of them, and one that is not found is named.

The vehicle that you work on stays the open one, with its own files.

### Files that were moved

**Save** and **Build vehicle** don't copy responses, meshes and your own CSVs, so a saved vehicle needs
them where they were. A folder that is moved or copied as a whole, with the vehicle in it, opens as
before.

When some are missing, **Find files…** appears beside the message. Choose the folder that they
are in now, or one above it. GRIM takes every missing file from there by its name, all at once,
first from the folder itself and then from the folders within it. If several of them have the same
name, GRIM says so, and you choose the right one in its part. A file that another part already uses is
taken only if it is the one that the vehicle was saved with. GRIM also says when a file is not the one
that the vehicle was saved with, and when a folder has too many files to look through.

### Without the window

A saved vehicle also runs without the GUI, with the same checks:

```powershell
python -m GRIM_Backend.assembly.headless validate vehicle.assembly.json
python -m GRIM_Backend.assembly.headless run vehicle.assembly.json
```

`x_vehicle.grim` and `x.grim` have the same parts file, `x_parts.grim`. The tab asks before it
replaces one. A run without the GUI stops when that file holds the parts of the other vehicle:
give the output another name.

## Scripts and response checks

A script can put a vehicle together from the same files as the tab:

```python
from GRIM_Backend.assembly.headless import Vehicle

vehicle = Vehicle("rocket.grim", "rocket.stl", units="inches")
vehicle.add_3d_part("fastener.grim", "fastener.csv")            # a copy at each point
vehicle.add_3d_part("inlet.grim")                               # stays where it was solved
vehicle.add_line("seam.grim", "seam.csv", mirror="x", correct_slant=True)
vehicle.build("rocket_vehicle.grim")
```

`add_3d_part(..., stand_up=True)` stands up a round part that GHOST solved lying on its side.
`folder="Fasteners"`, or `folder=("Fasteners", "Size one")` for one in another, puts a part or line in a
[folder](#folders) of the list.
`build` also writes `rocket_vehicle.assembly.json`, which the tab opens. `vehicle.values` holds the
other settings of the tab. [`build_headless.py`](../assembly/example/build_headless.py) is a complete script.

The Assembly tab and a run without the GUI both call
`GRIM_Backend/assembly/calculation/workflow.py`. `place_features.py` in the same folder is a thin
settings-based wrapper for unattended work. Units, fields, axes, and placement geometry are
checked. A stated phase, amplitude, time-sign, or polarization convention has to be compatible;
one that is not stated is assumed and recorded with the result. Only a very large workload has to
be accepted before it runs. The GUI uses the same placement, phase, expansion, and shadowing
implementation.

The 2-D `amplitude_version` is advisory during subtraction and line loading.
Operations record convention assumptions without inferring a field conversion.
Feature responses need no "delta" tag or declaration: any response with the
physical 2-D (line) or cavity-frame 3-D (point) convention, compatible units,
and grids is accepted. A file that Plotting's **Phase Center…** moved is used about its new
origin. For a moved body, the build says how far the mesh and the parts have to move, in the vehicle's
axes. Any other phase origin or normalization is still rejected.

`reconstruction.py` in the same folder compares a vehicle with independent full-wave results; its
`--help` describes the input format.
