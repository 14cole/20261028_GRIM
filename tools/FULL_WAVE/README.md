# FULL_WAVE

Compute coherent three-dimensional radar scattering from a surface file
or a NumPy triangle array. This tool runs in a terminal or a Python
process. GRIM is only needed for the optional interoperability tests.
The answer is the complex far-field amplitude in meters, with all four
linear polarization channels.

**Engineering use.** A converged linear solve can still give a wrong
answer near an edge, a resonance or a null. Check the warnings and
per-direction changes. Verify a new class of targets against independent
data. There is no universal per-look accuracy guarantee. See the
[support and refusal table](SUPPORT.md) for a guide by shape and
material, [METHOD.md](METHOD.md) for the equations and the
[evidence index](results/README.md) for benchmarks and experiments.

In [ten reserved tests](results/BLIND.md) covering oblique
views, all four polarizations and both radar modes, verification
was within 1 dB of the independent controls on 3,695 of 3,696
in-band samples. The largest differences were 1.6824 dB in band
and 2.1333 dB on weaker returns. Phase can be more sensitive.
One weak look differed by 40.84 degrees.

The [UT Austin aircraft holdouts](results/PRIME.md) show a practical
limit. Six of nine higher-frequency runs had no alert despite errors
above 3 dB against a published computation. [Two-grid verification](results/PRIME_AUDIT.md)
warned on every completed run, yet the original local tests missed
a 31.11 dB weak discrepancy on the resin aircraft. The newer
[geometry check](results/MOTION.md) flagged that look and many
accurate returns. It still missed a 4.42 dB error at 10.25 GHz.
Use `--verify` on a new geometry and check the input surface against a better tessellation
where possible. A small residual only tests the equation solved.

## First run

Use 64-bit CPython 3.11 or newer on Windows x64 or x86-64 Linux with
glibc 2.28 or later. From this folder, or after copying this folder alone,
run the following in a virtual environment.

```text
python -m pip install numpy scipy
python -m fullwave.selftest
python -m fullwave examples/box.json --plan
python -m fullwave examples/box.json
python -m fullwave examples/sheet.json --verify
```

The first run writes `examples/box.grim`. The plan builds the mesh and
reports currents, factor sizes and estimated wall time, RAM and temporary
disk by frequency. Estimates depend on the processor, BLAS, geometry and
numerical ranks. See the [time model](results/FORECAST.md) and
[errors on long metal bodies](results/ESTIMATES.md) before scheduling
a large sweep. A plan can describe a job that won't fit. Surface
plans report a shortage of RAM or free scratch space in `alerts`.
The solver prints these and geometry warnings before assembly.
It refuses to begin assembly when the estimated working set exceeds
the available budget. For expensive jobs, start with one frequency.

For verification, the solver checks both discretizations at a
frequency before starting either matrix solve. This includes paired
volume FFT grids. When the first solve has space to hold the next
mesh, its estimate includes `next_grid_bytes`. Otherwise the solver
releases that mesh and prepares it again when needed. A run can
still stop later if memory, free disk space or numerical ranks change.
Plan a whole band with `--plan` before committing to long sweeps.
The solve itself checks one frequency at a time. See the
[aircraft refusal replay](results/PRIME_AUDIT.md) for a case
where preparing the second grid early saved a complete first solve.

The final plan line on standard error sums solve time over every
planned grid, including both grids for verification. It gives peak
RAM and scratch, since factors are released between grids. Standard
output stays a JSON array. In Python use
`fullwave.plan_summary(fullwave.solve(..., plan=True))`. Solve time
excludes the measured surface mesh preparation (see `mesh_seconds`).
A checked interpolation can skip some planned solves. Failed
interpolation can cost extra. RAM includes a `sweep_bytes` allowance
for the complex output, direction workspace, diagnostics and any
per-look refinement arrays while the current system is live.
`over_budget` tests RAM. Check the alerts for disk shortages too.

The x64 libraries in `fullwave/lib` require only baseline x86-64
instructions. They check the CPU and operating system before using
optional AVX2 or AVX-512 instructions for well-separated triangles.
No compiler, graphics card, downloaded model or license server is
required. Set thread counts **before** starting Python. The options
field `threads` controls the native kernels. BLAS can use a separate
thread pool. These settings reproduce the four-thread Linux runs.

```bash
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
```

In Windows PowerShell use

```powershell
$env:OPENBLAS_NUM_THREADS = "4"
$env:OMP_NUM_THREADS = "4"
$env:MKL_NUM_THREADS = "4"
```

Use `-o my.grim` for an output relative to the working directory. Paths
inside the job are relative to the job file. To stop, press Ctrl+C, or
start with `--stop-file stop.flag` and create that file when needed.
Exit codes are 0 for success, 2 for refusal, 130 for cancellation.
The writer uses a same-directory temporary archive and a final atomic
replacement. A previous result remains in place on error or cancellation.

### Resume long direct sweeps

Use a private local directory when a sweep can take hours.

~~~text
python -m fullwave examples/box.json --resume completed
~~~

Run the same command after stopping. From Python pass
`resume_dir="completed"` to `solve`. Both paths are relative to the
working directory. Each completed frequency has its own atomic
`.grim` in that directory. The requested output is replaced only
on success. A stop within a frequency loses that frequency's work,
including any scratch factors. Delete the completed copies manually
when finished. Allow additional disk space for them and the final
archive. `--plan` budgets all frequencies without accessing the
resume directory. Its scratch estimate covers factors and work files.

Keep inputs and code fixed during a sweep. Reuse requires a matching
geometry, whole frequency grid, looks, polarization frame, material
descriptions and file contents, options, solver sources, native library
and Python, NumPy and SciPy versions. Changes normally start a new
set of files. The diagnostics for reused frequencies include
`resumed=true` and the timing of the original solve. A damaged
checkpoint stops the run. Move that file aside to repeat its frequency.
Use only trusted checkpoints. The digest detects accidental changes
and provides no authentication. Arbitrary Python material functions
and `frequency_tolerance` cannot be used with resume. Direct
frequencies with angular interpolation, verification, volume media
or a shared band mesh are supported.

The [restart check](results/RESTART.md) cancels a verified sweep,
loads the first five finished frequencies and fills the remaining
ones. It checks every complex field and both refinement arrays
against a direct run. It also replaces one checkpoint with a valid
file for another frequency to test the refusal path.

### Portable copy

To send the solver to a machine without GRIM, run `python bundle.py`
in this folder. Extract the resulting `scratch/FULL_WAVE.zip` on the
other computer. It includes both compiled libraries, the Python code,
native build sources, guides and examples. It leaves out local jobs,
results, developer checks and third-party controls. Use the included
`SHA256SUMS` for a file-by-file check. You can also rerun the bundler
after extraction to compare the entire archive. The guides link to
the public repository for the full measurement and test history.

After moving the folder, run `python -m fullwave.selftest`. This
checks the platform library against its manifest, solves a translated
metal sphere and a lossy magnetic sphere, reloads the complex fields
from temporary `.grim` files and compares both with exact series.
It prints the software versions, native vector width, relative
residuals, worst co-polar errors in dB, complex relative errors
and cross-polar leakage relative to the exact co-polar magnitude.
It exits with code 2 on failure. The tolerances in
[the test](fullwave/selftest.py) check this installation on these
specific cases. Check unfamiliar geometries separately.

## Python

```python
from pathlib import Path
import numpy as np
from fullwave import solve, read_surface_blocks

mesh = Path("examples/box.facet")
triangles, labels, names = read_surface_blocks(mesh)
print(names)
result = solve(mesh, [0.9, 1.0], np.arange(360.), [0., 15.],
               units="m", options={"quality": "survey"})
result.save("box.grim")
print(result.field.shape, result.sigma[0, 0, 0])
for info in result.diagnostics:
    print(info["ghz"], info["alerts"])
```

Pass `plan=True` to return a list of plans. Use `progress=None` to
silence messages or supply a function taking a string. For interactive
cancellation pass a zero-argument function returning true to `cancel` in
both `solve` and `Result.save`. Cancellation raises `InterruptedError`.
A triangle array has shape `(faces, 3, 3)`. A labeled mesh may also be
the tuple `(triangles, labels, names)`, with one zero-based integer label
per face indexing the unique strings in `names`. Give the Python API
expanded one-dimensional axes and use `root` to locate material and
scratch paths.

## A job file

```json
{
  "mesh": "box.facet",
  "units": "m",
  "blocks": {"*": {"minus": "pec", "plus": "air"}},
  "frequencies": [0.9, 1.0],
  "azimuths": {"start": 0, "stop": 359, "count": 360},
  "elevations": [0, 15],
  "options": {"quality": "standard", "memory_gb": 24},
  "output": "box.grim"
}
```

* Units are `m`, `mm`, `cm`, `in` or `ft`. Coordinates of the phase
  origin are unchanged by unit conversion. The CLI requires units.
* Use JSON numbers for coordinates, angles, frequencies, material values
  and numeric options. Use `true` or `false` without quotes for switches.
  Duplicate keys, unknown job keys and fractional block indices are refused.
* Frequencies are positive GHz. Angles are degrees. Supply lists or the
  inclusive linear grid shown above. Default elevation is zero. The
  Cartesian product is illuminated monostatically. Set
  `"transmitter": [30, 10]` for a fixed transmitter with a receive grid.
* Binary or ASCII STL has one block. Facet (`.fac`, `.facet`) and Exodus
  (`.exo`, `.e`, `.g`, `.gen`) can have named blocks. Use
  `read_surface_blocks` to inspect names. Classic NetCDF Exodus uses
  SciPy for CDF-1 and CDF-2. The built-in CDF-5 reader supports fixed
  geometry with 64-bit connectivity. A read-only netCDF-4 reader handles
  local primitive HDF5 datasets, including common shuffled and deflated
  connectivity chunks. Unusual layouts may require optional h5py or a
  classic Exodus export. External mesh storage is refused.
  The optional Python arguments `cancel` and `limit_bytes` to
  `read_surface_blocks` enable stop checks and a lower bound on the
  storage needed for triangle coordinates and labels. A solve passes
  these automatically. The check excludes temporary lookup tables
  and the cost of decoding an Exodus database. Cancellation is
  cooperative. Individual file operations, array operations and
  third-party decoders may finish before the next stop check.
  [Reader tests](results/INPUT.md) compare memory and time on
  four encodings of one tessellated surface.
