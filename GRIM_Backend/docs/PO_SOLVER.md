# PO solver

The PO Solver tab computes the radar cross section of a whole body from its surface mesh, by
physical optics (PO). A small body takes seconds, a large one with many looks hours. The
result is an estimate: the table under [Accuracy](#accuracy) says how close it comes. Where the
computer has the memory for it, **Full wave** solves the whole body with all its waves instead, and
99 to 100% of the single looks come within 3 dB (see [Full wave](#full-wave)).

1. **Body**: choose the surface mesh, or drop its file anywhere on the tab. The list beside the
   name holds the meshes that you solved lately. The units are inches unless you choose others.
   Compare the size that the tab shows, because mesh files do not say their units.
   As **Method** choose **Full wave** if the tab says that it fits this computer. For a rocket or a
   missile at higher frequencies, choose **PO with GHOST's round body** (see
   [Round body with GHOST](#round-body-with-ghost)). Else leave it at **PO**.
2. **Material**: bare metal, one coating, or a material for each block of the mesh. You can drop a
   material file on a block.
3. **Radar looks**: enter the frequencies, azimuths and elevations, each as a list or a range.
   Dots around the shape show from where the radar looks, one for each azimuth at each elevation.
4. **Result**: a name is proposed from the mesh and its materials, such as `body_po_nose_ram` with the
   coating `ram` on the block `nose`, or `body_full_wave` in full wave. Type another one if
   you like. Results go beside the mesh, or to the folder that you choose with **Folder…**.
5. Press **Solve**. The run joins the list beside the shape, and its plot takes the place of the one
   before when it is done. You can press it while the tab still reads the mesh: the run starts once the
   mesh is read.

The tab starts with the entries of the last time.

To try it, take the files in [`GRIM_Backend/po/example`](../po/example/README.md): a rocket with a material
for each of its three blocks, for the tab and for a script.

### Runs

Each solve is a run with a file of its own. The name goes on by itself, such as to `body_po_2`,
so no result takes the place of an earlier one. A file that exists is replaced only when you
enter its name and say yes. If another program saves a file under that name while the run goes on,
that file is kept, and the result gets the next free name.

You can enter the next run while one goes on, for example the same body with a coating. Runs solve
one after another. **State** says how much of a run is done. Rest the pointer on it to read how long
it still takes. A run solves the files as they were
when you pressed **Solve**: if its mesh or a coating is saved anew while it waits, it is not
solved, and the list says **Failed**. Click it to see why.

The list tells the runs apart: **Material** names each coating with its blocks, such as `nose: ram`,
or alone if it covers the whole body. **Looks** has the frequencies and the elevations, and the
azimuths unless they are a full turn. It also says when the bounces are limited, GHOST solves the
round body, or the run is in full wave. Rest the pointer on a run, also on one that waits, to read all of it.

A run that is done is plotted alone. Click another one to plot that one alone, or go to it with the
arrow keys. Check others to plot them with it, up to five at a time. With several runs, each has its
own color, and the plot shows VV. Choose **VV and HH** above it to see both. A run that you check is
shown at a frequency and elevation that it was solved at. Those that were not solved there are left
out, and a line above the plot says so.

Turn the wheel over the plot to zoom in on what is under the pointer, and drag to move it. The zoom
stays when you plot another run or choose another frequency, so that you can compare them. Double-click
to see the whole plot again. The deepest nulls are below its lower end at first: zoom out, or drag the
plot up, to see them.

The run that you clicked last is marked, and the buttons are for that one. A click on a run that waits
or goes on only marks it, and the plot stays. Assembly gets a run only if the plot shows it: when the
marked run leaves the plot, the last one plotted is marked in its place.

A warning sign in the list means that there is something to check, such as a mesh that is too coarse
for the highest frequency. Rest the pointer on the run to read it, and to see what the run was solved
with.

| Button | What it does |
| --- | --- |
| **Open result…** | Adds saved results to the list. It stands below the entries. You can also drop their files on the tab |
| **Use these settings** | Enters what the marked run was solved with, to change it and solve again |
| **Remove** | Takes the marked run off the list. Its file stays |
| **Cancel** | Stands in the place of **Remove** while a run goes on or waits. No file is changed |
| **Use as the body in Assembly** | Gives Assembly the marked run's response, the mesh and its units, to add inlets, points and lines |
| **Show in Plotting** | Loads the runs that the plot shows as datasets, beside your measurements and other solvers, and plots the same there |

The list starts empty each time you open GRIM. The files stay, and **Open result…** brings them back.

Plotting draws several runs only as far as the samples of one of them go. With two runs over
different azimuths or bands, such as 2 to 6 GHz and 4 to 8 GHz, the tab says which one is cut short.
Show that one alone to see all of it.

When a result in the list is saved anew, such as by a second window of GRIM, the tab reads it again as
you come back, and says so.

When a result cannot be saved at the end, because another program holds the file, it is saved beside
it under a new name, and the tab says so.

### The plot and the shape

The plot shows the levels in dBsm along azimuth, elevation or frequency. Rest the pointer on it to
read them. An arrow at the shape above then shows from where the radar looks. The ring around the
shape shows the azimuths, and the dots the looks that are entered. Those behind the shape are
fainter. Looks whose dots would run into each other share one. Click in the plot to follow the
rays of that look with **Show bounces** (see [Bounces](#bounces)). The dots are gone meanwhile.
Drag the lines between the shape, the list of runs and the plot to give one of them more room.

The shape is the mesh of the entries. When you mark a run of another mesh, press **Use these
settings** to see its shape.

### Azimuth and elevation

They count in the axes of the mesh, as in SENTRi and other solvers that are run on the same mesh:

| Azimuth | 0° | 90° | 180° | 270° (-90°) |
| --- | --- | --- | --- | --- |
| Radar on the side of | +x | +y | -x | -y |

Elevation counts up from the horizon, SENTRi's theta down from +z. To compare the two in Plotting,
use **SENTRi El→GRIM** on the SENTRi file. GHOST's bodies of revolution count azimuth from the
nose instead: add 90 to theirs with **Shift** before you compare. Assembly uses the axes of
the mesh as well, so a result fits its mesh there without a turn.

The file holds VV, HH and VH with their phase,
and is an ordinary `.grim` response. It says that it was solved from a mesh, with which
materials.

## What it counts

It counts what the metal skin reflects, what bounces between its surfaces, such as wing
and fuselage, which parts of the body hide others, and sharp edges. An edge is where the
skin turns by more than 30 degrees, or by more than 10 where it does not go on turning
beside it. A rounding much smaller than the wavelength is an edge too, such as the front of a
thin fin or a small fillet, however finely it is meshed. A step, rib or gap lower than about a tenth of
the wavelength is none, whether its corners are drawn sharp or round.
Every bounce is followed until the ray leaves the body (see [Bounces](#bounces)).

These are left out, so the real return is higher where they matter:

- Grooves and gaps narrower than about a wavelength. Add those as line features in
  Assembly, which use their own 2-D solution.
- Waves that creep or travel along the skin. They matter for bodies shorter than about
  5 wavelengths, and near the nose and tail of slender, pointed ones, where they are most
  of the return: the real one can be 5 to 10 dB higher, and far higher where both ends are
  pointed. Do not judge the nose-on level of such a body by PO alone: solve it in
  [full wave](#full-wave), or if it is round, let [GHOST](#round-body-with-ghost) solve it. A coating
  that absorbs little holds such a wave too: nose-on looks came out 4 to 25 dB low.
- Anything without metal behind it, such as a radome that the radar looks through.

In [full wave](#full-wave) the waves along the skin and between its parts are in the result.

## Full wave

With **Full wave** GRIM solves the electric currents on the whole skin at once, each part of it with all
others. So the result has every wave that PO leaves out: those that run along the body and its fins, creep
around them, and go back and forth between them. There are no bounces to choose, and GHOST is not needed.

GRIM makes the triangles for it by itself, from the mesh that you have. They are even, fine enough for each
frequency, finer along sharp edges and at pointed tips, and keep the edges and the round shape. So your mesh
needs no certain size of triangles. It must only follow the shape, as for PO.

This is how many single looks above -40 dBsm were within 3 dB of a reference, for four vehicles of bare metal
with wings and fins, 84 to 100 in long, at every degree of azimuth from nose to tail and at elevations 0, 10,
20 and 30 degrees, VV and HH. The references are full-wave solutions with the same equations and much finer
triangles:

| Vehicle | PO, 1.5 GHz | Full wave, 1.5 GHz | PO, 3 GHz | Full wave, 3 GHz |
| --- | --- | --- | --- | --- |
| Rocket with four canards and four tail fins | 49% | 99.7% | 55% | 99.8% |
| Rocket with four wings and four tail fins | 43% | 99.8% | 45% | 99.6% |
| Cruise missile with one straight wing | 48% | 99.9% | 52% | 99.7% |
| Rocket with four tail fins | 43% | 100% | 49% | 98.9% |

The looks that were further off are all weaker than -22 dBsm. The average level within 30 degrees of the nose was
at most 0.3 dB off, and with PO up to 12 dB. A solver that is not part of GRIM and has triangles of its own, finer
at the edges too, was run for three of the vehicles: 99.8% of the looks were within 3 dB of it in full wave.

Coatings are solved as well, from the same material files: on the whole body, on a part of it or on its blocks.
This is how many looks above -40 dBsm were within 3 dB for the rocket with canards at 1 GHz, at every second
degree of azimuth and at elevations 0, 10 and 30 degrees. The reference is bempp-cl, an open-source full-wave
solver that is not part of GRIM:

| Coating | PO | Full wave |
| --- | --- | --- |
| 60 + 170j ohm all over | 36% | 98.3% |
| 113 + 151j ohm on the canards and fins | 43% | 99.3% |
| 188 + 113j ohm on the body, bare canards and fins | 43% | 99.6% |

The others were at least 28 dB below the highest look.

To save memory the triangles get coarser as the frequency rises, up to sides of 0.22 wavelengths. Bodies 84 to
100 in long have the coarsest ones from 2.1 to 2.8 GHz on, the example rocket from 3.5 GHz. With them about 99%
of the looks above -40 dBsm were within 3 dB, on two round bodies, bare and coated, at 3.5 to 6 GHz against GHOST.

Full wave has its price: twice the frequency, or a body twice as long, takes up to 16 times the memory and 64 times
the time. The tab tells both beside **Solve**, once it has made the triangles for the highest frequency. For
360 looks at one frequency, on four processor cores:

| Body | 1 GHz | 2 GHz | 3 GHz | 4 GHz | 6 GHz | 8 GHz |
| --- | --- | --- | --- | --- | --- | --- |
| The example rocket, 60 in long | 5 seconds, 0.9 GB | 25 seconds, 2.1 GB | 30 seconds, 2.3 GB | 45 seconds, 3.1 GB | 4 minutes, 11 GB | 12 minutes, 26 GB |
| A rocket with wings and fins, 100 in long | 20 seconds, 1.9 GB | 30 seconds, 2.3 GB | 2.5 minutes, 7 GB | 7 minutes, 15 GB | 45 minutes, 60 GB | 4 hours, 190 GB |

These are bare. A body that is coated all over takes four times the memory and up to eight times the time, and
one that is coated on half of its skin about twice the memory and three times the time.

If a frequency needs more memory than is free, the tab says up to which one it fits. A few hundred more looks
take hardly any time, but thousands do: with 14,400 looks the example rocket took 32 seconds instead of 5 at
1 GHz, and about 2 minutes instead of 25 seconds at 2 GHz. Each frequency is solved by itself, so 20
frequencies take 20 times as long as one. The run is a process of its own: **Cancel** ends it at once, and
GRIM goes on if it runs out of memory.

A coating has the same impedance at every angle, as in PO. If it absorbs next to nothing and its reactance is
negative or large, such as 5 - 150j or 5 + 400j ohm, the result is less sure on a body with sharp edges: on two
disks one of five or six looks was more than 3 dB off with the first, and up to one of 16 with the second.

It needs a closed mesh. Solids may lie apart from each other, but not touch, nearly touch or
run into each other, because current flows from one to the other there: join them to one solid in CAD. If a mesh
cannot be solved, **Full wave** is gray in the list, and its tooltip says why.

## Round body with GHOST

PO reads the nose and the tail of a rocket too low, because it leaves out the waves that run along the
body. GHOST's solver for bodies of revolution has them, but it cannot solve fins. With **PO with
GHOST's round body** each does its part, in one run:

1. GRIM finds the round body in your mesh, between the fins, and outlines it in the view. No other
   file is needed.
2. PO solves the whole mesh, then the round body alone. The difference is what the fins add.
3. GHOST solves the round body, and the fins are added to it, with their phase.

Up to 4 GHz mesh by the row of your highest frequency in [the table](#how-fine-the-mesh-has-to-be), as for PO. For
6 GHz take the row for 10 GHz, and for 10 GHz the row for 18 GHz. On a plain round body 99% or more of the looks above
-40 dBsm are within 3 dB then. By their own rows it is about 98% at 6 and 10 GHz.

It can be chosen when most of the skin lies around one straight axis, in any direction. Materials
must go all the way around the body, such as a coated nose on a metal tube. Fins can have any.

The body can be made of several solids, as in a CAD assembly: a nose whose shoulder sits in the bored tube,
or a tube between two caps. They must touch, go into each other, or lie within 0.2% of the body's length
of each other, about 0.25 in on 10 ft. If they lie farther apart, the method is gray in the list, and its tooltip
says how long the longest of them is, or that a part inside or around it lies apart. A sleeve or a layer
around the tube is part of the body, and a ring wing on struts stays with PO, as fins do.

This is how far the average level of a rocket with four fins, 119 in long and of bare metal, was off
from a full-wave solution that is not part of GRIM, VV / HH, over elevations from 0 to 30 degrees:

| Looks | PO, 1 GHz | With GHOST, 1 GHz | PO, 1.5 GHz | With GHOST, 1.5 GHz |
| --- | --- | --- | --- | --- |
| Within 30 degrees of the nose | -7.1 / -7.0 dB | +2.5 / +2.1 dB | -8.0 / -6.4 dB | +0.2 / +1.1 dB |
| Within 30 degrees of the tail | -5.7 / -6.8 dB | 0.0 / -1.1 dB | -4.2 / -3.9 dB | +0.5 / +0.8 dB |

Single looks near the nose are still about 5 dB off, because waves on the fins, and between fins and
body, are left out. Between 30 and 75 degrees from the nose it does not help. It is meant for rockets
and missiles: on a small aircraft, whose wings make most of the return, the average near the nose got
1 to 2 dB worse.

The run takes about twice as long as PO alone, plus GHOST's time for each frequency: for this rocket
about 2 seconds at 1 GHz, 9 seconds at 4 GHz and 1.5 minutes at 10 GHz on four processor cores. The tab
counts both in.

To isolate a feature that goes all the way around, such as a ring gap, use GHOST itself: solve the
outline with and without the gap. Drop the two results on the Assembly tab, and it adds their
difference to the body.

## The mesh

It can be an STL file, a facet file (`.facet`, `.fac`) or an Exodus file (`.exo`, `.e`, `.g`,
`.gen`). It is solved as it is drawn, in its own axes, with +z up. Assembly uses the same axes. Only a gap
that goes all the way around needs a certain one there: the axis of the round body must lie along y.

It must be the whole outer skin, closed, and [fine enough](#how-fine-the-mesh-has-to-be) that flat triangles
follow the curved skin. The tab says up to which frequency it is, and whether it has holes. A fin without
thickness needs both of its sides drawn.
Solids that stand on each other or are mirrored halves may share a face: what lies inside
the body is left out, and the joint between them is no edge. Their meshes need not match there,
but they must lie within 0.1% of the body's length of each other, about 0.12 in on 10 ft. Join parts
that overlap in a flat outer face into one solid before the export: skin that lies in one plane
twice counts twice, up to 6 dB for that face.

Draw thin front edges and fillets with their rounding, in three steps or more: they need no coarse
mesh, and no sharp edge in place of the rounding. The solver takes a rounding for an edge, in any
number of steps, up to a radius of about a third of the wavelength: 3.5 in at 1 GHz, 1.2 in at 3 GHz
and 0.35 in at 10 GHz. If a fin also has a bevel of 10 to 30 degrees, use more steps than 360
divided by that angle, such as 26 for 14 degrees: with fewer, the solver can miss the edge where the
bevel starts. Triangles beside a small fillet should not be so wide around a body that their flat
faces cut deeper into it than a quarter of one step of the fillet. On the rear rim of a body, a fillet
with a radius of 0.13 to 0.4 wavelengths, 0.5 to 1.6 in at 3 GHz, is several dB off near the nose.
There, let [GHOST](#round-body-with-ghost) solve the round body.

Pieces that are drawn inside out, such as a mirrored wing in a CAD export, are turned the right
way. Only a mesh with holes cannot tell which side is out. For such a mesh **Show normals** and **Flip
mesh normals** appear. The first one shows in the view which way the normals point: a side that they
point away from is blue, with arrows, and its back is red. The body should be blue all around. If it is
red, flip it.

## Material

Each line reads **name: material**. A mesh without blocks has one, **Whole body**. A mesh with two
blocks or more has one for each block. Choose the material beside the name: **Metal (PEC)**, or
**Material file…** for a coating. A file that you chose for one block is offered for the others.
The first files are looked for beside the mesh, the next ones where the last one was.
Click a name to outline that block in the view, or click the block to find its line. Rest the
pointer on a name to see its share of the skin.

**All blocks**, above the lines, gives every block the same material at once. It reads **Mixed** while
they have different ones.

You can also drop a material file on a line, or on the block itself in the view. While you drag it, the
block that would take it is outlined. Drop it on **All blocks** to coat the whole body.

The view shows each material in its own color, so blocks of the same material look the same. A
material keeps its color when you change the others. Click the colored square to pick another one,
which the tab remembers. The eye at the end of a line hides that block in the view, for a look inside
a duct or behind a wing. It is still solved.

When you export the mesh again under the same name, the tab notices it as you come back. Each block
keeps the material that you gave its name. If the blocks have changed, the tab asks you to check the
materials before it solves. Two blocks may not hold the same surface with different materials: take
it out of one of them.

A material file holds the surface impedance of a coating on metal, the nominal IBC file that
FREDDY exports for a material stack. GHOST reads the same file. The mesh is the outer side of the
coating, not the metal under it. The file must cover the frequencies that you solve. The same
impedance counts at every angle, as in GHOST; FREDDY's **Check GHOST coating approximation** says
how much that changes your stack. GRIM draws straight lines between the rows of the file, so export them
0.25 GHz apart or closer: most coatings are then within 0.5 dB. Rows 1 GHz apart can be off by 5 dB and more.

### Coat only a part of a mesh without blocks

To coat a part of the body, such as the nose or the leading edges:

1. Split the skin along the border of that part in CAD.
2. Export the body's mesh.
3. Export the coated skin alone as a second mesh, in the same units and at the same place. If
   several places have the coating, put them all into this one file.
4. Press **Coat only a part…**, choose the second mesh, and choose the material of its line.

The line **Rest of the body** stays bare metal. The tab says how much of the skin the part covers,
so that a wrong file shows at once. It also warns when a piece of the part does not lie on the
skin, and when the border crosses triangles of the body's mesh: only whole triangles are
coated, so step 1 matters most on large flat faces. The part's mesh may be coarser than the
body's, and which way it is drawn does not matter. When you export the part again under the
same name, the tab notices it as you come back. **Whole body** goes back to one material.

### How fine the mesh has to be

Go by the highest frequency of the run. One mesh, with its blocks, then serves every lower frequency too. The
size is how long the sides of a triangle get on flat skin, and the angle is how far a triangle may lean from the
round skin that it stands for. Blocks change nothing here.

| Highest frequency | Size | Angle | Smallest size | Edges around a rim up to 10 in across | Triangles, finned rocket 96 in long |
| --- | --- | --- | --- | --- | --- |
| 1 GHz | 1.25 in | 8° | 0.3 in | 23 | 7,450 |
| 2 GHz | 0.9 in | 5.5° | 0.2 in | 33 | 14,754 |
| 3 GHz | 0.8 in | 4.5° | 0.2 in | 40 | 20,932 |
| 4 GHz | 0.7 in | 4° | 0.2 in | 45 | 25,916 |
| 6 GHz | 0.5 in | 3° | 0.15 in | 60 | 44,836 |
| 10 GHz | 0.45 in | 2.5° | 0.1 in | 72 | 66,336 |
| 18 GHz | 0.3 in | 1.75° | 0.07 in | 103 | 135,582 |

![The rear of a finned rocket, meshed by the table for 1, 3 and 10 GHz, and beside each the same with sides of 1/12 wavelength](images/mesh_by_frequency.png)

Without a smallest size a mesher makes tens of thousands of needless triangles along thin rounded edges. Where the
body has smaller roundings than the table expects, take less: the radius of a rounded fin edge, or half the radius
of a fillet, so that each gets its three steps.

Beside the units the tab shows the size of the mesh and up to which frequency it is fine enough, such as "good to
7.3 GHz". A mesh made by the table reads its row or more. If yours reads less than the frequency that it is for,
halve the smallest size, and if that doesn't help, take the next row.

A much finer mesh costs time and gains next to nothing. Sides of 1/12 wavelength work too, but at 10 GHz they make
556,668 triangles instead of 66,336, and reading those takes 49 s.

### Export from Coreform Cubit

1. Imprint and merge the geometry, so that the mesh has no gaps where blocks meet, and mesh
   the outer surfaces with triangles or quads. For triangles that are
   [fine enough](#how-fine-the-mesh-has-to-be) for 10 GHz: `surface all size 0.45`, then
   `surface all scheme trimesh geometry approximation angle 2.5 minimum size 0.1`, then `mesh surface all`.
2. Put the outer surfaces of each material into a block of their own, and name the block:
   `block 1 add surface 1 to 6`, then `block 1 name "nose"`. Once there is a block, Cubit
   exports only what is in one, so every outer surface needs a block. Keep the element types
   that Cubit chooses. With the types `TRI` and `QUAD` it writes a flat mesh without heights.
3. Give the command `export mesh "body.exo" overwrite`. GRIM reads both forms that Cubit writes,
   classic and HDF5. HDF5 needs the Python package `h5py`, which **Setup_GRIM.bat** installs: run
   it once more if your GRIM was set up before.
4. Check the units in GRIM. The file does not hold them.

Cubit writes a block that has both triangles and quads as two blocks. Give both the same
material.

Blocks of solid elements work as well: their outer sides are the skin. A surface block on a
solid gives that skin its material, and surfaces between two solids do not count. The solver
does not look inside a solid: a block of radome or foam is metal behind its impedance too. Side
sets, node sets and results in the file are not read. The facet files that Cubit exports hold no
blocks. A facet file of the kind that starts with a title and lists a material number for each
facet does, and its material numbers become the blocks.

## Radar looks

Enter each quantity as on the GHOST tab. **List** takes values, separated by commas or spaces.
**Range** takes a start, a stop and a step. The stop is always solved, also when the step does not
divide the range. Azimuths from 0 to 360 are a full turn: 360 is the same look as 0 and is solved
once.

The tab reads the mesh while you fill in the rest, and says how long the run takes. It tries some
looks on your computer for this, level and from above, with and without a coating. Its time is
usually good to about a third. With hundreds of frequencies a run can take twice as long as told.
Following the bounces takes most of it. Wings that are drawn as long thin triangles from root to
tip take 5 to 16 times as long as the same skin in short triangles. While a run goes on, the time
for a new mesh is told only after it.

The tab does not check the azimuth steps. A body has peaks as narrow as about
8.6 / (width in meters × frequency in GHz) degrees, where the width is the longest distance across it
seen from above. Wider steps can miss peaks, and averages over azimuth can then read several dB too
high or too low.

## Bounces

The radar's rays bounce from surface to surface before they leave. The solver follows each until it
does. How often they bounce depends on the shape: once on a box, two or three times between wing
and fuselage, often a dozen times or more in a deep duct. This is **Automatic**, and is right for
nearly every body.

To see it, check **Show bounces** below the shape and enter from where the radar looks. The body turns
transparent, and each ray changes its color with every bounce. The line below says how many of the
rays bounce more than once, and how often at most. **Rays with** draws only those that bounce at
least as often as you choose. Up to 60 rays are drawn. The percentages come from about 4,000 that
are sent, and count those that hit the body.

To solve with fewer bounces, open **Advanced** and choose a number. What the rays do after that many
bounces is left out: it is dashed in the view. With two bounces or more, the result also says how much
it is, as a share of what the radar lights. Choose a number for two reasons:

- To find out where a return comes from. Solve once with one bounce and once with automatic, and
  check both in the list: where the two differ, corners and ducts make the return.
- To save time. One bounce takes about a third of the time or less. Two or more hardly save any,
  except in a deep duct.

A ray that is still inside after 50 bounces is given up. In ducts of up to 5 widths deep that was
less than 0.3% of what the radar lights.

## Accuracy

[How the PO solver calculates](PO_SOLVER_METHOD.md) has the formulas and the comparisons behind these
numbers. They are those of PO, and the ones in full wave stand [there](#full-wave). Against exact solutions
of bare metal bodies the average level differs by:

| Look | Average difference |
| --- | --- |
| Round body: side and flat tail | Up to about 0.5 dB |
| Round body: between nose and side | Up to about 1.5 dB |
| Round body: between side and tail | Up to about 2.5 dB |
| Round body: within 30 degrees of a conical nose | Up to about 3 dB |
| Round body: within 30 degrees of a pointed, curved nose | 2 to 10 dB too low |
| The same, body pointed at both ends | Up to 30 dB too low |
| Into a corner, such as wing and fuselage | Up to about 4 dB |
| Into a hollow tail, 2 to 4 wavelengths wide and about as deep | Up to about 5 dB |
| Into a round duct, 1.8 to 4 wavelengths wide, 2.5 to 5 times as deep | Up to about 3 dB over all looks into it, up to about 11 dB over 15 degrees |
| Into a round duct, 6 to 10 wavelengths wide, 2.5 to 5 times as deep | Up to about 3 dB over all looks into it, up to about 8 dB over 15 degrees |
| Into a narrower rectangular duct, 1.2 to 1.5 wavelengths wide, 2.5 to 3.5 times as deep | Up to about 5 dB over all looks into it, up to about 10 dB over 20 to 30 degrees |

Single looks differ more, above all in the dips between peaks. The cross-polarized
return (VH, HV) of a small aircraft shape came out 5 to 15 dB low, so do not rely on it.
On a mesh whose triangles stand in rows, such as a globe made of rings, the average over one turn
in azimuth can be off by up to about 2.5 dB near the highest frequency that the tab names for the
mesh, and by less than 1 dB below a third of it.

Against exact solutions of coated round bodies the average level differs by up to about 1 dB
at every look, corners included, and by up to about 4 dB into a hollow tail. Near the nose
and tail of pointed bodies it came out up to 11 dB too low, as for bare metal. A real absorber
layer 1.6 mm thick on a body 12 cm wide also came out within 1 dB, and one 6 mm thick within
about 3 dB. Bare metal would have read 4 to 21 dB too high. Round bodies with a coating on a
part only came out within about 1 dB, and within 30 degrees of the nose within about 4 dB. With
two or three coatings on one body the differences were the same.

A pointed nose that is coated, with bare metal behind it, reads **too high** within 10 degrees
of nose-on: by up to 11 dB in VV on long wedges, while HH was within 1.4 dB. The radar wave
runs along the coating before it meets the bare rest and gets weaker on the way, which the
solver leaves out.
