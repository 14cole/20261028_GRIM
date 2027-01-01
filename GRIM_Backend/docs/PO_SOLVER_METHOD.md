# How the PO solver calculates

The [guide of the PO Solver tab](PO_SOLVER.md) says how to use it. This page has the formulas behind it
and the comparisons that its limits come from. The code is in `GRIM_Backend/po/calculation`, and
reads its meshes with `GRIM_Backend/geometry`.

## Bare metal

`mesh_estimate.estimate_body_from_mesh` writes a body response from a surface mesh by
physical optics with shadowing, plus the fringe field of sharp outer edges and what bounces
from surface to surface. With `d` the
look direction, `N` the outward area vector of a triangle and `<>` the mean over it, the
skin returns, in GHOST's amplitude convention,

```text
F_vv = F_hh = -j*k/(2*pi) * sum over lit triangles of (N.d) * <exp(2j*k*d.r)>
```

The mean is evaluated in closed form, so flat faces need no refining. An edge is sharp
where the outward skin turns by more than `SHARP_EDGE_DEG` = 30 degrees. A turn of more than
`CREASE_DEG` = 10 degrees is one too, unless the skin goes on turning: at another side of the
flat patch beside it, by a quarter as much or more about the same direction. Sides that
follow each other around a patch without a corner count as one. With `t` its unit
direction, `b` the angle between `t` and `d`, and `n*pi` the open angle outside the wedge,

```text
F_vv += 1/(2*pi) * integral [f*(t.v)^2 - g*(t.h)^2] / sin(b)^2 * exp(2j*k*d.r) dl
F_hh += the same with v and h exchanged
F_vh += 1/(2*pi) * integral (f + g)*(t.v)*(t.h) / sin(b)^2 * exp(2j*k*d.r) dl
```

`f` and `g` are Ufimtsev's backscatter coefficients: the diffraction of the wedge for the
field along and across the edge, less what physical optics holds of it for each lit face.
At the shadow edge of a face both parts are infinite and their difference is finite, so the
look is moved by 2e-5 rad there. The angle across the edge is the one in the plane square
to it, which is exact for an infinite wedge. A look that runs along a face to the edge at its
far end meets half the wave there: the limit of the coefficients from the lit side of the face
holds the wave and its image in the skin, which are one at grazing. Such an edge counts half, so
that a look from the very nose of a cylinder or a box is like the looks beside it. It fades in from
none to all within `_ALONG_A_FACE` = 1e-4 rad to either side of the face. In the plane of a wing, both faces
beside its front edge are equally near to the look, and a body or a pod may hide the edge over one of them only.
Each of them counts half there, as in the mean of a look from just above the plane and one from just below.

A flat triangle leans from the round skin that it stands for. At the rear rim of a tube, in a mesh of
irregular triangles, they lean away from the nose, by 1 to 2 degrees with 36 sides. A corner off the
rim lies on the skin, and the middle of a straight edge lies under it, by `c L^2 / 8` for an edge of
length `L` on a skin that bends by `c` rad per meter along it. How the rim turns from one edge to the
next gives `c`. This holds for a row of edges that bends by more than `_ROUNDING_DEG` = 18 degrees in all.
The faces of a fin and the panels of a twisted or a bent wing bend by less, and count as flat. A tube or a
wing is straight in one direction, and a rim that is cut at a slant crosses it at an angle. How the
direction of the skin turns along the rim tells that angle. Together they give the lean of each triangle.
For ends cut at 0 to 45 degrees, the direction is then off by 0.1 degrees (root mean square) with 36 sides
and by 0.01 degrees with 72. With 24 sides it is 0.9 degrees, because here and there two leaning triangles
meet at more than 10 degrees, which counts as an edge and breaks the row along the rim. A triangle with
another one in its plane beside it lies in the skin, as in the strips of a tube or a wing, and does not
lean. The edge takes the direction of the skin, fades in within a third of the lean, and is not hidden by
the skin ahead that rises over its middle.

A rounding much smaller than the wavelength is an edge to the radar as well: the front of a thin fin, the lip
of a duct, a fillet. Physical optics misses it when it is meshed finely, because no two triangles of it
meet at an angle. `small_roundings.py` finds it in any number of steps. Each bend of such a rounding gets
its share of one edge: the one that joins the skin 0.1 wavelengths before the bend with the skin as far
behind it, measured along the skin and square to the rounding (`JOINED` = 0.2 for both sides). The
faces of that edge have the directions of the skin at these two places. It lies in the middle of the bends
between them, out at the tip of the rounding. Its strength is the angle of the bend over that of all bends
between the two places. So a rounding shorter than that is one edge in all. Along a larger one, edges with
less bend each follow each other. They count in full up to a radius of 0.3 wavelengths, and not at all from
0.5 on, where physical optics is enough. The radius comes from the turns of all triangle sides around a bend.
In a rounding of few steps, bends of up to 70 degrees that are edges by themselves are joined the same way.
Edges are found for wavelengths that lie a factor of `sqrt(2)` apart, and those between share them. A
frequency gives the same edges alone as in a run, and nothing jumps where the rule begins or ends.

What counts as such a rounding:

- It ends in flat skin on both sides. Within 8 radii there is a stretch, one radius long, that bends by
  less than a tenth of what the rounding does over that length, and it counts in part up to a quarter. The
  skin of a tube and the tip of a nose go on bending, and have no such edge. Neither has a ball.
  Near the end of a swept wing, the way across its front runs off the wing before that. The rounding is
  then taken for what it is a little further along.
- It bends outward, by more than 12 degrees in all, and counts in full from 24 degrees on. A fillet at the root
  of a fin has no edge. Less is what the uneven triangles of a mesh do.
- It does not cross the border of a coating. Under one, it gets the edge of the coated skin.
- A bend of more than 70 degrees, as at a square-cut end, stays an edge of its own, but for low steps.

A triangle side longer than 1/80 of the body is judged in pieces of at most that length. So a post, a pylon or a
pocket beside a long edge takes strength only from the pieces that it stands beside, and an edge drawn as one side
gives the same as one with many corners along it. All other pieces count as the middle of the side does, or the
nearest piece to the middle that nothing stands beside and that no other solid covers, as a fuselage does with
a wing drawn in one piece from tip to tip.

A step, a rib or a gap much lower than the wavelength is no edge, whether its corners are drawn sharp or
round: behind it the skin goes on as before. So an inward bend takes its angle from the outward ones within
0.1 wavelengths of it along the skin, from each in proportion to its own. This counts where the skin bends
back by more than 12 degrees in all, in full from 24 degrees on, and runs along the edge there, as the body
at the root of a swept fin does not. Such a step hides no edge either: the ray to the radar starts as much
higher as the steps are that make up a length of a wavelength or more.