* `*` provides a fallback. The default is a closed PEC in air. Explicitly
  declare open panels as sheets. The side toward the outward normal
  of a simple closed body is `plus`. Its interior is `minus`. Use one
  interface per contact in a partitioned model. Keep region names
  consistent all the way around a junction. Include a named region
  inside every closed shell, even if it is air.
* The solver builds a mesh for each frequency. Preserve the geometry
  and seams in the input. Remeshing cannot infer an absent tip, a
  sealed opening or the intended occupant of an overlapping volume.
  Check the units first if small gaps seem to have closed.

For touching metal solids, give each part a separate block if possible.
For interleaved triangles it can try to close each solid using
[unambiguous edge adjacency](results/NONMATCHING.md). It can also
recover exact matching contact faces or paired planar patches on
identical rims. A union
that seals a cavity removes shielded surfaces. Edge-only or point-only
bonds are ambiguous. Give the contact finite area or leave a real gap.
See the [order and contact tests](results/ORDERING.md).

### Overlapping solids of different materials

Use [insert.json](examples/insert.json) with [insert.facet](examples/insert.facet)
to put a metal post through a magnetic dielectric block. All named parts
must be individually closed. Give each part an explicit `minus` material
and `plus` air. The following containers belong in the job file.

~~~json
{
  "blocks": {
    "body":   {"minus": "host", "plus": "air"},
    "insert": {"minus": "pec", "plus": "air"},
    "cut":    {"minus": "air", "plus": "air"}
  },
  "options": {"solid_order": ["body", "insert", "cut"]}
}
~~~

This extended example requires a third block named `cut` in the mesh
and a `host` definition in `materials`. At every point the **last
covering block wins**. Here the insert replaces the host and the cut
removes both. Omit the cut block and its entry in `solid_order` to use
the supplied mesh. Inspect `solid_partition` with `--plan` before
solving. It reports the input order, the surviving pairs of materials,
and `volume_m3` for every non-air occupant, including hidden ones at
zero volume. The volumes refer to the input geometry before solver
remeshing and any simplification of electrically identical regions.

If the order leaves a sealed pocket inside a perfect conductor,
the solver reports `shielded_faces` and removes those interfaces from
the field calculation. A through-hole remains open. The volume record
still describes the physical materials inside the shield. Look for
`exposed_interfaces` if the active media differ from the input
partition or an exposed hole changes the PEC side convention.

The option requires all the block names exactly once. It works with
scalar and spatial bulk properties and PEC. Use explicit interfaces
for sheets, impedance laws and automatic coating stacks. Leave
`solid_order` out for an already partitioned model. Without a declared
order, conflicting interiors are an error. Very small gaps, a point
bond or an unresolved cut can still make a model unusable.

### Circular cross sections

Regular polygons remain polygons by default, including when a finer
mesh subdivides the flat faces. For bodies detected as complete
rotational strips, `rings.input_sag_m` reports how far the polygon
falls inside the circle through the vertices. The default may merge
redundant CAD samples on a straight meridian before resampling it.
It keeps corners, poles, label boundaries and junctions. Compare
`rings.input_strips` and `rings.mesh_strips` before subdivision.
See the [straight segment trials](results/STRAIGHT.md).

The default angular diagonals break the mirror symmetry of a ring.
For very small cross-polar returns, set `"mirror_rings": true`.
This preserves the polygon and creates four triangles per trapezoid.
Check the plan for the increase in memory and time. On a principal
plane the ideal cross-polar field may vanish. Inspect its magnitude
in meters. A relative dB change at a true zero has no meaning.

On directly solved cyclic grids with scalar laws, `mirror_check` tests
the odd-to-even and even-to-odd reactions. It uses the target's actual
mirror plane even when V and H are rotated away from it. Look at
`maximum_m`, `relative_peak` and the number of eligible `directions`.
A `worst_index` counts from zero in the flattened look grid, elevation
varying fastest. Leakage exceeding −80 dB of the grid peak generates
an alert. No channel is set to zero.

If the input samples true circles, set `"smooth_rings": true` in `options`.
The mesher keeps the original vertices and meridian, adding points
on the circles to control the two-way phase change. This changes the
requested geometry between the vertices. Leave it off for faceted
hardware. The [directional flange study](results/DIRECTIONAL.md)
shows how that distinction can affect a weak return. You can combine
both options. They require recognized rotational strips and the
in-memory cyclic solver.

For a bare metal body of revolution, you can try
`"smooth_rings": true, "ring_extrapolate": true`. This runs standard
and fine resolutions and applies a second-order correction to the
complex amplitude. It enables verification. Use direct frequencies,
monostatic directions, a positive magnetic share and default mesh
sizes. The [four-channel calculations](results/FAMILY_CHANGE.md)
show why weak cross-polar directions can benefit. The
[slot trials](results/ROUND_CHANGE.md) test a different shape.
For [eight more pointed and recessed shapes](results/RING_CUT.md)
the corrected co-polar fields stayed within 0.52 dB of GHOST,
including the weak returns. These comparisons assume circular sections.
The assumed order can fail, particularly near a sharp feature or
a null. The default leaves this correction off.

