# Full wave

The Full Wave tab computes the radar cross section of a whole body from its surface mesh, by solving the
electric currents on the whole skin at once, each part of it with all others. So the result has every wave that
physical optics (PO) leaves out: those that run along the body and its fins, creep around them, and go back and
forth between them. Its time and memory grow fast with the frequency. Where they are too much, use the
[PO Solver tab](PO_SOLVER.md).

1. **Body**: choose the surface mesh, or drop its file anywhere on the tab. The units are inches unless you
   choose others. Compare the size that the tab shows, because mesh files do not say their units.
2. **Material**: bare metal, one coating, or a material for each block of the mesh.
3. **Radar looks**: enter the frequencies, azimuths and elevations, each as a list or a range.
4. **Result**: a name is proposed from the mesh and its materials, such as `body_full_wave`.
5. Press **Solve**. The tab says before how long it takes and how much memory it needs.

The tab looks and works like the PO Solver tab, so the guide of that one says the rest for both:

- [the list of runs](PO_SOLVER.md#runs), [the plot and the shape](PO_SOLVER.md#the-plot-and-the-shape), and what
  the buttons do, also with a result of the other tab
- [which way azimuth and elevation count](PO_SOLVER.md#azimuth-and-elevation), and
  [how to enter them](PO_SOLVER.md#radar-looks)
- [the mesh](PO_SOLVER.md#the-mesh), and its [export from Coreform Cubit](PO_SOLVER.md#export-from-coreform-cubit)
- [materials](PO_SOLVER.md#material), also on a part of the body only

The tab has entries, runs and a plot of its own, and starts with its entries of the last time. **Mimic PO tab
setup**, below them, enters the mesh, units, materials and looks of the PO Solver tab here. A folder that you
chose there for the results comes along. The button is gray while there is no mesh to take.

Full wave needs Windows or Linux on a 64-bit Intel or AMD processor.

## The mesh

GRIM makes the triangles that it solves by itself, from the mesh that you have. They are even, fine enough for each
frequency, finer along sharp edges and at pointed tips, and keep the edges and the round shape. So your mesh
needs no certain size of triangles. It must only follow the shape, as for PO.

The mesh must be closed. Solids may lie apart from each other, but not touch, nearly touch or run into each
other, because current flows from one to the other there: join them to one solid in CAD. If a mesh cannot be
solved, the tab says why under the units.

## How close it comes

This is how many single looks above -40 dBsm were within 3 dB of a reference, for four vehicles of bare metal
with wings and fins, 84 to 100 in long, at every degree of azimuth from nose to tail and at elevations 0, 10,
20 and 30 degrees, VV and HH. The references are full-wave solutions with the same equations and much finer
triangles:

| Vehicle | PO, 1.5 GHz | Full wave, 1.5 GHz | PO, 3 GHz | Full wave, 3 GHz |
| --- | --- | --- | --- | --- |
| Rocket with four canards and four tail fins | 49% | 99.8% | 55% | 99.9% |
| Rocket with four wings and four tail fins | 43% | 99.8% | 45% | 99.5% |
| Cruise missile with one straight wing | 48% | 100% | 52% | 99.7% |
| Rocket with four tail fins | 43% | 100% | 49% | 99.9% |

The looks that were further off are all weaker than -27 dBsm. The average level within 30 degrees of the nose was
at most 0.1 dB off, and with PO up to 12 dB. A solver that is not part of GRIM and has triangles of its own, finer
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
100 in long have the coarsest ones from 2.1 to 2.8 GHz on, the example rocket from 3.5 GHz. What they get wrong
adds up along a body, most of all near the nose. So this is how a long round body came out, 84 in long and 6 in
wide with a pointed nose, for which GHOST has an exact answer, at the same looks as above:

| Skin | Frequency | Looks above -40 dBsm within 3 dB | Within 1 dB | Most |
| --- | --- | --- | --- | --- |
| Bare metal | 3 GHz | 100% | 100% | 0.4 dB |
| Bare metal | 6 GHz | 100% | 99.6% | 2.4 dB |
| Bare metal | 10 GHz | 99.8% | 98.4% | 4.2 dB |
| 220 + 262j ohm all over, absorbs well | 6 GHz | 100% | 99.8% | 1.1 dB |
| 1.4 + 65j ohm all over, absorbs little | 3 GHz | 100% | 99.3% | 1.8 dB |
| 27.5 + 159j ohm all over, absorbs little | 6 GHz | 98.7% | 90.0% | 9.0 dB |
| 12 + 123j ohm all over, absorbs little | 5 GHz | 98.9% | 92.7% | 9.9 dB |
| 8 + 226j ohm all over, absorbs little | 3 GHz | 98.6% | 81.1% | 12.9 dB |
| 8 + 226j ohm all over, absorbs little | 5 GHz | 87.0% | 67.8% | 12.8 dB |

A coating has the same impedance at every angle, as in PO. If it absorbs little, it guides a wave along the skin,
and the larger its reactance, and the longer the body is in wavelengths, the less sure the result is. That shows in
the last rows. A reactance that is negative or about as large as the impedance of free space, such as 5 - 150j or 5
+ 400j ohm, is the hardest. On two disks one of six or seven looks was more than 3 dB off with the first, and up to
one of 15 with the second. On a thin plate with a bare rim it was more than one of three with the first. On the
long body it was one of seven with 5 - 400j ohm at 2 GHz, and one of eight with 11 + 377j ohm at 3 GHz.

## Time and memory

Twice the frequency, or a body twice as long, takes up to 16 times the memory and 64 times the time. The tab
tells both beside **Solve**, once it has made the triangles for the highest frequency. While a run goes on, here
or in the PO Solver tab, it tells them for a new mesh only after it. For 360 looks at one frequency, on four
processor cores:

| Body | 1 GHz | 2 GHz | 3 GHz | 4 GHz | 6 GHz | 8 GHz |
| --- | --- | --- | --- | --- | --- | --- |
| The example rocket, 60 in long | 8 seconds, 0.9 GB | 35 seconds, 2.1 GB | 35 seconds, 2.3 GB | 75 seconds, 3.1 GB | 8 minutes, 11 GB | 30 minutes, 26 GB |
| A rocket with wings and fins, 100 in long | 25 seconds, 1.8 GB | 45 seconds, 2.2 GB | 4.5 minutes, 7 GB | 12 minutes, 15 GB | 1.7 hours, 60 GB | 9 hours, 190 GB |

These are bare. A body that is coated all over takes four times the memory and up to eight times the time, and
one that is coated on half of its skin about twice the memory and three times the time.

If a frequency needs more memory than is free, the tab says up to which one it fits. What a run in the PO Solver
tab holds is not free meanwhile. The run is a process of its own: **Cancel** ends it at once, and GRIM goes on if
it runs out of memory.

A few hundred more looks take hardly any time, but thousands do: with 14,400 looks the example rocket took 54
seconds instead of 8 at 1 GHz, and about 4 minutes instead of 35 seconds at 2 GHz. Each frequency is solved by
itself, so 20 frequencies take 20 times as long as one.

## How it calculates

`mesh_estimate.estimate_body_from_mesh` writes the response, with `full_wave=True`. `full_wave.py` beside it in
`GRIM_Backend/po/calculation` solves the electric current `J` on the whole skin. On bare metal the electric field along the skin is zero, and
the magnetic one gives the current:

```text
L J = E0/eta                       L J = j k (1 + grad div / k^2) integral of G J dS
J/2 - n x K J = n x H0             K J = integral of grad G x J dS
G = exp(-j k R) / (4 pi R)         eta = impedance of free space
```

The solver takes the first equation. The second is less accurate, above all at sharp edges, and only serves where
the first one fails, see [False resonances](#false-resonances).

`J` is a sum of functions of one ampere over each side of the triangles (RWG), and the equations are tested with
the same ones. The far field follows from the current, `r` and `s` being V or H:

```text
F_rs = -j k eta/(4 pi) integral of (e_r . J_s) exp(j k d.x) dS
```

Triangles far from each other take three points each, and those nearer than 2.6 times the sum of their radii
seven. The three lie a little nearer to the middle than half way to the corners, and count a little less:

```text
x = k^2 (|c1|^2 + |c2|^2 + |c3|^2)      c1, c2, c3 = ways from the middle of the triangle to its corners
part of the way to a corner = sqrt(1/4 - x/640)         weight = (1 - x^2/15360) / 3
```

With that, a wave that runs along the skin is summed up right. At points half way, what a patch of such a wave
sends to another patch was 2 to 3% off with sides of 0.22 wavelengths, in the same way all along the body, and now
it is at most 0.5%. Those that touch or nearly do have the static part `1/R` integrated exactly over one, at 48
points of the other that are denser at its sides. The C code is in `native/full_wave.c`. The equations are solved
directly (LU), in single precision and in place, so `N` unknown currents take `8 N^2` bytes. Cavities and thin fins
are no trouble for that, as they are for iterations.

### False resonances

The first equation has them: at single frequencies the closed body holds a field of its own inside, as a cavity
does. Near one of these the equation hardly tells how much of the current of that field there is. Exactly solved
that would send nothing outside, but on triangles it sends a little, and there is a lot of it. Single looks were
then up to 20 dB off. The larger a body is in wavelengths, the closer these frequencies lie: about three in each
MHz for the long round body at 10 GHz. So `ringing.py` clears the result of them on bare metal. It costs next to
nothing:

1. Three solutions for random right sides bring out the currents that the matrix turns into next to nothing. Those
   that ring are among them. 16 are taken, or more for a large body, by its volume and its skin.
2. Some rows of the second equation, 16 for each of these currents, tell how much of each belongs to a look. They are
   taken all over the skin, but not beside edges that turn by more than 30 degrees.
3. The field follows from the cleared currents by an expression whose error is of second order in theirs.

A disk 0.3 m wide and 6 mm thick, right on the resonance of its triangles near 2.03 GHz, was up to 6 dB off
without that and is at most 0.3 dB off with it. Coated skin takes the energy of such a field and needs none of it.

### Coated skin

A coating is one impedance `z` at each frequency, as in PO, the same at every angle. The fields along
the skin are then not zero but `E = z eta n x H`, and it carries a magnetic current `M` (over `eta`) besides
`J`. Both are unknown on coated skin, and only `J` on metal. No `M` crosses the border between the two:

```text
L J + K M + a J - c n x M = E0/eta          a = z zi / (z + zi)
L M - K J + b M - c n x J = H0              b = 1 / (z + zi),   c = (zi - z) / (2 (z + zi))
```

The skin has an inner side, too, and nothing is said about it by the coating. `zi` is the impedance that the
solver gives it: `z`, but with a resistance of at least 0.3 of its size, or of 0.1, which is 38 ohm, if that is
less. Where `z` is above 1, the same holds for `1/z`. The field inside is zero either way, but only a loss makes
that the one solution. With `zi = z` a sphere 0.9 wavelengths across, whose coating absorbs next to nothing
(`z = -0.5j`), was more than 3 dB off at 222 of 362 looks, by a false resonance. With the loss inside every look is
within 0.1 dB. It costs no unknowns.

On a long body the loss does more. The wave that a coating guides runs along the inner side, too, in step with the
outer one, and uneven triangles let one leak into the other. With a loss of 0.1 of the size of `z`, 12 + 123j ohm
on the long round body at 5 GHz had 89% of the looks above -40 dBsm within 3 dB, now 98.9%. Too much makes the two
sides so unlike that the sums between them get worse: with 0.3 of the size whatever that is, 8 + 226j ohm at 3 GHz
had 95.4%, now 98.6%.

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

The middle of a triangle then still lies inside the round skin and its corners outside. `h`, how far outside the
drawn skin lies, is measured at seven points of each triangle. To first order the triangle returns what the skin
does if it has the reactance of so much air, for its current and for the charge, which is one more term in the
matrix:

```text
- j k integral of h (J_i . J_j - div J_i div J_j / k^2) dS          the same for M
```

It costs nothing. Spheres of 720 triangles with all corners on them were 4 to 8% off without it and are within 1%
with it, bare and coated. The long round body of bare metal at 6 GHz has 99.6% of its looks within 1 dB with it, and
97.4% without.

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

Against the exact solution of a sphere, 0.7 to 1.3 wavelengths across, level and phase are within 0.6%, also at its
first resonance. A round body, 1 m long and 0.12 m wide with a pointed nose, was compared with GHOST's
solution at 361 looks from nose to tail:

| Frequency | Unknowns | Average difference, VV / HH | Largest, VV / HH | Looks within 1 dB |
| --- | --- | --- | --- | --- |
| 1.5 GHz | 4,467 | 0.04 / 0.05 dB | 0.2 / 0.7 dB | 100% |
| 3 GHz | 12,621 | 0.03 / 0.05 dB | 0.3 / 0.5 dB | 100% |
| 5 GHz | 13,116 | 0.06 / 0.08 dB | 0.5 / 0.6 dB | 100% |

Most looks that are over 1 dB off lie in nulls. The table under [How close it comes](#how-close-it-comes) has four
vehicles with fins. Their references have sides of 0.11 wavelengths at 1.5 GHz and 0.16 at 3 GHz, cut twice at the edges,
and the electric field equation alone: 22,044 to 64,938 unknowns. Of 11,539 looks above -40 dBsm 20 were 3 dB or
more off, by up to 10 dB, and 98% were within 1 dB. Of all looks, deep nulls included, 99.7% were within 3 dB.

A moment-method solver that is not part of GRIM and shares no code with it was run for three of the vehicles at
3 GHz and for one at 1.5 GHz, on triangles of its own that were cut at the edges in the same way. 99.8% of 5,774
looks above -40 dBsm were within 3 dB of it and 98.5% within 1 dB, as many as for the references above. Without the
cut in GRIM, and with 0.05 times the second equation in the first one, it was 96.6% and 78%.

With coatings, spheres 0.9 wavelengths across are within 2% of the exact solution. The round body was compared with
GHOST again, with the coatings of the example rocket, in ohm:

| Coating | Frequency | Unknowns | Average difference, VV / HH | Looks within 1 dB | Within 3 dB |
| --- | --- | --- | --- | --- | --- |
| Magnetic, 15+89j, all over | 1.5 GHz | 8,934 | 0.07 / 0.15 dB | 99.4% | 100% |
| Dielectric, 0+31j, all over | 1.5 GHz | 8,934 | 0.05 / 0.07 dB | 99.7% | 100% |
| Magnetic on the front half | 1.5 GHz | 6,873 | 0.06 / 0.16 dB | 99.4% | 99.7% |
| Magnetic in front, dielectric behind | 1.5 GHz | 8,892 | 0.06 / 0.12 dB | 99.2% | 100% |
| Magnetic, 59+169j, all over | 3 GHz | 25,242 | 0.18 / 0.18 dB | 97.2% | 98.9% |
| Magnetic on the front half | 3 GHz | 19,809 | 0.12 / 0.07 dB | 98.9% | 99.7% |
| Magnetic in front, dielectric behind | 3 GHz | 25,254 | 0.14 / 0.09 dB | 98.6% | 100% |

A disk 2 wavelengths wide and 0.02 thick, as thin as a fin, was coated all over, on both faces or on one: every
look was within 3 dB of GHOST. With 5-150j ohm, which absorbs next to nothing, 83% were. Such a wave clings to the
sharp edge.

The finned rocket with coatings in the table above was compared with bempp-cl 0.4.2, which is not part of GRIM, on other
triangles, 7,720 of them, that were cut at the edges in the same way. For spheres that setup was within 0.3 dB of the exact
solution, and within 1.3 dB with 75+188j ohm. Without the cut in GRIM 98.2 to 98.7% of the looks above -40 dBsm
were within 3 dB of it, now 98.3 to 99.6%.

The time that is told is reckoned from some of the triangles of the body itself, which are tried against
all of them, and from a system of 3,200 unknowns. Runs with 5,900 to 26,600 unknowns took 0.7 to 1.2 times as
long as told, bare or coated, also those with 14,400 looks.

The solution runs in a process of its own. It says that it is ready before it gets its work, and GRIM looks
whether it is still there whenever nothing has come from it.