Beside a rounding, the direction of a wall is that of the way along it, from the last bend of the rounding to
where the joined skin ends. A single triangle there can lean from the wall by several degrees.
Pieces of edge that lie within about 1/24 wavelength and have nearly the same faces are taken as one. Those that
reach a wall are kept apart from those that end within the rounding: the mean of both would lean from the wall
by a few tenths of a degree, and a look along the wall would miss the edge.
Whether another part hides the edge, a ray tells as for a drawn one. It starts above all of the skin that the
edge joins, and above what the triangles beside it bulge, or irregular ones would hide a rim from a look along
the body.

Average level less that of GHOST's 2-D solver, for the half-round front of a long fin 12 in deep, bare metal,
0 to 60 degrees off its plane, with the field along the edge (HH), and share of looks within 3 dB. The rounding
has 3 to 48 steps:

| Radius, wavelengths | Without the rule, 6 to 48 steps | With it, 3 to 48 steps |
| --- | --- | --- |
| 0.02 | -9.9 dB, 0% | -0.6 to -0.4 dB, 100% |
| 0.06 | -5.8 dB, 0% | -0.7 to -0.3 dB, 100% |
| 0.12 | -2.6 dB, 68 to 77% | -0.7 to -0.5 dB, 100% |
| 0.2 | -0.8 dB, 100% | -0.6 to +0.5 dB, 100% |
| 0.3 | -0.2 to -0.1 dB, 100% | -0.3 to +0.2 dB, 100% |

With the field across the edge (VV) the wave that runs over the fin to its rear and back matters more, and
the rule does not help: the average is -3.5 to +4.0 dB off, and -1.6 to +2.5 dB without it. A bar or a strip
that is small in both directions, with all of its sides rounded, reads in VV as if it was drawn sharp, which is
too high: a bar of 0.15 by 0.10 wavelengths by 6 dB instead of 1 without the rule, a strip of 0.3 by 0.03 by up
to 14 dB instead of 2. Exactly in the plane of a wing, VV depends on the mesh, by 11 dB on average between two
meshes of one wing. From 1 degree off the plane on it does not.

If the coated block of a front ends where the rounding does, the creases there are the border of the coating and
no edges. HH is then 10 to 18 dB too low for 300 ohm on a metal plate at 3 GHz. If the block goes on for a tenth
of a wavelength past the rounding, HH is within 1.1 dB in any number of steps.

The same for a fillet on the rear rim of a body 96 in long and 8 in wide, against `solve_monostatic_rcs_bor`,
0 to 3 degrees from the nose, PO alone, HH / VV:

| Radius, wavelengths | Without the rule | With it |
| --- | --- | --- |
| 0.01 to 0.03 | -31 to -28 dB | -2.7 to -1.1 dB |
| 0.06 | -28 to -27 dB | -1.5 to +0.2 dB |
| 0.13 | -26 to -16 dB | -0.6 to +4.3 dB |
| 0.19 | -24 to -11 dB | +3.1 to +9.4 dB |
| 0.25 | -29 to -26 dB | -7.8 to +0.5 dB |
| 0.38 | -27 to -26 dB | -27 to -17 dB |

The number of steps matters little: from 0.03 to 0.17 wavelengths and up to 3 degrees from the nose, 5 to 48
steps agree within 1.5 dB at every frequency tried, and within 0.5 dB on average.

Between about 0.13 and 0.4 wavelengths a fillet there is neither an edge nor smooth, and physical optics is
several dB off with the rule or without. At 0.38 wavelengths the rule makes VV worse from 10 to 30 degrees from
the nose at elevation 0, -15 to -10 dB instead of -9 to -7 dB. With the round body solved by GHOST, the rim is
right at every radius.

A mesh can be too rough for the rule. Where the flat faces of irregular triangles cut more than about a quarter
of one step of the fillet into the curve of the body, the bends of the fillet drown in those of the mesh, and the
rim stays up to 8 dB too low, as without the rule. For a fillet of 1 mm on a tube 10 cm wide this is so with fewer
than 40 triangles around in 3 steps, 60 in 6 and 100 in 12. With more of them, regular and irregular meshes agree
within about 1 dB straight from the front at 1 to 6 GHz.

A crease of 10 to 30 degrees at the other end of a flat side that touches a rounding in few steps is taken for a
part of that rounding, and is then no edge. This is so when the half-round front of a fin has up to 360 / angle
steps, 25 for 14 degrees. For a swept fin 0.25 in thick with a bevel of 14 degrees at its rear, VV near the nose
then differs by up to 14 dB at 3 GHz from that of a finer mesh. With a bevel of 32 degrees, 3 to 48 steps agree
within 0.6 dB in both polarizations, wherever the fin returns more than -40 dBsm.

In a CAD assembly the end faces of the solids are drawn as well, and the rim of each is a sharp edge of
its solid, though the skin outside goes on from one solid to the next. `joints.py` treats the edges there as one
solid has them:

- An edge does not count where another solid covers one of its two faces right beside it, which means that it
  lies against that face within 0.001 of the body size, or holds it inside. If the skin of the other solid
  turns away there by enough for an edge, or has another coating, that is the edge. So a corner stays one where
  the end of a nose cone or a boat tail goes into the tube. Where both solids have the edge, each has half of it.
- Where the other solid covers the face only from more than 0.00025 of the body size farther in on, however thin
  it is there, the edge is that of a step. It does not count if the step is lower than 0.1 wavelengths, as in one
  solid, even if the skin behind it leans out over it like a flare behind the end of a tube.
- Two solids can make a small step at a corner together, such as a motor case that stands a little out of the
  tube. If the step is lower than 0.1 wavelengths and narrower too, its two edges are one between the two outer
  faces, as in one solid.
- Solids whose rims have the same corners are told apart by the angles of their triangles: going around a side
  where more than two meet, one leads into a solid, and the next one out of it.

Average level of a rocket body of two solids (length 1.6 m, width 0.2 m) less that of the same body in one, with
the edge at the joint and without it, for a nose with a shoulder in a bored tube, 0 to 30 degrees from the nose
at elevation 0, HH / VV:

| Frequency | With it | Without it | Looks within 3 dB with it, 0 to 180 degrees | Without it |
| --- | --- | --- | --- | --- |
| 1.5 GHz | +3.0 / +3.4 dB | 0.0 / 0.0 dB | 76% | 100% |
| 3 GHz | +3.2 / +4.2 dB | 0.0 / 0.0 dB | 73% | 100% |
| 6 GHz | +3.4 / +4.6 dB | 0.0 / 0.0 dB | 74% | 100% |

At a step up where one solid is wider than the next, the ring that shows is a part of a larger face, and the
rest of it is hidden. A piece of that face is seen or hidden as one. For a ring 3 mm high at 6 GHz the average
near the nose is then up to 2.5 dB too low.

Reflections are followed until the ray leaves the body, or up to a number that the user
chooses. What is still inside after `MAX_BOUNCES` = 50 is given up. The result holds a
warning when more than 1% of the lit cross-section would go on to another reflection at some
look. Every lit piece of the skin sends on a tube of rays: its middle ray, two sides, and
how the ray turns along them, which the curvature of the skin sets. Curvature comes from
normals averaged at each vertex, except across sharp edges. A metal surface turns the field
into `E_r = 2*(n.E)*n - E`. Where the tube lands, with cross-section `A`, on a face with
outward normal `N` that the radar sees, the current it excites adds, for each receive
polarization `p` and path length `s`,