Read `ring_extrapolation.applied` at each frequency. If the mesh
fails to refine or the proposed correction is too large, the solver
returns the direct fine field with an alert. Strict mode stops on
alerts. Use `result.comparison()` or the
[review command](#review-every-sample) to inspect both direct
fields. The stored `rcs_complex` includes an accepted correction.

For faceted parts with **noncircular repeated sectors**, try
`"algorithm": "dihedral"`. This is an explicit, in-memory option for
surface equations with a rotation order from 3 through 32 and mirrors
through the same axis. The labels and integrated constitutive laws
must follow both generators. The solver meshes one wedge, reproduces
the entire skin and solves angular Fourier systems. It shares the
factors for opposite orders only after checking the relation between
the matrices. The `dihedral` report includes the number of mesh
copies, sampled geometric and rotational errors, maximum relative
reflection error, and the actual LU count and storage. The estimate
allows for an independent factor at every order.

A plane containing a whole face, a short current orbit on the axis,
loss of symmetry during remeshing or an inconsistent matrix check can
prevent this reduction. So can an ambiguous principal axis. Leave
`smooth_rings` and `mirror_rings` off. If detection fails, use
`"algorithm": "auto"`. Use `"symmetry": false` as well for a full
comparison. The [repeated sector tests](results/LOBES.md) compare
against a full matrix on identical triangles. Check refinement
separately.

## Boundary and material choices

Complex properties use `[real, imaginary]`. A plain number means real.
With exp(+jωt) a passive relative permittivity or permeability has
nonpositive imaginary part. Surface impedance is R+jX in ohms, with
positive X inductive.

| Boundary | One block's specification |
| --- | --- |
| Closed metal | `{"minus":"pec","plus":"air"}` |
| Opaque impedance skin | `{"minus":"pec","plus":"air","impedance":[50,25]}` |
| Open PEC sheet in air | `{"sheet":0}` |
| Resistive sheet in air | `{"sheet":"resistance.csv"}` |
| Homogeneous solid | `{"minus":"resin","plus":"air"}` |
| Material contact | `{"minus":"resin","plus":"liner"}` |
| Metal under a drawn material region | `{"minus":"pec","plus":"liner"}` |
| Impedance wall under a drawn region | `{"minus":"pec","plus":"liner","impedance":[80,30]}` |
| Conducting film on a dielectric boundary | `{"minus":"resin","plus":"air","sheet":75}` |
| Sheet inside a homogeneous region | `{"minus":"resin","plus":"resin","sheet":75}` |

Use `"materials": {"resin":{"eps":[2.5,-0.1],"mu":1}}` in the job for
the solid example. Each omitted bulk property defaults to unity. Use
`{"table":"resin.csv"}` instead of the property object to load a GHOST
bulk table. Both impedance and sheet values may name a GHOST impedance
CSV. The reader interpolates real and imaginary parts at frequency and
refuses extrapolation. A direct multi-frequency run loads the CSV
tables and checks frequency coverage before it begins the first
matrix. Use fixed input files throughout a sweep.
Examples include [a resistive plate](examples/sheet.json)
and [its table](examples/resistance.csv).

A uniform scalar solid or coating can have a nonpositive real part
of ε or μ if that property has a strictly negative imaginary part.
For example, use `{"eps":[-2.4,-0.38],"mu":1}`. This trial uses direct
frequencies, the absorbing root and a planar surface-wave check. It
always raises a warning. Use `--verify` and an independent control,
especially if the wave impedances almost match. Mesh refinement
alone did not resolve a near null in [the sphere tests](results/NEGATIVE.md).
Lossless sign changes, extreme interface waves and combinations
with impedance, sheets, volume grids or `prism_intervals` are refused.
Supply measured dispersion over a band. The loader checks loss at
the requested frequencies and does not test causality.

For transmission surfaces with every material nearly air, the
solver computes a second field with air throughout.
It subtracts the numerical leakage of that problem. The extra solve
uses the same mesh, junctions and double-precision current basis.
See [near-air tests](results/CONTRAST.md) for the large errors without
this correction. Read `air_reference` in the diagnostics. When the
removed field is large, repeat at higher resolution and compare
with an explicit `volume_cells` run. A material table may cross the
automatic threshold during a sweep. To keep the correction active
at all frequencies on a purely dielectric or magnetic problem, set
`"air_reference": true`. Interfaces identical to air still disappear.

Small, weakly scattering bodies have an additional automatic
choice for **bistatic** measurements. For one constant scalar
material with |εᵣ−1| + |μᵣ−1| in (0, 0.01], use `minus` for
the material and `plus` for air throughout. At k₀Dn ≤ 0.5
across the whole frequency range, the solver tries
[volume polarization with a mean static correction](results/WEAK_DISPATCH.md).
D is the longest side of the enclosing box, and n is at least
one. Check for `automatic_weak_volume` in the plan. This path
requires at most 8,192 triangles and a feasible automatic grid
of at most 512,000 cells with room for the sweep. A material
table, a monostatic run or customized surface settings keep
the usual surface method. Explicit `air_reference` also keeps
the surface method. Use `volume_cells` for a specific grid.

For weak bistatic measurements, `air_reference.first_order_nulls`
or `static_mean.first_order_nulls` counts receive and transmit
polarizations whose first-order scattering cancels for every
active medium. A [surface warning](results/BORN_NULLS.md) or
volume diagnostic gives the strongest such sample above 1e−12 of the computed peak. Its
zero-based look index runs through elevations first, then
azimuths. The first polarization letter is the receiver.
True multiple scattering can produce a finite signal here.
Treat it as unresolved until you check both formulations.

Use [coated.json](examples/coated.json) for physical shells. List layers
in order from metal toward air. Each has a bulk `material` and positive
`thickness_m` in meters regardless of mesh units. The offset constructor
adds termination walls. Adjacent stacks can differ in depth and material.
At the seam, each material faces its actual neighbor or air. Mitered
corners share the least-squares offset of the covered faces. Inspect the
modeled shape if an actual coating has rounded edges or gaps. For
ambiguous or inverted offsets supply separate, labeled interfaces.
A uniform stack can follow a joined PEC exterior. Fuse intersecting
parts before assigning different stacks to the common surface.
For uniform stacks the noncyclic path transports the original miter
vectors on one remeshed metal support. This keeps neighboring layers
paired even when they are thinner than the chord error. Read the
displacement range in the plan. The default `miter_limit` of 5 rejects
large extensions along a sharp edge. Increase it only if the physical
edge really extends to the intersection of the offset planes. For
example, a setting of 12 allows a 2 mm layer to extend up to 24 mm.

For drawn and generated material interfaces check `acute_wedges` in
the plan. If the smaller opening at an edge is below 60 degrees,
the solver warns even when the offset passes the miter test. The
diagnostic counts one edge per affected material and includes the
total length and smallest angle. A local tip can dominate a weak
return. Check the termination against the part and rerun on a
different mesh. This applies to solid materials as well as coatings.

For a second calculation on a uniformly coated metal part, try
[prism.json](examples/prism.json). Set `"prism_intervals": 1` or a
larger positive integer. This uses Maxwell edge elements in each
layer with two radiating currents at the outer boundary. The
default method uses coupled surface equations at every interface.

~~~text
python -m fullwave examples/prism.json --plan
python -m fullwave examples/prism.json -o prism.grim
~~~

The experimental prism path requires one closed PEC support with
the same automatic stack everywhere. It uses matched triangles
on both sides of every layer. Repeated adjacent identical media
are combined. `verify` and `strict` refine the tangential mesh and
double the interval count per remaining layer. The `prisms` record
gives counts of cells and private field unknowns, volume checks,
minimum Jacobian determinant and setup storage estimate.
On uniform scalar materials the `depth_check` compares the complex plane reflection
of the stack with its linear approximation through the thickness.
A maximum absolute discrepancy over 0.01 generates an alert.
Increase `prism_intervals` for a phase or resonance problem.
This screen omits curvature, the lateral mesh, diffraction and
higher exterior modes. See the [oblique tests](results/PLANE.md).
For a stronger check, compare with a separate surface transmission
run on a finer mesh.

The separate `shear_check` measures how far the prism edges
tilt away from the normals of the first and last surfaces.
For slopes from zero to the largest observed ratio of lateral to
normal motion, it compares discrete normal reflection with the
untilted result at the same thickness. A change above 0.01
raises a tilt alert. It samples a flat model. A fine mesh along
each surface and the correct rim profile still matter.

On a [finned body with long miters](results/SPARSE_PRISMS.md)
two prism grids agreed within 1.47 dB above the floor. The finer
one differed by up to 11.73 dB from a more resolved transmission
calculation. Both grids can share an error. [Tilted edges](results/SHEAR.md)
can distort reflection even when the flat thickness test passes.
Use the actual edge profile and compare both formulations.

For a thin coating with spatial or directional properties see
[gradient_layer.json](examples/gradient_layer.json). The metal and
the thickness of every layer must follow the same stack everywhere.
Inside each layer you can use `diagonal`, `tensor`, an axis gradient,
a property grid or a Python function as described below. With
`prism_intervals` specified, this uses fitted layer elements. Without
it, the solver attempts a Cartesian volume calculation.

~~~bash
python -m fullwave examples/gradient_layer.json --plan
python -m fullwave examples/gradient_layer.json --verify -o gradient.grim
~~~

Use symmetric tensors with positive definite real part and
negative semidefinite imaginary part. Define them in the original
Cartesian axes. Cover the whole fitted stack with a margin. The
solver checks material domains on the incident interface vertices,
face centers and prism integration points. A symmetry of the metal
can be lost in a coating. The solver checks the integrated material
matrix and uses the full basis if needed.

The scalar reflection tests do not apply to this problem. Read
`prisms.tensor_check` for the sampled index, change across each
cell and estimated phase along transverse edges. Review individual
depths under `tensor_intervals`. A thin band of material can fall
between samples. Use direct frequencies and check `--verify`.
Sampled tensor coatings always warn, so `--strict` refuses them.

Leave `prism_intervals` out for explicit interfaces, open or
partially covered supports, bevels and cyclic modes.
A twisted prism or a failed volume check stops the run.
For complex mitered parts, inspect the modeled offset before relying
on either method.

For a uniformly coated part with a flat cap along each sharp convex
ridge, try `"bevel_ratio": 3` in `options`. Supply a value from 2 to
32. This selects the **shape** of the coating. An edge is capped
when its two face planes would meet farther than the ratio times
the local depth. The cap advances one depth along the outward angle
bisector on a straight ridge. The metal stays sharp. Remeshing
repeats the construction and checks the selected ridges. The
`miter_limit` still applies to the final offsets. Review the modeled
shape and use finer controls. The option warns even on success.
Reentrant or branching sharp ridges, ambiguous cuts and partial
coverage require drawn interfaces. A rounded edge needs its own
geometry.

An impedance is a model for a local
field ratio. It cannot generally represent scattering by a resolved
dielectric shell over a sweep of incidence angles.

You can place a local impedance on a metal surface in direct contact
with a named material. Give the metal and dielectric separate, labeled
boundaries, with metal on the minus side of the wall. Use another
block at a change of material or impedance. You can add a sheet at a
separate material contact. The surface solver retains the wall's two
currents and propagates the fields through the shell. See [the radial
checks and the junction test](results/WALL.md).

For a second discretization of an opaque wall, try
`"options": {"dual_wall": true}` in the job or `Options(dual_wall=True)`
in Python. This averages two local wall equations before the solve.
It applies to nonzero scalar and tangential impedances. It leaves
sheets, films and PEC patches alone. On an entire impedance body in
air the two sets of currents then obey electric and magnetic exchange
on a common grid. A change in the result can expose sensitivity.
Both calculations can still miss the physical answer. In the
[exchange tests](results/EXCHANGE.md) averaging helped on one
resolution and hurt on another near matched impedance, so it is off
by default.

### Sheets and opaque skins in the same exterior

Use a block per law. For example, a metal cylinder with a bonded
flange can use the following pair of blocks in the job.

```json
{
  "blocks": {
    "cylinder": {"minus":"pec","plus":"air","impedance":[70,35]},
    "flange": {"sheet":[85,15]}
  }
}
```

A free sheet sees air on both sides. Use zero ohms for a perfect
fin. The mesher imprints intersections and trims the portions
inside the solid. Contact implies a perfect electrical bond along
the seam, with no additional lumped resistance. A sheet with a
resistive law can carry a nonzero electric field along that seam.
Avoid overlapping opaque solids. Supply their exterior with the
correct laws already assigned. For a sheet on a dielectric boundary
instead, specify two distinct media and the sheet on the same block.
Use `verify` to check refinement and inspect the interior field
when a closed body is present. See [the flange checks](results/FLANGE.md).

A sheet can also share space with dielectric bodies or cross their
boundaries. Give both sides the same name for a sheet inside a medium.
Split it into named blocks at each change of surrounding material.
The contact line need not follow existing edges on the dielectric
mesh. A bare `sheet` entry means air on both sides. If the two media
become equal at a frequency, the sheet survives that simplification.
The solver checks the host on every connected patch and reports an
inconsistent label. A reactive sheet in a regional model with a free
sheet raises the standard automatic `minimum` to 4,800. An explicit
value takes precedence. [Sphere checks](results/EMBEDDED.md) include
the coarse misses that prompted this change.

### Spatial and directional properties

Use [fabric.json](examples/fabric.json) for a directional, graded
surface. Both `sheet` and `impedance` take the scalar, diagonal,
tensor, gradient, grid and Python callable forms below. Use ohms.
For a grid file, name its property array `sheet` or `impedance`
as appropriate. Supply a symmetric three-dimensional tensor in the
original Cartesian axes. The solver projects it onto each triangle.
Its tangential resistance must be positive semidefinite and the
projected law must be invertible unless the whole block is PEC.
Split the mesh into named blocks where a finite coating ends. This
local law excludes gain, nonreciprocity, dependence on arrival angle
and nonlocal response. Use physical layers for internal propagation.

The grid must cover the sampled surface after fitting. Include a
margin at the boundary. There is no extrapolation. Inspect
`surface_law` for the minimum nonzero and maximum singular values in
ohms and the largest relative deviation from the panel mean. A
large change within one triangle gives a warning. Variation between
samples can escape this check. Reduce the spacing or delineate a
discontinuity as a block edge. Alignment is off for spatial laws.
Before using a geometric symmetry the solver also checks the
integrated surface impedance. A mismatch disables that reduction.
Forcing `algorithm="cyclic"` on a mismatched law raises an error.

[graded.json](examples/graded.json) uses the experimental volume integral
solver. Give a property as `{"diagonal":[2,3,4]}` or a reciprocal symmetric
`{"tensor":[[2,0,0],[0,3,0],[0,0,4]]}` in the original Cartesian frame.
Entries may be complex. Assign graded values with `axis`, `at_m` and
`values`. For three-dimensional data use `{"grid":"medium.npz"}` for
the property. Save coordinate arrays `x_m, y_m, z_m` and the corresponding
`eps` or `mu` array, with those three axes first and optional final axes
of shape `(3,3)`. Cover the occupied cell centers. In Python a callable
`property(points_m, ghz)` can return a scalar, a tensor or one of either
per point. A high-contrast or unresolved model can be refused. Inspect
the field changes before using the extrapolated amplitude.

When every region is homogeneous and isotropic, the solver can
recognize a constant diagonal or full tensor that is exactly a
scalar times the identity. This also works on one-axis profiles
with identical tensors at every knot. An NPZ law can take this
path when **every** grid value is identical and isotropic. For
either bounded form the property must cover the material's entire
box before conversion. An automatically offset coating with a
bounded law keeps its spatial treatment. The solver uses the homogeneous
surface formulation and lists the reduced properties under
`constant_bulk_properties`. It never infers uniformity from a
sample of a callable or grid. On tensor inputs set `volume_cells`,
choose `volume_extrapolate` explicitly, or choose a nondefault
`volume_iteration` to keep the volume calculation. A request
for fitted prism layers is also preserved. See the [high-contrast
comparison](results/HIGH_CONTRAST.md) for a case where even
extrapolation on a fine volume grid missed by more than 8 dB.

For a thin band, include every change of slope in the material table.
The volume solver integrates those changes within a cell. A profile
along one axis uses separate normal and tangential responses. More
general grids use a volume average. See `volume_sampling` for the method,
changed cells and maximum change from the center value. These local
models do not resolve propagation through a layer. Prefer actual
interfaces for uniform layers. Python functions must accept sample
points throughout occupied cells, including off-center probes. The
solver checks for a profile along one axis and samples that profile
adaptively. For general functions it uses cell centers. A function
can hide a feature between probes even with `verify`. See the
[thin-band test](results/SUBCELL.md) and [translated bands](results/MOVED.md).

A plan checks each NPZ header for array shape, type and uncompressed
length. It includes the decoded values, coordinates and a temporary
read buffer in `sweep_bytes`. The separate `material_grid_bytes` entry
shows that contribution. Each file and property pair has one shared
interpolator in a run. Automatic bulk sizing reads admitted property arrays during
planning. Surface laws and explicit volume resolutions still use
the headers alone for file admission. A plan can miss errors in
a deferred array or in coverage of individual occupied cells.

Use real numeric coordinates and finite numeric arrays for spatial
grids. Equivalent constant scalar, diagonal and full tensors cancel
across a redundant internal boundary. Linear gradients must agree
in axis, breakpoints and all entries. For a cut through one medium,
use the same material name wherever possible. Separate grid files,
tables or Python functions need not be recognized as identical.

For a volume solve, `cell_fractions` compares the integrated volume
of each material in the grid with its signed triangle volume. The
[geometry tests](results/CELL_FLUX.md) include oblique faces and a
through-hole. This checks the space occupied by the input geometry.
You still need enough cells for local field variation, material
gradients and close interfaces. A perfectly integrated sliver may
have a poor current approximation.

The automatic volume grid targets 12, 24 or 32 cells per estimated
internal wavelength at survey, standard or fine quality. See the
[resolution trials](results/ELECTRICAL.md) and the
[spatial file comparison](results/GRID_WAVES.md). The plan uses constant
tensors, linear profiles and bulk tables. With automatic bulk
sizing it also scans the NPZ knots needed for trilinear
interpolation in the material's box, including the bracketing
knots. This can overestimate the index of a thin or curved part.
The plan lists deferred properties, including Python functions, in
`volume_resolution.unresolved`. Check `cells_per_wavelength` in
the same diagnostic after sampling. If necessary, increase
`volume_cells` and compare the results. A specified count is a
minimum across the longest side. It overrides the internal target
and still observes the minimum for free space.

For one volume material in air, a small electrical size changes
how the solver estimates the boundary direction and chooses
the grid. Let D be the longest bounding box side and n the
known planning bound on refractive index, at least one. When
k₀Dn ≤ 0.5 the solver takes centered differences of clipped
cell fractions. The automatic grid also provides at least
2, 4 or 6 cells across the mean thickness 2V/S at survey,
standard or fine quality. A specified `volume_cells` replaces
this thickness target. See [the depth tests](results/CELL_DEPTH.md)
and inspect `volume_resolution.interface_normal` and
`mean_thickness_cells`. A thin feature can still be much
smaller than this average.

A weak, uniform volume material in this size range gets an
additional check. For 0 < ‖εᵣ−I‖₂ + ‖μᵣ−I‖₂ ≤ 0.01, the
solver tightens the iterative tolerance. With up to 8,192
triangles it also computes the mean static response on the
actual boundary and adjusts the grid operator. Inspect
`static_mean.applied` and `relative_shift` after a solve.
If the integral fails a trace or positivity check, the
solver warns and keeps the cell response. Such a warning
matters most in a polarization where the first scattering
term vanishes. See the [tilted prism checks](results/WEAK_BOXES.md).
Neither this correction nor its trace test certifies a weak
look. Very small fields can depend on roundoff, faceting and
higher orders of scattering.

Larger bodies, multiple bulk materials, mixed conductor problems
and properties whose index bound is unknown use nearest facets.
This includes an NPZ file with an explicit grid count when
planning defers reading its knots. Check for artificial steps
if a sweep changes interface methods. Recheck weak returns with
the [independent transmission approach](results/DUAL_FIELDS.md)
when the material is a single scalar dielectric or magnet.

Where several triangles tie for closest on a single material
against air, a [checked symmetry of the skin](results/TIES.md)
can help resolve which direction to use. If present,
`interface_projection` reports the number of geometric
symmetries and the affected cells. This check works independently
of `symmetry`. A spatial material can still prevent any field reuse.

The volume solver skips empty padding during the Cartesian FFTs and
applies the electric and magnetic Green tensors in the native library.
See [performance and field checks](results/FFT.md) for the repeated
products and full runs at the same resolution. The library stores
[one octant of the Fourier tensor](results/OCTANT.md) and reflects
its entries as needed. The plan includes `fft_shape` for the padded
grid and `estimated_spectrum_bytes` for the operator alone. After
a solve, `spectrum_bytes` gives the actual operator size.

On direct volume sweeps the solver can reuse the clipped mesh at
nearby frequencies within the same call. Read `volume_reuse.mode`
and `volume_reuse.reused` to see whether it kept geometry or also
the constant contrast tensors. Tables and spatial laws still run
at each frequency. The plan budgets this extra storage only when
there is room. The time estimate assumes a fresh grid.
[All seven test sweeps](results/VOLUME_SERIES.md) gave identical
complex fields with and without grid reuse.

For at least four strictly increasing or decreasing frequencies,
GMRES can start from previously solved currents. Each new frequency
still has its own matrix and final residual check. See
`volume_prediction` in the plan and results. A failed prediction
gets a retry from zero. Set `"volume_prediction": false` for an
independent comparison. For long [angular cuts](results/VOLUME_CUTS.md)
only identical incident rays and polarizations can reuse a saved
solution. Changing the sample count resets those histories. The
extra directions at nulls or after failed checks can use any slots
left over. Jobs with a conductor, a sheet, `verify`, `strict` or a resume directory
omit the prediction, as do primary short-recurrence solves and
jobs without room for previous solutions. See the
[frequency tests](results/VOLUME_SERIES.md).

The volume solver checks the residual of the original polarization
equation after every solve. With `volume_iteration` set to `"auto"`,
the default, it normally starts with GMRES. When the estimated
workspace would exceed your memory limit it tries a smaller basis
or a short recurrence. Set `"compact"` to request this behavior
from the start. Set `"gmres"` to keep the original restart length
and disable automatic retries. Coupled wall problems always use
GMRES. See `volume_iteration` in each diagnostic for the planned
iteration, estimated saving, retry counts and reasons. A small
residual indicates convergence on that grid. For an accuracy check
compare grids or use an independent scattering solution.

The [volume time estimate](results/VOLUME_TIME.md) assumes a
dedicated core and one attempt per column. The plan gives the
assumed count in `volume_iteration.estimated_steps`. Compare with
the measured `max_iterations` after the run. Heavy CPU contention,
callable and NPZ properties or a resonance can make the run
substantially slower.

A bulk medium can also touch or surround a closed PEC. Use a named
metal interface with `minus` set to `pec` and `plus` set to the adjacent
medium, or use a layer stack. This selects an experimental coupled
volume and surface solve if a property varies or `volume_cells` is set.
With homogeneous materials, prefer the transmission surface solver
by leaving `volume_cells` unset.

The coupled method uses a dense in-memory conductor factor and a dense
transfer matrix, even when the volume grid is large. Use `algorithm` set
to `auto` or `dense`, omit `scratch_dir`, and check the plan. A closed
wall uses automatic interior constraints. The closed PEC magnetic share
and user-specified CHIEF option do not control this path.

For a sheet in a graded solid, give both sides the solid's name.
For a conducting film on its surface use that solid and air. For
an opaque impedance wall in the solid use `{"minus":"pec","plus":"host",
"impedance":[80,30]}`, replacing `host` with the material name. A
separate sheet in air can still use `{"sheet":75}`. Name separate
patches where the host changes. Each law may be a scalar, table or
reciprocal tensor. Use scalar `sheet: 0` for a perfect conducting sheet.
A disconnected closed sheet at zero ohms through the sweep excludes
the enclosed volume. A closed PEC also works with a spatially varying
coating on its exterior.

The sheet and volume combination is experimental and always raises
a warning. With a sheet inside one named material, the volume method
refuses strong reactance and high material contrast. A small residual
can accompany large field errors. See [the exact sphere comparisons
and rejected variations](results/CELLS.md). High contrast is checked
after sampling the material during the solve. A successful plan only
checks the geometry and estimated resources.

Check `conductor.held_max`, `conductor.boundary_residual` and
`mean_thickness_cells`. Verification refines both discretizations.
For a thin or graded region, increase `volume_cells` and compare
again. A change in the conductor mesh alone can destabilize a coarse
volume solution. If the volume grid and surface mesh are incompatible
the solver stops. Automatic volume extrapolation is disabled for the
coupled method.

## Accuracy, speed and limits

Choose settings in `options`. CLI switches `--quality`, `--power-check`,
`--verify` and `--strict` override job defaults.

| Option | Meaning |
| --- | --- |
| `quality` | `survey` is for screening. Start at `standard`, then run `fine` for shorter edges and higher integration order. |
| `verify` | Repeat on a finer mesh, return the fine solution and keep the signed dB and complex field changes per sample. The volume solver and the optional coating-free circular correction can extrapolate after the comparison. |
| `strict` | Request verification and refuse a result with outstanding alerts. An alert-free result can still have discretization error. |
| `spacing`, `grading`, `minimum` | Override the target edge in local wavelengths, feature-to-bulk edge ratio, and minimum target resolution based on total area. The final number of currents can differ. A bulk edge target longer than the survey target triggers an alert. See [two large misses](results/BAND_DETAIL.md) despite power balance within 0.5%. |
| `near_tolerance` | Optional control of ordered near-panel integration, e.g. `0.0001`. Expect substantial extra cost. Look at `near_integrals`. |
| `share` | Closed metal magnetic share. Zero enables an electric-only trial with a resonance warning. |
| `algorithm` | `auto`, `dense`, `hierarchical`, `axial`, `symmetric`, `cyclic`, `dihedral` or `loop_tree`. Complete regular rings can use Fourier sectors. Long PEC bodies can use [automatic axial compression](results/CROSSOVER.md). Other in-memory surfaces normally start with dense LU when it fits. |
| `prism_intervals` | Optional positive number of linear edge-element intervals for a complete metal-backed stack. See [scalar](examples/prism.json) and [tensor](examples/gradient_layer.json) examples. |
| `smooth_rings` | False by default. Interpret complete regular rings as sampled circles. Requires in-memory cyclic symmetry and the same law around every strip. |
| `ring_extrapolate` | Experimental two-grid field estimate for smooth circular PEC bodies. Requires `smooth_rings` and the automatic standard resolution. See [circular cross sections](#circular-cross-sections). |
| `memory_gb`, `scratch_dir` | RAM budget in decimal GB. Set a directory on a local drive for temporary factors. Use `algorithm: hierarchical` with scratch for compressed pieces. Always check the plan first. |
| `precision` | `auto`, `double`, or `mixed`. Dense mixed LU checks and corrects solutions using the original double matrix. Compressed single factors have a separate projected residual test. |
| `factor_tolerance` | Optional looser factor with iterative current correction against the retained hierarchical matrix. See [the sweeps](results/DEFECT.md). |
| `correction_cache_gb` | Optional decimal GB of RAM for decoded operator blocks during current correction with disk storage. See [cache measurements](results/WARM.md). |
| `projection_looks` | Maximum number of independent monostatic directions to group after projection. Optional with symmetric disk factors and no CHIEF constraints. |
| `defer_merges` | Delay axial or symmetric disk compression of adjacent strips to factor time. Off by default. More scratch space may be needed. |
| `rank_tolerance`, `leaf_size` | Local hierarchical approximation and subdivision controls. Tighter rank tolerances increase memory demand. The tolerance does not control RCS error. |
| `symmetry`, `align`, `fit` | Enable or disable symmetry, a stable geometry frame and CAD chord correction. Set `weld_m` for an explicit absolute vertex tolerance in meters. |
| `gap_refine` | True by default. Look for close facing portions of the outer skin, refine near curved gaps and limit fitting motion. Inspect the optional `clearance` report. On regular PEC rings, standard and fine also grade the lips and walls of recognized deep rectangular grooves. Open sheets use separate mesh rules. See `opposed_air` and `grooves` for sampled facing patches and groove dimensions. |
| `smooth_check` | Optional. Evaluate how motion toward a smooth surface fitted through input vertices could change each monostatic channel. Leaves direct results unchanged. See [smooth bodies](#smooth-bodies). |
| `geometry_tolerance` | Optional positive limit on sampled remeshing error, in radians at the free-space wavenumber. For example, `0.04` requests local retries where the sample test fails. Refuse the grid if the test still fails. Forces ordinary surface triangles. Omit for a single remesh with geometry warnings. |
| `tip_refine` | Set true for a longer zone of smaller triangles at isolated tips. The test runs on the whole skin before symmetry cuts, works through local gap and fin grading and limits movement of the tip during the surface fit. Read `tip_refinement`. This selects the ordinary triangle mesher even on a round body. Incompatible with cyclic ring settings and volume materials. Default false. See [tip trials](results/TIPS.md). |
| `fin_refine` | Refine creases beside thin closed walls. Automatic on standard bare PEC unless you set `spacing`, `grading` or `minimum`. Choose true to request it at other settings, false to disable it. When a rim is found, cap the automatic bulk spacing at 0.16 wavelengths and the rim size at 42% of that bulk spacing. Explicit `spacing` takes priority over the bulk cap. Inspect `fin_refinement`. Free sheets and regular rotational meshes have separate rules. See [the fin measurements](results/FINS.md) and [independent controls](results/RIMS.md). |
| `compress_rhs`, `angular_interpolation` | Select independent excitations and check angular interpolation. Disable both for all requested columns apart from symmetry. |
| `frequency_tolerance` | Optional checked frequency interpolation for combined-field PEC and eligible scalar material surfaces. Omit for direct frequency solves. Incompatible with `verify`, `strict`, `power_check`, zero `share`, spatial surface laws and volume media. |
| `band_mesh` | Size each eligible band at its highest frequency with an upper bound on the material index. Automatic with `frequency_tolerance`. Set true to compare direct frequencies on the same mesh or false to size each frequency separately. |
| `interior_points` | Off-surface consistency checks on closed boundaries. Zero disables them. No finite set can detect every spurious mode. |
| `power_check` | Optional. Use `lossless` to check energy conservation or `passive` to test for apparent gain with any input polarization. Requires solved currents at each frequency. |
| `chief_points` | Add interior electric field equations on a closed PEC or impedance skin. Defaults to zero. See the reciprocal surface option below. |
| `volume_iteration` | Choose `"auto"`, `"gmres"` or `"compact"` for volume solves. This setting does not select a discretization. |
| `volume_basis` | Use independent incident directions to start compact volume solves. Default true. |
| `volume_images` | Store and combine the corresponding FFT responses with direct checks. Default true when space permits. |
| `volume_prediction` | Start eligible direct volume solves from previous frequencies. Default true. No frequencies are skipped. |
| `volume_cells`, `volume_extrapolate` | Select a volume grid by count across the longest side and choose whether to extrapolate. Allow at least twelve cells per free-space wavelength. An explicit count overrides automatic material sizing. |
| `air_reference` | Automatic on transmission surfaces when every non-air medium has abs(εr − 1) + abs(μr − 1) below 0.1. Choose true to force or false to disable. Requires double-precision dense, cyclic or low-frequency loop and tree factors without conductors, walls or sheets. Disk-backed dense factors are allowed. |

For a large body, try one survey frequency with
`{"quality":"survey","algorithm":"hierarchical","scratch_dir":"scratch"}`.
Create the directory first. A lossless 3-D volume or electrically large
open sheet can exceed desktop resources. Split frequencies or looks to
reduce sweep workspace. Splitting the angles cannot shrink a single
matrix. Hierarchical ranks depend on the shape and frequency and can
exceed preflight assumptions. The implementation stops at its storage
checks and does not silently relax the requested tolerance.

For bare metal, `auto` can start with compressed axial factors when
the long axis is fixed by symmetry and the reduced matrices are large.
This changes the residual test. Use `algorithm: dense` if you want
the uncompressed matrix entries retained for a full residual check in
each sector. Adding `scratch_dir` to `auto` selects disk LU. To spill
compressed factors instead, choose the algorithm explicitly.

When a coarse target leaves a thin crease ungraded, the planner
can report `thin_wall_check`. Read `minimum_m` as a sample of
the inward distance across a wall. The outward gap scan is
separate. Try `"fin_refine": true` and `--verify`. The
[platform controls](results/RELEASE.md) show a large mesh
change with a small matrix residual. A missed crease is possible
when a wall or detail lies between sample rays.

### Smooth bodies

When the input approximates a smooth surface, `--smooth-check`
adds a warning based on the solved currents and local curvature.
It fits a quadratic to the vertices around each input face and
estimates the effect of a small normal displacement. Its accuracy
depends on the input tessellation. **Use this only for smooth
closed bodies** separated by air. They may be bare metal, have a
uniform scalar surface impedance per body, or be filled with a
homogeneous isotropic material of positive real ε and μ.

~~~text
python -m fullwave job.json --plan --smooth-check
python -m fullwave job.json --smooth-check --verify -o smooth.grim
python -m fullwave.review smooth.grim --motion --csv sensitivity.csv
~~~

In Python, set `smooth_check=True` in `Options` and use
`result.smooth_flags()` to get the Boolean mask with the same
axes as `result.field`. The answer is the direct field, including
at flagged samples. No estimated correction is added. This option
uses direct angles and frequencies. Budget space to keep the
current for each independent look. The command line prints the
estimate before assembly. Use `--plan` first on a large problem.

A flag means that the magnitude of the estimated complex change
exceeds the field change needed for a 3 dB reduction. This can
happen from phase alone. The `smooth_check` diagnostic records
the maximum estimate, the input fit, and a separate measure at
numerical zeros. With verification, the mask includes both grids.
`--motion` exports `smooth_final`, `smooth_coarse`, `smooth_any`
and `either_flag`. The last also includes the angular test.
A flag on either grid participates in strict refusal.

The check refuses detected creases, changes of material within
one surface, junctions, volume grids, layers, spatial wall laws,
CHIEF, cyclic, low-frequency and air subtraction solves. Use a
direct triangle method such as `algorithm="dense"` on a small
body with circular rings. A coarse or irregular input, a poor fit
or disagreement about the outward normal can also stop the check.
Some sharp details may evade detection. On [the asymmetric test
cases](results/STAR_MOTION.md), combining the two warnings still
missed errors above 3 dB on the lower-resolution input. Compare
against a better input tessellation and an independent control.

## Reading results

The `.grim` file is an unpickled NumPy archive in GRIM version 2 raw
field format. `rcs_complex` has axes azimuth, elevation, GHz, polarization.
The order is VV, HH, VH, HV, receiving letter first. The mesh's original
coordinate origin sets phase. With unit incident field the outgoing wave
is F exp(−jkR)/R. `4π |F|²` is RCS in m². For a fixed transmitter the
grid describes receive angles. Additional metadata records that mode and
the transmit angles. Use the original archive for that distinction.

```python
import json
import numpy as np

with np.load("examples/box.grim", allow_pickle=False) as a:
    fields = a["rcs_complex"]
    sigma_m2 = 4 * np.pi * np.abs(fields)**2
    with np.errstate(divide="ignore"):
        dbsm = 10 * np.log10(sigma_m2)
    for row in json.loads(str(a["full_wave_diagnostics_json"])):
        print(row["ghz"], row["alerts"])
    if "full_wave_change_db" in a:
        change = a["full_wave_change_db"]
        print(np.unravel_index(np.argmax(abs(change)), change.shape))
```

A positive change means that the finer mesh increased RCS. Near a null,
inspect the absolute complex field as well. Monostatic cross-polar
reciprocity, interior cancellation, linear residuals and mesh comparisons
diagnose different errors. No single indicator is sufficient.

Read `geometry_change` in the surface plan to find a detail moved
by remeshing. The `input_to_mesh` and `mesh_to_input` entries give
the worst sample in each direction. `source_m` and `closest_m` are
points in the original coordinate frame in meters. `kind` identifies
a vertex, midpoint or triangle center. The `boundary` index is internal
after geometry repair and merging of equivalent media. A rim test also
checks material seams and junctions within each boundary. A sampled
displacement over 0.08 radians in air or a changed presence of rims
generates an alert. See [the geometry checks](results/GEOMETRY.md).
This measures movement from the prepared input. A detail absent
from the input cannot be detected.

Use `"geometry_tolerance": 0.04` for a job with a small detail or a
sensitive material seam. The solver first makes the ordinary mesh.
It can then remesh the prepared input up to four more times with
shorter target lengths near the missed sites. Each trial repeats the
full displacement audit. This can increase planning time and the
current count. A failed target or a change in rim presence stops
the job. See `geometry_change.refinement.passes` for the measured
error and triangle count on every attempt. A shared frequency mesh
uses the highest frequency of its band. Explicit cyclic settings and
volume materials are incompatible with this option. The limit applies
to the sampled geometry in air. It cannot bound RCS error, guarantee
a continuous distance bound or account for a shorter internal
material wavelength.

With `--verify` or `--strict` the surface plans record `surface_resolution`
on both grids. Look for `mesh_comparison` on the second grid. Its
`panel_ratio`, `edge_ratio` and `target_ratio` are the panel count,
area-weighted RMS longest edge and requested spacing on the second
mesh divided by the corresponding values on the first. If the requested
spacing reaches its lower limit, the second mesh can gain currents near
creases with no reduction in bulk spacing. An exact repeat, a failure
to add panels or currents, or a failure to shorten either length
generates an alert. In that case compare separate runs with different
`minimum` and `spacing` settings. A reduction in both lengths cannot
guarantee that a particular detail improved.

With verification, read `check_worst` in each diagnostic for the
largest absolute dB changes. Each entry names the original azimuth,
elevation and channel. `main` goes down to −40 dB, `weak` from
below −40 dB through −80 dB, and `deep` below −80 dB, using the larger
of the two local amplitudes and the fine-grid peak. These two
weaker groups together make up `check_weak_samples`. An absent group
had no samples. For magnitude changes under the warning threshold,
`phase` identifies the largest additional flagged complex change
relative to the larger amplitude. An undefined phase is null.
The terminal shows the worst main case, changes over 3 dB in the
two weaker groups, and any additional phase flag before a strict
refusal. Changes below −80 dB can be numerical noise and do not
trigger refusal on their own. For either extrapolation option these
comparisons use the direct fields.

### Review every sample

Run the following from this folder. The second command prints a JSON
summary by frequency and writes all the directions and polarizations,
including zeros and weak returns, to a CSV file.

```text
python -m fullwave examples/sheet.json --verify
python -m fullwave.review examples/sheet.grim --csv errors.csv
```

The sign is fine minus coarse. Use `fine, coarse = result.comparison()`
in Python. The archive keeps `full_wave_change_complex` in meters and
`full_wave_change_db` in dB, both before any extrapolation.
The review command undoes that extrapolation to recover the direct
grids to roundoff. It holds both fields in RAM.

To see how much extrapolation alone moved the delivered field,
run `python -m fullwave.review output.grim --correction --csv correction.csv`.
This reports the returned field minus the direct fine field. It
uses the fine field to set the peak and classify weak returns. The
CSV contains both phasors and the signed magnitude and phase changes.
The command requires an applied correction at one or more frequencies.
Other frequencies have a zero scale and unchanged fields. Review
separately from `--motion` or `--reference`. Warnings on either
contributing grid count for `strict` when extrapolation is applied.
See the [comparison with exact fields](results/EXTRAPOLATION.md).

On a verified surface run, `point_flag` marks a magnitude or complex
change that exceeds the local threshold at a visible return. A return
is visible here if either grid reaches −80 dB of the fine peak.
`local_change_m` is the largest absolute change at this angle or
nearby on either angular cut, in the same channel. `angular_extra`
marks a visible return that passed the point test and might change by
more than 3 dB under a perturbation of that size. Check both columns.
The `check_angular` diagnostic includes `window_deg`, counts and
the most sensitive additional sample. This warning cannot bound the
error. See the [calibration](results/CALIBRATION.md) and
[missed aircraft errors](results/WARNINGS.md). Those three columns
stay blank for older archives, direct external comparisons and volume
grids without this screen. The separate `complex_flag` column applies
the complex threshold even below −80 dB.

A separate geometric check is available even after a single direct
surface solve. To list all looks of the surface grids that have this
diagnostic, run

~~~text
python -m fullwave.review output.grim --motion --csv sensitivity.csv
~~~

For each grid, `final_proxy_m` or `coarse_proxy_m` scales the
difference between this magnitude and a larger nearby one by
a sampled phase displacement. This is a sensitivity indicator in
meters. It can be large even at an accurate answer. `motion_flag`
is the union of the two flags if two grids exist. `final_m` is the
magnitude on the last direct grid before any extrapolation.
`geometry_sensitivity` in the frequency diagnostics gives the count,
angular window, phase scales and largest flagged proxies. A frequency
without a direct surface test is marked unavailable in the summary
and omitted from this CSV.

Check an alert by inspecting the input tessellation, refining the
surface and changing the angular step. Angular neighbors can be
sparse or absent. An intentional polygon can trigger a warning from
its radial difference to a circle. See [the comparison with
independent controls](results/MOTION.md) for missed errors and the
number of false alarms. The warning participates in strict refusal.
It does not modify the direct field.

The [finned-body verification](results/CHECKED.md) compares the
alerts with errors against two numerical controls, one look at
a time. The controls themselves differ by more than 6 dB at a weak
3 GHz return. Inspect the disagreements before using either as
an acceptance reference.

Use `python -m fullwave.review test.grim --reference control.grim --csv errors.csv`
to compare **stored** results, even without verification. The sign
is test minus control. Both files must have matching FULL_WAVE phase,
amplitude and polarization metadata, the same transmitter and the same
axis values. Reordering is allowed. Check the physical origin and units
yourself. There is no registration, rescaling or interpolation.

To enforce the magnitude targets before replacing a result, supply
an independently computed control with the same conventions. For
example, use `python -m fullwave job.json --require-agreement control.grim`,
or `answer.save("out.grim", require_agreement="control.grim")` in
Python. The control must be a separate file. The CLI checks its header
before assembly, including with `--plan`. Publication checks the saved
field, including any extrapolation, in two passes over the control. It
holds blocks of that field and the axis mappings in RAM. At **each**
frequency all magnitudes, including weak ones, must agree within 3 dB.
At least 99% of control samples through −40 dB must agree within 1 dB.
On failure the message names the worst direction per failing group.
On success `full_wave_agreement_json` records these scores in the output.
Call `answer.require_agreement("control.grim")` to check without saving.
Use `--resume` to retain completed frequencies if a comparison fails.

A control may itself be wrong. The gate checks magnitude agreement
only. Review complex errors and phase separately, including near nulls,
and use `--strict` as well to refuse internal warnings.

Each frequency has one peak across its channels. A sample through
−40 dB counts if either grid reaches that level relative to the fine
peak. With an external control use its values alone for the cutoff.
For the dB ratio, clip each amplitude at 10⁻¹⁵ of the peak. Leave
undefined phase blank. Inspect `absolute_error_m` at a true zero.
`complex_flag` checks the distance between the two complex numbers
relative to the larger magnitude. It catches changes that magnitude
alone misses. See [these phase examples](results/COHERENCE.md).

### Electrically small conductors, sheets and material regions

Let D be the longest side of the input body's bounding box in the
working frame and k₀ = 2π divided by free-space wavelength. Below
k₀D = 0.001, `auto` switches bare conductors and scalar resistive
sheets in air to the [loop and tree electric equation](results/LONG_WAVE.md).
Each [sheet load](results/SHEET_LIMIT.md) can be zero, a constant
or a table. Require R ≥ 0.1 |Z| at each frequency on this path.
A free sheet may attach to bare metal. An opaque impedance wall
needs the ordinary equations.

For closed regions with uniform, scalar, positive-index media,
`auto` also balances both currents below k₀D = 0.001.
[The transmission method](METHOD.md#low-frequency-transmission)
supports touching regions, buried boundaries and physical layers
on PEC. Every connected regional boundary must have no handles,
pinched nodes or free edges. A hollow shell can have separate
inner and outer skins. Use regular material interfaces without
resistive films, opaque impedance laws or a prism discretization.
For near-air materials the companion transparent solve uses
the same stabilized basis. Inspect `loop_tree.electric`,
`loop_tree.magnetic` and `loop_tree.regional_skins` in the run
diagnostics. The number of regional skins counts both sides
of a transmission interface.

For 1e−10 ≤ k₀D ≤ 0.5 you can also select
`"algorithm": "loop_tree"`. It solves the full mesh in memory,
in double precision. Check the forecast first. The method uses
direct frequencies and all requested directions. It skips symmetry
reduction, angular interpolation, incident compression and the closed-metal
combined-field correction. Do not combine it with a scratch directory, CHIEF, mixed
precision, ring extrapolation or frequency interpolation. Other
surface laws still have the original lower limit. DC is outside
the solver's range.

An input [coordinate symmetry](results/AXIS_CYCLE.md) can protect
a deep minimum. For free scalar sheets in air, `auto` can also
use the stabilized method up to k₀D = 0.5 when cycling x, y, z
preserves every labeled input triangle but fails on the generated
mesh. The plan then shows `axis_cycle.frames`. One factorization
serves the three rotated illuminations. The solver restores the
origin phase before averaging, and warns about large changes.
See the [automatic sheet checks](results/CYCLE_FIELDS.md).
For material regions already using the stabilized equations, the
same [three rotations](results/DUAL_ORBITS.md) require matching
face orientation as well as labels. The power check uses the
corrected first illumination in each frame. Interior probes use the
original currents. On the coarsest two-layer ball the main error
still exceeded 3 dB. Check the layer thickness and refine.
Set `symmetry=false` to opt out. This does not correct general
mesh errors or label mismatches.

A small `relative_residual` in the scaled system does not measure
surface or edge resolution. With `power_check` enabled, see
`dipole_check` for the leading electric and magnetic contributions
to integrated radiation in m². At very small sizes, cancellation
in the forward wave can spoil the extinction estimate. The code
keeps the power warning and marks `extinction_uncertain`. Compare
the dipole prediction with integrated radiation using
`dipole_check.relative_change`. Small differences test the radiation
calculation only. For a resistive sheet, `power_check.sheet_loss_m2`
gives heating from the currents and `relative_sheet_mismatch` compares
it with optical absorption relative to total power. Near the upper end of the range, physical higher
moments can make the difference appreciable.

### Energy balance

For example, add `--power-check lossless` to a bare-metal run or
`--power-check passive` for an absorber. This integrates radiation
over a sphere for **one solved direction** without a second
factorization. It checks arbitrary combinations of the two input
polarizations. The extra directions and memory appear in
`power_plan`. For large electrical sizes, check this cost first.
The result appears in `power_check` in the diagnostics.

With a fixed transmitter the check uses that transmitter. Otherwise
it uses the first independent illumination after any symmetry and
angular reduction. The `direction` vector points toward that
transmitter. The two rows of `basis` give the corresponding electric
vectors in the input coordinate frame. `absorption_eigenvalues_m2`
gives the range of apparent absorption over all incident polarization
states. A large positive value is allowed for a passive material.
The volume checks apply before extrapolation. Frequency interpolation
and power checks cannot be combined. See [the tests](results/POWER.md)
for full-sphere comparisons. A power balance cannot isolate a bad
backscatter direction.

## Tests and rebuild

Run from this folder in the repository for the complete tests. A
standalone copy can skip checks that require the GRIM checkout.

```text
python -m unittest discover -s checks -t . -p "test*.py" -v
python -m unittest checks.long -v
```

The Windows workflow also checks the shipped libraries and volume
iteration with NumPy 1.26.4 and SciPy 1.11.4. To repeat this
compatibility check, use a fresh Python 3.11 or 3.12 environment.

~~~text
python -m pip install numpy==1.26.4 scipy==1.11.4
python -m fullwave.selftest
python -m unittest checks.compat -v
~~~

To check the main comparison tables without a numerical solve, run
`python -m checks.audit`. This replays the saved complex amplitudes
with NumPy and verifies the [summary](results/ACCEPTANCE.md).
`python -m checks.catalog --check` also checks the evidence index,
local links and record formats.

The distributed binaries suffice for these commands. To verify a build,
put Zig 0.13.0 on PATH or install it in a separate build environment.

```text
python -m pip install ziglang==0.13.0
python native/build.py
```

The builder cross-compiles both targets and checks the source manifest
and binary bytes. Use `python native/build.py --install` only when
intentionally updating the checked-in binaries and hashes. For additional
external comparisons and machine-readable results, see [METHOD.md](METHOD.md)
and [LOG.md](LOG.md).

The [processor checks](results/PORTABLE.md) include a complete small
Linux solve on emulated Nehalem, Sandy Bridge and Haswell CPUs. They
exercise the actual runtime instruction dispatch.

### Axial assembly and its checks

For a long object, `algorithm="axial"` builds a spatially ordered
hierarchy. It tries row interpolation for separated blocks, checks unseen
columns and sampled rows, and integrates directly on failure. This check
is statistical. Inspect `diagnostics[i]["hierarchy"]["axial"]` for the
actual integrated entry count, checks and rank. On a short object or
an incompatible symmetry it uses directly integrated blocks. Compare
with `hierarchical` or `dense` on a smaller sweep before relying on it.
For a sufficiently wide source interval it may split off a far end
and integrate the rest directly. When present, `hierarchy.axial.split`
counts trials, accepted splits and skips due to limited RAM.
Use `scratch_dir` to spill unfinished strips to a temporary file.
The plan gives a disk allowance. You can set `scratch_gb` to a lower
hard cap for the compressed algorithms. A lower cap carries the risk of
stopping during assembly. The solver warns before starting and removes
its temporary file on refusal or cancellation. On disk, sufficiently
large axial and reciprocal sweeps can combine completed strips early.
A cap below the forecast also enables extra compression attempts
within large blocks. Inspect `hierarchy.axial.early_merge` for their
storage costs. When an axial or symmetric solver actually fills
the file, whole blocks can stay in spare RAM, up to the reported
`hierarchy.ram_retention_limit`. The amount still in memory at the
end of assembly is `hierarchy.axial.resident_matrix_bytes`, when
present. The working RAM limits
and high-water marks for blocks are separate for assembly, factorization
and substitution. These track solver arrays and omit the rest of the
Python process, which has its own allowance in the plan.

For a long factorization the progress count gives completed nodes
in the planned tree. A large dense factor can take much longer than
many small nodes. `hierarchy.factor_profile` records wall seconds per
sector for combining blocks, expanding dense subtrees, factoring
them, joining child factors and transferring data between stages.
It also records the largest dense size, rank and factor bytes.

When a compressed solve has a `scratch_dir`, completed subfactors and
upper-level blocks can use space freed by the original matrix. Check
`hierarchy.scratch_io` for the file high-water mark and total I/O,
and `hierarchy.displaced_factors` for the amount moved from RAM. A
plan with `in_memory_forecast` expects to need this feature. Read
`estimated_bytes` as the planned RAM ceiling in that case. Leave
room for other applications and the file system. The solver still
needs enough RAM for active panels. A sudden increase in numerical
rank, or a block requiring dense factorization, can cause a refusal.

For tighter temporary storage, set `pack_scratch` to `true` with
`scratch_dir` and `algorithm` set to `hierarchical`, `axial` or
`symmetric`. This experimental option needs auto or mixed precision
and a rank tolerance of at least 1e-5. It rounds off-diagonal work
arrays to signed 24-bit components with one scale for each group of
32 real values. Diagonal blocks, factored matrices and illumination
keep their original precision. The disk forecast assumes ordinary
storage. The `scratch_gb` cap still applies. Inspect the input and
output byte counts and the worst local error in `hierarchy.scratch_io`.
The local error does not bound field error. Check the same sweep with
packing disabled. See [the storage trials](results/PACKING.md).

If the sweep uses several sectors and angle batches, the solver can reuse
the incident and receive projections from disk. By default this uses only
space left in the scratch budget after assembly. Set `cache_waves` to
`true` to include an allowance for all these projections in the plan,
or `false` to recompute them. The hard cap still applies. If a factor
needs the space, the solver discards cached panels and regenerates
them on demand. `hierarchy.wave_cache.bytes` is the peak volume held
by this cache. Look for `evictions` and `evicted_bytes` when the
cache has given space back to the factors.

### Reciprocal surface problems

`algorithm="symmetric"` uses a complex transpose-symmetric hierarchy for
impedance skins, sheets and transmitting regions. It averages the two
close-pair integration orders, stores one off-diagonal half, and checks
the omitted half by independently integrating selected complete rows.
With scratch storage it also writes only one triangle of each exactly
symmetric diagonal block. The full block is restored before factorization.
This saves temporary space even when `pack_scratch` is off.
Large diagonal blocks can also use packed symmetric factors when
workspace permits. The original matrix stays in memory until a
stability check passes. A failed check falls back to ordinary LU.
Inspect `hierarchy.reciprocal_leaves` for the number of attempts,
fallbacks and bytes saved. See [the comparisons](results/LEAVES.md).
It uses the axial shortcut when separated interaction blocks qualify.
Small problems can take longer than dense LU. This option is incompatible
with the default combined-field PEC test.

For large reciprocal systems, `compress_joins=true` also tries to
reduce the columns passed to distant child factors. It requires
`algorithm="symmetric"`, automatic or mixed precision and
`rank_tolerance` of at least 1e−5. This experimental option defaults
to off. Inspect `hierarchy.responses` for attempted and accepted
projections, memory skips and the largest local relative error.
The [sector replays](results/RESPONSE.md) check the current residual
on every row. Always compare the far fields with a run on the same
mesh with the option off before relying on it in a new problem.

Use `factor_tolerance` to try a less expensive inverse and correct the
currents on the original compressed matrix. For example, add
`"factor_tolerance": 0.03` to an in-memory `"algorithm": "symmetric"`
job with a scalar impedance. The range is 0.0002 to 0.03. This also
works with `axial` and `hierarchical`. Choose auto or mixed precision,
`rank_tolerance` of at least 0.000005 and `compress_joins=false`.
The default leaves this off. Leave `rank_tolerance` unchanged for a
same-mesh comparison. A larger factor tolerance only relaxes the
inverse. It can make the corrections fail, in which case the solver
stops. Inspect `hierarchy.current_correction` for errors before and
after correction. See [the dense controls](results/DEFECT.md).
Keeping the original strips live costs memory. Additional operator
products can slow a disk run. The time estimate uses ordinary factors.

On a disk run with `factor_tolerance`, set `correction_cache_gb`
to a positive RAM allowance in decimal GB to keep some or all of
the original work arrays after the factor is complete. Omit it
to reread them for each residual product. For instance,
`"correction_cache_gb": 1` allows up to 1 GB within `memory_gb`,
and may free some scratch space. Small batches with many right
sides tend to benefit most. For a single large batch, restoring a
cache can cost more than it saves. Check `operator_cache` under
`hierarchy.current_correction` for the actual bytes retained per
sector. See [the warm and cold solves](results/WARM.md).

For long monostatic sweeps with `algorithm="symmetric"` and
`scratch_dir`, try `"projection_looks": 181`. This groups projected
columns before substitution while reading incident waves in the same
small batches. It works best when substitution repeats for current
correction. The group size adapts to the remaining RAM in each sector.
Inspect `hierarchy.projection_groups` for actual lengths, incident
columns and solved columns. The group limit has no effect if the
wave batch already covers the cut. Omit it for bistatic runs or
`chief_points`. See [the wave trials](results/SECTORS.md).

With `algorithm="symmetric"` or `"axial"` on disk, `defer_merges=true`
skips the optional early compression of adjacent strips. This can help
when the inverse uses looser tolerances. The full strips must then fit
until factorization. This can increase scratch use and trigger a
resource refusal. See [the storage comparison](results/FOOTPRINT.md)
before changing it.

The [10 GHz impedance test](results/LARGE_SKIN.md) includes the raw
complex fields, peak RAM, temporary disk and timings by stage. It
exceeded the one-hour goal. The [10 GHz PEC test](results/LARGE_PEC.md)
fit that time but reported poor interior cancellation. Both cuts use
the survey mesh. Neither has a measured field reference.

See the [desktop plans](results/DESKTOP.md) before choosing a large
mesh. At 10 GHz the standard impedance mesh for that airframe needed
730,320 currents. The plan predicted 26.978 GB of RAM and 72.241 GB
of scratch before packing. The test machine could not run it within
its memory budget. The automatically beveled 2 mm physical coating
hit the surface mesh limit before assembly. Resolving a physical
layer and applying a surface impedance have different costs and
different fields.

[Meshing one repeated sector](results/LAYER_CAPACITY.md) at that
coating's 10 GHz survey spacing gave 2,040,588 currents when
replicated, before the extra faces at ridges. The cost model
predicts 95.91 hours and 107.24 GB with the nominal leaf size.
Smaller leaves reduce the predicted minimum active RAM with disk
paging. These forecasts extrapolate beyond the completed plans.
The 10 GHz physical coating remains outside the tested range.

For a closed conductor a reciprocal alternative is
`{"algorithm":"symmetric","share":0,"chief_points":20}`. This fits
the interior field on up to 32 points and measures it on a different
set of `interior_points`. It keeps all requested illuminations because
the fit points can break mirror symmetry. Inspect `chief.held_after`
and `chief.boundary_correction`. The subsidiary solve residual omits
the deliberate boundary change. Avoid using the pure electric equation
without either a combined field or this additional constraint. Even
with the constraint a mode can have a node near every fit point.
The `chief.sensitivity` record compares magnitudes before and after
adding interior constraints, down to a roundoff floor. Indices give
the flattened direction (elevation varies fastest), then the channel
in VV, HH, VH, HV order, both starting from zero. See
[the coarse-mesh failures](results/CHIEF.md). A large correction is
a reason to check a finer mesh even if `held_after` looks small.

### Closely spaced frequencies

Try `"frequency_tolerance": 0.001` in `options` for a dense, narrow
sweep. The solver removes the phase
associated with the bounding-box center. It checks directly solved
frequencies left out of the fit and compares two interpolation orders.
A band with a mesh change, a numerical warning or a failed check
uses direct solutions throughout. A custom coarse-mesh warning
or a thin-wall warning for identical geometry at every directly
solved sample can pass through the interpolation. The warnings
follow all returned samples. Inspect
`frequency_check` and `algorithm` for each frequency. Indices refer to
the original frequency array and start at zero. An interpolated sample
has no independent mesh, current or residual. Narrow resonances can
remain undetected. Leave the option unset for an accuracy study or
when checking a suspected resonance. The plan budgets every frequency.

Run `python -m fullwave examples/band.json --plan` to inspect a
narrow sweep of the resistive plate. Drop `--plan` to write
`examples/band.grim`. The sheet uses a CSV table in ohms. The
[complete example and direct comparison](results/EXAMPLE.md) include
loading all four channels with GRIM. The difference between the
survey and fine meshes was much larger than the interpolation error.

For scalar materials the solver first checks all requested frequencies
against the CSV ranges. A fit stops at a table knot. It also limits the
band by wavelength, material loss and rate of change. Ordinary lossy
dielectrics, magnetic media, coatings, resistive sheets and opaque
scalar impedances can qualify. A lossless or high-index region, strong
reactance, a near match, a possible change of interface or a mixture of
impedance or sheets with bulk regions can force a direct sweep. Look
for `frequency_policy.direct_reason`. Use direct frequencies for a
spatial surface function, tensor or volume problem.

By default this option uses the shortest wavelength in the band to
choose all mesh sizes, even after a fallback. The plan records the
sizing frequency as `mesh_ghz`. The physical frequency is always
`ghz`. The shared sizing policy needs at least 28 well-distributed
frequencies per eligible band, even when requested explicitly for
direct solves. Shorter bands use ordinary per-frequency sizing and
may still reuse a mesh if the requested sizes coincide. To isolate the effect of interpolation, use the **same full
frequency list**, omit `frequency_tolerance`, set `band_mesh` true
and disable `angular_interpolation`. Compare the two archives with
`fullwave.review`. Repeat with a finer mesh before trusting weak
returns. See [the frequency sweep trials](results/SPECTRUM.md) and
[the material series and table checks](results/MATERIAL_SWEEPS.md).
Check phase as well as power. The coarse reactive sphere in the
latter test was within 0.171 dB while its maximum complex error was
16.59% of the reference peak.

### Many surface directions

On a dense azimuth or elevation cut the surface solver can sample the
complex response on a periodic grid. It compares the number of direct
and sampled looks after symmetry reduction. This works for both
monostatic and fixed-transmitter bistatic runs. The plan reports the
estimated number of independent directions in `angular_plan`. The run
checks requested directions held out of the fit on each cut. Inspect
`angular` for the errors. An unresolved minimum or a failed test triggers
a fresh direct solve subject to a new resource check. Allow for this
extra work. Verification, CHIEF and pure PEC electric-field runs
skip this optimization. With frequency interpolation, an eligible
band on a shared mesh can also use angular sampling. It must pass
additional angular checks before the frequency fit. Rotational modes have a
separate spherical sampling scheme. Use `"angular_interpolation": false`
to suppress both. See [the per-channel controls](results/ANGLES.md).

### Many monostatic volume directions

On a long azimuth or elevation sweep the volume solver may use Fourier
samples and directly test additional requested directions on every cut.
This also works with spatially varying and anisotropic properties.
Inspect `angular` for the largest held-out error, Fourier tail and
fallback flag. A failed check recomputes the remaining requested looks.
An isolated deep minimum in an otherwise visible channel also gets
a direct solve. `direct_nulls` counts those extra directions.
A plan shows both possible counts. Verification and strict mode use
all directions directly on both volume grids.


For electrically compact bodies the volume solver can select
independent incident waves and use their currents to start other
directions. This applies inside the iterative solver, including on
sampled cuts. Each column has to pass the residual test for its own
incident wave. Inspect `direction_basis.batches` to compare `rank` with
`looks`. A batch records the number of proposed starts in `installed`,
the number requiring further iteration in `solves` and any failed
predictions retried from zero in `cold_retries`. The grid's
`prechecked` counts starts from either direction or frequency
prediction which already satisfy the equation.

The [independent-direction tests](results/MOMENTS.md) show
where a prediction saves work and where discretization still
limits the physical answer.

Large batches are split by stride to keep each group within the
storage estimate. If `reused` appears in a batch, it gives the number
of previously solved directions used on the same grid at this
frequency. See [the four batching schedules](results/RAYS.md).

With `volume_images` enabled, the solver may retain the FFT response
of each independent current. It combines them to test predicted
currents against the actual incident wave. The memory plan includes
these arrays. In each batch the solver checks the first eligible
prediction of each polarization directly, then one in sixteen,
plus every prediction outside its acceptance margin. A failed
roundoff check discards the entire sweep and repeats it using direct
checks. Look for `volume_image_retry`. Set `"volume_images": false`
to require a fresh FFT for every predicted current. The reported
`relative_residual` includes a roundoff allowance for predictions
that used stored responses. This allowance is empirical. Use
`--verify` for a separate grid check.

The [stored-response tests](results/IMAGES.md) include a run with
every predicted response checked against an independent convolution
and a comparison with storage disabled.

When space permits, `last_product` counts the GMRES calls that
can reuse the final full FFT result in the residual check. A hit
requires an exact match of the current vector. The solver can also
tighten the independent solves on a repeated grid if many predicted
directions needed further iteration. The `tight` count shows how
often it did so. Set `"volume_images": false` to turn off both of
these optimizations. See [pivot measurements](results/PIVOT_PRODUCTS.md).

Set `"volume_basis": false` to turn off the direction predictor.
For isolated direct iterations at every monostatic volume angle,
also disable `volume_prediction`, `angular_interpolation` and
`symmetry`. The angle predictor skips surface coupling, power
checks, short recurrences, verification, strict mode and resumed
sweeps. A grid can also skip it for storage or numerical reasons.

For a volume without surface currents, `symmetry` checks which
reflections and axis permutations preserve both the occupied grid and
the electric and magnetic tensors. It reuses the complex fields in
the requested polarization basis and with the original mesh origin.
See `volume_symmetry` for the group order and checked partners,
and `independent_looks` for the number of directions actually solved.
The estimate precedes this check. For a direct comparison turn off
both `symmetry` and `angular_interpolation`. See [the full comparison
including off-axis tensors and the poles](results/VOLUME_ORBITS.md).