```text
F_p += -j*k/(2*pi) * a/2 * [(u.p)*(N.E) - (u.N)*(E.p)] * <exp(j*k*(d.r - s))> * j^m
a    = sqrt(A0*A) / |u.N|
```

with `u` the direction of travel and `A0` the cross-section at the start, so that a tube
that spreads carries a weaker field, and `m` the number of foci passed. The mean over the
footprint is the closed form above. VH and HV, which physical optics gives unequal values,
are averaged. Pieces are to be at most 1/40 of the body size, and 1/160 where another surface
rises from the piece or cuts through it. On a body with much skin they are larger, because at most
about 40,000 are aimed at. A tube is split into four, up to three times, while its phase bends by more
than 2 rad across the footprint, or the slope at which it lands varies by more than half. The parts count
only for the frequencies that need them, so each one gives the same alone as in a run with others. The
frequencies between two powers of 2 of the wavenumber, such as from 3.05 to 6.1 GHz, are split together, some of
them at down to 1 rad. They share their tubes, and a run with many of them takes little longer. The
footprint is flat, so on a curved wall its parts lie off the skin, on a hollow one behind it. Each part of a
tube that has bounced is therefore followed again from halfway along its last leg to where it lands itself. Doubling the number of pieces changed strong looks of a winged
body by about 0.3 dB, and its cross-pol, 20 dB and more below them, by a few dB.

A curved skin reflects a tube in the direction that the skin has there, which the triangles around that
place give together. A flat face keeps its own direction, also beside a crease of 1 to 10 degrees, which is
no edge. The triangles tell the two apart: a curve goes on bending at three lines of sides or more, by at
least a third as much from one to the next, and no strip of it is ten times as wide as the one beside it.
Against the double reflection between two beveled fins at a right angle, in closed form, 300 mm deep and
300 mm wide, elevation 15 degrees, VV, looks within 40 dB of the peak, the middle of the differences:

| Bevel | Flat faces kept flat | Taken for a curve |
| --- | --- | --- |
| 6.8 degrees, 3 GHz | 0.04 dB | 2.1 dB |
| 6.8 degrees, 5 GHz | 0.04 dB | 6.5 dB |
| 4 degrees, 5 GHz | 0.06 dB | 9.8 dB |
| 2.5 degrees, 5 GHz | 0.17 dB | 9.6 dB |

Bevels below 1 degree still count as a curve. The bounces are right this way, but the level of a finned body
does not come closer to a full-wave solution on the whole, because what physical optics leaves out on
such fins is larger. Corners whose plates bend outward come out less close: of 36 with 1 to 9.5 degrees
of bend, 88% of looks are within 3 dB of GHOST's exact 2-D solution, and 97% if the faces are taken for a curve.
Each flat part now has a beam of its own, and diffraction, which fills the gap between them, is left out.

## Coated skin

A coating is its surface impedance over frequency, for its outer side, from the same CSV that
`IBCS_Resistances` reads. With `z` that impedance over the one of free space, and `c` the
cosine of the angle of incidence, a field across and one within the plane of incidence
return, relative to metal,

```text
a = (1 - z*c) / (1 + z*c)        b = (c - z) / (c + z)
```

Each triangle returns `b*I + (a-b)*s*s` times its metal value, with `s` the unit direction
across its plane of incidence. A tube's field is reflected with the same two factors, and
where it lands both currents radiate, `n x H` and `E x n` of the incident and reflected
field together. Two square corners of coated plates meet `a1*a2` and `b1*b2` to six digits.

Edges use Maliuzhinets' exact solution of a wedge with an impedance on each of its faces. For
the field along the edge an angle has `sin = 1/z`, for the field across it `sin = z`. His
function is integrated with `_NODES` = 80 points, within 1e-6 of a calculation with 400. The
solution holds square to the edge. So the metal wedge is split into its direct part and one
part for each face, each face's part is multiplied by what that triangle returns at the true
angle of incidence, less physical optics, and what the exact solution adds to that sum is
tabulated over wedge angle and look at each frequency. The table is within 0.003 of the exact
solution for skins that absorb, where a square metal edge returns about 1.

`z` is kept between 1e-4 and 1e4, but exactly 0 ohm is bare metal. Only the edge table takes bare
metal beside a coating as 1e-6 and stays 1e-3 rad off the metal's own plane, where even 1e-4 would
keep the wave off it. A layer has another impedance at other angles, which one number per
frequency leaves out, here as in GHOST's solvers. Largest error of the average level in VV and HH against GHOST's
`solve_monostatic_rcs_bor` with the same impedance on TYPE 2, at 6 GHz:

| Body | Impedance (ohm) | 0-30 | 30-75 | 75-105 | 105-150 | 150-180 |
| --- | --- | --- | --- | --- | --- | --- |
| Cylinder, 6 wavelengths long | 120+150j, 300+80j | 0.1 dB | 0.4 dB | 0.5 dB | 0.4 dB | 0.1 dB |
| Cone-cylinders, 7 and 14 wavelengths | 120+150j, 300+80j | 1.0 dB | 0.3 dB | 0.4 dB | 0.6 dB | 0.1 dB |
| Ogive with flat base, 20 wavelengths | 120+150j, 300+80j | 0.5 dB | 0.2 dB | 0.1 dB | 0.4 dB | 0.0 dB |
| Ogive nose, cylinder, flat base, 12 wavelengths | 120+150j, 300+80j | 7.4 dB | 0.2 dB | 1.0 dB | 0.9 dB | 0.2 dB |
| The same with a boat tail | 120+150j, 300+80j | 9.6 dB | 0.3 dB | 0.5 dB | 1.0 dB | 0.3 dB |
| Ogive pointed at both ends, 10 wavelengths | 120+150j, 300+80j | 10.6 dB | 0.6 dB | 0.6 dB | 0.6 dB | 10.6 dB |
| Cylinder on a disk, square and 10 degrees off | 120+150j, 300+80j | 1.0 dB | 1.0 dB | 0.7 dB | 0.9 dB | 0.1 dB |
| Hollow tail, half as deep as wide | 120+150j, 300+80j | 0.7 dB | 0.2 dB | 0.2 dB | 1.0 dB | 3.9 dB |

Near the pointed ends the estimate is mostly too low, at exact levels of -47 to -66 dBsm.
The estimate of the same bodies in bare metal reads up to 28 dB above those levels.

Two real layers on the smaller cone-cylinder, 12 cm wide, were solved with their thickness, as
TYPE 3 over TYPE 4 at 6 GHz. With 1.6 mm of `eps = 12-1j`, `mu = 1.7-1.3j` the estimate was
within 1.0 dB in every range, where bare metal read 8 to 21 dB high. With 6 mm of
`eps = 2.2-1j` it was within 3.3 dB, and bare metal 4 to 17 dB high.

A coating on a part of the skin is drawn as a second mesh. A triangle of the body belongs to it
when a line through its middle, square to it, meets that mesh within 1e-3 of the body size,
plus twice the distance of either flat triangle from the curve it stands for, facing alike. The
second mesh is split at its sharp edges into patches. The skin beside those of its points that
lie closest to the body tells which way a patch faces, however it is drawn, so that a coating on
one side of a thin wall stays on that side. Only whole triangles are coated. Points spread over
both meshes, 200,000 at most or one per triangle, tell how much is coated beyond the area and how
much of it stays bare; from 5% of the area on, that is said, and from 2% on that a part of it does
not lie on the skin. The rest of the skin has `z = 0`, and returns what metal does.
An edge with a coating on one face takes `z` there and metal on the other. The line on smooth
skin where the coating ends is an edge as well, of a wedge that is flat.

Prisms coated in part were compared with GHOST's 2-D solver over all angles around them, at
120+150j, 60-200j, 300+80j and 900+300j ohm: a box with one side, two sides, half a side or a
strip 0.7 wavelengths wide coated, a wedge of 20 degrees with its tip or one face, and a
pentagon with one side. The average level was within 0.3 dB. For the field across the edge
the line where the coating ends brings the error from 19 to 35 dB below the field to 24 to
50 dB below it. With inner corners, on a step and in a channel, the level was within 0.4 dB.
Round bodies, 3.5 to 6.5 wavelengths long, against `solve_monostatic_rcs_bor` with the same four
impedances:

| Body, coated part | 0-30 | 30-75 | 75-105 | 105-150 | 150-180 |
| --- | --- | --- | --- | --- | --- |
| Cone-cylinder, its cone | 3.1 dB | 0.8 dB | 0.3 dB | 0.1 dB | 0.4 dB |
| The same, front 42% of the cone | 3.0 dB | 0.4 dB | 0.3 dB | 0.3 dB | 0.2 dB |
| Cylinder, front half | 2.6 dB | 0.4 dB | 0.3 dB | 0.3 dB | 0.4 dB |
| Cylinder, a belt around its middle | 0.4 dB | 0.4 dB | 0.3 dB | 0.4 dB | 0.4 dB |
| Cylinder, middle of its front end | 0.7 dB | 0.5 dB | 0.1 dB | 0.1 dB | 0.4 dB |
| Cylinder with round ends, front 45 degrees of the cap | 1.2 dB | 0.4 dB | 0.3 dB | 0.2 dB | 0.4 dB |
| Cylinder on a disk, face of the disk | 1.0 dB | 0.6 dB | 0.7 dB | 0.9 dB | 0.3 dB |

A mesh with blocks can have a coating on each of them. Every triangle then carries the number of
its coating, 0 for metal, and an edge takes the impedance of either face. The same comparison
with two to four of the impedances side by side, where the line between two coatings on smooth
skin is again an edge of a flat wedge: on 17 prisms (box, wedge, step, channel) the average level
was within 0.3 dB, with an error of the field 21 to 42 dB below it on the convex ones and 12 to
18 dB on step and channel. Round bodies, from the nose to the tail, coatings a = 120+150j,
b = 60-200j, c = 300+80j and d = 900+300j:

| Body, coatings | 0-30 | 30-75 | 75-105 | 105-150 | 150-180 |
| --- | --- | --- | --- | --- | --- |
| Cone-cylinder: a, metal, b | 4.3 dB | 0.3 dB | 0.3 dB | 0.0 dB | 0.3 dB |
| The same: a, b, c and b, c, d | 0.6 dB | 0.7 dB | 0.6 dB | 0.4 dB | 0.1 dB |
| Cylinder, halves: a and b, c and d, b and c | 0.1 dB | 0.3 dB | 0.4 dB | 0.3 dB | 0.1 dB |
| Cylinder, ends a, side b and c | 0.1 dB | 0.4 dB | 0.4 dB | 0.3 dB | 0.0 dB |
| Round ends: a, metal, b and d, c, a | 0.8 dB | 0.2 dB | 0.3 dB | 0.2 dB | 0.9 dB |
| Cylinder on a disk: a, b, face of the disk c | 2.5 dB | 0.3 dB | 0.4 dB | 0.3 dB | 0.1 dB |

Near the nose the estimate is mostly too high with a coated cone, where the bare rest returns
most, and too low with a blunt end whose coating nearly matches free space. More so on wedges: with
a coated nose of 34 or 60 degrees on a bare slab, 5 and 10 wavelengths long in all, it was 4 to 10 dB
too high in VV within 4 degrees of the nose, up to 11 dB from 5 to 10 degrees and up to 2.5 dB
beyond, and in HH within 1.4 dB. Coated all over the same wedges came within 1.6 dB, one case 4.2 dB.
The wave that reaches the bare slab along the coating is weaker than physical optics has it.

A skin with inductive impedance and little loss holds a wave that travels along it, returns
from the far end, and is left out. On the cone-cylinder, nose-on looks came out 4 to 7 dB low
with 0.5+6j ohm, 11 to 17 dB with 2+60j, and 5 to 10 dB with 40+60j, where the wave loses
13 dB on the way there and back; on the ogive 12 to 26 dB with 2+60j. That loss is
`2*k*L*|Im sqrt(1 - z^2)|` over the length `L` of the coated skin, or the same with `1/z` for a
capacitive skin.

## Checks and limits

Neighboring triangles are first turned to face the same side, and every closed part is
turned outward by its volume. A build does the same with its surface mesh (`outside` in
`GRIM_Backend/geometry/orientation.py`), so that both take the same side of the skin as the outer
one. Where a sheet is drawn with both of its sides, each returns, and its rim is the
edge of a half plane. A strip narrower than 1e-4 of the body size takes the normal of
the skin along its long side: CAD programs write triangles with next to no height, whose
own normal is rounding noise, and a rounding that small is a sharp edge. In a row of strips
the two triangles of each are taken together or not at all.

Triangles with the whole body behind their plane are never hidden. The others are cut to at
most 1/80 of the body size, or larger where that would be more than 120,000 pieces, and each piece
is lit when the ray from its middle is clear.
Beyond 20,000 pieces, near pieces that face alike share a ray, with as many rays as that allows.
Tracing 15 times more points changed the average level of a winged body by at most 0.13 dB. A rocket with
four fins, 3.2 m long at 10 GHz, was compared with pieces a quarter as large, all traced, after one bounce:
81% of the looks were within 3 dB, 71 to 73% of those within 30 degrees of the nose.

Largest error of the average level in VV and HH against `solve_monostatic_rcs_bor`, bare
PEC, over the looks in each range (degrees, 0 is the nose):

| Body | 0-30 | 30-75 | 75-105 | 105-150 | 150-180 |
| --- | --- | --- | --- | --- | --- |
| Cylinder, 6 wavelengths long | 0.1 dB | 0.2 dB | 0.3 dB | 0.2 dB | 0.1 dB |
| Cone-cylinders, 7 to 14 wavelengths | 2.9 dB | 0.3 dB | 0.3 dB | 2.1 dB | 0.2 dB |
| Ogive with flat base, 10 and 20 wavelengths | 2.1 dB | 0.4 dB | 0.2 dB | 0.8 dB | 0.2 dB |
| Ogive nose, cylinder, flat base, 12 wavelengths | 6.4 dB | 1.1 dB | 0.6 dB | 2.4 dB | 0.3 dB |
| The same with a boat tail | 10.0 dB | 1.2 dB | 0.4 dB | 2.4 dB | 0.8 dB |
| Ogive pointed at both ends, 10 wavelengths | 29 dB | 1.4 dB | 0.2 dB | 1.4 dB | 29 dB |

Near the ends of the last three the estimate is always too low. What returns there is the
wave that runs along the skin to the far end and back, strongest with the field in the plane of
the axis, which is HH at elevation 0. The estimate leaves it out, and says so wherever it is shown.

How the triangles lie matters little. Average level in VV / HH less that of `solve_monostatic_rcs_bor`
over 0 to 3 degrees from the nose at elevation 0, bare metal, bodies 96 in long and 8 in wide with about 40
sides, as irregular triangles and as straight strips, and, as described under Round body, with GHOST:

| Body | Irregular | Strips | Irregular, with GHOST |
| --- | --- | --- | --- |
| Ogive nose, 1 GHz | -11.0 / -12.7 | -11.8 / -11.7 | -0.1 / 0.0 |
| Ogive nose, 3 GHz | -2.5 / -0.7 | -2.4 / -1.6 | -0.3 / -0.1 |
| Cone, 1 GHz | -9.5 / -9.7 | -9.5 / -9.3 | -0.1 / +0.1 |
| Cone, 3 GHz | -5.3 / -3.2 | -5.4 / -4.2 | +0.4 / +0.2 |

With the direction of each triangle alone, the rear rim was missing there: the ogive nose at 3 GHz
read -14.5 / -5.2 dB, and -5.2 / -2.6 dB with GHOST.

Single looks at bounces depend on the mesh more. Of the looks at the example rocket within 40 dB of the
peak, 1.9 / 2.7 / 5.6% moved by more than 3 dB at 3 / 5 / 10 GHz when every triangle was cut into four,
and up to 0.6% when it was turned by 33 degrees, but at most 0.3% with one bounce.

Closed forms for square corners at broadside, 16 wavelengths wide, are met within 0.05 dB:
`8*pi*(a*b)^2/lambda^2` for two plates and `12*pi*a^4/lambda^2` for three. Largest error of
the average level in VV and HH for looks into the corner or opening, with one bounce and
with all, against `solve_monostatic_rcs_bor` for the round bodies and a separate 3-D
moment-method solution (EFIE, 5 to 8 unknown edges per wavelength) for the others:

| Body | Looks | One bounce | All |
| --- | --- | --- | --- |
| Two plates, 3 wavelengths wide, at 60, 80, 90 and 100 degrees | Square to the fold | 20 dB | 2.8 dB |
| Three square plates, 2 and 3 wavelengths wide | 0, 20 and 35 degrees above one plate | 43 dB | 2.6 dB |
| Cylinder on a disk, 3 and 6 wavelengths high | 10-85 | 21 dB | 1.6 dB |
| The same, 10 degrees off square | 10-85 | 11 dB | 2.9 dB |
| Hollow tail, 1.8 and 3.6 wavelengths wide, half as deep | 105-170 | 14 dB | 3.5 dB |
| The same, 1.7 times as deep as wide | 105-170 | 17 dB | 4.8 dB |
| Fuselage with swept wings and fin, 4 and 7 wavelengths long | Side, 30 degrees above | 14 dB | 4.1 dB |

On that last body VH stayed 5 to 15 dB low. Rays do not describe what is narrower than about
a wavelength: a body with a groove 0.2 wavelengths wide and deep read up to 7 dB low
nose-on, so a groove belongs in a line feature. Deep ducts need many reflections. For round
ones of 1.8, 2.7, 3.6, 6 and 10 wavelengths, 2.5 and 5 widths deep, in meshes of 36 and 72 sides, the
average over 105 to 170 degrees is 3.4 dB low to 2.3 dB high. Averages over 15 degrees are up to 5.8 dB
low and 11.4 dB high up to 3.6 wavelengths, and up to 6.5 dB low and 8.2 dB high in the wider ones. Of the
same pipe, 8 wavelengths wide and 2.5 widths deep, 36, 72 and 144 sides give averages over 15 degrees within
0.9 dB of each other, and 16 times as many tubes change them by up to 0.9 dB: what is left is the limit of
rays. `ray_view.py`
follows single rays by the same rules, to show them. Creeping and traveling waves, and the
diffraction of concave edges and of reflected rays at edges are not included, except in
[full wave](#full-wave). The file is
marked in `component_provenance_json` with the mesh's hash and units, the number of bounces
and whether these are all, the name and hash of the coating file and of the mesh of the
coated area with its share of the skin, or of the coating file of each block, the warnings,
the azimuth of CAD +y (`nose_azimuth_deg`: 90, as the azimuth counts from CAD +x toward
+y), and a hash of the response. While that hash fits, Assembly takes the axes of the file
from there.

### How fine a mesh is

A mesh is fine enough up to the frequency at which its flats lie 1/250 wavelength below the round skin, on all but
1% of that skin. Round skin is where the turn goes on from facet to facet by up to 50 degrees, and the distance is
that from the circle through them. Creases between flat faces, such as the bevel of a fin, don't count. An
octagon may be a round body drawn with few sides. But the corners of a mesh lie on the skin, so where one lies
inside a flat face with all its triangles in one plane, that face is flat, and creases between two such
faces don't count either.

Where 1/250 comes from: each flat triangle lies a little below the round skin. In even rows, as in a mapped mesh, it is
the same little everywhere, and the small false returns of neighbors cancel. Most meshers lay irregular triangles,
which act like a slightly rough skin. Full wave on a round body 8 in wide and 60 in long, in bare metal, at 3 GHz
against GHOST's exact solution, looks above -40 dBsm:

| Triangles | Edges around the rear rim | Within 3 dB | Within 1 dB |
| --- | --- | --- | --- |
| Even rows | 26 | 99.9% | 96.7% |
| Irregular | 26 | 98.6% | 88.9% |
| Irregular | 32 | 99.7% | 94.4% |
| Irregular | 40, by the table in the [guide](PO_SOLVER.md#how-fine-the-mesh-has-to-be) | 100% | 98.6% |

And on a finned rocket, 96 in long and 8 in wide, in bare metal against a much finer solution:

| Triangles | Frequency | Edges around the rear rim | Distance, wavelengths | Within 3 dB | Within 1 dB |
| --- | --- | --- | --- | --- | --- |
| Even rows | 3 GHz | 20 | 1/108 | 98.7% | 88.6% |
| Irregular | 3 GHz | 26 | 1/185 | 97.1% | 80.2% |
| Irregular | 3 GHz | 30 | 1/230 | 98.5% | 88.7% |
| Irregular | 3 GHz | 36 | 1/330 | 99.4% | 92.6% |
| Irregular | 3 GHz | 40, by the table | 1/394 | 99.5% | 94.5% |
| Irregular | 2 GHz | 20 | 1/153 | 98.3% | 87.5% |
| Irregular | 2 GHz | 30 | 1/345 | 99.9% | 97.6% |
| Irregular | 1.5 GHz | 15 | 1/117 | 97.4% | 83.5% |
| Irregular | 1 GHz | 15 | 1/175 | 99.9% | 97.8% |
| Irregular | 1 GHz | 20 | 1/305 | 100% | 99.2% |

By the table, a vehicle with four canards, one with straight wings and a tail, and one with mid wings and tail fins
have 99.7, 99.7 and 99.4% within 3 dB at 3 GHz, and 96.8, 96.9 and 94.7% within 1 dB.

The same limit serves the other ways of solving. **Solve the round body with GHOST** has 95.4% within 3 dB on a plain
round body at 10 GHz from a mesh that reads 10 GHz, 97.7 to 98.2% by the table, and 99.7 to 99.8% by its next row, all
from irregular triangles. Up to 4 GHz the table's own row gives 99% or more, as shown under
[Round body](#round-body).

Where 1% comes from: the round nose of a tube 8 in wide and 96 in long is 4% of its round skin. GHOST solved it with
the nose in few steps from its tip to the tube, and as it is. Looks above -40 dBsm within 30 degrees of the nose:

| Steps | Good to | 3 GHz, within 3 dB | Within 1 dB | 10 GHz, within 3 dB | Within 1 dB |
| --- | --- | --- | --- | --- | --- |
| 3 | 0.34 GHz | 70.5% | 34.4% | 72.1% | 28.7% |
| 4 | 0.61 GHz | 99.2% | 91.0% | 77.0% | 32.8% |
| 6 | 1.3 GHz | 100% | 99.2% | 83.6% | 44.3% |

Two cases in a CAD export read too low: twisted faces that it draws with two triangles each, and a body that
really has several flat sides in a row. From a mesher, with corners inside the faces, both read right. A mesh in
even rows and a CAD export in regular panels read lower than they need to as well, because GRIM can't tell how the
triangles lie. A part below 1% of the round skin is overlooked, and so are bends of more than 50 degrees, such as
a half-round edge in three steps.

## Round body

With `round_body=True` the result is

```text
F = F_estimate(whole mesh) - F_estimate(round body) + F_BoR(round body)
```

`round_body.py` finds that body in the mesh. Lines that the normals of most of the skin meet are tried as
its axis. Each triangle counts there with its whole face, so it does not matter how a flat side is cut into
triangles. A large wing, or fins that are not spread evenly, can pull such a line away from the body. So lines
that three triangles tell are tried as well: the normals of a tube or a cone make one angle with its axis, and
meet it. Three are drawn 2,000 times by their area, always the same ones, and 500 others tell which three lines
are the best. A tube has skin on every side of its axis and a wing on two only, so the direction with less of it
counts. Of a mesh of more than 20,000 triangles, the search looks at all large ones, such as those of
fins, and at an even part of the others, which then count for all of them. An axis within 0.00005 of the
body size of an axis of the mesh is that axis. 29 cuts along each axis, at odd angles so that some pass
between the fins, each give an outline from one end of the axis to the other. The one whose surface shows
the most in the mesh is taken, and at least 60% of its surface must be there. Of several axes, that with the
most skin around it is the body's, so a round pod below the wing is not. Each triangle counts with the
part of it that lies within 0.001 of the body size of the outline. Those that face around the axis, as the
sides of fins do, do not count, so a cut along a fin does not turn it into a disk. Fins hide only their
feet. As their tips and edges pull a bit at the axis, it is then fitted once more to the skin in this cut
alone. If other round solids lie outside that outline on the same axis, the body is all of them together, as
most of the cuts show them. The way along the outline of the topmost one goes over to the next one where it
goes into it, or meets it from outside within 0.002 of the body size, and so on to the axis. It passes one
that only goes on inside of the solid it is on, such as the end of a nose cone that goes into the tube. A
layer that sticks out by 0.00025 of the body size or more is in the outline, a thinner one stays with the
estimate. So does a ring that touches none of the others, such as a ring wing on struts, unless it goes
along more than half of the body or past its ends. Then, or if one of the solids is not inside the outline,
there is no such body, and the user is told so. For several solids the round body is estimated with their
own triangles and the same points for the rays, so that what the estimate gets wrong where they touch
cancels as well. That holds only if these triangles make up the whole outline. If fins are one solid with a
part of the body, a mesh of the outline is used, as for a body of one solid. A flat strip on the skin goes
around only a part of the axis, so it stays with the estimate, however low it is. On the finned rocket
below, the outline was within 0.03 in of the one that the mesh was made from, on a length of 119 in.

The estimate of a round body of one solid is that of a mesh of this outline with as many flat sides around as the
whole mesh has, with the same coatings and bounces, so that what both leave out or get wrong on the
body cancels. `solve_monostatic_rcs_bor` solves the outline, without the points that lie within 0.001
wavelength of the line past them, with 12 elements per wavelength. Against 20, the average level within
30 degrees of the nose changed by up to 0.03 dB, in bare metal at 1, 3 and 10 GHz and with a coated
nose at 1 and 3 GHz, and single looks by up to 0.6 dB in the dips.

Some sides between irregular triangles take the whole turn of the round skin, and the sides beside them next to none.
PO takes many of those for creases that the body doesn't have. The even strips have none, so these edges would stay in
the result. So in both estimates an edge between two triangles of the round skin counts only if it runs
around the axis, within about 18 degrees, as a rim or a step does, or if a coating ends there. A triangle is one of the
round skin if it lies within 0.001 of the body size and twice the depth of the flat sides of the mesh from the outline,
next to its corners and in its middle, and if it hardly leans from the skin: by 5 degrees more than the skin turns from
corner to corner of it, and by 60 degrees at most. So a strap along the tube and a real flat keep their edges, also
where small triangles lie beside them. A round body 96 in long and 8 in wide with a boat tail, bare metal, 361 azimuths at
elevation 0 in VV and HH, against GHOST's exact solution of the true shape: looks above -40 dBsm within 3 dB (within
1 dB), for two ways of laying irregular triangles, Delaunay / MeshAdapt:

| Frequency | Mesh by the row for | Without the rule | With it |
| --- | --- | --- | --- |
| 1 GHz | 1 GHz | 93.9 (73.4) / 94.0 (73.5)% | 99.7 (97.6) / 99.9 (97.4)% |
| 2 GHz | 2 GHz | 96.2 (74.9) / 96.5 (80.8)% | 99.3 (95.7) / 99.7 (96.4)% |
| 3 GHz | 3 GHz | 98.0 (78.2) / 95.4 (74.1)% | 99.3 (90.9) / 99.3 (94.0)% |
| 4 GHz | 4 GHz | 97.2 (73.4) / 95.9 (69.9)% | 99.4 (89.0) / 99.0 (88.5)% |
| 6 GHz | 6 GHz | 97.4 (80.6) / 95.9 (78.6)% | 98.8 (88.6) / 97.5 (84.5)% |
| 6 GHz | 10 GHz | 96.8 (82.2) / 96.6 (82.8)% | 99.4 (92.6) / 99.5 (92.5)% |
| 10 GHz | 10 GHz | 95.6 (72.3) / 96.6 (78.2)% | 97.7 (78.2) / 98.2 (84.5)% |
| 10 GHz | 18 GHz | 99.8 (87.8) / 99.5 (88.4)% | 99.8 (93.6) / 99.7 (93.6)% |

Six other round bodies, among them a cone and one with a step of 0.3 in, have 99.2 to 100% within 3 dB at 1 GHz, and
without the cone 97.7 to 100% at 3 GHz, each by the row for it. In a coarse mesh a low and narrow cover with beveled
sides can lose its edges, because PO takes its top, its sides and the tube for one rounding there. The result still
gets closer: with a cover 60 in long, 0.5 in wide and 0.09 in high, its sides beveled by 45 degrees, 99.7% of the looks
at 1 GHz are within 3 dB of **Full wave** by the row for 1 GHz, and 95.8% without the rule. By the row for 10 GHz it
keeps its edges.

Its amplitudes have the phase and the level of the estimate. With `a` the axis, a look `d` is at
`acos(d.a)` from it. `V` and `H` of the frame are taken apart into those about `a`, which GHOST solves,
and the phase moves with the place of the outline. Over the angle from the axis the field is a sum of
cosines, about `2*k*R` of them with `R` the farthest point from the middle. When there are more looks
than that, that many even steps are solved, and the sum gives the rest.

The reference for the finned rocket is a separate 3-D moment-method solution that is not part of
GRIM (EFIE, 7 to 11 unknown edges per wavelength; without fins it met GHOST's solution within
0.14 dB in the average of each range below). Average level less that of the reference, VV / HH, four
fins, bare PEC, 119 in long and 9 in wide, over elevations 0, 10, 20 and 30 degrees:

| Looks from the nose | Estimate, 1 GHz | With GHOST, 1 GHz | Estimate, 1.5 GHz | With GHOST, 1.5 GHz |
| --- | --- | --- | --- | --- |
| 0-30 | -7.1 / -7.0 | +2.5 / +2.1 | -8.0 / -6.4 | +0.2 / +1.1 |
| 30-75 | -2.6 / -3.0 | -3.6 / -1.6 | -1.7 / -3.4 | -2.4 / -2.6 |
| 75-105 | +1.8 / -0.2 | +0.9 / -0.2 | +0.2 / -0.9 | +0.2 / -0.7 |
| 105-150 | +1.7 / -6.0 | +0.3 / -2.0 | +1.1 / -0.2 | -1.9 / +0.1 |
| 150-180 | -5.7 / -6.8 | 0.0 / -1.1 | -4.2 / -3.9 | +0.5 / +0.8 |

The median difference of single looks within 30 degrees of the nose went from about 8 dB to 5 dB at
1 GHz, and from 7 dB to 5 dB at 1.5 GHz. What the estimate leaves out on the fins, and between fins and
body, stays left out. On a small aircraft, whose wings make most of the return, the average near the
nose got 1 to 2 dB worse.

## Full wave

With `full_wave=True` the estimate is not used. `full_wave.py` solves the electric current `J` on the whole
skin. On bare metal the electric field along the skin is zero, and the magnetic one gives the current:

```text
L J = E0/eta                       L J = j k (1 + grad div / k^2) integral of G J dS
J/2 - n x K J = n x H0             K J = integral of grad G x J dS
G = exp(-j k R) / (4 pi R)         eta = impedance of free space
```

The first equation alone has false resonances: at single frequencies the closed body holds a field of its own,
and the result can be 20 dB off. The second alone is less accurate at sharp edges. The solver takes the first
plus 0.01 times the second. The resonances of the triangles were calculated for two rockets near 1.51 GHz, two
for each. There single looks above -40 dBsm changed by up to 4.2 to 10.6 dB with the first equation alone, and by
at most 1.7 dB with both. 0.05 times the second did the same, but what that one gets wrong shows near the nose of
a long body: for the rocket with four tail fins at 3 GHz it took the looks within 3 dB from 98.9 to 98.2%.

`J` is a sum of functions of one ampere over each side of the triangles (RWG), and the equations are tested with
the same ones. The far field follows from the current, `r` and `s` being V or H:

```text
F_rs = -j k eta/(4 pi) integral of (e_r . J_s) exp(j k d.x) dS
```

Triangles far from each other take three points each, and those nearer than 2.6 times the sum of their radii
seven. Those that touch or nearly do have the static part `1/R` integrated exactly over one, at 48 points of the
other that are denser at its sides. The C code is in `native/full_wave.c`. The equations are solved directly (LU),
in single precision and in place, so `N` unknown currents take `8 N^2` bytes. Cavities and thin fins are no
trouble for that, as they are for iterations.

### Coated skin

A coating is one impedance `z` at each frequency, as in the estimate, here at every angle. The fields along
the skin are then not zero but `E = z eta n x H`, and it carries a magnetic current `M` (over `eta`) besides
`J`. Both are unknown on coated skin, and only `J` on metal. No `M` crosses the border between the two:

```text
L J + K M + a J - c n x M = E0/eta          a = z zi / (z + zi)
L M - K J + b M - c n x J = H0              b = 1 / (z + zi),   c = (zi - z) / (2 (z + zi))
```

The skin has an inner side, too, and nothing is said about it by the coating. `zi` is the impedance that the
solver gives it, `z` with a loss of at least 0.1 of its size. The field inside is zero either way, but only a
loss makes that the one solution. With `zi = z` a sphere 0.9 wavelengths across, whose coating absorbs next
to nothing (`z = -0.5j`), was more than 3 dB off at 222 of 362 looks, by a false resonance. With the loss inside
every look is within 0.1 dB. It costs no unknowns.

A coating that is not lossy guides a wave that is shorter than in air. It runs at `sqrt(1 - z^2)` times the
wave number of air where the reactance is positive, and at `sqrt(1 - 1/z^2)` where it is negative. The wanted
side of the triangles is at most 0.22 of that shorter wavelength, unless the wave dies out within a third of a
wavelength.

### Triangles

`native/even_mesh.c` makes them from those of the CAD file, whose own can be too long, too thin or too many. It
splits sides longer than 4/3 of the wanted one, closes up those shorter than 0.7 of it, turns the diagonals,
and moves the corners along the skin, six times over. Each corner is then put back on the skin of the CAD mesh.
Edges of more than 22 degrees stay, and so do borders between solids. No triangle may leave the skin by more than
0.03 of a side. In the end the corners on round skin are raised a bit, so that the triangles lie on it on
average and not inside: that took a quarter off the error of a round body.

The wanted side is 0.22 wavelengths. Where the body then has fewer than 12,000 unknowns, it is shorter, down to
0.11. Frequencies within 5% of each other share their triangles.

The currents peak along edges that turn outward by more than 42 degrees, at pointed tips and at corners, and even
triangles cannot follow them there. So each triangle that touches such an edge is cut in two along it, at a third
of its height. At a tip or a corner, where the angles around the point fall short of a full turn by more than half
a radian, the sides that leave it are cut, also those along an edge. Sides shorter than 0.15 of the wanted one
stay whole.
This comes on top of the 12,000 unknowns. On a disk, a tube and a cone with a pointed tip at 1.5 GHz it took what is
wrong to a quarter. Edges that turn inward, as at the foot of a fin, have no such peak and are not cut. Edges that
turn by 25 to 40 degrees don't need it: tubes that narrow with such a bend stay within 0.2 dB of GHOST without
it. So a round body drawn with few sides, but nine or more, is cut at its ends and not along each of its sides.

### Checks

Against the exact solution of a sphere, 0.7 to 1.3 wavelengths across, level and phase are within 1.2%, also at its
first resonance. A round body, 1 m long and 0.12 m wide with a pointed nose, was compared with GHOST's
solution at 361 looks from nose to tail:

| Frequency | Unknowns | Average difference, VV / HH | Largest, VV / HH | Looks within 1 dB |
| --- | --- | --- | --- | --- |
| 1.5 GHz | 4,467 | 0.04 / 0.06 dB | 0.1 / 0.8 dB | 100% |
| 3 GHz | 12,621 | 0.03 / 0.05 dB | 0.3 / 0.4 dB | 100% |
| 5 GHz | 13,116 | 0.08 / 0.10 dB | 0.8 / 0.6 dB | 100% |

Most looks that are over 1 dB off lie in nulls. The table under "Full wave" in the [guide](PO_SOLVER.md) has four vehicles
with fins. Their references have sides of 0.11 wavelengths at 1.5 GHz and 0.16 at 3 GHz, cut twice at the edges,
and the electric field equation alone: 22,044 to 64,938 unknowns. Of 11,539 looks above -40 dBsm about 40 were 3 dB
or more off, by up to 10 dB, and 97% were within 1 dB. Of all looks, deep nulls included, 99.5% were within 3 dB.

A moment-method solver that is not part of GRIM and shares no code with it was run for three of the vehicles at
3 GHz and for one at 1.5 GHz, on triangles of its own that were cut at the edges in the same way. 99.8% of 5,774
looks above -40 dBsm were within 3 dB of it and 97.6% within 1 dB. Without the cut in GRIM, and with 0.05 times
the second equation, it was 96.6% and 78%.

With coatings, spheres 0.9 wavelengths across are within 2% of the exact solution. The round body was compared with
GHOST again, with the coatings of the example rocket, in ohm:

| Coating | Frequency | Unknowns | Average difference, VV / HH | Looks within 1 dB | Within 3 dB |
| --- | --- | --- | --- | --- | --- |
| Magnetic, 15+89j, all over | 1.5 GHz | 8,934 | 0.07 / 0.15 dB | 99.6% | 100% |
| Dielectric, 0+31j, all over | 1.5 GHz | 8,934 | 0.04 / 0.07 dB | 99.9% | 100% |
| Magnetic on the front half | 1.5 GHz | 6,873 | 0.07 / 0.15 dB | 99.4% | 99.9% |
| Magnetic in front, dielectric behind | 1.5 GHz | 8,892 | 0.06 / 0.12 dB | 99.2% | 100% |
| Magnetic, 59+169j, all over | 3 GHz | 25,242 | 0.17 / 0.18 dB | 97.1% | 99.2% |
| Magnetic on the front half | 3 GHz | 19,809 | 0.15 / 0.07 dB | 99.0% | 99.7% |
| Magnetic in front, dielectric behind | 3 GHz | 25,254 | 0.13 / 0.11 dB | 99.0% | 99.7% |

A disk 2 wavelengths wide and 0.02 thick, as thin as a fin, was coated all over, on both faces or on one: 99.5
to 100% of the looks were within 3 dB of GHOST. With 5-150j ohm, which absorbs next to nothing, 84% were. Such a wave
clings to the sharp edge.

The finned rocket with coatings in the guide was compared with bempp-cl 0.4.2, which is not part of GRIM, on other
triangles, 7,720 of them, that were cut at the edges in the same way. For spheres that setup was within 0.3 dB of the exact
solution, and within 1.3 dB with 75+188j ohm. Without the cut in GRIM 98.2 to 98.7% of the looks above -40 dBsm
were within 3 dB of it, now 98.3 to 99.6%.

The time that is told is reckoned from some of the triangles of the body itself, which are tried against
all of them, and from a system of 3,200 unknowns. Runs with 10,000 to 22,000 unknowns took 0.8 to 1.4 times as
long as told, bare or coated, one with 31,000 took 1.3 times, and those with 14,400 looks 1 to 1.8 times.

The solution runs in a process of its own. It says that it is ready before it gets its work, and GRIM looks
whether it is still there whenever nothing has come from it.

## Azimuth steps and run time

A body that is `D` wide from above, at elevation `el`, has no lobe over azimuth narrower than
`wavelength / (2*D*cos(el))` radians, and steps up to that hold the whole pattern of its field.
Averages over 40 to 90 degrees of a box, two cone-cylinders and a winged body, 30 to 71
wavelengths wide, were compared with those of steps four times finer than the lobe, from
every first look:

| Step, in lobes | Largest error of the average level |
| --- | --- |
| 1 | 0.9 dB |
| 1.5 | 4.5 dB |
| 2 | 17 dB, where the looks miss the flash of a flat side |

With steps of one lobe the average is right, but the highest level of a cut can lie between
two looks: it read up to 4 dB low, and up to 1 dB with half the step. The steps are the user's
choice: nothing checks them.

The rays are followed in a small compiled library (`ghost_rays`), and the returns of the triangles are
added up in another one (`ghost_phase`), or both in NumPy with the same result where they are missing.
Looks that would take more than about 5 seconds are shared out to one process per processor core, shorter
ones to threads. On 4 cores, 360 looks at the example rocket take about 5 seconds with 1 frequency or 41, and
10 seconds with 201. Without `ghost_phase` they take 5, 14 and 52 seconds.

The run time that `estimate_advice.py` tells is reckoned from 8 looks around the mesh, tried
with 1 and 17 frequencies, half of them at elevation 0 and half at 20, in bare metal and coated
all over. Runs on that rocket and a winged body, with 1 to 200 frequencies at one or both of these
elevations, took 0.75 to 1.15 times as long as told on 4 cores.
