# Numerical method and limits

This directory is independent of GRIM at run time. The test programs use
the checkout for reference fields, examples, file compatibility and a
separate implementation to compare against. Index lengths in meters and
frequencies in GHz at the public boundary.

## Reference problem

Use time dependence exp(+jωt), free-space wavenumber k₀ and impedance η₀.
A transmitter at direction r sends a unit electric field
Eᵢ(x) = p exp(+jk₀ r·x), η₀Hᵢ = −r × Eᵢ. The receiver direction s uses
the same convention for its polarization vectors. In degrees converted to
radians, r = (cos e cos a, cos e sin a, sin e), H = (−sin a, cos a, 0)
and V = H × r. The first channel letter selects the receiving vector.
Define F by Eₛ(Rs) ~ F(s) exp(−jk₀R)/R. The complex translation multiplier
is exp(+jk₀(r+s)·d). Power is σ = 4π|F|².

### Small dense comparator

`checks/reference.py` solves the conducting electric field integral
equation (EFIE) at supplied triangles. A current coefficient represents
flux through a shared edge, in units with J = η₀ Jphysical. On either
triangle T of area A with opposite vertex a, one half function is
f(x) = ±(x−a)/(2A), with surface divergence ±1/A. The same coefficient
enters both triangles with opposite signs. At a junction with m incident
panels there are m−1 independent zero-sum fluxes. At a free edge there is
no normal flux. All tests use a bilinear product, without conjugating the
receive vector. Define G = exp(−jkR)/(4πR), R = |x−y|. In air,

```text
Zᵢⱼ = j k ∬ [ fᵢ(x)·fⱼ(y) − div fᵢ(x) div fⱼ(y)/k² ] G dSᵧ dSₓ
Bᵢ(r,p) = ∫ fᵢ(x)·p exp(+jk r·x) dSₓ
Z u = B(r,p)
q·F(s) = −j k B(s,q)ᵀ u / (4π)
```

For a two-sided resistive sheet add ∫ (Zsheet/η₀) fᵢ·fⱼ dS to Z.
This is the tangential electric field divided by the net sheet current.
A conductor with an opaque impedance boundary has a different equation.
The EFIE comparator is sensitive to interior eigenmodes of closed bodies
and to poor scaling when k shrinks. Do not use its agreement alone as a
certificate of accuracy.

### Near-integral construction

For each fixed test point x, project it onto the source triangle at p.
Let h be its signed height and Ω the unsigned solid angle. Write Iₘ for
the source integral of Rᵐ and Lₘ for the corresponding integral on an
edge with signed outward distance d from p. Integrate the two-dimensional
divergence of (y−p)Rᵐ to obtain

```text
I₋₁ = Σ d L₋₁ − |h| Ω
I₀  = area
Iₘ  = (Σ d Lₘ + m h² Iₘ₋₂)/(m+2)                 m ≥ 1
∫ (y−p) Rᵐ dS = Σ ν Lₘ₊₂/(m+2)                ν = outward edge normal
L₋₁ = [asinh(t / sqrt(d²+h²))] from start to end
Lₘ  = ([t Rᵐ] + m(d²+h²)Lₘ₋₂)/(m+1)           m ≥ 1
```

The edge coordinate t is measured from the closest point on its infinite
line. The limits are finite in the surface integral. Combine the moments
with the Taylor coefficients of exp(−jkR). The Python comparator uses a
graded Gauss rule on the testing triangle and independently averages the
two testing orders for close pairs. It refuses panels beyond its permitted
electrical length. It uses tensor Gauss on separated pairs.

### Geometry

Weld only coincident points and bounded clusters within the tolerance.
Propagate face winding over shared edges. For each closed component use
signed volume about a nearby point to fix global orientation. Edge counts
do not detect interpenetration. Search bounding boxes by triangle size,
test signed distances to each plane, and intersect the resulting intervals.
Use separating edge axes in nearly coplanar cases. For finite-area PEC
contacts, cut faces along opposing planes and coplanar edges, classify
both sides of each remaining polygon by solid angle and split common
edges at all coincident vertices. Recheck the manifold and intersections.
Refuse unresolved topology. A buried PEC shell is electromagnetically
invisible from outside an unbroken PEC enclosure.

For independently closed blocks with `solid_order`, use the same
plane cuts for all material pairs. Enumerate the components in
priority order. At any polygon from component k, its minus side lies
in k. Visit the other solids from highest to lowest priority. A
higher solid on either side masks this polygon. A reversed
coincident contact therefore survives only once, on the
higher-priority solid. Otherwise the plus side takes the first
covering lower-priority medium, or free space. A named air cut
participates in this ordering. Discard identical occupants. Preserve
the directed pair on an enclosed cavity, where the bounded side can
itself contain air.

For a test against one solid, remove all triangles touching its skin
from the face adjacency graph. A connected patch of the remaining
faces cannot cross that skin. One interior point per patch suffices
for the solid-angle test. On intersecting faces test every cut
polygon on both sides and retest apparent shared boundaries at a
smaller offset. Recheck vertex fans, intersections, the closed skin
of every material and the signs of occupied volumes. Canonical input
and output order make the result insensitive to ordering or winding
in the file. See `python -m unittest checks.test_solids` for a
comparison with explicit volume interfaces and checks on rotated,
nested and overlapping solids. The method can refuse cuts that leave
slivers, inconsistent junctions or gaps too small for the side tests.

[Explicit interface controls](results/ORDERED_SOLIDS.md) compare
five rectangular cuts against a separate partition of space at
every distinct input coordinate. The largest standard difference
through the cutoff was 0.035434 dB on the isotropic cases and
0.33315 dB with unequal principal values. The weaker discrepancies
on these examples stayed below 0.18 dB. A concentric example with
two layers and a PEC core differed from the exact series by up to
0.12925 dB at standard settings. The directional example originally
failed with an apparent overlap. The signed cell integrals below
resolved it without changing the geometry.

For ordered solids retain the directed classification through the
winding check. An enclosed air pocket need not be the unbounded
medium. Find the connected PEC boundaries after cutting, with the
normal pointing away from PEC. Compare one representative of each
disjoint interface component with every outward closed PEC skin.
Remove components with positive interior winding. This also removes
a sealed material pocket abutting the inside of the shell. A post in
a through-hole lies outside the closed conductor and stays active.
Orient exposed PEC walls alike so the entire perforated bare body
uses the combined field equation. See `checks.test_solids`.

When connected topology, block labels and consecutive STL runs
fail, try separating bare PEC solids by crossing only edges with
exactly two incident triangles. Use exact coordinates for that
adjacency. Then weld, orient and check closure on each candidate
separately. Require unambiguous pair intersections and a valid
exterior after cutting. [Partial contacts](results/NONMATCHING.md)
expose the distinction between a shared edge in the input and
solids whose only physical contact is a line. Across the [order tests](results/CONTACT_FIELDS.md)
the largest absolute change was 8.05659e−16 m. This does not show
that the notch in the same trial was electrically resolved.

If the groups cannot close, mark repeated triangle pairs using
exact coordinates. Split remaining
faces at multiway edges. Two planar patches can match if their
boundary edges agree exactly, the patches have the same area
and plane and neither self-intersects. Remove candidates on a trial
copy. Permit one further ordinary solid union on the remainder.
Require a closed manifold without intersections and no cuts
between candidate faces and that skin. Test both sides of every
discarded triangle by winding. They must lie inside. A real gap
does not supply a pair. This test cannot resolve arbitrary
nonmatching contact edges. Perform the enclosed-shell test after
ordinary Boolean unions too, since joining pieces can seal a cavity.
For an entirely bare PEC union, rotate each surviving triangle
to start with its lowest vertex index, order the faces and remove
artificial block seams. With automatic alignment, repeat the union
in the original coordinates. Compute the working axes from this
exterior before rotating the illumination and receiver. This avoids
orienting a symmetric body by a discarded face or quantizing it
twice. As shown in [shuffled STL contacts](results/ORDERING.md),
the shell in the paired trial changed by 5.5536 dB on shuffling
in one weak direction. The reordered results using exterior axes
agreed to the last stored bit. Independent re-triangulation of the
same box still moved a weak result by 5.1675 dB at the coarse
minimum. Consistency under permutation cannot demonstrate accuracy.

[Refinement and the independent dense solver](results/EXTERIOR.md)
locate the discrepancy at 345° azimuth and 38° elevation, with a
cross response near 39 μm. Relative to the finer external solve,
survey missed by 3.1075 dB at that look despite no alert.
Standard reduced the largest difference across the shared channels
to 0.071688 dB. Tightening again was not monotonic. The standard
result can be closer by chance. This matters for acceptance when
a weak channel is itself the signal of interest.

The remesher marks rims, sharp dihedrals and block seams before refinement.
It splits long edges, collapses independent short edges subject to a link
and orientation test, improves triangle quality by diagonal swaps, then
relaxes points and projects them to the input skin or its sharp lines.
A bounding volume hierarchy accelerates projections. Directional checks
reduce jumps across thin sections. A large angle deficit protects a cone
tip and reduces target spacing nearby. Projection and the symmetry check
are sampled numerical safeguards. They do not establish a Hausdorff bound.

A smooth cone tip can have no large dihedral. The sum of the corner
angles there can still be far below a full turn. Cutting the mesh
on a symmetry plane turns that point into a rim vertex and hides
it from the local test. With `tip_refine`, compute the angle sums
before cutting, using the base skin for a generated coating. Keep
vertices below 300° except on open edges, junctions, seams or
dihedrals above 24°. At distance d from this set use a further
edge size cap 0.16 h + 0.055 d, preserving tighter bounds including
those from narrow gaps. Pin the original selected vertices during
remeshing and limit surface fit motion to 0.1 d. With no added
setting the triangle remesher uses the shorter sector-local cap
0.14 h + 0.21 d. The [tip experiment](results/TIPS.md) varies
these sizes without the added fit motion limit.

On the 100 inch finned body at 3 GHz the longer cap cut six weak
misses against the tighter control to four. The worst was still
5.122 dB. At 4 GHz the maximum through the floor decreased from
0.844 to 0.674 dB. Changing the magnetic share from 0.03 to 0.12
reduced the 4 GHz interior maximum from 0.239 to 0.200 of incident,
but the worst weak disagreement rose from 2.829 to 8.193 dB.
Keep the small magnetic share and offer the longer cap as an
option. These trials do not establish truth on a finned body.

### What a straight input edge can hide

The [chord experiment](results/CHORD.md) treats the supplied
geometry as a sampling of a smooth part. Keep separate normals
on each side of a crease. For directed chord e and endpoint
normals n₀ and n₁, define pᵢ = e − nᵢ (nᵢ · e).
A cubic Hermite fit predicts a transverse correction

~~~text
s = (I − e eᵀ / |e|²) (p₀ − p₁) / 8
~~~

at the midpoint. For the 36-sided can, leaving rims unchanged,
the predicted area-weighted RMS correction was 199.48 μm. The
original distance to the analytic cylinder was 200.62 μm RMS
and the displaced points were within 1.1437 μm RMS.
The method still underestimated the distance on 36 edges.
A polygonal body might also have been intended. The experiment
does not change the shapes used for ordinary predictions.

On the [Austin aircraft](results/CHORD.md) compare with the CC
tessellation. On the closed-duct AA mesh the predicted RMS movement
was 35.137 μm with the rims fixed. The actual midpoint difference
was 59.24 μm RMS. The correction reduced that to 43.387 μm RMS,
while 3,510 individual points moved farther from the control.
The maximum on the open-duct AA mesh increased from 557.34 to
557.63 μm. In [preflight](results/chord_plan.jsonl), moving
the crease points of that model generated an intersection.
Reproduce with `python -m checks.airframe IVC crease --band 2
--plan`. This estimate cannot bound the error in the input.

### Narrow air channels

The [groove trials](results/GROOVE.md) found a missed resonance on
a flat channel with no curvature to trigger gap sizing. Check final
exterior triangles by casting outward centroid rays to h/2. Keep
nearly parallel, opposed hits (direction cosines above 0.98 in
magnitude). Group the source faces by connectivity through vertices.
For each patch compare the square root of the area with both four
times the largest sampled width and a tenth of the vacuum wavelength.
A patch above both limits earns an alert unless the dedicated groove
checks apply. See the [screening cases](results/SLOT_SURVEY.md).
A gap that lies between samples can go undetected.

For a closed PEC body of revolution combine collinear meridian
segments for recognition. Test a bottom shorter than 0.75 h with
parallel, perpendicular-to-bottom walls of common extent at least
four bottom widths and a tenth wavelength. Exclude pole fans.
Count crossings along increasing radius from midway up the
channel to distinguish air from a metal fin. Keep the original
corners and polygon. With standard or fine quality and `gap_refine`,
insert stations on both sides of each lip. Begin at the larger of
a quarter width and h/64. Grow steps by 1.8 until a step would
reach 0.72 h or the distance would reach 1.8 h or 45% of the
segment. Cap the remaining wall spacing at twice the width
clamped to [h/3, h]. Retain existing breaks and suppress slivers.
The usual ring sizing still applies on each interval.

Flag ungraded grooves, widths below h/16, and depths d near an
odd quarter wavelength (|cos kd| below 0.25). These tests target
sensitivity. Even a resolved opening can couple to a high-Q mode.
Compare adjacent frequencies, refine the meridian and check the
circumferential polygon independently. Smoothing changes the
geometry and requires an intended circular surface.

On the [reserved radial, double and stepped grooves](results/SLOTS.md)
the standard meshes put 99.649% of 854 VV and HH samples within
1 dB and all within 1.328 dB of GHOST. The worst ungraded
difference was 4.773 dB. Fine with circular resampling reduced
the maximum to 0.4572 dB. Between the last two reference
resolutions the largest change was 0.03123 dB. None of the
co-polar reference samples was below the floor. The cross
channels should vanish and are reported as absolute leakage
relative to peak.

After topology repair, compare each retained boundary separately
against the final discretization. A missing boundary stops the run.
Compute point-to-triangle distances for centers, vertices and edge
midpoints in **both** directions. Within each boundary, edges with
incidence other than two also define a set of segments. Compute
point-to-segment distances for the endpoints and midpoints of these
edges. A whole rim set on only one side triggers an alert. Keep the
worst displacement and both locations. Transform these locations
back to the input axes, including on a cache hit. Use k₀ times
the maximum distance for the existing 0.08-radian warning.
The [shallow features and material seam](results/GEOMETRY.md)
include a tangential shift of 0.12893 radians that the earlier
one-way center test missed completely. This criterion measures the
size of a path change in air. It has no dependence on loss, local
refractive index or individual near-null conditioning.

A [field replay](results/GEOMETRY.md#field-sensitivity) used four
resistive sheets. With a very light mesh the warning caught the bump,
beads and seam. On the crease it missed 44 in-band discrepancies
above 3 dB relative to a finer solution. Standard settings kept
the worst changes through the cutoff to 1.733 dB or less. The
crease still shifted by 7.062 dB in a weaker return. This sample
test cannot certify the currents or an individual look.

If `geometry_tolerance` is set, let D be its value divided by
the highest free-space wavenumber sharing this mesh. Retain both
ends of sampled displacements greater than 0.8 D. Downsample
candidate positions to at most 65,536 after removing duplicates.
If any distance exceeds D, make a new mesh from the same prepared
input. In retry j starting at zero, also limit the target at distance
d from the nearest retained site to 0.42 h 2⁻ʲ + 0.34 d. Limit the
surface fit motion there to 0.13 D + 0.025 d. Keep the tighter of
these bounds, the previous passes and the underlying gap, tip
and rim controls. Test the new surface in full. A change in rim
presence or failure to meet the sampled tolerance in four retries
is a refusal. Refinement can move the worst site and the error can
increase between attempts.

[Repeating the field check](results/LOCAL.md) against all 8,000
original triangles gave a different judgment of the weak returns.
For the standard crease the maximum weak discrepancy was 2.4908 dB.
A 0.012 radian geometry tolerance reduced it to 2.1688 dB. Explicitly
pinning vertices gave 1.7875 dB there but increased the standard
bump discrepancy from 2.9860 to 3.1490 dB. In survey mode, imposing
a 0.02 radian limit on the beads cut the largest in-band error
from 5.4469 to 3.2960 dB while the weakest group worsened from
9.5048 to 19.2263 dB. Retain local control as a geometry option.
Keep vertex pinning experimental and check the returned fields
separately.

Use the original index order of the geometrically sorted vertices or
edges for equal keys in welds, collapse selection and diagonal swaps.
The previous quicksort broke ties differently between NumPy CPU paths.
A different independent set at the first collapse can change the
entire mesh. The Windows and Linux geometry regression in
`checks/mesh_trace.py` records ordered connectivity and quantized
vertices. It does not guarantee identical floating-point results for
arbitrary input rotations, library versions or processors. Use
`python -m checks.legacy_measure` in place of `python -m checks.measure`
to reproduce a historical benchmark on its original NumPy CPU path.

For a closed air-facing skin on an unstructured mesh, query a bounding
box tree for nearby triangles whose normals oppose a vertex normal.
Use the projected line and both normals to reject the back face of a
thin solid. Estimate curvature K from the maximum of 2|n·d|/|d|² over
incident chords d. For clearance g, bound the local chord sag Kh²/8
relative to g. Grade outward from both endpoints, pin strict local
clearance minima that occur at CAD vertices and limit the fit displacement
nearby. The nominal sag target is 2.25% of g, or 1% in fine mode.
Compare the resulting surfaces along the original sample lines.
A closed sample or intersection fails the run. A change over one quarter
of a sampled clearance triggers a warning. This check can miss an edge
pair without a nearby vertex. It ignores interior material contacts and
has no effect on the separate profile-preserving ring mesher.

## Reproducing the comparison

From this folder in the pinned checkout, set OPENBLAS_NUM_THREADS,
MKL_NUM_THREADS and OMP_NUM_THREADS to 4. Run

```text
python orchestration/checks/full_wave/bodies.py ../.. scratch/fixtures odd
python -m checks.meshes
python -m checks.investigate
python -m checks.tables
```

The comparator at commit 9f3ea0a0147df0587cea2e44eb8eae80a0510d09
is an external test dependency. Only run the following if you trust that
commit and its prebuilt library. It needs Git, psutil and the GRIM
checkout. The script extracts the baseline Python entry point and native
library under ignored scratch and calls its own skin, sizing, remeshing,
assembly, factor and field routines in a fresh process per case.

```text
git fetch --depth=1 origin 9f3ea0a0147df0587cea2e44eb8eae80a0510d09
python -m checks.baseline_suite
```

The named comparator branch advanced during testing. Its Python
solver and the two libraries were unchanged at
58baf5e7c132a64f4479396f77fff135e373bfc4. Check the three objects
directly without switching branches.

```bash
git fetch --depth=1 --filter=blob:none --no-tags origin 58baf5e7c132a64f4479396f77fff135e373bfc4
git diff --exit-code 9f3ea0a0147df0587cea2e44eb8eae80a0510d09 58baf5e7c132a64f4479396f77fff135e373bfc4 -- ../../GRIM_Backend/po/calculation/{full_wave.py,native/full_wave.linux-x86_64.so,native/full_wave.windows-amd64.dll}
```

The supplied assembly example is scaled uniformly from its 60-unit span
to a length of 100 inches. There is no independently known exact field
for that rocket. Score agreement separately from absolute accuracy.
Use the unscaled supplied reference bodies for comparisons with Mie
and GHOST. The first sweep included light development activity and the
first cross-compile on the same host. Use the suite in isolation for
timing replication.

[The round-body comparison](results/FAMILY.md) covers every supplied
frequency for both programs. It checks the archived outliers at both
thresholds. The [support table](SUPPORT.md) links the independent
controls for other targets and identifies remaining failures.

For the [full noncoplanar direction list](results/FAMILY_ANGLE.md)
resolve each distinct polar angle with GHOST at 12, 20, 40 and 80
panels per wavelength. Compare the last with the computed 3-D
matrix in laboratory polarizations. In the 13 cases there are
27,563 samples through the floor, 5,145 weaker nonzero samples and
4,940 exact zeros by symmetry. Standard kept 99.9311% of the
first group within 1 dB. Fine kept all within 0.89772 dB. The
largest discrepancy in the second group was 34.742 dB on the
standard 2 GHz can at azimuth 46°, elevation 20°, HV. Fine still
missed 15 weak samples by over 3 dB. Retain the absolute leakage
at symmetry zeros. [Replaying the local tests](results/FAMILY_CHANGE.md)
on the two grids missed two weak discrepancies above 3 dB.
For smooth circles a second-order extrapolation of the two complex
fields brought all nonzero samples within 2.5749 dB. First order
increased the in-band error on the same pair. This experiment
does not establish an order of convergence for other shapes.

[On 21 deep-groove cuts](results/ROUND_CHANGE.md) the same
second-order formula, with circular resampling and no basis
projection, improved the maximum errors on both groups. On
the seven reserved profiles and frequencies the largest
discrepancy fell from 0.45711 to 0.23059 dB. None of these
groove samples fell below the floor.

The experimental `ring_extrapolate` option applies the same formula
to monostatic circular PEC grids with automatic standard and fine
sizes. Let r = h_f / h_s, using the requested bulk lengths. Add
(r² / (1 − r²)) (F_f − F_s) to F_f, channel by channel, after
translating both solutions to the mesh origin. This cancels a
leading error proportional to h² under the hypothesis that its
coefficient is unchanged. We have no such guarantee for edge
singularities, geometry error or nulls. Preserve F_f − F_s and
the scale in the output for the review tools. Refuse the correction
if the target, area-weighted edge size, panel or current counts do
not refine, the peak vanishes or the largest complex correction
exceeds (1 − 10^(−1/20)) times the fine peak. Keep direct-grid tests
and flag extra magnitude or reciprocity changes on the corrected
fields. The treatment of ideal zeros is unchanged. See
`python -m unittest checks.test_ring_change`.

On the [public runs](results/RING_CUT.md) at 2 GHz the largest
nonzero weak discrepancy fell from 4.3206 dB on the circular fine
grid to 1.2529 dB after correction on the can. On the spindle it
fell from 3.7207 to 2.5749 dB. Both retained their grid-change
warnings. Do not apply a polarization projection or suppress
direct values to force a match on these examples.

The [point and rim comparisons](results/POINTS.md) add ten
GHOST controls, including two impedance surfaces. The automatic
3-D branch kept all co-polar returns within 1.4207 dB through the
cutoff, with a 4.8749 dB discrepancy below it on the cone. Tip
grading on a separate triangular mesh cut the cone's weak error
from 10.2824 to 0.8627 dB. The same grading increased the largest
in-band discrepancy for the flare from 1.3352 to 1.7821 dB.

On the eight PEC profiles excluded from choosing the order of
the circular correction, the largest in-band error after correction
was 0.2029 dB. The largest weak error was 0.51247 dB on the cone.
Correction worsened the weak return on the flare from 0.081547 to
0.41936 dB. The comparison uses circular GHOST meridians, so it
assumes that the original polygon rings describe circles. Preserve
the choice of physical geometry as an explicit input.

[The isolated runs](results/MATCHED.md) use the pinned dense comparator,
the standard mesh at `adbd234`, and a refined fin mesh with automatic
or axial factorization. From the saved complex fields, compare the
magnitudes, weak look changes and peak-normalized complex errors
against common controls. At 3 GHz the refined axial run took 67.04 s
against 265.92 s externally. At 4 GHz it took 116.26 s against 761.04 s.
On this Linux EPYC 9V74 with four threads the corresponding peak
memory figures were 1,776 vs 5,162 MiB and 3,454 vs 10,477 MiB.
The axial runs had no errors over 3 dB through the floor on either
comparison. Four weaker 4 GHz samples changed by more than 3 dB.
These differences are with respect to a finer solution from the same
code. They cannot establish the accuracy of that solution.

[Changing the external edge target](results/EQUAL.md) matters.
At 1.5 GHz the scale of 0.65 reaches 98.88% within 1 dB and
keeps every sample within 3 dB against the original control.
Shortening further to 0.55 reduces the worst in-band miss from
2.472 to 2.021 dB, while the 1 dB fraction drops to 98.46%.
At 3 GHz the scale of 0.78 brings every sample through the
floor within 3 dB. Nineteen weaker samples still miss by more
than 3 dB. Making the 4 GHz mesh coarser cuts the time, at
the cost of larger errors. At scale 0.95 the 4 GHz dense
solver used 39,834 currents, 1,037.20 s and 12,954.5 MiB.
Its maximum discrepancy through the floor was 3.6932 dB on
the original control and 3.3504 dB on the tight one. The weak
maxima were 12.3600 and 11.2223 dB. The [current runs](results/CURRENT.md)
rescore the public defaults against the same archived fields.
Use the threshold rows to decide which settings are comparable.

The [second control comparison](results/CURRENT.md#sensitivity-to-the-control)
separates samples that reach only one of the two floors. On the same
Linux host the public defaults took 10.31, 56.66 and 113.65 seconds
at 1.5, 3 and 4 GHz with 679, 1,713 and 3,246 MiB peak RSS. On both
controls, at least 99% of the samples through each floor are within
1 dB. The largest difference in any sample reaching either floor
is 1.482 dB at 3 GHz. The two controls disagree by more than 6 dB
at two weaker 3 GHz samples. At 4 GHz the default has four weak
misses over 3 dB against the first control and none against the
second. Both controls use the same method. Retain both scores.

A later comparator, `e84b8b4638921963881225dba30fc8de76e9ad83`,
changes the Python entry point. The native libraries match the
first pin. Keep both data sets. The option `--revised` selects
the later external revision in `checks.baseline`, `checks.equal`
and `checks.loaded_baseline`.
It has its own ignored working directory. No part of the external
solver is used in FULL_WAVE.

~~~bash
git fetch --depth=1 --filter=blob:none --no-tags origin e84b8b4638921963881225dba30fc8de76e9ad83
git diff --raw --abbrev=12 9f3ea0a0147df0587cea2e44eb8eae80a0510d09 e84b8b4638921963881225dba30fc8de76e9ad83 -- ../../GRIM_Backend/po/calculation/{full_wave.py,native/full_wave.linux-x86_64.so,native/full_wave.windows-amd64.dll}
python -m checks.equal 4 1 --plan --revised --limit 13.25
~~~

A third version, `852b41e3eb7cfc5d68d114abf6c00bdba8b81469`,
uses a different convex crease threshold and a different edge set
for bulk sizing. The two native blobs match the second pin. The
resulting [six meshes](results/comparator_mesh.jsonl) all change.
At 4 GHz with a metal skin the unknown count changes from 39,000
to 38,823. Use `--sharp` for this third pin. In the following
preflight, `seconds` includes the two successive setups and
array comparisons, with no factorization or field solve.

~~~bash
git fetch --depth=1 --filter=blob:none --no-tags origin 852b41e3eb7cfc5d68d114abf6c00bdba8b81469
git diff --raw --abbrev=12 e84b8b4638921963881225dba30fc8de76e9ad83 852b41e3eb7cfc5d68d114abf6c00bdba8b81469 -- ../../GRIM_Backend/po/calculation/{full_wave.py,native/full_wave.linux-x86_64.so,native/full_wave.windows-amd64.dll}
OPENBLAS_NUM_THREADS=1 python -m checks.comparator_mesh >results/comparator_mesh.jsonl
~~~

The Python solver and both distributed libraries were unchanged
on the comparison branch at `bc50e0177e60ebcc4102780ed4033744d435ffe8`.
Check the object identities without running the other branch.

~~~bash
git fetch --depth=1 --filter=blob:none --no-tags --no-write-fetch-head origin bc50e0177e60ebcc4102780ed4033744d435ffe8
git diff --exit-code 852b41e3eb7cfc5d68d114abf6c00bdba8b81469 bc50e0177e60ebcc4102780ed4033744d435ffe8 -- ../../GRIM_Backend/po/calculation/{full_wave.py,native/full_wave.linux-x86_64.so,native/full_wave.windows-amd64.dll}
~~~

The [first Windows run](results/WINDOWS.md) and [reverse order
replay](results/WINDOWS_REPEAT.md) both used the sharp version of
the comparison. Each pair ran on a common runner with four workers.
The runner changed from EPYC to Xeon between jobs, so no inference
about order alone is possible. On both hosts the smaller 3 GHz grid
beat the external code in wall time and process peak working set at
matched accuracy on both controls. Each host declined the external
4 GHz solve because of the free-memory guard. No comparison can use a
declined time. The reports include reproducing commands, complex fields,
every miss and a separate cross-platform comparison. Do not infer
bitwise equality of fields from bitwise reproducibility of binaries.

[Repeating with the revised default](results/REVISED.md) changes the
accuracy comparison. The following runs use four native workers and
BLAS threads on the same Linux EPYC 9V74. The slower external times
here include some low-priority development checks. Peak MiB is
process RSS. For both controls take the smaller percentage within
1 dB and the larger absolute difference in each band. The last
column includes all weaker co-polar samples.

| GHz | Run | Wall s | MiB | Within 1 dB | Worst dB | Weak worst dB |
|---:|:---|---:|---:|---:|---:|---:|
| 1.5 | Revised external | 61.50 | 1771.1 | 99.58% | 1.1213 | 0.9180 |
| 1.5 | Default | 10.31 | 678.9 | 99.16% | 1.4037 | 1.3083 |
| 3 | Revised external | 392.99 | 6429.1 | 97.22% | 2.1706 | 7.3763 |
| 3 | Default | 56.66 | 1713.3 | 99.38% | 1.4818 | 5.7462 |
| 4 | Revised external | 1028.03 | 12644.3 | 99.61% | 1.4852 | 8.2892 |
| 4 | Default | 113.65 | 3245.5 | 100.00% | 0.8440 | 3.4091 |

At 1.5 GHz both meet the thresholds but the external result has
lower maximum errors. At 3 and 4 GHz the default here is faster
and matches or improves all six metrics on both controls. That
does not mean every individual angle is closer. At 301° HH on
the tight 3 GHz control the signed discrepancies are +5.7462 dB
for the default and +0.4494 dB for the revised external code.
See [the per-angle comparison](results/REVISED.md#when-is-the-external-default-closer)
for the largest differences favoring the other solver.

[The third comparison](results/SHARP.md) retains the adjusted
crease settings of the external solver. On both controls it
again favors that solver over our default by worst error at
1.5 GHz. At 3 GHz the lean settings match all six criteria and
at 4 GHz the defaults do. See [the independent rescore](results/ACCEPTANCE.md)
before interpreting the time ratios. Host load varied.

All nine [public retimings](results/DELIVERY.md) on the Linux
EPYC 9V74 with four workers reproduced the archived complex
values in all four channels exactly. Under heavier contention,
the lean setting at 3 GHz took 87.61 s and 1,357.3 MiB with
1.3078 and 1.5062 dB maximum in-band errors and 4.9817 and
5.7423 dB weak. At 4 GHz the default took 310.08 s and
3,381.1 MiB with 0.7673 and 0.8440 dB in-band and 3.4091 and
2.8290 dB weak. Both still met the six comparison criteria.
Relative to the stored sharp run the time ratios fell to
7.01 and 6.96. A time comparison between separate virtual
machines or at different loads is particularly uncertain.

The [two-grid experiment](results/CHECKED.md) used `verify=true`
at 1.5, 3 and 4 GHz on the same 100 inch metal assembly, with
four workers on the Linux EPYC 9V74 under competing load. Every
in-band co-polar sample on the second grid agreed with each
control to within 1 dB. The largest weak discrepancies at 3 GHz
were 8.6445 and 1.5247 dB against the original and tight controls.
All four misses above 3 dB had a magnitude alert. At 4 GHz the
second grid used 131,664 unknowns. The complete check took
1,943.78 s and 6,090.9 MiB. The maximum error was 0.3275 dB
in band and 2.2047 dB on the weaker looks across the two controls.
A user who requires such a check should budget for the cost of
both solves. The [independent aircraft test](results/PRIME_AUDIT.md)
illustrates the risk of accepting quiet samples as accurate.

[The loaded assembly](results/LOADED.md) also has three external
results at 1.5 GHz. SplitRim matches the third solver on both
controls, but misses the second solver's peak-relative complex
error against highRim, 0.002191 versus 0.002162. Its largest
weak discrepancy is 2.946 dB against highRim and 5.813 dB
against fine. These are numerical comparisons. They give no
absolute per-sample bound. The later dense configurations
forecast over 23 GiB at 3 GHz and over 47 GiB at 4 GHz. They
stopped after planning on the 16 GiB host.

[First boundary variations](results/NORMAL_MOTION.md) test
whether a normal displacement toward the input surface can undo
error from remeshing. Across the three size settings it resolved
14 main errors above 3 dB and caused 5. The largest error increased.
We left the original fields unchanged.

A related [translation check](results/TRANSLATION.md) evaluates
the exact identity for moving the whole scatterer. With the
parallel component and 3 dB threshold it caught all 25 main
and 27 weak misses on these closed PEC controls. It also
flagged 1,622 main and 50 weak samples within 1 dB. That is
promising for locating trouble but requires further tests on
asymmetric assemblies.

[Exterior Maxwell stress](results/TRACTION.md) gives the
two-current version of the same check. Both the normal and the
tangential traction matter. With the same longitudinal 3 dB test
it missed 12 of 13 main errors on the smallest two-sphere meshes.
At 1 dB with all three Cartesian components it missed 2 of 13.
The stress depends on the discretized normal. The represented
boundary can differ substantially from the intended one while
the identity holds on that boundary. Keep the test experimental.

On the same pairs compare the [normal stress jump](results/RADIUS.md)
against a multipole derivative at fixed center positions. The two
independent traces give the first variation with respect to motion
of the material boundary. On the smaller grid the change toward
the nearest input facets resolved all 13 main and 16 weak misses
above 3 dB. The worst main error fell from 11.3254 to 1.75441 dB.
Knowing the analytic surface reduced it further to 0.482567 dB.
This family has smooth boundaries and no junctions. A normal
displacement on a sharp edge cannot use the same argument.

Independent [rotation and scale tests](results/STAR_STRESS.md)
exercise these identities on [nonspherical expansions](results/STAR_REFERENCE.md).
Rotating a body about the radar line mixes its polarization
responses by a known matrix. Integrating the full exterior
torque gives this change even for the asymmetric loaded surfaces.
Omitting the trace-free curvature of the surface from the
impedance formula caused up to 5.24% relative error in the
derivative. The full formula was within 1e−7 of peak on the
three smooth impedance problems at degree 16. This comparison
uses the continuous fields and the analytic surface normals.

[Forty ordinary triangle runs](results/STAR_MOTION.md) test a
quadratic fit on each connected patch. The unmodified standard
results reached 100% within 1 dB through the −40 dB floor,
with maxima of 0.95737 dB there and 1.1457 dB below it. On an
intermediate mesh of the inductive body, adding the fitted
displacement to the field increased the weak misses from two
to four. Keep the physical answer from the original solve.
The motion itself often detects trouble. Combined with the
angular test, it caught every error above 3 dB on the denser
input surfaces. On lower resolution input it missed two main
and two weak samples, including a 6.2152 dB discrepancy.

The optional `smooth_check` uses that displacement as a warning
on monostatic problems with smooth closed boundaries in air.
The solver rejects visible creases and material edges before
assembly and checks local fit conditioning. It uses only vertices
on the connected patch. On close walls, candidates must also face
the same way and have the same physical properties. The patch fit
and current contractions are batched. The count of incident looks
after symmetry folding determines the size of the extra current
matrix. Both the memory reserve and the time estimate are in the
plan. See [the implementation](fullwave/smooth.py).

Unfold the bilinear reaction with both polarizations before
comparing its absolute value to (1−10^(−3/20)) |F|. The test
depends on no arbitrary translation of the phase origin. At
amplitudes no greater than 1e−12 of peak, report a maximum
absolute change separately. A change there above 0.1% of peak
also generates an alert. Each direct grid keeps its own Boolean
flags in `smooth_check.flags_hex`, packed by NumPy with little
bit order over the C-order azimuth, elevation and channel axes.
The result and review APIs combine these across verification
grids. The fit cannot validate the input shape or bound errors
in the currents themselves.

The later [single-grid tests at 1.5 GHz](results/INTERMEDIATE.md)
closed the remaining six-metric gaps on these assembly comparisons.
On both metal controls splitRim met all criteria for both later
comparators at 36.40 s and 546.6 MiB. The largest errors were
0.88571 dB in band and 0.89258 dB on weaker samples. For the
100 + 15j Ω load the short setting met all criteria for revised
in 79.43 s at 1,049.5 MiB. Its weak discrepancy still reached
7.1623 dB against fine, with two samples above 3 dB. Both studies
used Linux EPYC 9V74 and four workers. These are development
meshes selected after earlier trials. The public defaults and
the held-out comparisons are unchanged.

## Decisions from the prototypes

See [the complete experiment tables](results/INVESTIGATION.md) and raw
JSON lines for wall time, peak memory and errors. These small experiments
separate different causes of error. A modal test cannot rank production
speed on a triangulated aircraft, and a matrix comparison cannot measure
the error from moving a sharp rim. Only compare costs at a common passed
error threshold, with the reference named.

| Question | Evidence and decision |
| --- | --- |
| Closed PEC | The smallest electric modal pivot was 5.34e−6 over the size sweep. A magnetic share of 0.03 raised it to 0.03. The exact spherical radiation factor also vanishes at an interior mode and can conceal the problem. Use a small combined-field share on closed PEC and check actual fields across resonance. No jump term from a fictitious interior on open sheets. |
| Material interface | In the modal perturbation test at ε = 12, PMCHWT, Müller and phase-weighted traces had worst errors of 0.30, 1.35 and 0.41 dB. At ε = 1.05 all three missed 3 dB. Use two independent electric and magnetic currents. Cancel identical regions explicitly and flag small contrast. The test perturbs matrices and does not prove superiority on general meshes. |
| Layer treatment | At 0.05 free-space wavelengths, a normal-incidence input impedance in place of a physical shell missed by 19.4 dB for ε = 3−0.03j. Keep shell and impedance models distinct. |
| Discontinuous elements | Driving the jump below 1e−4 with a broken half-function penalty took a condition number above a million compared with 35.2 for exact connectivity. Keep conforming fluxes, repair the geometry first. This first penalty trial led to a [nonmatching seam experiment](#nonmatching-sheet-trial). |
| Near integration | At a gap of 0.02 base lengths the tensor rule of order 5 missed by 0.479 in relative Frobenius norm. Graded testing with analytic source moments missed by 0.000105, dropping to 0.00000106 at order 8. The same tensor rule at unit separation missed by only 2.76e−8. Switch by separation and electrical size. |
| FE with boundary integral | Radial condensation at ε = 12 missed by 15.6 dB with 12 cells and 0.13 dB with 192 cells. This is a useful independent check. The [tetrahedral experiment](#tetrahedral-interior-with-a-boundary-integral) tests the coupling in three dimensions. |
| Frequency shortcuts | For the dielectric trial, even a cubic spline at every fourth point missed by 15.97 dB. Testing midpoints exposed this failure. Use separate solves by default. Checked band interpolation is optional. A nearby factor did precondition the small test, with 24 to 80 GMRES iterations total over eight incident waves. |

### How to interpret the equation experiments

For spherical order n, the radial unknown u solves a scalar Riccati–Bessel
equation. Use state (u, u′/p), with prime in k₀r, p = ε for TM and μ for
TE. Let Pᵣ project onto the regular radial solution along the outgoing one,
and Pₕ = I−Pᵣ. At a dielectric boundary, a physical state t satisfies
Pᵣ,air t = tinc and Pₕ,body t = 0. Compare the combination
Pᵣ,air + W Pₕ,body with W = −I, diag(1/p,p), and −exp(−jπ/12) I.
These isolate cancellation of the identity, cancellation of leading large
order terms and phase weighting, respectively. The perturbation is an
independent complex Gaussian draw per entry scaled by a prescribed fraction
of each modal matrix norm. The direct determinant quotient is the reference.
For the radial FE test, eliminate the interior piecewise linear nodes and
match boundary flux and value to an exact exterior wave. For the volume
trial, use isotropic electric dipoles and a volume-equivalent spherical
self cell. Vary fill sampling separately from the number of cells.

### Discretization and linear algebra selection

| Trial | Finding and choice |
| --- | --- |
| Flat and curved triangles | At a 0.1 dB threshold and order 9, the coarsest curved RT0, BDM1 and RT1 passed with 30, 60 and 100 unknowns. None of the flat variants at that subdivision passed. RT1 reduced complex error on the curved geometry but increasing order on a flat geometry left a large bias. Use RT0 fluxes on arbitrary CAD triangles with feature grading. Reserve analytic curvature for verified special cases. |
| Dense or iterative | At a 0.001 dB algebraic threshold all the direct solvers passed at 720 samples and relative compression tolerance 1e−5. Block-Jacobi GMRES took longer even for two columns. Retain dense direct factors on small problems. These are cold, small runs and are unsuitable for extrapolating timings. |
| Symmetric factor | SYTRF reduced the arithmetic, but its LAPACK interface used the same full allocation and did not beat LU in this trial. The combined equation also loses transpose symmetry. |
| Block and hierarchical compression | At 1e−5, the block factors retained 69.6% of full dense entries. The HODLR Woodbury recursion retained 185%. The SVD-based prototypes were slow. Reserve compression for larger systems with well-separated blocks. |
| FMM and butterfly | At 0.7 wavelength width and relative error below 1e−5 the diagonal plane-wave expansion needed 126% of dense storage against 3.13% for SVD. At 48 wavelengths width, an isolated middle-level partition used 20.8% against 17.7% for SVD. This tests the primitive, not a multilevel FMM or complete butterfly factorization. |
| Many looks | Fourier truncation retained 38 of 720 columns at 1e−5, against 36 from a full SVD. Neither saved time here. For larger systems favor symmetry and band-limited reconstruction with a direct check. |
| Mirrors | One plane reduced matrix entries by half, three planes to one eighth. Worst power differences were below 3e−8 dB. Do the reduction before assembly. |
| Volume | For ε = 8, even 8 cells across with subcell fill missed by 4.16 dB and the relative complex error exceeded unity. Keep volume discretization separate from homogeneous transmission and require explicit resolution checks. |

The element experiment uses surface Piola maps, a Duffy fan for coincident
panels and ordinary tensor rules between distinct panels. Neighbor errors
there are mixed with basis errors. The solver study isolates algebra by
reusing the same matrix and incident field for all methods. Reported
factor fractions exclude input and temporary allocations, so inspect
the measured resident sets before judging actual memory use. The
initial entries above cover simplified prototypes. The later seam,
butterfly, multipole and tetrahedral experiments address more of the
complete scattering problem.

### Complete plane-wave iteration

[The single-level FMM experiment](results/FMM.md) solves for all currents
and both illuminations at each direction. Enclose both triangles of every
assigned edge in its group sphere. Integrate directly for center distances
at most 1.8 times the sum of radii. For each other pair let R point from
source center to observer center. In plane direction s the electric kernel
including the factor jk has translation

    k²/(4π) Σ_{l=0}^L (2l+1)(−j)^l h_l^(2)(k|R|) P_l(s·R̂).

Average over solid angle with Gauss nodes in cos θ and periodic azimuth.
Project each source current on both transverse vectors with the positive
phase about its center. Test the incoming plane with the negative phase
and the same transverse vectors, including the magnetic part of CFIE.
The incoming magnetic vector changes sign when reversing direction.
Increasing L cannot correct the difference between the quadrature used
for these projections and that in the full matrix.

Use right-preconditioned block GMRES with two orthogonalizations, deflation
by QR and SVD and a final residual check on every column. On the separated
balls, degree 4 and dense LU both kept all above-floor samples within
1 dB of the independent series at 64 directions. The timings were 7.94 s
and 9.30 s with peaks of 105.5 and 190.2 MiB on a single EPYC 9V74 thread.
On the connected body, even the exact matrix missed convergence with
independent group solves. Factoring the full near graph restored convergence.
Degree 16 then needed 18.31 s and 330.5 MiB, against 10.10 s and 350.4 MiB
for dense LU, with a maximum change of 0.0842 dB above the floor. The
weakest ratios exceed 140 dB and include equatorial cross-polar zeros.
At these sizes and sweep lengths the connected result favors direct
factors. The benchmark does not predict a multilevel crossover.

### Full butterfly transfers

The [nested experiment](results/BUTTERFLY.md) uses exact block SVDs
as a rank study. Begin with the entire target and the finest source
intervals. Save the retained right singular vectors as transfers. Pass
the left vectors times their singular values to the next level. Bisect
the targets, concatenate pairs of sibling source blocks on each half
and repeat up to the coarsest source level. If the right space is full,
use identity instead. The squared discarded singular values add over
all levels because successive approximations live in the retained
right spaces. Divide the relative Frobenius budget by the square root
of the number of levels to bound the combined error.

For the 2 GHz rocket sector, the smallest fraction including near blocks
was 64.97%, against 65.11% with separate SVDs. Both passed a 0.001 dB
sector threshold, including weak reactions. The economics change with
geometry. For the separated strips 256 wavelengths long, depth 5 used
4.55% of the matrix against 32.13% for SVD. Applying to 32 columns took
0.00401 s versus 0.02115 s at relative product errors of 5.81e−6 and
1.07e−5, respectively, with 156.2 and 444.2 MiB peak on a single EPYC
9V74 thread. A wide aperture with many separated, electrically large
interactions deserves further study. Retain direct hierarchical
factors for the connected sweeps.

### Separate three-dimensional assembly

[Comparisons with Bempp-cl](results/BEMPP.md) check the Green
function convention, tests, normalization and quadrature on a skew
brick and a folded sheet. Use the same flat triangles for the external
RWGs and the high and normal integration rules, then let the public
solver remesh the original geometry. The external program computes
the outgoing electric field a second way using far-field operators at
the fixed transmitter. Both systems still share the linear basis and
the formulation of local impedance terms. Their agreement on a
polyhedron does not measure faceting or discretization error.

For example, on the folded metal sheet with 544 unknowns at
1.04 GHz the high rule differed from the degree-six Bempp result
by at most 0.0000652 dB on the bistatic cut. The two Bempp grids
differed by as much as 4.2412 dB. Relative to the finer of those,
the automatic standard and fine solutions missed HH at azimuth 112°,
elevation 23° by 3.0941 and 3.2144 dB, respectively. Neither run
warned. The standard solutions on the magnetic dielectric brick
differed by at most 0.1005 dB in band and 0.21272 dB below it. All
four channels and complex values for both cuts are retained.

A [second experiment at the same direction](results/FOLD_GRID.md)
moves the integration mesh toward the free edges in both programs.
For the same 2,240 currents, an independent degree-six solution
on the graded mesh differs by 1.2914 dB there from degree four
on the uniform mesh, but by just 0.00035 dB from degree four on
the graded mesh. Relative to that finer Bempp calculation, the
public standard and fine solutions differ by at most 0.1468 and
0.0816 dB across the whole bistatic cut. Continuing refinement
to 5,088 currents in FULL_WAVE moved the minimum's magnitude
by another 0.181 dB at the specified look. This points to edge
resolution in the first control. Neither sequence proves convergence
at other folds or angles.

## Production near-pair control

Use analytic source moments for neighbors. For the source derivative
the surface gradient contributes minus the sum of outward edge normals
times line integrals of G. The static normal term is the oriented solid
angle divided by 4π. For the curl use the identity
∇ₓG × (y − b) = ∇ₓG × (x − b). The self principal value vanishes on a
flat panel. On two distinct close, nearly parallel panels the solid-angle
term can approach a discontinuous indicator of the overlapping area.
Partition the test triangle along the projected lines of the source
edges. Grade the test rule toward the edges of every subtriangle.
Triangulate a nontriangular cell of the arrangement around its vertex
mean so reversing a face does not choose a different diagonal.

Set `near_tolerance` for an optional order study during assembly.
The analytic source region then extends to 1.8 maximum panel side lengths
between centroids. For these ordered pairs apply edge-graded Gauss orders
5, 7, 10, 14, 20, 28 until the changes in the averaged scalar term and
both local potential and curl matrices are below the requested relative
norm. The curl test uses an absolute norm floor of 1e−9 before the 4π
division to suppress noise at zero. At the last order report unresolved
pairs, their maximum change, and the corresponding zero-based test
and source face numbers per material. Counts include repeated pair
evaluations in different row slabs. These are changes between rules.
They do not bound error on distant interactions, the Taylor truncation,
the geometry, the solved currents or any individual scattering direction.

Run the following with OPENBLAS_NUM_THREADS=1 on Linux or Windows.

```text
python -m checks.thin_pairs --unsplit
python -m checks.thin_pairs
python -m checks.random_runs --seeds 913 --kinds solid --order 9
python -m checks.random_runs --seeds 913 --kinds solid --order 9 --tolerance 0.0001
```

The first two commands compare to the exact limiting trace on the
overlap polygon as separation tends to zero. At a gap of 1e−8 times
the nominal unit edge, the mismatched pair's relative difference fell
from 0.0122 to 3.11e−8 with the fixed rule. At nonzero gap the difference
also includes the physical departure from that limit. See
[unsplit](results/thin_pairs_unsplit.jsonl) and [split](results/thin_pairs.jsonl).
The [random hull](results/hull_tolerance.jsonl) previously missed by
3.95 dB at standard order against the independent order-9 trial
([earlier results](results/random_orders.jsonl)). Increasing the default
dual integration order reduced the worst error to 0.385 dB. Fine reached
0.0017 dB and tolerance 1e−4 reached 0.0194 dB. The independent rule has
its own residual error. Smaller local changes need not reduce every
far-field discrepancy.

## Production surface equations

Write h = η₀H. Orient an interface normal n from its `minus` medium into
its `plus` medium, let Rv = n × v and let P denote the tangential
projection. In a medium with relative ε and μ choose k = k₀√(εμ) with
Im k ≤ 0. For the Green function defined above form the following
bilinear forms. The gradient acts on the observation point x.

```text
T(f,g) = j k₀ μ ∬ f(x)·g(y) G − j/(k₀ ε) ∬ div f(x) div g(y) G
D(f,g) = T(f,g) with ε and μ interchanged
K(f,g) = PV ∬ f(x)·[∇ₓG × g(y)]
L(f,g) = ∫ f·g
C(f,g) = ∫ f·Rg
```

All surface derivatives are piecewise surface divergences. The shared
edge basis cancels the edge terms in integration by parts. A coefficient
of J represents flux of n × h and a coefficient of M represents flux of
−n × E. With n pointing into the region under consideration, the
one-sided tangential equations in this convention are

```text
[ T       K + C/2 ] [ J ]   [  P Eᵢ ]
[ K + C/2    −D   ] [ M ] = [ −P hᵢ ]
```

The right sides denote testing with the respective basis. This follows
from Eₛ = −T J − K M and hₛ = K J − D M off the boundary, since the
one-sided limit of the curl potential from this region is K − C/2.
Here T, D and K acting on a density denote their field operators. The
receive reaction in air uses the same right side with the receiver
direction and polarization, including the minus sign on hᵢ. Apply
−jk₀/(4π) to its transpose product with the solved coefficients.
There is no complex conjugation. In the combined-field case the
receive reaction still uses the original electric test.

### Nested currents on fixed triangles

A second check on the basis keeps every point on the original flat
surface. In `checks.enrichment` split a face into three triangles
from its center or four from its edge midpoints. Write the endpoints
of a directed child edge as parent barycentric coordinates a and b.
The flux of parent half i through it is det(eᵢ,a,b). Use these
coefficients on the child halves to retain the original current
exactly. Add three interior edge functions per face. On a bisected
edge give its two halves opposite signs, using the lower vertex ID
to define the positive end. Apply this operation to each parent
junction flux. This adds one edge difference for each parent
current. It contributes no net flux on an original edge.

Integrate both the restricted and enriched spaces with the same
child rules. Separately evaluate the original parent rule to check
quadrature sensitivity. Partition the child system as

~~~text
[ A E ] [ x ]   [ b ]
[ C D ] [ u ] = [ g ] .
~~~

Write w and v for the receiving tests of the original and additional
currents. With x₀ = A⁻¹ b and y₀ = A⁻ᵀ w, the correction to the
bilinear reaction wᵀ x₀ is

~~~text
(v − Eᵀ y₀)ᵀ (D − C A⁻¹ E)⁻¹ (g − C x₀) .
~~~

This transpose has no complex conjugation. Check the full correction
against both equations and direct evaluation of the corrected field.
For less work try D, the block diagonal of D or the block diagonal
of the Schur complement. Local blocks couple the three new interior
fluxes on a face and treat each edge difference separately. Even an
exact solve in the enriched space leaves a polygonal approximation
to a curved boundary. Run `python -m unittest checks.test_enrichment`
to check the span, pointwise current, flux balance and full reaction
against ordinary RWGs on the same refined geometry.

[The nested current tests](results/ENRICHMENT.md) include 38
mesh and integration choices. For the four-way split, full
elimination flagged 195 of 209 errors above 3 dB in band and
only nine of 19 below. Using just local blocks flagged 203 and
18, respectively. The local correction also introduced 50 new
in-band failures. On the 2 GHz can, full elimination reduced the
worst in-band error from 3.925 dB on the restricted space to
2.501 dB. On the 1 GHz spindle it increased from 8.977 to
10.337 dB. The geometry is fixed throughout each test. Do not
use these corrections to approve a result or replace remeshing.

### Moving a PEC surface at fixed solved currents

The [normal motion trials](results/NORMAL_MOTION.md) treat the
material derivative separately from enrichment on fixed faces.
Let h measure normal displacement from the solved surface to the
original mesh. On a smooth conductor, receive direction b and
source direction a have the first variation

~~~text
δFᵦₐ = ∫ h [k² Jᵦ · Jₐ − div Jᵦ div Jₐ] dS / (4π).
~~~

Here J is the normalized electric surface current and the
divergences are surface divergences. Check the sign with a rigid
translation and the scale with the exact sphere derivative. Build
the local quadratic forms with three and twelve integration sites.
On the coarse 1 GHz sphere the twelve-site projection reduced the
worst in-band error from 0.581 to 0.075 dB. On the coarse 2 GHz
can the maximum grew from 3.969 to 5.483 dB. Keep the motion
experiment out of the returned fields. The smooth derivative
does not handle a change in edge topology.

### Nonmatching sheet trial

[The disk experiment](checks/discontinuous.py) cuts an open conducting
or resistive sheet along a diameter. Mesh each side independently
with a different number of radial rings. Let uᵢ denote the integral of
the outward normal component of a surface current on one of the seam
intervals. It has length ℓᵢ and is incident on one triangle. Let sᵢⱼ
be the length of its overlap with interval j on the opposite side.
The two independent piecewise constant outward flux densities on that
overlap are uᵢ/ℓᵢ and uⱼ/ℓⱼ. Consistent current requires their sum to
vanish. The discontinuous Galerkin trial uses their signed central
flux. Replace the contribution of the seam to the cell's integrated
divergence by

~~~text
uᵢ + (B u)ᵢ = ½ Σⱼ sᵢⱼ (uᵢ/ℓᵢ − uⱼ/ℓⱼ)
Bᵢⱼ = −½ (δᵢⱼ + sᵢⱼ/ℓⱼ).
~~~

Both sides then contribute equal and opposite numerical flux. Lift
the correction as a constant divergence on that triangle by dividing
by area. Apply this change on trial and test sides of the divergence
term of T. Ordinary vector terms and the tested sheet law act on
the discontinuous half functions. Add a penalty bilinear form in the
normalized impedance matrix. For outward jump Jᵢⱼ(u) = uᵢ/ℓᵢ + uⱼ/ℓⱼ
use p Σᵢ<ⱼ sᵢⱼ hᵢⱼ Jᵢⱼ(u) Jᵢⱼ(v), hᵢⱼ = 2ℓᵢℓⱼ/(ℓᵢ+ℓⱼ).
The trials also set B to zero with the penalty retained, block both
fluxes, or split intervals at the union of all endpoints and connect
ordinary basis functions. The latter is the geometric strategy
used for production. The numerical flux study is for a planar
interface between two sheet patches. It provides no stability
guarantee at a general material junction.

On the [disk](results/DG.md), central fluxes with a penalty of
0.05 met the stated targets for the resistive case with 486
unknowns. Exact connectivity first passed at 1,308. Both needed
the same level of radial refinement on PEC, where the successful
central penalty was 1 and the conforming solve used less memory.
Simply suppressing transmission through the seam failed throughout.
So did omitting the correction from the penalty method if the
1 dB target is included. These results support further central
flux work on sheets if meshes have to remain independent.

### Conductors in air

On a closed PEC, M vanishes. Let Kᵣ test the curl field with f × n
instead of f. Combine the electric and normal-cross-magnetic equations

```text
[(1−s) T + s (L/2 − Kᵣ)] J = test[(1−s) Eᵢ + s R hᵢ].
```

The default s is 0.03. This small magnetic share breaks the interior
electric resonance while limiting the error from testing on faceted
corners. It does not ensure accurate currents on arbitrarily sharp
features. For a two-sided sheet in air use the total jump current and
T + z L, with z = Zsheet/η₀. Use s = 0 even when the sheet attaches
to a body. The normal magnetic trace on a free sheet cannot impose
the closed-body condition. The resulting closed parts can have false
resonances. Where m metal faces meet along an edge, use a basis of
the m−1 zero-sum fluxes. A lone edge terminates the current.

For opaque impedance z = Zsurface/η₀ the exterior condition is
P E = R M = z J, hence R J = −M/z. Use both currents, with the local
load shown below added to the principal-value matrix [T K, K −D].

```text
zi = z + 0.25 |z|          w = zi / (zi + z)
[ w z L             (1/2 − w) C ]
[ (w − 1/2) C        −L/(zi + z) ]
```

Substitution of the two trace identities gives the same half jumps
as the exterior equation. The real addition to zi loads the fictitious
interior, leaving the physical exterior relation unchanged. The
opposite signs make the local matrix symmetric because Cᵀ = −C.
At z = 0 drop M and use the PEC electric equation. At the edge of a
coated patch J continues and M stops. A coating patch needs at least
one interior edge. For weakly attenuated plane-bound waves the mesher
also considers |Re √(1+κ²)|, with κ = −jz or −j/z for a skin, −2jz
or −j/(2z) for a sheet, retaining decaying normal fields. This heuristic
cannot predict a returning rim wave, so large low-loss reactances
generate a warning. An impedance fit has no internal path length,
multiple scattering between physical layers or explicit end wall.

For `dual_wall=true` take the arithmetic mean of the ordinary load
and the dual load rotated back to the original unknowns. Write the
ordinary local matrix as [A B, Bᵀ D]. Define z′ = −R z⁻¹ R at each
quadrature site. Use the blocks [−D′ B′ᵀ, B′ −A′] of the rotated
matrix, where primes denote evaluation at z′. For a scalar wall
this replaces w by wₐ = 1/2 + j Im(w), and the lower right block
by −(1−wₐ)L/z. The same
exterior traces satisfy both jump equations. The formula needs
a nonsingular wall and changes no other boundary loads.

On a body covered entirely by such a wall in air, with identical
J and M spaces and a common grid, E′ = h and h′ = −E interchange
the numerical solutions. The two incoming and outgoing magnetic
field signs in the radar frame give (−HH, −VV, HV, VH) in the
standard stored order. Extra sheets, mixed PEC patches or changing
the medium on just one side break the global identity. The
[comparison with exact and round-body fields](results/EXCHANGE.md)
shows that enforcing the identity cannot establish the accuracy
of either solution. The reduced sphere at z = 0.992 moved from
5.027 to 7.456 dB worst error. Keep this as an optional check.

An exactly isotropic tensor uses the scalar input on both tangents.
Forming the two frame dot products first perturbed the edge target
by about 1e−17 m on the reduced reactive sphere in the
[implementation comparison](results/EXCHANGE.md#check-the-public-option-against-the-integrated-load).
That changed the mesh by 48 currents. With equal sizing the two
public implementations differed by at most 3.29e−16 m across the
trial set. The corrected hard case still missed the series by
1.7033 dB. On fine grids averaging brought the worst z = 0.992 pair
error down to 0.40539 dB. It also reduced the worse of the two
slant maxima while increasing the first. These are mesh effects.

For a free sheet and a skin sharing an exterior use one exterior
wave operator. Conserve J at every branch including the sheet. Use
the opaque load only on the skin and add z L to the electric block
on the sheet. M is supported only on finite-impedance skin faces.
The two skin halves at a junction can carry equal and opposite
outward M fluxes because this flux measures the tangential E along
the seam. A zero-ohm branch imposes zero E along the line, so both
fluxes vanish there. Construct the M links separately from J.
Deleting the sheet rows of a randomly ordered J basis can lose a
necessary link. Orient the closed portion separately from the free
panels, including after remeshing. Refuse isolated patches that
cannot represent the required currents.

### At small electrical size

[Low-frequency comparisons](results/LONG_WAVE.md) use a sphere
with a deliberately coarse surface, fixed incidence and four
receive channels at 168 directions. At k₀a = 0.00051 all four
ordinary formulations on the public mesh met the 1 dB goal
through the floor. The opaque impedance missed a weaker sample
by 6.8882 dB. The public interface warned about current conditioning.
These data do not warrant extending the ordinary solve toward DC.

Let D map current coefficients to integrated triangle divergences.
For ordinary electric fluxes each column is an edge of a graph
whose nodes are the triangles. Select a spanning tree per connected
component. For each omitted edge, return along the tree path to
give one column of L. The remaining coordinate columns form P.
This gives DL = 0 without a tolerance decision. Constructing cycles
in the graph includes large loops around holes.

For reference length h and δ = k₀h, write the PEC electric equation
in free space as Z = δV + S/δ. V contains the vector potential and
S the tested charge term. Both retain the actual radiating Green
function. Compute balanced sums V + S and V − S at the same k₀ by
changing only integration prefactors. Split their sum and difference
before any inverse electrical scale is applied. With U = [L, δP],
the stabilized system is

~~~text
(Uᵀ Z U / δ) y = Uᵀ b / δ,      J = U y,
Uᵀ Z U / δ = Uᵀ V U + diag(0, Pᵀ S P).
~~~

Both scalar potential factors vanish against L. The constant term
in the plane wave also has zero integral against each loop, by
integration by parts of a linear potential. Evaluate the remainder
using `expm1` before dividing by δ. Use the same scaled projection
for radiation, restoring δ in the bilinear reaction.

On a fixed 480-current sphere at k₀a = 2e−8 the ordinary electric
system had reciprocal condition estimate 4.67e−21 and missed by
67.54 dB. Projecting **after** the large terms were assembled
still gave a 31.685 dB error despite a residual of 2.85e−14.
Separating the potentials gave 0.300 dB through the floor and
0.308 dB below. The same coarse 120-current trial remained
over 1 dB through much of the cut. Stable coordinates cannot
remove faceting error.

The production version uses the square root of mean doubled
triangle area for h. The forest works across open edges, disconnected
pieces and multiway flux constraints. Verify DL = 0 by sparse
multiplication before assembly. The residual is in the scaled system.
The implementation keeps the entire system in memory and uses a
pivoted double precision factorization. D in the size test k₀D is the
longest side of the working box, distinct from the divergence map.

For the optional radiation check, write the physical current as
J = Jₗ + δJₜ. Use the two incident polarizations as separate columns.
Compute the electric and magnetic moments by integrating panel
polynomials at their centroids,

~~~text
A = ∫ Jₜ dS,      B = ∫ (x × Jₗ) dS / (2h).
~~~

Measure x from the box center. The zeroth moment of Jₗ is zero.
Its first moment is antisymmetric by integrating the gradient
of xᵢxⱼ against the loop. Up to higher powers of k₀D the projected
transverse radiation is proportional to A projected on the
tangent plane and a cross product with B. Integrating over
directions eliminates the cross term and gives the approximate
radiated power form k₀²δ²(AᴴA + BᴴB)/(6π). This checks the
radiation integrals independently of plane-wave quadrature.

[Production comparisons](results/LONG_WAVE.md#production-loop-and-tree-basis)
at k₀a = 2e−8 gave worst errors of 0.073504 dB through the floor and
0.076185 dB below it with automatic resolution. The dipole power
differed from the spherical integral by 5.909e−11 relative, yet
the optical test gave order-one imbalance. For a small lossless
object the part of the forward field needed to measure extinction
can be smaller than the leading field by order (k₀D)³. Roundoff or
even tiny nonreciprocity in quadrature can mask it. Retain the
warning and label extinction uncertain below k₀D = 0.001.

### Choosing current paths on a resistive sheet

For a sheet in air, add the local tangential mass matrix B
weighted by ζ = Z/η₀ to the electric operator. Form the additional
term Uᵀ B U / δ **after** separating the two potentials. A loop that
crosses a resistive surface now carries a term of order |ζ|/δ.
Simply scaling each ordinary loop is insufficient. A linear
combination can cancel its loaded currents and recover a PEC loop
at an entirely different scale.

At every junction pair the least loaded half with each remaining
half. This ensures that the subspace on any subset of panels with
|ζ| ≤ w has a basis of arcs supported entirely in that subset.
Assign each arc the larger |ζ| of its incident panels. Add arcs in
order of nondecreasing weight while rejecting cycles, as in
Kruskal's minimum spanning forest. For equal weights a breadth-first
tree also suffices. An omitted arc of weight w has a return path of
weight at most w on every segment. Thus the cycles generated through
weight w span all flux loops on those panels. The w = 0 group spans
all PEC loops with **exact** zeros on the dissipative panels.
Multiply each loop by (1 + w/δ)⁻¹ᐟ², using that same column for the
incident field, reaction and physical current. Keep the tree
coordinates scaled by δ.

The [fixed-panel comparison](results/SHEET_LIMIT.md) includes
a fully resistive sphere, a half-PEC sphere and a drum with a
resistive fin. At k₀a = 2e−10 on the fin the weighted tree alone
left 31 cycles with load. Choosing the least loaded junction half
reduced this to 16, equal to the rank of the restricted current
space. The reciprocal condition estimate rose from 4.81e−18
to 0.000118. Across the three bodies and all sizes this combination
agreed to 5.931e−13 of peak amplitude with the dense singular-value
control on the same panel space. The sphere series still gave up
to 0.299 dB through the floor and 0.433 dB in weaker returns.

Limit this path to blockwise scalar Z, with Re Z ≥ 0.1 |Z|. The
factor bounds the magnitude by ten times its dissipative part.
The experiment does not establish uniform conditioning for an
almost reactive sheet or for a sheet inside a second medium.
Power checks on this path compare the Hermitian form Jᴴ Re(B) J
for the two incident columns with extinction minus scattered
power. Currents here are normalized by η₀. Report the mismatch
in spectral norm relative to the larger of the total-power scale
and the load loss. Retain a warning when it exceeds one percent.

The [public free-sheet trials](results/SHEET_CHARGES.md) use three
loads spanning 0.003 to 2,000,000 ohms per square. On the four
standard grids the worst errors were 0.1045 dB through the floor
and 0.105 dB below. On the twelve intentionally coarse grids the
worst errors were 0.287 and 146.2 dB. At a 90° azimuth offset
the incident horizontal electric dipole contributes zero to HH.
Even a small directional bias in the numerical mesh can dominate
the remaining radiation. Such a change may have very little
effect on a total power measurement.

### Cyclic coordinate symmetry of an electrically small sheet

The [orientation pilot](results/AXIS_CYCLE.md) compared groups of
order 1, 3, 12 and 24, reusing one factorization. The last two
include signed axis permutations. Cycling the three axes alone
reduced every weak error larger than 3 dB in the seven selected
coarse cases to less than 0.228 dB. Additional sign changes gave
no appreciable gain. The two selected standard grids already
met the angular target.

Use a proper rotation Q that takes (x,y,z) to (z,x,y) about the
center c of the input box. For a free scalar sheet in air the
exact solution is covariant under this rotation if it preserves
the labeled geometry. Match vertices bijectively to within 256
machine epsilons times the maximum span. Also match every labeled
triangle, disregarding winding because both hosts are air. Only
apply the correction when the input passes this test and the new
mesh fails it. It requires no hypothesis about the curvature of
the surface. The test refers to the solver's working coordinates.

For each power q = I, Q, Q², rotate **both** polarization bases
along with source and receive directions s and r. The same LU
handles all three illuminations. If A(q) is the reaction matrix
in the rotated bases, restore the origin phase and return

~~~text
F = (1/3) Σq A(q) exp[ik₀ (s + r − q(s + r)) · c].
~~~

Use the same formula in the optical and angular power checks.
Undo the source phase and rotation on the dipole vectors before
averaging them. Compare the inferred absorption with mean heating
over the three currents. Averaging radiation amplitudes removes
the frame variance from radiated power, so a discrepancy can
reflect broken symmetry, in addition to integration error. Keep
a warning if the averaged complex return differs appreciably
from the first orientation.

The automatic switch applies only within the low-frequency range,
with symmetry enabled, for eligible free sheets and in-memory
settings compatible with the loop and tree method. Ordinary
explicit algorithms remain unchanged. Arbitrary off-axis rotations
and other approximate symmetries do not trigger this test.
[A rerun through the automatic public interface](results/CYCLE_FIELDS.md)
used the three frames on all twelve coarse sheets. It kept the
four standard meshes at a single frame. The largest errors across
the sixteen cases were 0.22693 dB through the floor and 0.22761 dB
below. The weak miss count fell from 98 to zero. The same geometry
helped choose the correction. This comparison tests the implementation,
with no claim of performance on unseen shapes.

### Low-frequency transmission

A [small sphere test](results/COUPLED_LIMIT.md) separates the failure
of the vector and scalar potential sum from the failure of the curl.
For 960 current coefficients at k₀a = 2e−8, the ordinary two-current
equation missed by 56.92 dB. Stabilizing only the diagonal electric
and dual electric equations left a 1.718 dB error. Removing the
numerical static curl in the loop block reduced it to 0.299 dB.
All three solutions share the same flat panels. Curvature and
resolution still affect the last comparison.

For each homogeneous region take the two divergence-free traces
f and g on its closed boundary. The magnetostatic field
H = curl S₀ g is curl-free on either side, since the scalar
single-layer potential S₀ is harmonic off the boundary and
div S₀ g vanishes. On each genus-zero boundary component, the
tangential trace of H is a surface gradient. Its reaction with f
vanishes by surface integration by parts. Both limiting traces
have this property, hence so does their mean. This argument does
not cover global circulation around a handle.

At k₀a = 2e−10 direct subtraction of two assembled integrals
left a maximum normalized cross entry of 1.289e−6, versus
5.388e−13 from the rescaled difference. Dropping the whole cross
block between loops also gave good magnitudes here, but omits a
physical interaction at finite frequency. These trials motivate
calculating the dynamic part directly before summation.

The installed solver computes a separate spanning forest for each
of J and M. Across a junction the two sets may have different
sizes. In each connected patch retain the independent edge fluxes.
Use the patch sums of the remaining junction divergences to select
additional independent charge columns with integer pivots. Solve for
the balancing tree fluxes, round to integers, then demand exact zero
triangle divergence for every loop in every physical region. Reject
an unresolved pivot, unmatched trace, open boundary, handle or pinched
vertex. Opposite regional orientations do not change this test.

Apply `U = diag([Lⱼ,δPⱼ],[Lₘ,δPₘ])` to both indices and divide
the equation by δ. For each diagonal form `A₁ = V+S` and
`A₂ = 2V+S/2`, keeping every propagation constant unchanged.
Then `V = (2A₂−A₁)/3`. For either curl block K the four parts are

```text
[ Lᵀ(K−K₀)L′/δ     Lᵀ K P′    ]
[ Pᵀ K L′           δ Pᵀ K P′  ] .
```

The first assembly includes the full curl. In the second, remove
the inverse-distance term before differentiating analytic moments.
For direct samples multiply the displacement vector by
`((x−1)exp(x)+1)/(4πR³)` with `x = −ikR` for each material. At
|x| ≤ 1/4 use terms `(m−1)x^m/m!` from m = 2 through 13.
This evaluates the loop interaction even when exp(x) rounds to one
in its real part. The charge and vector potentials retain the full
Green function in both assemblies. A [separate native entry
point](results/STATIC_CURL.md) preserves the ordinary instruction
sequence. The tested in-kernel branch made the ordinary PEC trial
29% slower in median process CPU time. Test both polarization frames
with the compensated incident and outgoing projections. After
solving, the response includes the δ removed by dividing both test
vectors by δ. Transparent references use the same bases, including
the buried traces. Combine electric and magnetic dipoles with their
dual contributions before forming the power matrices.

See `checks.test_remainder` for the quadratic limit, ordinary
subtraction and controlled close pairs, and `checks.test_transmission_loops`
for a matrix congruence check, a partially covered PEC box, a
buried interface, a weak junction, a sphere and refusal cases.

The [kernel comparison](results/DUAL_FIELDS.md) holds mesh and
representation fixed before applying the rotation correction.
At k₀a = 2e−8 the default solid and larger-index solid both used
5,712 currents. Their respective worst main errors were 0.073822
and 0.073746 dB. Two layers around metal used 4,560 currents and
had a 0.39807 dB maximum. These are leading-dipole size checks,
with numerical zeros contributing only to the leakage column.

At very low contrast the reference can lose digits too. The
[extended-precision comparison](results/RADIAL_PRECISION.md)
recomputes both radial coefficients with 60 and 90 decimal digits
and projects the leading dipoles directly. For εᵣ = 1.0001−1e−5i,
μᵣ = 1 and k₀a = 2e−8 the original double series put 36 samples
above a 1e−12 relative null threshold that the more accurate
control puts below it. Retain their absolute leakage. At k₀a =
0.02 there are no such changes.

If the stable transmission path is already selected, also test
for a cyclic permutation of the three coordinate axes. Require the
input triangles, block labels and the winding of every triangle
to be preserved around the bounding box center. A proper rotation
preserves the side assignment. The working mesh can lose this
symmetry. In that case, rotate the incident and receive frames,
restore the phase, and average as for the scalar sheet. Compare
the identity orientation and the mean after subtracting any
transparent reference. Accumulate both current pairs for the
first illumination in each orientation for energy and dipole
checks. Interior probes still see the original physical currents.

In the [orbit comparisons](results/DUAL_ORBITS.md) the maximum
main error on a coarse single layer decreased from 3.6159 to
1.3424 dB. Two layers at the smallest mesh setting still missed
by 3.7205 dB. With a minimum of 650 it was 1.1757 dB. Using 24
frames was more expensive in receive columns and left the
coarse double layer above 3 dB. The nearly transparent sphere
still had large errors below the floor.

### Graded and directional surface laws

Let U have two rows, a unit tangent and its cross product with n
in the order n × tangent. Project the world-coordinate tensor on
each panel as Z = U Zworld Uᵀ / η₀. In these two coordinates R
is the positive quarter turn. Evaluate either an interpolated
material field or a Python function at the integration points.
Use six area samples, twelve at fine. For every local block Q
assemble the contribution

```text
Lij(Q) = Σq wq (U(xq−pi))ᵀ Q(xq) U(xq−pj) / (4 area).
```

Here pi is the vertex opposite edge i and the quadrature weights
sum to one. Contract these local products with the corresponding
half-function maps into a sparse matrix. On a free sheet the only
load is JJ = Z. On an interface between media the two diagonal
loads are Z/2 on the electric jump and R Z⁻¹ R/2 on M.
On the nonzero part of an opaque surface set

```text
δ = 0.25 ‖Z‖F / √2       B = (2 Z + δ I)⁻¹      W = (I + δ B)/2
JJ = W Z                 JM = (I/2 − W) R
MJ = JMᵀ                 MM = R B R.
```

For a reciprocal tensor W and Z commute. R generally does not
commute with them. Substituting R M = Z J recovers R M/2 and
R J/2 in the two equations. The two cross blocks are transposes.
For Z = z I the scalar equations above follow exactly. A
zero-ohm block uses the PEC trace space instead of an inverse.

Check the eigenvalues of the tangential resistance and the
singular values of Z on input vertices and centroids and again at
the final integration points. For anisotropic sizing, bound the
positive reactive parts of a Z and Z⁻¹/a by their largest
eigenvalues in the real tangential basis. Here a is two for a
sheet and one for an opaque surface. If their positive maximum
is b, use √(1+b²) as an estimate of surface wave resolution
relative to air. Recheck this estimate after remeshing. It is a
sizing heuristic, with no guarantee for general guided waves on
finite bodies. Isotropic samples retain the scalar attenuation
test. The code will reject abrupt switches to a perfect short
inside one named block. It cannot identify an oscillating
material missed by every quadrature sample.

Retain the original axes. Geometry alone does not establish a
symmetry of a graded or directional surface. Before sector
reduction compute the signed permutation P of the current basis
for each generator. Require Pᵀ L P = L for the assembled sparse
material load. Use a floating-point tolerance proportional to the
geometric mean of the two local row maxima with a small absolute
floor. This avoids hiding a weak local discrepancy under a
large load elsewhere. If any check fails, keep the full system.
For automatic cyclic reduction also replan on an unstructured
mesh so that a failed test does not leave an oversized system
on the ring mesh. The test covers the discrete material operator
only. An undersampled material distribution remains a risk.

### Independent meridian check

The [ring calculation](results/RINGS.md) in `checks/ring_trace.py`
revolves straight meridian panels. Write ρ for radius, s for arc
length, t for the unit generator tangent, u for the azimuthal
unit vector and ℓ for the panel length. The surface normal is
t × u. For each harmonic exp(jmφ) expand either surface current
as A(s)t/ρ + Bu/ℓ, with A linear between the two end fluxes and
B constant. Set the flux to zero at the axis. Enforce zero sum
of outward fluxes where panels meet, with the restrictions above.
The divergence times ρ has coefficient A′ + jmB/ℓ.

Use the negative harmonic for testing. If θ is the source azimuth
minus the test azimuth, the squared range is the squared meridian
separation plus 4ρρ′ sin²(θ/2). For that range d define

```text
Gₘ = ∫ exp(jmθ) exp(−jkd)/(4πd) dθ       over one revolution
H = −(1+jkd) G / d²                    with G the original kernel
∫ exp(jmθ) H sin θ dθ = −jm Gₘ/(ρρ′).
```

The last identity follows by periodic integration by parts. Keep
H(cos θ − 1) as a product to avoid cancellation. Scale the near
angular interval with a hyperbolic sine change of variables.
Use a Duffy map for panel pairs sharing an endpoint and a cubic
substitution toward the diagonal for a panel with itself. The
incident expansion uses jᵐ Jₘ(kρ sin α) for polar angle α measured
from the axis. After solving the modal systems, the monostatic
copolar amplitude is −jk/2 times the sum of b₋ₘᵀ xₘ over signed
m. Reflection allows doubling each positive harmonic.

This check shares the surface laws but uses separate integration,
basis construction and field recovery. On the
[branching flange](results/FLANGE.md) the largest standard
copolar difference was 1.0224 dB. The fine result reduced the
maximum to 0.72484 dB. A test allowing M to cross a perfect seam
barely changed this cut. It cannot validate the contact model on
its own. The skew tests in the same report use another assembly
on matching triangles to isolate algebra and quadrature errors.

For a regular ring of radius r with n polygon edges the sagitta
is 2r sin²(π/(2n)). Subdividing those edges does not change it.
If the user specifies a smooth revolution, increase the number
of sides to a multiple of n. Enforce 2πr/n ≤ h at the largest
ring and k r π²/n² ≤ τ, an upper bound on the phase associated
with the two-way sagitta. Use the wavenumber used for sizing.
The phase targets for survey, standard and fine are 0.005, 0.002
and 0.001 radians, respectively. This leaves the meridian and
all named circular junctions intact. An intended circular profile
must be specified explicitly. A polygonal input alone is ambiguous.

[The directional study](results/DIRECTIONAL.md) uses independent
principal impedances along a meridian and around each ring. In
the bonded model the standard maximum mismatch on a 32-sided
polygon was 3.36 dB, reduced to 1.58 dB with the circular
assumption. Increasing the input to 128 sides and using fine
integration kept every sampled copolar magnitude within 0.98 dB
of the tight modal result. These controls check the discretization
and the Cartesian projection. They share the assumed contact law.

### Regional transmission, films and junctions

For each distinct propagating medium d, let Qd map the global
coefficients to local J,M. Use sign +1 on the plus side, −1 on the
minus side and zero elsewhere. Sum the tested contributions

```text
A = Σd Qdᵀ [ Td   Kd ] Qd       b = Qairᵀ [ Eᵢ, −hᵢ ]
           [ Kd  −Dd ]
```

The opposite half jumps cancel across a dielectric interface. This is
the symmetric-sign PMCHWT equation. A PEC contributes no interior
operator or magnetic unknown. In assembly each region has its own
support and Green function, even when its material occupies several
disjoint volumes. Equal media merge at the requested frequency. A
material identical to air with no remaining surfaces returns a zero
field. Use passive isotropic bulk parameters. For close-to-air
material, subtraction of equivalent currents can magnify relative
errors. The shortest material wavelength controls the common mesh.

#### Lossy sign changes

For each nonpositive real coefficient require strictly negative
imaginary part. For k = k₀√(εμ) select Im k ≤ 0. With double-negative
material the real wavenumber then points against the energy flow.
Use the original complex ε and μ in the two field operators. Disable
frequency interpolation. A local planar screen supplements sizing
by the magnitude of the bulk index.

Let nᵢ² = εᵢ μᵢ. For a TM wave put (p,q) = (ε₁,ε₂), and for TE use
(μ₁,μ₂). With β the tangential wavenumber divided by k₀, set

~~~text
β² = (q² n₁² − p² n₂²) / (q² − p²)
gᵢ = √(β² − nᵢ²)
q g₁ + p g₂ = 0
~~~

Skip identical coefficients. Refuse near complements within 10⁻¹⁰
relative to the larger magnitude. Require Re gᵢ > 0 on both sides
and test the unsquared equation to 10⁻⁷ relative to the sum of
the term magnitudes. Count a root with |Im β| ≤ 0.35 Re β toward
the shortest mesh wavelength. Refuse Re β above 6 for such roots.
Flag a relative difference below 2% between ε₁μ₂ and ε₂μ₁ as a
possible cancellation. These screens in [regions.py](fullwave/regions.py)
cannot estimate the error of an edge or cavity field. The
[complex controls](results/NEGATIVE.md) found a 30.7% normalized
field error in a nearly matched sphere even on the finest grid tested.
Always warn the caller.

#### A transparent reference

Let A be the assembled transmission operator. On exactly the same
discrete interfaces let A₀ be the operator with every medium set to
air, retaining **all** current maps. Its exact solution radiates
nothing into the exterior. The discrete solution may have a small
field even as material contrast vanishes. The computed reaction is
therefore corrected using

~~~text
A x = b             A₀ x₀ = b
F = −j k₀ wᵀ (x − x₀) / (4π)
A (x − x₀) = (A₀ − A) x₀
~~~

In the first expression for the field use linearity to subtract the
two radiation patterns. Only retain the first incident current pair
when needed for [energy balance](results/POWER.md). Integrate power
from the difference currents. The interior cancellation check is on
the physical total currents. With one bulk material opposite air the
two maps have opposite signs and A₀ is twice the air operator. For
several materials, rebuild the Green functions using each region's
own original incidence map. Thus even a buried interface has rows and
columns. A body specified as air uses the equal-medium shortcut.

The [five-way numerical pilot](results/CONTRAST.md) checks the last
identity directly. Also interpolate the incident traces into the flux
basis. On a directed opposite edge from u to v, use the integral of
−hᵢ along the edge for J and of Eᵢ for M. This is inexpensive but less
accurate than solving for x₀, particularly near cancellation of the
electric and magnetic responses. On the small matched sphere at
ka = 2.17 it missed by 15.23 dB. The solved reference still missed
by 6.41 dB at that resolution. Standard resolution reduced the
largest error to 0.90 dB. In the sphere test at contrast scale 1e−8
the standard solver without correction missed by 61.58 dB, with it
by 0.022 dB. For a cuboid the independent first derivative at air is

~~~text
δFqp = k₀²/(4π) (δε q·p − δμ (q × s)·(p × r)) ∫V exp(jk₀(r+s)·x) dV
~~~

Here r and s point toward the transmitter and receiver. The integral
in principal axes is the volume times the center phase times three
sinc factors. Sum the first variations for the adjacent or separated
boxes. Their omitted multiple scattering and nonlinear response are
second order in the contrast.

By default subtract the reference on a pure transmission problem
when every active non-air medium satisfies |εr − 1| + |μr − 1| < 0.1.
This threshold retains the earlier weak-contrast diagnostic. It is a
heuristic. Use double precision and full excitation columns. Disable
internal cyclic angle reduction. General angle checks, when requested,
are on the corrected field. Refuse compressed factors to avoid
subtracting different matrix approximations. `air_reference` can
override the default, for example to retain the same formulation
across a material sweep. Warn if the selected formulation changes,
the transparent peak exceeds 10% of the returned peak, a contrast is
below 1e−7, or the monostatic electric and magnetic contrasts differ
by less than 10% of their summed magnitudes. Compare the individual
matrix residuals in the diagnostics. They cannot bound the error
near a cancellation.

On a weak-contrast bistatic cut with the reference active, test
the polarization factor in the first variation separately for
each active region. Count a null if the factor for each region
is at most 1e−12 times its |δε| + |δμ|. This test requires no
Fourier integral or symmetry of the input. If a returned field
in one of these channels exceeds 1e−12 of the computed peak,
record the count and the largest affected amplitude, then
warn. The test cannot detect cancellations between separated
regions or zeros of the volume transform. It also flags some
accurately resolved higher-order returns.

On the [nearly transparent sphere](results/BORN_NULLS.md)
at k₀a = 0.02, at both tested surface resolutions it selected
all 36 finite errors over 3 dB. The other 28 selected channels
were zeros at reference precision. Replacing these with zero
would erase any genuine multiple scattering in the selected
channels. Preserve the full complex result.

For an automatic scalar bistatic request on a single weak
uniform solid, try the [volume correction](#mean-polarization-of-weak-uniform-solids)
before scheduling both surface solves. The input must have the
same medium on the minus side and air on the plus side everywhere.
Keep material tables, scalar reductions of tensor profiles and
requests with surface controls on their original paths. A fixed
transmitter needs only two incident polarizations for the entire
receive grid. With a nondispersive property, the largest requested
frequency bounds the electrical size, power rule and grid counts.
Use this frequency to check the plan and reserve storage for all
frequencies. Fall back to the surface method when either grid would
exceed the memory budget or 512,000 cells, when the input exceeds
the static integral budget, or when the volume domain cannot be
prepared. Separate checkpoint keys so a RAM-dependent choice
cannot mix the two approaches.

On the [automatic weak bistatic study](results/WEAK_DISPATCH.md)
the standard solve kept every finite sample on the sphere at
k₀a = 0.02 within 0.21395 dB. Explicit surface selection with
otherwise automatic settings missed 36 by more than 3 dB and
reached 34.21 dB despite the air solve. Errors below the floor
on the tilted rod reached 0.15514 dB with the new selection.
In three additional prism tests the worst standard result
including the series allowance was 0.071038 dB. For volume
polarizations retain the same first-variation diagnostic as
a note. Even a true zero of the smooth body may have a small
nonzero field on a triangulation.

#### Junction currents

At each geometric edge represent its incident panels as directed links
between region names. Build the fundamental cycles of a spanning forest.
They give a basis of the nullspace of the signed incidence matrix. Thus
every regional current has zero net edge flux. Remove PEC links for the
magnetic basis. An independently specified sheet on a material interface
splits the electric link at a conductor node, giving J₊ and J₋, and
Δ = J₊ − J₋. A resistive film keeps one M. With R M = z Δ add z L/2
on Δ and −L/(2z) on M. These are the remaining half jumps. A perfect
film drops that magnetic link and the resistive terms, keeping the two
independent electric traces.

For a free sheet in one medium d, the difference Δ is the entire
source in d. Use one directed link from the conductor node to d.
There is no magnetic jump on that panel. Add z L to the tested
electric equation. The halves still sum to zero at a junction, even
where the sheet crosses another interface. A perfect sheet stops
magnetic flux through its contact line. A finite resistance permits
a common tangential electric field along that line. Imprint the
contact, orient the material boundaries separately, then test a point
in each connected sheet patch by solid-angle winding. Never join
patches across a multi-surface edge in this test.

The plane-wave sizing estimate for a sheet embedded in d uses
z√(εᵣ/μᵣ), relative to its host. Keep z = Z/η₀ in the equation.
For strongly reactive sheets in such models, increase the automatic
standard minimum from 2,600 to 4,800 and apply the usual verification
factor to that new minimum. See [the concentric sheet tests](results/EMBEDDED.md).
The independent radial match adds the sheet admittance to the
regular interior TE and TM admittances and propagates both resulting
states through the same material to the outer boundary. Matching
that state to regular and outgoing waves in air gives the complex
backscatter. Check the limiting cases of all air and a film at the
outer boundary, along with junction fluxes and scalar versus tensor
loading, using `python -m unittest checks.test_embedded`.

For an opaque wall under a dielectric the normal points into
the adjacent propagation medium. Retain a single exterior pair
J, M on the loaded area. Insert the wall load on J and M in
addition to the exterior medium operator. Do not split J into
two film traces. Only the impedance matching and surface-wave
mesh estimate use the local characteristic impedance. The
equations keep the common free-space normalization. Give
finite-impedance wall links a separate conductor node in the
magnetic incidence graph. This permits a common tangential E
along an edge where the host changes, and stops it at a bare
PEC rim. In the electric graph the same conductor node serves
metal, loaded walls and the ends of film currents. See
[the sphere controls](results/WALL.md) and
`checks/test_wall_host.py` for examples with a vertical material
contact, a directional load and a resistive film.

For actual shells the layer list runs from PEC outward. Form a common
least-squares miter v from the covered face equations n·v = 1 at each
vertex. Move the vertex to x + d v for cumulative depth d. Reject a
fold, a long miter beyond the chosen limit or a self-intersection.
On a uniformly coated body the noncyclic mesher transports v by
barycentric interpolation from the original metal mesh. A common fit
prevents unrelated chord errors from closing a thin layer. The projection
of a triangle's oriented area on its original normal is quadratic in
depth. Check its minimum across the whole offset and require the normal
cosine at every interface to exceed 0.5. For an isolated fold introduced
by remeshing, try exchanging the shared diagonal on both the substrate
and all displaced skins. Require a smooth patch (normal cosine at least
0.99), shape quality 4√3 area / sum of squared edge lengths at least
0.12 and diagonal separation at most the smaller of 2% of the target
mesh spacing and 10% of the first nonzero interface depth. Recheck
all offsets and the global intersections. No vertex is moved by the
exchange. Reject overlapping exchanges and unresolved inversions.
Subdivide edges longer than 1.85 times the target on either end of
the stack. Use the same midpoints through all layers. A transported
edge is affine in the depth so the endpoint lengths bound every
intermediate length by convexity. Complete two marked edges of a
triangle to three to avoid choosing between symmetric diagonals.
For differing stacks split the vertical riser at the union of interface heights of
its two neighbors and split its endpoints at all incident heights.
Create a panel only for two different media. A miter is a geometric
choice. A physically rounded tip should be drawn with its actual
interfaces if this construction changes the part appreciably.

For the optional `bevel_ratio` first test the two-face extension
factor ρ = √(2 / (1 + n₁·n₂)). Select convex edges with ρ above
the requested ratio. At a vertex with two selected edges, split
the fan between the two edges. At a terminal vertex split across
the unique opposite edge or face intersected by the bisector plane.
For either side solve the incident equations n·v = 1 with the extra
conditions c·v = 1 for each closing plane, where c is the normalized
sum of the two ridge normals. Use a relative singular value cutoff
of 0.08. Require normal advances from 0.5 to 1.5 depths. At positive
depth connect the split vertices with cap panels. Use a center fan
on quadrilaterals to preserve reflections. The metal has the
original connectivity. On a panel collapsed at zero depth, the
oriented area divided by depth is affine. Check both endpoints
against the closing plane's normal cone. Keep all other area checks.

The bevel path repeats these fits on the remeshed support. Require
the same number of terminal vertices, total ridge lengths within
2.5%, and sample vertices and midpoints in both directions within
the smaller of 3% of the target element length and a quarter of
the outer depth. Test actual intersections as for the other shells.
These sampled tests can miss local errors. This is a choice of
physical boundary. Omit it for a layer that fills the long miter.
See `fullwave/bevel.py` and `python -m unittest checks.test_bevel`
for closed-form volume and boundary checks on a coated prism,
including both types of termination and reflection.

In the [layered bicone test](results/BEVEL.md), changing only the
outer termination changed the reference by up to 13.746 dB through
the floor. Against the finer meridian control the 144-sided explicit
flat cap reached 0.196 dB worst through the floor and 0.091 dB
below. A similarly refined point differed by 1.601 dB and 14.655 dB.
The two finer independent point controls were within 0.272 dB of
each other below the floor. The weak misses on the pointed 3-D model
remain a serious limitation.

On the same [finned test body](results/BEVEL.md) at 1.5 GHz, using the
flat option with `bevel_ratio=3`, standard and fine differ by at most
0.713 dB through the floor and 2.942 dB below it. Survey differs from
fine by 6.145 dB below the floor. Even at standard resolution changing
the ridge to a miter changes one through-floor look by 6.365 dB.
These comparisons measure sensitivity. Independent truth for this
non-axisymmetric body is unknown.

The code paths are in `fullwave/boundary.py`, `regions.py`, `miter.py`, `screens.py`,
`assembly.py` and `native/fields.c`. Use `python -m unittest
checks.test_boundary checks.test_regions checks.test_stacks checks.test_miter
checks.test_screens checks.test_dual checks.test_joint_symmetry` for
small sign, basis, loading, interface and geometry controls.

## Volume polarization solver

If every supplied bulk tensor or knot tensor is exactly one
constant times the identity per property, and all other regions
are homogeneous, use the scalar transmission formulation.
Equality is exact. An off-diagonal entry of 1e−20, a varying
profile or a Python function prevents the reduction. For bounded
laws check the entire input support of the named medium before
dropping any coordinates. Automatic layer offsets have unknown
support at this point and retain the bounded law. The NPZ test
visits all values including those outside the body. An explicit
volume or prism choice keeps the requested discretization.
The [spatial file trial](results/GRID_WAVES.md) found
136 misses over 3 dB when the header-only planner omitted a
permittivity of 5.9. Recognizing the exact constant brought
all nonzero returns within 0.708 dB of the sphere series.
A small residual and a small lossless power mismatch were
present even on the inaccurate run.
Sizing on the actual knots improved the graded sphere from
2.1032 to 0.45626 dB worst and the radial tensor sphere from
0.75635 to 0.33077 dB above the floor. The warped sphere was
already at 0.14572 dB and went to 0.14884 dB. Its worst weak
sample went from 0.36582 to 0.48154 dB. The index bound controls
sampling cost. It cannot guarantee improvement in a specific look.

This matters on the [high-contrast sphere](results/HIGH_CONTRAST.md)
with εᵣ = 5.9 and μᵣ = 1.05. At k₀a = 2.3 the 44 and 71 cell
grids gave maximum errors of 8.4981 and 4.7862 dB. Extrapolation
increased the latter to 8.8754 dB. All 12 misses above 3 dB had
refinement warnings even though the final residual was 1.72e−7
and lossless power violation was 0.0002932. The scalar and
automatically reduced tensor inputs both gave 0.70759 dB
maximum error with identical complex fields. This is a reason
to prefer the surface formulation in its domain and to check
strongly varying media against an independent calculation.


For varying or directional ε and μ solve in the original Cartesian
frame. Put p = (ε − I) E, q = (μ − I) h and χ = diag(ε − I, μ − I).
In free space define A = (k₀² I + ∇∇) G and c = −j k₀ ∇G. Then

```text
V [p,q] = [ A * p + c ×* q,  A * q − c ×* p ]
(I − χ V) [p,q] = χ [Eᵢ,hᵢ].
```

Here * denotes volume convolution and ×* the convolution with a vector
cross product. The negative derivative of G produces the positive
imaginary prefactor of the electric field due to q. At receive angle s
test the transform of p − s × q against the transverse receive vector.
Multiply by k₀²/(4π). Average the incident wave and integrate the
outgoing plane wave over a cubic pulse by the product of the three
sinc factors. Include the cell volume in the outgoing transform. Omit
the q unknowns for nonmagnetic materials.

The convolution samples cell centers. At grid offsets up to three cells
in each direction, integrate the static Hessian over the source cube
by signed corner sums of arctangent and inverse hyperbolic sine. This
includes the distributional self term −I/3. Apply a tensor product
four-point Gauss rule per axis to the remaining weak singularity and
the curl. At greater distances use the center rule. Use a zero-padded
Toeplitz embedding at least 2n−1 along each axis and retain only the
occupied targets. The FFT avoids periodic images. Check the convolution
against a direct sum independently of the Krylov solve.

The [FFT profile and paired trials](results/FFT.md) isolate the cost
of applying this propagator. On the forward pass transform x only
for occupied y and z ranges, y only for the physical z range, then z
everywhere. Each Fourier sample uses a common complex symmetric
dyad D and a curl vector c. For electric and magnetic polarizations
p and q overwrite the two triples with Dp + c × q and Dq − c × p.
Reverse the transform order and restrict the output after each axis.
This uses one work array, skips zero rows exactly and preserves the
same Fourier kernel, including its self integral.

Across the paired grids the median CPU ratios to full padded products
were 0.8647 for the fused loop alone and 0.5099 after pruning. Starting
with z instead gave 0.5570. Growing the work array one axis at a time
gave 0.5818. On repeating the comparison with tiled products, the
untiled x-first method won five grids and had the lowest median ratio.
Keep it for both systems. Individual solves vary with contention,
including slower cases. The maximum change in any of the six
complete packaged sweeps was 3.075e−15 of the original peak. This
tests the algorithm change independently of the volume resolution.

The [single-octant implementation](results/OCTANT.md) stores the
operator at Fourier indices from zero through floor(n/2) on each
padded axis. First keep only nonnegative spatial offsets reached by
a source and target in the physical box. Reflect one dimension at a
time for the FFT. The diagonal terms are even, each off-diagonal
term is odd in the two corresponding axes, and each curl component
is odd along its own axis. The transformed entries have the same
parities, with no complex conjugation. Enforce zero at the fixed
points of an odd reflection. The product reads the negative half
of each row in reverse order and applies the signs before combining
the components. This works with asymmetric materials and sources.

On the prototype with a 50 by 52 by 47 grid and both electric and
magnetic currents, Fourier operator storage fell from 137.04 to 17.832
MiB. Across the paired grids the maximum relative product change
was 4.709e−16, the median CPU ratio was 0.8945 and setup used
1.9867 CPU seconds in total. Substituting type-I trigonometric
transforms for even padded lengths took 2.2477 CPU seconds to set
up. The release uses reflections throughout. The padded working
vectors and the Krylov basis still require full storage.

In the separate release comparison, setup took 1.7409 versus
7.6248 CPU seconds. The median ratio for the products was 0.9706,
with individual regressions up to 1.4363. On the 32-cell radial
case peak process memory was 179.3 versus 209.2 MiB. The largest
field change over all release sweeps was 3.136e−15 of peak. Keep
the reduced storage and faster setup. The product speed varies
with shape and cache behavior.

The [pulse Galerkin trial](results/PULSE.md) also averages the
receiver over a cube. At separation n measured in cell widths
this replaces the point Green function G by its convolution A
with ∏ᵢ max(0,1−|xᵢ|). Evaluate (kd)² A I + ∇∇A and −j kd ∇A by
moving derivatives onto the weights. The second derivative of
one factor is δ(x+1) − 2δ(x) + δ(x−1). Use Duffy maps to include
the singular contribution to the face and volume quadratures.
The scalar Helmholtz equation gives trace 2(kd)² A − δₙ₀.
At offsets beyond three cells multiply the point kernel by the
angular mean of the two pulse form factors through fourth order.
A second trial changes just the part of the operator associated
with radiated power, keeping the original reactive interaction.

For the lossless magnetic sphere with ten cells across the diameter
and k₀a = 1.48, the double integration reduced the power imbalance
from 0.00523 to 3.42e−8, while the maximum in-band difference from
the exact field increased from 5.0485 to 5.5603 dB. The version
changing only the radiation term reached 5.1271 dB. For the denser
dielectric even a power imbalance of 1.7e−8 accompanied 22.624 dB
error. Do not choose the kernel by energy agreement alone.

On the 16 and 26 cell grids the same magnetic case gave 0.15178
dB maximum in-band error for the center test, 0.29008 dB for two
cube integrals and 0.16635 dB for changing only the radiation term.
For the denser dielectric at k₀a = 2.73 on the 24 and 39 cell
grids, the center rule missed by 2.0771 dB in band and 9.4766 dB
below it. Integrating both cubes gave 2.6398 and 8.9502 dB. Keep
the point receiver and investigate the grid count separately.

For NPZ laws read the coordinate and property headers before
allocating any field. Require the payload size to match the product
of dimensions and item size. Reserve real double coordinates and
complex double values independent of source precision or ZIP ratio.
Read the numeric arrays in bounded chunks with cancellation checks,
including column-major storage and byte order conversion. Retain one
interpolator per file path and property for the sweep. The
[grid data tests](checks/test_grid_data.py) cover decoder reuse,
malformed records and stopping before allocation.

Before evaluating fractions, compare constant material tensors entry by
entry, including the identity when a property is omitted. Compare
linear laws by axis, all coordinates and all tensor values. Remove
interfaces with identical laws, preserving current sheets. This also
avoids changing the closest normal when a single region is subdivided.
For file and function laws require the same path or callable identity.
The [split-box tests](checks/test_volume.py) compare both forms of the
geometry, including NumPy and JSON descriptions.

To find the fraction of a Cartesian cell occupied by a closed material,
map its corners to grid coordinates with unit cell width. For the
cell at height k choose a vertical flux that is zero below k, linear
in z between k and k + 1 and one above. Its divergence is the
indicator function of the cell inside that vertical column. The
flux across the vertical column walls vanishes. Integrate the
outward-oriented projected triangles clipped to the column. A
further cut at each integer height gives polygons P in band l with
signed projected area A and first moment B = ∫_P (z − l) dx dy.
For each polygon add A − B at level l and B at level l + 1. A
reverse sum of levels strictly above k gives the desired fraction.
Triangles above the entire grid supply their signed area at the
top level. Those below the grid supply nothing.

The triangle fan of each planar piece integrates the linear
function exactly in real arithmetic. A per-material check compares
the sum with the independent closed-skin volume. Refuse a relative
mismatch over 5e−8. Also check cell bounds, nonoverlap and the
occupied exterior next to metal. Include a metal wall in this last
test even if only part of it intersects the FFT box. Its full
enclosed volume need not be inside that box.

In the [geometry trial](results/CELL_FLUX.md), four transverse
samples per axis missed 1,290 partially filled cells on an offset
box. Independent sampling refinements on two sides of a shared face
can even give a total fraction above one. The clipped calculation
missed none on the test shapes with per-cell controls. Its maximum
absolute fraction error was 7.11e−15 or less. Earlier volume
experiments used transverse sampling. The control routine remains
in `checks/cell_samples.py`. These numbers test geometry, with no
guarantee about the polarization error.

Use a local planar laminate with unit normal n. In general take
the closest triangle normal. An exception below takes centered
differences of the occupied cell volume. For either relative
constitutive tensor B
put X = B−I, a = X n, b = nᵀB n and let brackets be volume averages,
including air. Eliminating the normal field subject to continuity of
tangential field and normal flux gives

```text
Xeff = ⟨X − a aᵀ/b⟩ + ⟨a/b⟩ ⟨a/b⟩ᵀ / ⟨1/b⟩ .
```

This preserves a constant medium and reduces to arithmetic and harmonic
means for a scalar laminate. Several interfaces in one cell violate
the planar assumption. Material samples at the cell center may require
property tables extending slightly beyond the interface.

For one volume material against air, the nearest facet need
not transform like the body. Points on a bisector can be equally
close to faces with different normals. This changes the dyad
even with accurate occupied volume and a small iterative residual.
In the [interface comparison](results/INTERFACE.md), at 18
cells across a nearly transparent sphere, the maximum weak error
was 45 dB. Reducing the iteration tolerance to 1e−13 left almost
the same error. At each active index i, use instead the vector

~~~text
g_j = f(i−e_j) − f(i+e_j)      n = g / ‖g‖
~~~

where f is the clipped solid fraction and f = 0 outside the box.
Use n = 0 below or at ‖g‖ = 2e−7. This gives the arithmetic
volume average. Warn for such a cell when f and 1−f both exceed
1e−7. The gradient reduced the weak maximum to 0.38709 dB.
Direct clipping of the vector area gave 0.4762 dB. The simpler
gradient also avoided a separate per-cell integration.
[Finite-size trials](results/CUT_WAVELENGTH.md) showed
mixed results, including additional weak misses in a radial
tensor. Restrict the change to nonhybrid single-material grids
with known index bound nₘ and k₀Dnₘ ≤ 0.5, D the longest box
side. The limit is a heuristic. A total fraction cannot reveal
the orientation of a buried interface between two materials.
Report a change of method across the frequency sweep.

#### Resolving ties outside the gradient regime

On the nearest-facet path, a single material against air can
use an additional [geometry check](results/TIES.md). Limit
the search to at most 8,192 faces and 262,144 occupied cells.
Verify signed permutations of the grid about its center against
the input vertices to within 256 machine epsilons times the
maximum box span. Require a bijection and the same labeled
triangles in cyclic order. Reverse the ordering for a reflection.
Require closure of the accepted group. Skip the correction if
there is only the identity or no fill below 1 − 1e−10 among
active cells. Every occupied cell must map to an occupied cell
under every retained operation and the absolute difference of
their fill fractions must be below 5e−13.

Average the fractions over this group. At a partial cell with
the center more than a millionth of a cell width from the
closest point, use the direction to that point when the
absolute cosine with the selected facet normal exceeds 0.995.
This removes dependence on the selected triangle at shared
edges and vertices with small turns. Average unit vectors
over the same orbit only when all transformed directions
match the original to within 1e−8 per component up to sign.
Normalize the sum. Larger discrepancies retain the local
choice. The laminate is even in the normal. The procedure
changes no property samples. Look reduction still requires a
separate comparison of every resulting constitutive tensor.
Use the geometry check even for direct angular and verification
runs, so that disabling field reuse leaves the equation unchanged.

### Mean polarization of weak uniform solids

Even an accurate fit to the main return can leave a large
error when the first variation vanishes. Let s be the sum
of the spectral norms of the two relative contrast tensors.
For a uniform material under the same electrical size
restriction with 0 < s ≤ 0.01 use the smaller of the normal
residual target and max(1e−14, 2e−7 s). Warn below 1e−9.
Use the [static energy integral](results/STATIC_CHARGE.md)
to compute the mean depolarization tensor N of the actual
polyhedron, without an ellipsoid assumption. For each of
the two polarizations P (electric or magnetic, including
fill fraction) add the same real reciprocal term to the
local field at every active cell,

~~~text
W = Σ fᵢ
Nₕ = (Σ fᵢ(1−fᵢ)nᵢnᵢᵀ − Σ fᵢ Hᵢⱼ fⱼ) / W
ΔEᵢ = (Nₕ − N) Σ Pⱼ / W .
~~~

H is the static part of the convolution including its
diagonal. With contrast X, the second-order static mean
polarization for uniform drive changes from −X Nₕ X to
−X N X times the drive. [Derivation and comparisons](results/MEAN_FIELDS.md)
include an example at higher contrast where this correction
still missed by more than 3 dB. Keep all dynamic and curl terms.
Evaluate the double sum using one real FFT autocorrelation.
Compute N once per geometry. Start at quadrature level 1,
retry at level 2 for a nonpositive tensor or trace defect
above 1e−5, and start at level 2 for fine quality. Skip the
correction with a warning above 8,192 triangles, on a
nonpositive result or if the final trace defect exceeds
1e−4. Otherwise normalize by the trace. Warn if the norm of
the change exceeds 0.1. These thresholds are diagnostics.
The [weak prisms](results/WEAK_BOXES.md) include cases where
tighter residuals alone missed by 26.792 dB. The installed
solver stayed within 0.19176 dB on the reported samples
including the series allowance. This allowance excludes
numerical integration and roundoff.

A tabulated volume law can change *inside* a homogeneous geometry
cell. Test every supplied knot for passivity, reciprocity, positive
real principal values and contrast before averaging. For a profile
along a Cartesian axis, including a grid constant in the other two
directions, intersect the cell interval with the region bounds and
table. Retain the midpoint on affine intervals. Split at changes of
slope. For a tensor B the normal n is the profile axis. Over the
resulting interval integrate

~~~text
b = nᵀ B n,  u = B n
B_eff = ⟨B − u uᵀ/b⟩ + ⟨u/b⟩ ⟨u/b⟩ᵀ / ⟨1/b⟩ .
~~~

For each linear segment use moments of 1, t and t² over
b₀ + t(b₁−b₀). Evaluate the log divided difference and polynomial
remainders, switching to the power series at small slope.
[Tests](checks/test_subcell.py) independently integrate by fixing
the tangential fields and normal flux and reconstructing both
vector fields. This local planar model neglects phase through a
sublayer. It precedes the geometry fraction calculation. The two
operations need not commute at corners, inclined cuts or junctions.

For a multidimensional grid, a layer normal need not exist. On
each coordinate crossing an interior knot, integrate the piecewise
linear basis on the clipped interval. Use the center value along
unbroken coordinates. Their tensor product gives the exact box
mean for an interior trilinear cell, an approximation to the
constitutive response. Stream the products in chunks. Report
changes relative to the center tensor and flag a change over
one percent. Small changes cannot certify that fine structure is
resolved. The [thin band](results/SUBCELL.md)
was missed by two center grids. In the combined electric and magnetic
case the arithmetic mean missed by 10.9808 dB and the one-dimensional
profile by 0.6369 dB on the same pair of grids. The comparator is an
independent surface solution of a sharp layer.

Python functions receive a set of probes beyond the initial cell
centers. For a candidate profile on an axis, require consistent
center values across each plane. Probe nine locations per occupied
coordinate. If one varying direction survives, check a shifted
transverse sample for each cell and bisect curved segments of each
representative profile. Stop at the linearity or interval threshold
in `fullwave/subcell.py`, refuse excessive subdivision, then use the
same laminate integral. For other functions keep the center rule.
Warn on conflicting profile probes or all-air samples. These probes
cannot certify a function outside the sampled set. The
[translations](results/MOVED.md) recover all 320 co-polar samples
within 1 dB on an axis-aligned band. The worst complex difference
from the shifted surface control still reaches 6.089% of peak.

For automatic volume meshing, estimate the material wavenumber
using k₀ times the largest value of √(‖ε‖₂ ‖μ‖₂) over participating
media, including air. Within one medium combine the separate maxima
for each tensor. The spectral norm on a linear segment cannot exceed
the larger endpoint norm. Evaluate every internal knot and both
endpoints of the profile clipped to the material extent. Include
the bulk table values at the requested frequency. For trilinear
interpolation all weights are nonnegative and sum to one. Bound the
norm by the largest supporting knot norm in the box, including the
immediately bracketing knots. Cache this maximum for each file,
property and range of indices. Only decode after the file and memory
checks. A callable and an NPZ on an explicit grid are deferred and
labeled unresolved. Continue to test the actual discretized
properties after sampling.

Use at least 12 cells per wavelength in air, and target 12, 24 and
32 per estimated internal wavelength for survey, standard and fine.
The existing minimum count across the longest side and mean-thickness
check still apply. An explicit `volume_cells` overrides the internal
target. The sampled resolution test can refuse the result below seven
per internal wavelength. A resolution alert compares the sampled
wavenumber with the target on an automatic grid.

For the small single-material case also choose an automatic
cell width no greater than (2V/S)/m with m = 2, 4, 6 for survey,
standard, fine. Else use m = 1. Apply these limits before
the second grid. An explicit count replaces the target while
retaining the thin-region and memory checks. With automatic
extrapolation, [triaxial controls](results/CELL_DEPTH.md) gave
a worst weak error of 5.065 dB at m = 3 and 2.4681 dB at m = 4.
The next tested value gave 0.87576 dB. On the thin body the
process CPU time rose from 14.785 to 29.641 s at the last step.
The table gives the machine, memory, wall times and per-run
errors. Use the smaller of the passing values for standard
quality. The checks use the [static limit](results/ELLIPSOIDS.md)
with independent principal axes for geometry, εᵣ and μᵣ.

On three [additional ellipsoids](results/CELL_DEPTH.md#installed-rule-and-additional-cases)
at k₀a = 2e−8 the largest errors were 0.24415 dB in the main
set and 0.82717 dB below it. Forty local flags on the thinnest
body illustrate the conservatism of the two-grid comparison.
The [first-order null test](results/BORN_NULLS.md) also
fired on accurate samples, including all 64 selected polarizations
of the flat weak-contrast body at the larger surface minimum.
It did catch the rod's 61 errors over 3 dB on that grid.

[The wavelength study](results/ELECTRICAL.md) compares five media on
the same shape. With the former standard minimum of 16 cells across
the diameter followed by 26, the dense lossless material at k₀a =
2.73 gave errors up to 4.8509 dB in band and 11.079 dB below. A
target of 20 per internal wavelength reduced the maxima to 1.0007
and 4.4574 dB. At 24 the grids had 41 and 66 cells across. The
maxima were 0.61651 and 2.9919 dB. Keep the extra resolution despite
the increase in work. This still depends strongly on extrapolation.
The finer direct field in the last pair missed by 3.645 dB in band.
No uniform accuracy guarantee follows from this sizing rule.

Use restarted GMRES with a cellwise inverse of I−χ Aself. Recompute
the full relative residual and refuse nonconvergence. See
`fullwave/volume.py` for the contrast, passivity and grid guards. The
solver checks symmetric tensors, positive definite real parts and
negative semidefinite imaginary parts. These conditions alone do not
guarantee a well-conditioned iteration. A residual tests the discrete
equation only. The default finer-grid correction extrapolates linearly
in the cell width and rejects a correction larger than half the fine
peak. It is a heuristic for cut-cell errors. The saved changes compare
the two direct grids before extrapolation. Set
`volume_extrapolate=false` to inspect the uncorrected fields. Use
`python -m unittest checks.test_volume`, `python -m checks.volume_runs`
and `python -m checks.volume_convergence` with one BLAS thread.

[Separating the extrapolation effect](results/EXTRAPOLATION.md)
compares a returned phasor with the direct fine result at every
sample. Use the fine peak, treating the direct result as reference.
A second local warning on this difference would add 1,297 flags
on the first 20 volume trials. Two of these extra samples missed
1 dB against the series and none missed 3 dB. Expose the comparison
through `fullwave.review --correction`. Keep the original two-grid
test for detecting sensitivity. When the correction is applied,
warnings on either participating grid count for strict refusal.

### Repeated direct volume frequencies

A [sweep profile](results/VOLUME_SERIES.md) on six frequencies
for each of seven media and observation settings attributed
10.592 CPU seconds to the grids and 46.877 to field solves out
of 66.523. Of 1,691 applications of the convolution, including
residuals, ordinary reuse of just the last solved current saved
little. Test polynomial prediction with the known incident
phase removed. For a fixed grid, source polarization and
incident direction r define

~~~text
Qᵢ(k) = exp(−j k r·xᵢ) Pᵢ(k).
Pᵢ,start(k) = exp(j k r·xᵢ) Σₛ ℓₛ(k) Qᵢ(kₛ).
~~~

Here P is the solved polarization including the cell filling,
xᵢ the cell center and ℓₛ the Lagrange weights at earlier
wavenumbers. Keep the ordinary incident wave, matrix and
final residual at k. This predicts an initial guess and
interpolates no output samples. A quadratic prediction on
raw polarizations needed 1,331 products. Removing phase
reduced this to 1,286. Allowing a quartic with a sum of
absolute weights limited to 32 needed 1,229. The largest
field difference from the original runs in the quartic test
was 9.282e−8 of peak. The worst error against the independent
controls in that test was 0.96097 dB through the floor and
1.48 dB below. The profile gives per-process wall time,
CPU time, processor, memory and fields, including leakage
at theoretical zeros.

For direct volume sweeps with no conductor or sheet, key each
grid by shape, cell width, boundary normal rule and use of the
static correction. Reuse clipped cell indices, fractions and
directions on matching grids in the same call. A constant,
nondispersive medium can also reuse the final susceptibility
tensors when the material key still matches. Resample
callables, tables, profiles and property grids at every
frequency. Disable reuse on tabulated static corrections.
Keep only the matching current coarse and fine sizes, with
a cap of 256 MiB, a twelfth of the job budget and the
available headroom, whichever is smallest. Include both
levels in the memory estimate. In the [cells trial](results/VOLUME_SERIES.md)
the grid cost fell to 3.884 CPU seconds and all output fields
agreed bit for bit. Whole-sweep timings varied with load.

In the installed version use up to five saved columns per
source polarization on a strictly monotone sweep with at
least four frequencies. Keep a separate history keyed by
grid, direction and incident polarization. Reduce the
polynomial order for storage or excessive weight gain.
The predictor has its own 256 MiB and one-twelfth budget
limits. Drop the history on a component count change or
a step with |Δk|D above 0.25, D the longest grid side.
Reject a start with norm above four times the norm of
the new right-hand side. Check the actual polarization
residual, retry from zero on failure and retain the usual
short recurrence fallback. Omit prediction for compact
iteration, verification, resumed jobs and coupled surface
systems. The installed [warm run](results/VOLUME_SERIES.md)
used 1,229 products and 50.468 CPU seconds, with a maximum
process peak of 133.1 MiB. The improvement was uneven.
Some individual sweeps took longer with prediction.

On a [long monostatic cut](results/VOLUME_CUTS.md) reserve two
columns per training and check direction, before symmetry. Use the
larger estimate across the active grids for each and clear both
histories if that count changes. A direction from a fallback or
an extra solve near a minimum can fill an unused slot. Neither
can expand the reservation. Require identical incident direction
and polarization coordinates for reuse. If the same ray is needed
again at the same frequency, solve the check from zero and keep a
single sample at that abscissa. The residual controls iteration
error only. The forced ten-cell grid on the tilted case missed
the 3 dB target 192 times above the floor with either starting rule.

### Independent volume incident fields

Use a Taylor expansion of the incident field to find dependencies
of the sources at one frequency. Write the incident factors as

~~~text
c(r) = exp(j k r·o) ∏ᵢ sinc(k d rᵢ/2)
bₚ(r) = c(r) χₚ q(r) exp(j k r·(xₚ − o))
~~~

Here sinc(t) = sin(t)/t, o is the center of the active point box,
d is the cell width, and q contains both transverse electric basis
vectors and, if needed, their cross products with r. Group the two
polarizations of one direction into a single column. Form rows
qₗ(r) r₁ᵃ r₂ᵇ r₃ᶜ √(m!/(a!b!c!)) with a+b+c = m for every degree
up to p. These are entries of the symmetric tensor powers of r,
normalized so the sum of squared monomials at each degree is one.
Any exact linear dependence in this matrix implies the same
dependence of the Taylor fields through degree p, after division
by c. Multiplication by the local susceptibility and application
of a fixed linear inverse preserve those dependencies.

Bound the phase remainder by B^(p+1)/(p+1)! using the unit
modulus of the exponential along the real segment. B is k times
half the diagonal of the active point box. Require the bound
below 0.005 times the requested relative residual by degree nine.
Use pivoted QR with diagonal cutoff 1e−12 of the first diagonal.
Solve the triangular system for columns of weights. Restore the
c ratios and require a maximum sum of absolute weights of 16.
Also require |c| ≥ 0.1 and at least a quarter fewer independent
directions. The Taylor estimate controls only source selection.
No polynomial expansion replaces the convolution or radiation.

Reserve space for a maximum of 256 directions and 48 independent
pairs, reduced by the available memory and the number of planned
directions. Use a cap of 256 MiB and one twelfth of the job budget.
A larger batch is split by stride into the fewest groups that fit,
so that each group covers as much of the angular sweep as possible.
Within one grid at one frequency, keep one set of pivot currents.
Try the same directions on later groups and on additional direct
checks. Recompute expansion coefficients by ordinary QR on just
the old pivots. Require a maximum Euclidean coefficient residual
of 1e−10 before restoring phases, with the same gain and minimum
phase magnitude limits as for a new set. On failure free the old
currents before looking for new pivots. Skip a new set that has
fewer than eight directions or needs more currents than reserved.
The [schedule trials](results/RAYS.md) show why contiguous chunks
can cost more than fresh factorizations of the source matrix.

Skip this method
for fixed transmission, a coupled surface solve, primary short
recurrences, a power audit, a resumed job or grid verification.
Solve the pivots first. Reject a new candidate with norm above
four times its right-hand side norm. A rejected start can still use
the previous frequencies. Return the fields in the original order.

For frequency guesses and uncached direction guesses first apply the
actual operator to the proposed current and test the residual. On success
the solve is complete. Otherwise allow GMRES to reuse that one
product only on its first multiplication and only if every
input component agrees exactly. Recompute the residual for the
final iterate and retry from zero on failure. This keeps a separate
accuracy check even for highly correlated sources and weak rays.

[The pilot measurements](results/MOMENTS.md) separate the cost of
new directions from that of retesting an unchanged prediction.
On the tilted ellipsoid, using the automatic grids, the original
frequency predictor needed 9,940 convolutions. Reusing solved
directions reduced this to 8,468. Testing each initial prediction
once brought it to 4,726. On Linux EPYC 9V74 with one low-priority
worker the last run used 341.66 CPU seconds and 262.9 MiB peak RSS.
The worst differences after grid extrapolation were 0.28516 dB
through the cutoff and 0.50998 dB below against the independent
static tensor response. This is a case where individual grids
were misleading. The fine field still missed the 3 dB criterion
on 48 weaker samples. The extrapolation improved the dB result
but increased the peak-relative complex error from 0.007404
to 0.008849. All frequencies had warnings.

#### Combining the verified operator responses

At the accepted pivot iterates uᵢ, save both uᵢ and the full
polarization products A uᵢ from their final FFT checks. This also
covers pivots initially solved by frequency prediction. With
u = Σ cᵢ uᵢ the residual is Σ cᵢ A uᵢ − b in exact arithmetic.
Test against the actual right side b including cell averages
and spatial contrast. The Taylor polynomial only selected cᵢ.
Store the products for both polarizations only if space remains
in the same direction budget. Keep one grid's products at a time.

Let q be the component count, n the active cell count, N the
padded grid size, C the optional mean correction and P the FFT
multiplier. The padding and extraction have unit norm. Fourier
normalizations cancel. A q by q multiplier has spectral norm at
most q times its largest absolute entry, and each local contrast
block has three rows. Use the empirical roundoff allowance g

~~~text
L = 1 + 3 max|χ| (q max|P| + n ‖C‖F)
g = 256 ε (16 + pivot count + log₂ N) L Σ |cᵢ| ‖uᵢ‖₂
e = (‖Σ cᵢ A uᵢ − b‖₂ + g) / ‖b‖₂
~~~

Here ε is double machine epsilon. L is a norm bound in exact
arithmetic. The numerical margin depends on FFT and BLAS behavior.
Require e below 0.95 times tolerance before skipping a product.
Test the first eligible candidate per polarization in each batch,
every sixteenth thereafter and every less certain candidate with
the full operator. If a checked difference exceeds g, or an
eligible candidate fails its direct test, recompute **all**
frequencies with direct products. This also discards the frequency
histories. The returned residual includes e on skipped products.
Use `volume_images=false` to disable this optimization.

The [direct tests of combined responses](results/IMAGES.md)
include an audit at every prediction, the pilot and the integrated
version. For the automatic tilted ellipsoid, the same strided schedule
took 4,726 convolutions with just the current predictor and 1,783
with saved images. On Linux EPYC 9V74 with one low-priority worker,
wall seconds, CPU seconds and peak MiB were 1,171.003, 292.844,
265.1 and 487.857, 153.267, 273.9 respectively. The largest errors
of the returned fields were 0.28516 dB in band and 0.50998 dB on
the weaker channels. The direct coarse grid alone had 48 main
misses above 3 dB. In all 21 paired grid comparisons the complex
fields were byte-identical. A correct reuse result still needs a
separate discretization check.

### Checking the final FFT and adjusting pivot solves

[The pivot study](results/PIVOT_PRODUCTS.md) separates the
last GMRES application from initial guesses. GMRES often forms
A u on its final update. Retain copies of the two complete vectors
for the latest multiplication by the true operator during one
call. Consume the pair once. If the returned u matches every
component, recompute the true residual from that product and b.
Otherwise apply A again. The decision uses neither a preconditioned
residual nor an Arnoldi norm. This pair needs at most two complex
six-component cell vectors. They share the direction workspace
cap. A short recurrence, independent check run, power audit,
restart file, coupled grid or fixed transmitter disables this path.

A small initial residual on pivot i contributes up to |cᵢ| times
that residual to a combined candidate. Always tightening the
pivots wasted work on the mapped sphere. Instead, count follow-up
solves on direction predictions. If this count reaches the sum
of positive ranks on a grid, mark that grid during frequency
prediction. At subsequent frequencies with the same dimensions,
cell width and component count, divide the pivot tolerance by
2 max(1, max column sum of |c|). Apply this to a frequency seed
and its first solve, with the usual cold tolerance still available
if GMRES fails. The rule remembers at most the grids in the
previous frequency step. It never loosens the public tolerance.

On the automatic tilted ellipsoid in that study the public
implementation made 1,279 convolutions, taking 103.577 s wall
and 83.761 s of CPU with 276.5 MiB peak on the same shared
Linux EPYC 9V74 and a single worker. It matched the adaptive
pilot on each grid within 1e−11 of peak. Relative to the
previous implementation the returned main and weak responses
shifted by at most 2.7915e−6 and 5.1391e−6 dB respectively.
Errors against the independent control still reached 0.28516
and 0.50998 dB. Use the product counts when comparing work
under changing processor load.

### Short recurrences for volume polarizations

[Six volume iterations](results/KRYLOV.md) reuse the same field
interaction. Matrix products took between 80.35 and 93.26 percent
of iteration CPU time in the baseline. Across twelve trials GMRES
with restart 30 needed 860 system products for two incident columns
per problem. Restarts of 12 and 20 each needed over 1,000 products.
BiCGSTAB needed 1,165. The conjugate orthogonal iterations COCG
and COCR needed 827 and 809. The largest change relative to GMRES
was under 0.0005 dB in all five alternatives after excluding
analytical nulls. Differences in the speed of individual runs on
the shared processor were larger than most savings.

Let K = sI + K′ split off the scalar self term. In field variables
the response is H = (I − sχ)⁻¹χ and p = H u. Solve

    (I − K′H) u = u_inc.

The off-diagonal electric and magnetic curl operators have
opposite signs. Reciprocity gives WK′ = (WK′)ᵀ for
W = diag(I, −I). The local H is symmetric and commutes with W,
so the field equation is symmetric in the transpose form with
weight WH. No inverse of a zero or rank-deficient χ is needed.
The physical polarization residual is χ times the field residual.
In particular the smallness of a bilinear form in this indefinite
metric does not establish convergence.

The production iteration begins with GMRES(30) by default. On
a pure volume it can retry with COCR if convergence fails. When
the forecast exceeds the memory budget, or `volume_iteration`
is `"compact"`, begin with COCR and keep space for GMRES(12).
Hybrid problems use only the corresponding GMRES basis because
the conductor coupling has no verified transpose reduction.
A request for `"gmres"` retains restart 30 without retries.
Recheck the reduced forecast before allocating the grid. The
full estimate includes six components for each possible Arnoldi
vector. Compact mode removes 18 vectors and allows space for
two additional 3 by 3 tensors per cell on pure volume problems.

Abandon COCR if the absolute reaction is at most 1e−13 times
the product of Euclidean norms, the residual grows by a factor
of 1e6 or 60 updates fail to gain a percent. Each method has a
limit of 300 inner updates. Recompute the original Euclidean
residual by a separate operator application. Reject a false
convergence and restart from zero if a fallback is available.
For explicit failures and a dual cube with a vanishing reaction,
run `python -m unittest checks.test_recurrence`.

Across [seven stress cases](results/RECURRENCE.md) production
compact iteration needed 522 products versus 955 for GMRES.
On a grid with 223,344 unknowns, the peak resident saving was
91.8 MiB. The largest finite change between solvers in these trials
was below 0.00036 dB. All iterations missed one coarse high-contrast
return by over 23 dB against the analytical series. That run raised
both a resolution warning and a contrast warning.

[Volume time forecasting](results/VOLUME_TIME.md) uses the excess
phase η = πD(n − 1)/λ₀ with the largest extent D and the same
index bound n used for sizing. On 25 trials the rounded quadratic
fit to the fine-grid iteration count gave 2 + 8η². Use its ceiling
between 20 and 300 steps for one attempt. For five other media
the worst error factor against CPU time fell from 2.51 to 1.73.
Even with this change the worst factor against actual elapsed
time under competing workloads was 4.1. Discarding unknown
material contributions and ignoring retries can make predictions
optimistic.

### Independent tensor controls

[The anisotropy experiment](results/TENSORS.md) has a known exterior
solution even though neither physical tensor is constant or diagonal.
Use a virtual sphere with radial and tangential properties that are
quadratic in its normalized radius t. For a TE wave put P = μ, Q = ε.
For TM interchange them. With x = ka t, the Riccati radial unknown u
and the continuous flux p satisfy

```text
p = (du/dx) / P_t
dp/dx = [n(n+1) / (x² P_r) − Q_t] u .
```

Subscripts t and r here denote tangential and radial components. Scale
u = x^(n+1) y and p = x^n v. Propagate the regular state (y,v) from
near the origin with initial values (1,(n+1)/P(0)). At the boundary
match (x y,v) to the regular Riccati–Bessel wave minus the scattering
coefficient times the outgoing Riccati–Hankel wave. Sum in the plane
of propagation with πₙ = Pₙ′(cos θ) and
τₙ = n cos θ πₙ − (n+1) πₙ₋₁. For coefficients Aₙ (TM) and Bₙ (TE),
the perpendicular component is

```text
1/(jk) Σ (2n+1) (Aₙ πₙ + Bₙ τₙ) / [n(n+1)] .
```

Interchange π and τ for the parallel component. Rotate both bases to
GRIM V and H and apply the translation phase. Check Bessel solutions
for constant profiles, reciprocal channels and the optical theorem
in `checks.test_tensor_reference`.

Let w be position relative to the center in units of sphere radius.
Inside the sphere map w to the virtual coordinate
y = w + c (1 − |w|²)^p with fixed vector c and p equal to one or two.
Outside, take y = w. The maps agree on the surface and have positive
Jacobian determinant throughout. If J = ∂y/∂w, the physical bulk
tensor for either virtual tensor T is

```text
Tphys(w) = det(J) J⁻¹ T(y) J⁻ᵀ .
```

This is the coordinate transformation law of Maxwell's curl equations.
Tangential fields agree at the outer interface. All these physical
variants share the original virtual field outside the sphere. In
particular, mapped air must be invisible. The solver sees the sampled
tensors and triangles only. The faceted sphere and finite cut cells
break the mathematical invariance slightly.

[Replaying the tensor family with clipped volumes](results/FLUX_FIELDS.md)
left a maximum in-band error of 0.55593 dB on the standard grids.
The nonzero weak maximum of 1.4714 dB fell to 0.76852 dB on the
fine grid for the displaced high-contrast case at ka = 1.71. Better
volume integration need not improve each field. The smooth contrast
case at ka = 1.32 went from 0.48403 to 0.55593 dB maximum in band.
The standard mapped-air tests still leak up to 2.784e−5 m. Use
absolute leakage at zeros.

### Tetrahedral interior with a boundary integral

The [independent edge-element experiment](checks/edge_fem.py)
uses a conforming tetrahedral mesh for the inhomogeneous interior.
It shares the Galerkin free-space Green operator with the surface
solver. The volume discretization and linear solution differ from
the FFT volume scheme. This control constructs nested tetrahedra for
a spherical test geometry. It has no general tetrahedral CAD mesher.

For each oriented edge ab the first-family lowest-order Nédélec shape
is N = λₐ ∇λᵦ − λᵦ ∇λₐ, with barycentric coordinates λ. Its curl is
2∇λₐ × ∇λᵦ. Match signs to give unit line integral along the global
directed edge. Assemble the reciprocal complex symmetric sparse form

~~~text
Aᵢⱼ = ∫ (∇×Nᵢ) · μ⁻¹(∇×Nⱼ) − k₀² Nᵢ · ε Nⱼ .
~~~

Evaluate both tensors at four equal-weight tetrahedral quadrature
points. This integrates the mass term exactly for a constant tensor.
The outward normal points into air. Number surface edges first.
Let P select these components from the electric field coefficients
e. Orient a boundary N so its tangential trace is R f, with f the
unit-flux basis and R = n×. Then Pe are the flux coefficients of
M = −n×E. With J = n×h, integration by parts gives
A e + j k₀ Pᵀ C J = 0. Insert this relation into the second exterior
equation above to obtain

~~~text
[ T                (K + C/2) P         ] [ J ]   [ b_E    ]
[ Pᵀ(K − C/2)    −Pᵀ D P + (j/k₀) A ] [ e ] = [ Pᵀ b_H ].
~~~

Here b_E tests Eᵢ and b_H tests −hᵢ. The opposite half jumps
ensure symmetry since Cᵀ = −C. An equivalent scattered-field
formulation replaces both right sides. Use zero on the first
row and the volume load

~~~text
ℓᵢ = ∫ j k₀ Nᵢ · (ε−I) E_inc + (∇×Nᵢ) · (I−μ⁻¹) h_inc
~~~

on the second. This forcing vanishes identically for unmapped
air. Factor the interior-only block of A by sparse LU. Condense
its action in column panels onto the boundary. Solve the dense
coupled boundary system for the two sets of sources with one LU.
Restore every interior coefficient and check the original equations.
This condensation needs a nonsingular interior block. The trial
offers no remedy for an interior Dirichlet resonance.

As a separate radiation calculation reconstruct E and
B = (j/k₀) ∇×E, adding the incident pair when solving for scattered
fields. The volume reaction toward s with polarization p is

~~~text
F = k₀²/(4π) ∫ [p · (ε−I)E − (p×s) · (I−μ⁻¹)B] exp(j k₀ s·x).
~~~

Compare this reaction with the surface reaction for each source.
For a monostatic pair, the total-field volume result and scattered-field
surface result should be transposes in the polarization indices.
[The tests](checks/test_edge_fem.py) also check edge integrals, volume,
reciprocity, transparent air, changes of cell orientation and convergence
toward the Bessel solution. These tests keep the imposed media passive.

The [equal-threshold runs](results/FEM.md) use a Linux x64 EPYC
9V74 and four workers. For the high-contrast bistatic problem the
ordinary Cartesian solver met the band and weak limits in 6.039 s
at 173.2 MiB. The fastest tetrahedral result meeting the band limit
took 7.953 s at 131.2 MiB. Including the weak channels required
127.742 s at 1,343.3 MiB for that method. Both of these tetrahedral
runs use the known volume of the sphere, two consecutive levels
and the polarization reaction. For ordinary air the contrast load
and polarization field vanish exactly. For the coordinate transform
of air both approaches leave a measurable numerical field, even
though the exact result is zero. See the individual leakage columns.

Keep the Cartesian scheme in the standalone tool. The tetrahedral
comparison has favorable storage on the smaller grids and is useful
for verification. It needs a volume-fitted mesher, and the rapid
increase in sparse fill makes the finer grids expensive. To separate
the cost of the equations from sparse elimination, `checks.fronts`
also partitions cells by centroid and passes dense corrections
through the remaining shared edges. For block G with coupling C to
the active edges, store G⁻¹ C, contribute −Cᵀ G⁻¹ C and recover
interior loads in both tree orders. This assumes reciprocal material
tensors and uses pivoting only inside each eliminated set.

In [eleven separator trials](results/FRONTS.md) at 14,856
unknowns, the largest change in any field was below 3e−15 m.
On the constant tensor, interior condensation dropped from
92.288 to 9.573 s and peak process memory from 1,343.2 to
968.5 MiB. The new and old timings were on a shared host at
different times. Errors against the physical control did not
improve. The rescaled transformed high-contrast sphere still
missed a weak polarization return by 3.848 dB. Keep this method
as an independent check for a conforming tetrahedral mesh.

### Prisms for metal-backed layers

[The prism formulation](fullwave/prisms.py) uses a common triangular
connectivity from a PEC core to the air exterior. One prism maps
a reference triangle times 0 ≤ w ≤ 1 by barycentric interpolation
within each end triangle and linear interpolation between them.
Let λᵢ be triangle barycentric coordinates. For each oriented
triangle edge ij, multiply λᵢ ∇λⱼ − λⱼ ∇λᵢ by 1−w and w to obtain
the two tangential traces. The other three shape functions are
λᵢ ∇w on the transverse edges. Carry these nine fields by the
covariant Piola map. With Jacobian columns ∂x/∂u, ∂x/∂v, ∂x/∂w,
the fields transform by J⁻ᵀ and the curls by J/det J.

Across each shared face the tangential traces agree. Drop tangential
coefficients at the PEC. Use the same Maxwell bilinear form and
radiating coupled matrix as in the tetrahedral experiment. Interior
traces and transverse coefficients are eliminated with sparse LU.
Apply the Schur complement to the exterior magnetic-current block.
Recover private coefficients and reevaluate all rows, including
eliminated ones. There is no plane-wave or normal-incidence assumption
in the layer. The dense exterior and explicit Schur complement limit
this version to small examples.

The determinant is affine in the triangle coordinates and at most
quadratic in w at a fixed barycentric position. Check its minimum
on all three vertical edges including stationary points. A twisted
prism can have two positive end determinants and a singular interior.
Independently compare integrated volume with the difference of the
signed enclosed volumes. Local checks cannot rule out a distant
self-intersection. Use only a known matched pair of embedded surfaces.
See [element tests](checks/test_prisms.py) for a constant gradient,
assembled curl nullspace, loss sign and an inverted map.

The [public sparse path](fullwave/prisms.py) keeps the sparse
interior terms in the same vector as the two boundary currents. In
one slab the unknown count is two per surface edge plus one per
surface vertex. The wave operator and incident fields see only J and
the outer tangential trace. Interior coefficients enter Maxwell's
sparse form and have location coordinates for the block tree. They
have zero radiation and incident columns. Apply the same symmetry
to the complete load. A reflection changes the sign of an axial
flux relative to a polar flux. It preserves the oriented edge
from metal toward the dielectric exterior when both endpoints
are reflected. Verify the entire permuted sparse matrix before
using any symmetry. [Tests](checks/test_prism_sparse.py) compare
full and reduced products, and compare monostatic and bistatic
fields against explicit elimination on a two-layer sphere.

The public option `prism_intervals` uses the paired coating remesh,
so adjacent surfaces share one triangulation. It keeps the shortest
material wavelength for the surface target. It requires one closed
metal body with the same complete layers everywhere. It excludes
bevels, changes of layer count and junctions. Only the experiments
include tangential sampling with the exterior wavelength. A short
normal path does not eliminate guided waves.

In the [matched mesh trials](results/PRISMS.md), compare speed at
both a magnitude limit and a field limit. One coarse prism solve
of the stronger shell passed a 0.25 dB magnitude test with a 20.88%
complex error relative to peak. Requiring all co-polar returns to
stay within 1 dB and all four fields within 2% of peak changed the
choice. The fastest passing stronger-shell prism and transmission
solutions took 31.711 and 29.655 s respectively, errors 1.4539%
and 1.3064%, peak RSS 836.5 and 168.9 MiB. On the thin shell
the corresponding times were 6.626 and 39.307 s, errors 1.8267%
and 1.3758%, peak RSS 118.4 and 168.9 MiB. All four runs used the
Linux EPYC 9V74 on a shared four-core quota. The test includes
assembly and solution and excludes geometry preparation. The
optimum depends on the coating and the acceptable phase error.

The [sphere comparison](results/PRISM_API.md) found a smaller worst
magnitude error with surface transmission in all four cases, so
it remains the default. Each survey sweep met the 1 dB co-polar
target. The largest prism discrepancy was 0.7288 dB or 10.44%
in complex amplitude on the dip case. This trial exposes the
difference between the two metrics. It uses analytical fields
for the smooth shape while the input consists of flat facets.
See [the explicit Schur complement](checks/prisms.py) and the
[complete API tests](checks/test_prism_api.py).

The [sparse prism sweeps](results/SPARSE_PRISMS.md) show a
failure on a long miter. Two grids with one interval through
a 2 mm layer on the finned body agreed within 1.4647 dB in
band at 1.5 GHz. Against the finer transmission calculation
the standard prism result missed 50 of 716 in-band samples
by over 3 dB and all four weaker ones. The maximum in-band
change was 11.7314 dB. The calculation took 251.92 s and
1067.1 MiB peak RSS on the four-core Linux EPYC 9V74 quota,
including a repeated solve after angular checks failed.
Keep surface transmission as the default. Even that control
has a substantial mesh dependence here.

For the public path prepare the sparse load in batches before
planning dense or hierarchical factors. Budget for the local
nine-by-nine terms, copies during sparse sums and verification
of signed permutations. Check cancellation at every quadrature
site in every batch. The flat-stack control below tests TE and
TM from 0° to 85° in half-degree steps and reports an alert
above 0.01 maximum absolute complex difference. It does not
adjust the answer. Verification doubles intervals and refines
the lateral mesh at the same time.

#### Spatial tensors on the fitted layer

For a tensor material evaluate both properties at each physical
integration point. Use E ε Eᵀ in the mass term and H μ⁻¹ Hᵀ in
the curl term. Here rows of E are the mapped electric shapes
and rows of H are their physical curls. The transpose has no
conjugation. Test passivity, reciprocity and positive real
principal values at each sample. The direct prism form has no
iteration on material contrast. [Constant fields and linear
rotations](checks/test_prism_laws.py) give exact independent
tests of the electric and magnetic terms respectively.

For [a transformed sphere](checks/transformed_layer.py) a
physical shell a ≤ r ≤ b corresponds to a virtual shell with
radial coordinate f = b + s (r − b). In addition rotate each
radial vector about a fixed oblique axis u by t (r/b − 1).
This transformation is continuous with the identity in air.
The image of the conducting boundary is still a sphere, with
radius b − s (b − a). If n is radial and v = u × n, the derivative
in the rotated frame is

~~~text
D = (f/r)(I − nnᵀ) + s nnᵀ + (f t/b) v nᵀ.
~~~

Multiply the scalar relative ε and μ by det(D) D⁻¹ D⁻ᵀ to
construct the physical tensors. Require the same exterior
amplitudes as the scalar coated sphere with its virtual
metal radius. The test differentiates the transformation
independently to check that the numerical tensors transform
back to the identity.

The [user path](fullwave/prism_laws.py) sizes a grid from
the largest sampled product of the spectral norms of ε and μ
under a square root, using vertices and centroids of incident
input interfaces. Sample again inside the mapped prisms. Store
the maximum norm of each property separately and the largest
Frobenius norm change relative to the first quadrature site
inside each cell. Warn if the index estimate increases by over
1%, the relative change exceeds 0.25 or the optical length of
any transverse edge exceeds 0.5 radians. These are refinement
indicators. The samples can miss an interior extremum or an
entire band. Always issue a model warning for tensor layers.
The scalar stratified-medium reflection tests are inapplicable
when part of the stack contains a tensor.

Use the sparse signed transformation of the actual prism matrix
for each proposed symmetry generator. If this fails, retain
the geometric mesh and use the full set of currents. Turn off
principal-axis alignment before evaluating spatial materials.
Repeat property setup at every requested frequency. The
[example](examples/gradient_layer.json) exercises an electric
gradient and a diagonal magnetic tensor.

In [the fixed-interface comparison](results/TENSOR_SHELL.md)
the strongly stretched layer at 1.5 GHz had a 10.068 dB
bistatic error through the floor on the first subdivision.
The second reduced that to 1.3844 dB with one depth interval
and 1.3872 dB with two. The 1.96 GHz case retained a 2.8865 dB
weak error with one interval on that grid. Exact zeros are
sensitive to broken symmetry. On the twisted layer the second
subdivision left 0.00036552 m of leakage at these zeros.
On a user survey mesh that layer needed the full set of
currents even though the conducting base was symmetric.

In the end-to-end mesher tests all six standard settings with
one interval kept at least 99.68% of the in-band values within
1 dB for these particular examples. The largest in-band difference
was 1.1713 dB on the long stretch. There the worst weak discrepancy
remained 3.0436 dB, down from 3.1739 dB on survey. Doubling
the depth count on standard moved that result to 3.0510 dB,
with two weak discrepancies exceeding 3 dB. A single interval
on the fine surface instead reduced the maximum weak difference
to 2.8682 dB. The in-band maximum rose slightly to 1.1789 dB.
Treat the ideal zeros separately in meters. These materials are generated by a
coordinate transformation. They do not represent every variation
or orientation of a constitutive tensor.

#### Oblique transfer as an independent check of the prism interior

In a homogeneous slab use z measured outward from the backing,
q = sin θ and the state (E, D) with tangential E and D = A E′/k₀.
The scalar problem is −(A E′)′ − k₀² B E = 0. For TE use
A = 1/μᵣ, B = εᵣ − q²/μᵣ. For TM eliminate the normal field,
giving 1/A = μᵣ − q²/εᵣ and B = εᵣ. In an interval of thickness
d set u = k₀d/A, v = k₀dB, t² = uv. Exact propagation from
bottom to top and the corresponding linear-element propagation are

~~~text
T     = [cos t      u sinc t]    T_h = [1 − t²/3         u      ] / (1 + t²/6)
        [−v sinc t  cos t   ]          [−v(1 − t²/12)  1 − t²/3]
~~~

Here sinc t = sin(t)/t. The second matrix follows by imposing
the two end fluxes on the stiffness minus mass matrix. Start at
(0,1) on the metal. Scale each state after applying a layer since
the answer is a ratio. Air has Y = cos θ for TE and 1/cos θ
for TM. The tangential reflection at the outer surface is
(i Y E − D)/(i Y E + D).

[Periodic cell tests](results/PLANE.md) identify translated edges
of two prisms with the Bloch phase exp(−i k₀ q · Δx). Impose
exact edge integrals of the two incident traces, with one outgoing
admittance per polarization. All private tangential and transverse
coefficients are free. A test on a resonant dielectric found
maximum complex reflection error 1.063 while the largest magnitude
error was 0.03083 dB. On an air spacer at 85° the tangential
discretization itself produced large error even with eight intervals
through the thickness. This test deliberately omits coupling to
higher exterior diffraction orders. Its role is to check the
element and to expose risk in the phase.

#### Slanted layer edges

In a [tilted periodic prism](results/SHEAR.md), move the top
laterally by s times the interval thickness d. For E parallel
to the shift at normal incidence the covariant field has an
extra vertical component C − s E(w). Testing with the vertical
degree of freedom removes the mean. The mass term retains a
variance s² (E(1) − E(0))²/12. The coefficient multiplying the
difference term in the dimensionless transfer is consequently
(1 − εᵣ μᵣ (k d s)²/12)/(μᵣ k d). The other polarization
retains the unsheared coefficient. This splitting creates
spurious mixing in a rotated basis.

At 4 GHz on the 2 mm example, one interval gave normal-incidence
complex reflection error 0.000067842 for s = 0 and 0.85613
for s = 10. The maximum matrix entry discrepancy between the
independent linear transfer and the discrete periodic test was
8.07e−13. The physical answer is independent of s. This is one
possible source of miter error. Oblique, nonperiodic and edge
fields need further checks.

On a user prism grid the solver measures the ratio of tangential
to normal motion for each vertex of each paired face using both
end normals. For 65 slopes from zero through the observed maximum
it evaluates the above normal-incidence transfer for the nominal
layers and their actual interval counts. Compare with zero slope
at the same discretization. Add an alert for a change above 0.01
in absolute reflection. This is a sensitivity test. Actual slopes
can vary within an element and a local field need not be normal.

[Three higher-order trials](results/GRADIENT.md) test the effect
of giving the transverse field a linear dependence on w. Add
λᵢ(1 − 2w)∇w, its curl-free completion ∇[λᵢ w(1 − w)], or
the latter and w(1 − w) times each tangential Whitney function.
All added traces vanish tangentially at both ends. Conforming
copies share coefficients along the vertical edges and side faces.

The gradient removes the excess variance for a normally incident
plane wave. All 50 cases passed the normal test with one interval,
but only 18 passed the combined oblique magnitude and complex
criteria. Four quadratic intervals and eight linear intervals have
the same number of unknowns and passed the same 30 of 50 cases.
Do not infer adequate resolution from the normal check alone.

The [full sharp bicone test](results/GRADIENT_BODY.md) rejected
all three additions for general use. On the fine mesh with
the 2 mm dielectric a gradient reduced the worst in-band error
from 24.36 to 16.41 dB with one interval. Replacing the dielectric
with air during assembly also exposed large errors. On the
intermediate slope 0.4, keeping the same two surfaces with only
air between them gave errors of 6.75 dB for a single regular
interval and 3.64 dB for transmission. Neither solve issued an
alert. A normal job removes such an air boundary before assembly.
This diagnostic isolates the behavior of the discrete equations.

Sampling the projected position of a buried metal ridge is also
[unreliable on its own](results/WEDGE.md). In the 144-sided
explicit transmission model it cut the largest in-band error from
4.519 to 0.20054 dB and the worst weak error from 23.263 to
1.6941 dB. In the 72-sided model the same rule increased those
errors from 0.67968 to 2.5617 dB and from 5.2723 to 18.153 dB.
Changing the near tolerance alone to 0.001 left the latter plain
mesh at 0.67157 and 5.1638 dB. Keep this an experiment.

The [wedge diagnostic](fullwave/regions.py) examines each
material separately on the actual remesh. With its outward face
normals a, b, the cosine of the smaller opening α is −a · b.
The intersection of planar unit offsets lies 1/sin(α/2) from
the corner along the bisector. Warn below 60°, where this ratio
exceeds two. This is a geometric risk criterion even on a drawn
surface without an offset. Both concave and convex edges count.
Skip equal material sheets. At shared edges include each affected
nonmetal material once, so their summed lengths can exceed the
length of unique edges. A longer miter already has its own alert.
[Tests](checks/test_acute.py) check subdivision, junctions and
reversal of one shared interface.

[Seventeen preflight replays](results/EDGE_LAYER.md) preserve
the current counts on the prior models. For example the
144-sided explicit bicone now warns about an 11.4239° edge.
In the medium bicone trial the angle rule also flagged the
ordinary transmission calculation, which was within 0.4542 dB
at standard quality. The warning indicates a shape at risk.
It does not predict the actual error. In the three additional
profiles the six cases with an alert included both runs with
a discrepancy over 1 dB and four within it. All three unflagged
cases were within 1 dB. None of these nine tests had a sample
below the floor or a miss above 3 dB.

#### Metal ridge at the base of a bevel

A flat cap adds triangles to the outer surface. On each of these
prisms the bottom triangle degenerates to a line. In reference
coordinates the determinant must have a simple zero at w = 0.
Test the sign of the remaining affine polynomial at both ends and
all three vertices. A lift with nonzero initial derivative can
produce a curl whose squared norm has divergent integral.

Write hᵢⱼ for a reference Whitney edge form, aᵢⱼ for its tangential
coefficient at w = 1, and bᵢ for the transverse line integral at
vertex i. On the first slab use

~~~text
B = Σ λᵢ bᵢ
E = ∇(w B) + Σ gᵢⱼ(w) (aᵢⱼ − bⱼ + bᵢ) hᵢⱼ
g(w) = w [1 − (1 − w)ᵖ] on edges of collapsed prisms, w elsewhere.
~~~

For regular elements this recovers the ordinary first slab. For
a degenerate base, the curl of the lift is O(w). The gradient
part has zero contraction along the collapsed direction at the
metal and zero curl everywhere. The mapped fields have finite
energy. Share g on both sides of every quadrilateral face,
including the regular neighbor of a collapsed cell. The trace at
the top is unchanged. The circulation of a nodal gradient around
each loop remains zero. The [unit cases](checks/test_collapsed.py)
test the trace, gradient and loss sign. The [cap trials](results/CAPS.md)
on a coarse bicone missed ten samples through the floor despite a
small projected residual. Increasing p to three and using two
depth intervals cut the worst main error on the 72-sided survey
mesh to 0.6532 dB. The effect did not transfer directly to a
finned body. Two trial spacings lost the ridge and three graded
solutions failed the projected residual test. Retrying the four
failed calculations in double precision at a tighter rank tolerance
allowed all four solves. On the rocket the 72,296 unknown case
still triggered a residual warning. It differed by up to 2.6813 dB
in band and 0.7760 dB below against the fine surface control.
Against the survey control the differences reached 4.4148 and
5.6118 dB. Neither is an exact answer. This basis is experimental
and remains outside the user solver.

### Coupled conductor and variable volume

For a PEC in or near an inhomogeneous medium solve for surface J
and volume polarizations v = (p, q) in a common air background.
This is an experimental dense surface and FFT volume method. Remove
the PEC from the volume fill. Reconstruct its closed skin, remesh
and test the reciprocal electric equation. Let C map J to (E, η₀H)
at the volume test points and D = diag(I, −I) in each cell.
Electromagnetic reciprocity gives the volume load on the skin as
S v = j k₀ d³ Cᵀ D v for cell width d. Test both signs against Cartesian
derivatives of the point Green function with `checks.hybrid_link`.

Use a thin QR of the tall matrix M = [Z, h Cᵢ] stacked vertically,
where Cᵢ maps the currents to electric fields at interior points.
Here h is the conductor target edge length. Let K map the augmented
right side b = [B, −h Eᵢ] to its least-squares solution. Eᵢ includes
the incident wave and volume radiation at the fit points. Keep
independent held-out locations to test cancellation. In addition to
monitoring this initial fit, use the stationary bilinear reaction to
restore reciprocity. With A selecting the boundary rows of b, form

```text
u = K b
H b = Aᵀ u + Kᵀ (A b − Z u) .
```

H is symmetric under transpose, since Z is. The least-squares map
satisfies K M = I, so Mᵀ H b = A b. Check this last identity on
each solved excitation. The lower entries of H b are auxiliary
weights for the fit locations. Retain them in the volume feedback and
the receive test. Discarding them breaks reciprocity. The held-out
check uses the fit before introduction of the auxiliary weights.

Denote by T the full augmented volume load, including the lower
rows for volume radiation at the fit locations. For F₀ the incident
fields at the volume points, b₀ the augmented plane-wave load, Gᵥ
the FFT volume propagator and W = D Tᵀ/(j k₀ d³), solve

```text
v = χ ( F₀ + Gᵥ v + W H (b₀ + T v) ) .
```

Use GMRES with the conductor QR reused for every matrix product.
Add the reaction of the augmented receive vectors to the direct
volume radiation. The reaction multiplier is −j k₀/(4π). Require
enough RAM for the dense transfer matrix and the QR factors.
The joint verification pass refines both the PEC mesh and the
Cartesian grid. Volume extrapolation is off by default for this
method. The geometry of the coating and its thickness must be
resolved independently of the linear residual.

At a wall, sample each intercepted cell at tensor Gauss points
outside the metal. Average their plane waves and conductor fields
with the same normalized weights. If all samples miss a sliver,
use a point just outside the closest metal face and report it. Use
the same sources for the interior fit. Cap target spacing on a
touching surface at half the volume cell diagonal. Use the larger
of two and ceil(d/h) samples per axis, with a maximum of four.
Reject thinner under-resolved combinations. The mean depth
indicator 2V/S approaches thickness for a thin slab, but can miss
one small detail attached to a large region.

At a sharp edge the nearest point can belong to several faces.
Selecting one normal can classify a point beside the edge as
inside because it lies in the continuation of a face. Use the
signed normal distance on perpendicular projections and the
Euclidean distance with the solid-angle winding sign otherwise.
Exclude points outside the bounding box from the winding work.
Apply this test both at cell centers and at integration points,
including the metal near a sheet. See `checks.test_hybrid` for
face-order ties, reentrant corners and the separated reciprocal
pair that exposed this issue on the older Windows wheels.

For an exterior volume fraction v, form the laminate on the exterior
part of the cell and multiply its contrast by v. Call this χₑ.
Approximate the exterior as a prism of dimensions 1 × 1 × v along
the local normal n. Integration of the end-face solid angles at
the center gives the normal static depolarization factor
Nₙ = (2/π) atan2(1, v√(2+v²)). The equal transverse factors are
Nₜ = (1−Nₙ)/2. With N = Nₜ I + (Nₙ−Nₜ) nnᵀ, use

```text
χ = [I + χₑ (N/v − I/3)]⁻¹ χₑ .
```

This replaces the cubic self-field by a local slab estimate without
double counting the FFT self term. It is approximate for a curved
or oblique cut and for a cell containing several boundary normals.
Keep the [failed variants and field comparisons](results/HYBRID.md)
in mind when interpreting small residuals.

### Volume polarization with sheets, films and opaque walls

Use the free-space operator and exterior laws for the actual
conductor currents. The volume polarization already represents the
bulk contrast at a film. Only the physical electric jump and its
full sheet load remain. Use J and M with the auxiliary dissipative
load on a finite-impedance wall. Obtain the six rows of C by
evaluating the electric field of (J,M) and of its dual (M,−J).
Use the same signed transpose in T as for the PEC. Check this with
an independent direct quadrature of the dyadic and curl kernels in
`checks.test_sheet_cells`. Apply the interior fit only inside closed
walls. With sheets alone the boundary system is square and there
are no auxiliary test rows.

On cells cut by a sheet, average the reaction and field samples
at an even number of Gauss points per axis. At a coincident sample
split the weight equally over two points displaced along the local
normal by 0.0001 d. At a film on an air boundary sample on the
material side. If no point survives in a partially occupied cell,
try extending the nodes toward the cube corners, retaining the
fill from column integration. Refuse an unresolved sliver. Skip
free sheets when computing bulk laminate normals. Use the metal
normal for the slab correction. These approximations can be poor
near a junction or near a narrow gap.

For a complete, disjoint, zero-ohm scalar sheet at all frequencies,
orient the closed component outward and replace its inner side by
PEC. Remove enclosed components by winding number. If this excludes
all the bulk material, the exterior surface problem is sufficient.
This avoids a singular or ill-conditioned solve behind a perfect
shield. It does not apply to a finite sheet, even at small resistance.

In the presence of a sheet between identical non-air hosts the
volume method refuses a strongly reactive surface law. It also
refuses a sampled material index bound above two. This bound is
the square root of the product of the maximum effective relative
permittivity and permeability matrix norms over all occupied cells.
It can be conservative for separated materials. See [the cut-cell
experiments](results/CELLS.md) for the failure of a residual-only
test and the attempted local correction. These guards are empirical.
They do not bound the remaining discretization error.

## Solving a surface sweep

### Symmetry and illumination

Detect real geometric isometries on the labeled surfaces, including
different diagonals on planar quadrilaterals. Clip a fundamental piece,
remesh it, then reflect or exchange coordinates to rebuild the full
discretization. Verify a signed permutation of the current degrees of
freedom. J transforms as a polar vector and M as an axial vector.
If the two transverse principal moments coincide, use the argument
of the fourth integral moment of (x + jy) to recover candidate planes.
When it vanishes, also try the sixth moment. This resolves mirror
orientations for three- and six-lobed surfaces. The test on the actual
labeled surface is still required. See [the intersecting boxes](results/CHALLENGE.md).
At a junction use the signed half-function map, including traces hidden
from the exterior. A geometry that passes the shape check may lack this
permutation, in which case use the full current basis.

For a real signed lift P, a block can be formed by restriction to its
representative test rows of Z P. Equivalently, when D = Pᵀ P is
diagonal, the block is D⁻¹ Pᵀ Z P. For several commuting reflections
use the sign characters. With the coordinate exchange there is also
a repeated block for two different lifts. Stack their right sides and
solve using the same factors. Integrate one union of physical test
rows for all blocks. For reciprocal equations restore D on both matrix
and right sides before using transpose symmetry. Principal-plane
excitations at roundoff are skipped. Transform receiver and transmitter
polarization frames and the phase when folding equivalent looks.

For a polygonal meridian, reduce oversampled collinear runs before
applying the usual spacing and crease grading. Keep every branch,
pole, corner and change of material. Test both local collinearity
and the deviation of the full chain, bounding each by 256 times
machine epsilon times the profile extent. Require strictly positive
forward progress, at least three segments and at least 1.5 times the
number of target lengths rounded up. Skip this change when resampling
circles explicitly. The [independent trials](results/STRAIGHT.md)
compare the fields to GHOST on both meshes.

The ordinary angular mesh alternates diagonals along the meridian.
It need not preserve a mirror through a ring vertex. Reflecting every
other wedge preserves the face count for even polygon orders but halves
the rotational group. In the [mirror trials](results/STRAIGHT.md) this
increased the fin's worst weak difference from 3.192 to 3.481 dB.
For `mirror_rings=true` connect the four corners to their mean. The
trapezoid is planar and the mean commutes with reflection. Leave the
triangular pole fans alone. The fin's largest weak difference fell to
2.030 dB. The three trials ran for 2.395, 3.237 and 5.979 s with peaks of
292.7, 369.5 and 534.6 MiB on four EPYC 9V74 threads. The extra faces make
this an explicit choice. No cross-channel field is overwritten.

The [public mirror option](results/STRAIGHT.md#accuracy-against-ghost)
was separately run on eight polygonal targets. The largest GHOST
discrepancy was 0.5133 dB through the floor and 2.1173 dB below.
The maximum absolute leakage at a principal-plane null was
1.427 × 10⁻¹⁴ m. Two cases still warned of possible returning surface
waves. The inductive washer also gave an interior cancellation alert.

For each directly solved cyclic cut with scalar constitutive laws,
the possible mirror planes include the rays through polygon corners
and midpoints. Find the nearest such ray using the direction with
the larger transverse projection. Require both look vectors to have
normal components no greater than 2e−12 in magnitude. In each
polarization frame express the unit mirror normal as a two-component
vector u and choose its orthogonal complement v in that frame.
Evaluate the absolute reactions uᵣᵀ F vₜ and vᵣᵀ F uₜ. Both must
vanish. A rotation, a translation of the phase origin or a change of
laboratory polarization frame need not preserve the original VH
magnitude. They preserve this null. Count any direction exceeding
1e−4 of the peak magnitude over the original channels as suspect.
This threshold is the same visibility floor as for the weak-look
refinement alerts. See `python -m unittest checks.test_mirror_check`.
Skip spatial surface laws because cyclic invariance alone does not
establish reflection invariance.

For complete labeled polygon rings with the cyclic signed permutation
use the first block row of the block-circulant matrix. An FFT of the
signed columns gives one small matrix per discrete angular harmonic.
Use inverse transforms of the excitation and forward transforms of the
radiation weights. Test the full residual in each active mode. For
many looks, remove the origin phase and work in a co-rotating spherical
basis. Sample a periodic polar and azimuthal grid using the bandwidth
estimate ceil(z + 5.5 ∛z + 12) with z = 2k₀ times the bounding radius
or transverse radius. The azimuthal harmonics are multiples of the
ring order. Check the interpolated complex field at 17 independent
requested directions spread over polar angle. Require absolute error
below 1e−8 of the sample peak and relative error below 1e−5 with a
1e−4 peak floor. Revert to all directions on failure. This is sampled
validation. Use `angular_interpolation=false` to disable it.

Use SciPy's BLAS for the cyclic residual and interior continuation
as well as the triangular solves. [Worker pool measurements](results/POOL.md)
on four EPYC 9V74 cores show why. For the loaded disk the mixed and
shared libraries took median 12.580 and 6.175 s with 497.1 and 497.5 MiB
peak. All four channels were identical. The largest co-polar change
from the independent circular control was 0.219 dB. A lower minimum
mesh count saves time but made the capacitive disk miss by 1.949 dB
and by 6.313 dB below the floor. Retain the standard mesh target.

For the other surface methods try pivoted QR of a signed sum of all
incident rows. Select actual columns and reconstruct the remainder.
Test every reconstructed column against its full incident vector and
allow relative error at most 2e−10. Fall back if the rank is too high
or the bound is missed. The result tests the excitation, not its
amplification by the inverse. At fixed frequency a fixed bistatic
transmitter needs just two polarized incident fields. In a disk-backed
sweep, repeated batches can reuse stored plane-wave integrals.

#### Discrete rotations on noncircular surfaces

[Same-mesh controls](results/LOBES.md) test a generalization to a
dihedral group. In principal coordinates form z = x + iy in the
transverse plane and integrate zⁿ over the entire surface relative
to its area centroid. On a flat triangle its mean is the complete
homogeneous symmetric polynomial of degree n in the three complex
vertex positions divided by (n+1)(n+2)/2. The generating function
∏(1−zᵢt)⁻¹ gives a three-term recurrence. Nonzero coefficients give
candidate orders and mirror phases arg(∫zⁿ)/n. Check the rotation
and reflection of each block at vertices, edge midpoints and face
centers before cutting a wedge. Reject faces on a cut and require a
bijective action after welding. Average inverse images over the
group to keep points on their symmetry axes and planes.

An electric current transforms as a polar vector and a magnetic one
as an axial vector. Suppose reflection maps generator j to generator
p(j) at shift ℓⱼ with sign sⱼ. Its action from harmonic −m to m is
Pₘ[p(j),j] = sⱼ exp(2πimℓⱼ/n). Test the full pair ZₘPₘ and PₘZ₋ₘ
before sharing a factor. Solve the negative order with
Pₘ* Zₘ⁻¹ Pₘ b₋ₘ and check the residual on Z₋ₘ.

On the threefold metal case at 36 mm, restoring the axis reduced
the full relative rotation error from 6.74e−6 to 9.81e−16.
Even before restoration the paired modal residual was below 1e−12.
A reduced residual alone cannot detect a broken group action.
The test compares currents and radiated fields with direct dense
assembly on the same mesh. Both paths share the elements and
quadrature.

The opt-in `dihedral` surface path accepts a measured generator
displacement up to 1e−8 of the mesh size. It checks half-basis maps
and integrated loads just as in the plane-reflection solver. Before
taking the FFT it independently assembles one rotation of up to 16
evenly spaced representative rows. It requires relative row errors
and relative Frobenius defects of every nontrivial reflected mode
pair no larger than 1e−9. Factor storage then covers at most
⌊n/2⌋+1 modes. Active modes with zero and half-turn indices retain
their own solves. Substitution still uses the original right-hand
sides and checks each original modal residual. The physical row test
samples the isometry and can miss localized assembly errors. The
[public API tests](checks/test_lobes.py) cover tilt, a fixed
transmitter, surface loads, and the transparent companion solve.

On the finer [eightfold loaded example](results/LOBES.md) the
retained LU arrays fell from 92.170 MB for the full system to
11.530 MB after rotation and to 7.206 MB for the paired modes.
Sharing factors does not always reduce elapsed time. For the
twelvefold PEC model the paired path took longer than the cyclic
path even though the LU arrays were smaller. Keep it opt-in.

#### Oblique four-channel holdouts

For an independent monostatic control on a tilted round body, express
the world V/H directions in the local spherical frame. If Q maps
polarization coefficients from the world to that frame and c is
the translation, transform the diagonal GHOST amplitudes with

~~~text
F = exp(2j k r · c) Qᵀ diag(F_VV, F_HH) Q .
~~~

The rotation is real. In the [independent multipole solver](checks/multipoles.py)
one can also illuminate the spheres from a fixed transmitter. Form
just two columns on the right and contract every receive projection
with the same two solutions. The [tests](checks/test_multipoles.py)
compare that extension to the homogeneous spherical series, transpose
the transmit and receive roles on a dissimilar pair, and check the
tilted-frame formula against direct rotation and displacement of two
spheres. See [the held-out targets](checks/blind.py) for the input
shapes, frequency, directions and two resolutions of each control.

The [four-channel holdouts](results/BLIND.md) combine independent
meridian references, a magnetic annulus and tilted multipole tests
for metal, resin and impedance clusters. The reserved trials include
monostatic and fixed-transmitter cuts. Do not adjust solver settings
on these cases. On the finer grid, 3,695 of 3,696 main comparisons
were within 1 dB. All 3,800 comparisons were within 3 dB, with
a maximum of 1.6824 dB for the in-band metal cluster and 2.1333
dB on the weak impedance flare. The metal cluster has up to
40.8388 degrees of weak phase error despite passing the magnitude
target. The independent controls can disagree on other bodies,
especially near sharp cancellation nulls.

### Independent surface cuts

For a fixed system, the reaction at one direction is wᵀ Z⁻¹ b.
The receive weights w and incident columns b each have angular
bandwidth about k₀R plus the transition region of the Bessel
coefficients and polynomial polarization factors. Their product
has a maximum path of 2R from a centered origin. At fixed transmitter
only w varies so the path is R. Use the cyclic bandwidth estimate
with the appropriate path, and round the number of full-period
samples up to a multiple of four. This includes the cardinal axes.
Work in the requested world polarization frame, with the translation
phase removed. For azimuth use the transverse radius times the
maximum absolute cosine of the fixed elevations.

Use the cheaper periodic cut with 13 additional requested angles
off the training grid on each cut. Require at least 28% fewer
independent directions after mirrors. Apply the held-out and
spectral tests described for the volume method below. Keep direct
values on shared grid angles and check points. In a channel exceeding
1e−3 of peak, an unsampled value smaller than the larger of 5e−11
of peak or 1000 times the maximum observed absolute error or spectral
tail triggers a full direct solve. This also applies if the holdout or
tail fails. Each factor is released after its sector, so repeat the
resource check and assembly. No sampled test can rule out every
unseen error. With the [complete controls](results/ANGLES.md)
the largest absolute field change divided by peak was below 1.2e−14.
The test suite also injects a wrong held-out field and a null between
training angles to exercise direct fallback.

### Independent volume cuts

For a monostatic volume sweep, the matrix and material tensors are
fixed in space. Only the incident and receive waves vary with angle.
Choose the cheaper of full-period azimuth or elevation sampling when
it saves at least one fifth of all solves. Estimate the angular bandwidth
from twice the wavenumber times the bounding radius, using the projected
radius for azimuth. Use the same transition margin as in the cyclic case.
Reconstruct after removing the translation phase. The tangent basis
extends continuously beyond the poles for a fixed azimuth.

Keep 13 separate requested directions on each cut and solve them
directly. Reject interpolation for relative error of 0.001 or larger
with denominator floor 1e−4 times peak. Also reject a peak-normalized
error or the sum of the outer three Fourier orders on each side
reaching 2e−6. Keep direct values at check directions. Directly solve
additional directions below 1e−4 of peak in a channel reaching 1e−3
of peak elsewhere on the cut. This limits artificial filling of deep
nulls by interpolation. A whole channel at the numerical noise floor
still needs to be interpreted in meters. On failure
solve every remaining requested direction. Interpolated sweeps use
a linear residual tolerance of 2e−8 instead of 2e−7. Disable this option for a direct
comparison or use verification. See `checks/test_cuts.py` for an
unresolved harmonic, shifted fields on both axes and an anisotropic
grid compared with direct iteration.

For a pure Cartesian solve also test each signed permutation R that
preserves the grid dimensions. Rotate about the grid center c. Build
an integer lookup from cell indices to occupied row numbers. Require
every occupied cell to land on another occupied cell and require
RχRᵀ to match the destination for each of the electric and magnetic
contrasts separately. Compare the maximum entry error against 2e−13
times the larger local maximum. Magnetic vectors transform with
det(R)R so that the determinant signs cancel in the material law.
The curl blocks carry one change of parity. The symmetric cubic
source, transverse projector and scalar Green function are invariant
under this change of coordinates. For a weak solid with a uniform
field correction M per cell, also test n‖RMRᵀ − M‖_F ≤ 2e−13,
where n is the number of active cells. This is the Frobenius norm
of the change in the full rank-three term for one sector. A detail
in the actual surface can break a symmetry of the cell tensors.
Approximate tensor equality is not transitive. Before finding
orbits require the accepted transformations to be closed under
multiplication. If needed, grow a subgroup from the identity,
accepting a generator only when every product it introduces also
passed the cell tests. This covers the composition of the inverse
frame of one image and the forward frame of another.
See [the operator tests](checks/test_grid_symmetry.py).

Use one actual requested frame per set of equivalent directions,
keeping the first frame for the power check. If U maps the incident
polarization coordinates from the representative to the target,
recover the Jones matrix by U F Uᵀ and multiply by
exp(2j k₀ (r − r₀)·c). Compute U from inner products of the two
transformed tangent bases, including at the poles. When at least
four solves would be removed check the most separated pair and
the pair with greatest cross-polarization mixing. These can coincide.
Require error below ten times the linear tolerance relative to the
peak and below 0.001 relative with the usual 1e−4 floor. If a check
fails, solve the remaining directions directly. The aligned periodic
grid includes the principal axes and keeps the check angles off it.
The planning estimate does not assume any savings from this step.

In [six complete sweeps](results/VOLUME_ORBITS.md), symmetry alone
changed the complex amplitude by at most 1.616e−14 of peak. With
sampling enabled as well, the largest change was 2.389e−7 and
the worst weak change was 0.00010082 dB. On a magnetic cube the
combined method solved 13 of 144 directions including checks.
Adding a permeability gradient to the rotated dielectric removed
every nonidentity symmetry. The aligned sampling grid then cost
three extra solves. The same-grid comparisons do not resolve cell
error. The sphere still missed the independent series by up to
0.3215312 dB in co-polarized amplitude.

### Dense and hierarchical direct solvers

Keep the unmodified dense matrix in complex double precision. Use
pivoted LU and solve panels of right sides. The automatic path tries
complex single factors at block size 2048 or greater. Form full residuals
in double precision and correct the solution up to three times. Use
double factors if the single solve fails. Dense disk LU streams panels
of columns and applies prior pivots on entry. The SciPy BLAS and LAPACK
Cython capsules are checked for the expected ABI. The in-memory dense
path also has a SciPy factorization fallback.

The hierarchical variant orders supports along a long axis or by a
spatial tree. Split each diagonal block in two. Each leaf inserts
its complete diagonal and strips for every off-diagonal sibling.
For each strip form batches of signed random linear combinations of
columns of the current residual. After QR project the residual onto
the range, subtract and measure the entire remaining Frobenius norm.
Trim the last batch only if the norm of the omitted coefficients plus
the residual fits the tolerance. Store uncompressible strips densely.
If strips have representations Qᵢ Vᵢ, compress the vertical stack of
Vᵢ and left-multiply the resulting basis by blockdiag(Qᵢ). For a tight
RAM budget combine subsets first with a tighter tolerance. See
`fullwave/hierarchy.py` and `lowrank.py`.

For the in-memory automatic choice, form the effective sector size
Σ nᵢ³ / Σ nᵢ² from the dimensions of the distinct symmetry blocks.
Use axial compression for a combined-field PEC if this is at least
6,000 and the largest sector splits into at least four leaves. Require
the longest coordinate span to be at least four times the second and
invariant under the group. The rule applies to automatic precision
with rank tolerance at most 1e−5. The assembly still checks compatibility
and can integrate all retained rows. Otherwise choose dense when it
fits, with the existing storage-based fallback. The special cyclic
path has priority. A scratch directory and an explicit algorithm
override the automatic in-memory choice.

This cutoff was inferred from a finned body and an asymmetric wedge.
The [dense and axial timings](results/CROSSOVER.md) include a different
mirrored wedge. The rule missed a useful speedup at 4.4 GHz on that
body. The cutoff trades speed and storage for the exact residual
check on smaller dense systems. Revisit it on other machines.

When an axial or reciprocal assembly uses disk and at least eight
leaves, try the same merge as soon as a complete sibling of at least
four strips becomes available. Require at least 4% space savings.
Use the actual live allowance to limit the stack, sketch, range
and lifting products. If the file cap is below forecast, also try
quarter merges at 0.15 times the requested rank tolerance for
siblings at least eight strips wide. No input is discarded on a
failed optional merge. On success, release inputs before storing
the smaller output. The factorization can read an already combined
block without a second compression pass. See the
[physical strip comparison](results/EARLY.md) for the tradeoff.

For the axial and symmetric paths only, a hard disk cap below
forecast can also use part of the estimated RAM ceiling for assembled
blocks. When the next whole array no longer fits on disk, charge it
against the minimum of the three phase allowances and the shortfall
in disk space. Keep that charge until the array is consumed. Do not
attempt an optional early merge on mixed storage. A smaller combined
result might still fit in neither store individually.

An opt-in disk setting, `defer_merges`, skips the optional merges
during axial assembly. This preserves the unmerged strips for a
checked product and allows the relaxed inverse to combine only a
prefix of each strip. It removes one source of approximation from
that product. It also increases temporary file use. See the
[calculation from byte counters](results/FOOTPRINT.md).

For symmetric monostatic reaction without CHIEF, `projection_looks`
permits grouping several physical wave batches. A sector with real
lifts P and D = PᵀP uses PᵀB for reception and D⁻¹PᵀB for normalized
illumination. Store only the former while accumulating batches.
The latter is formed for the nonzero columns, with each threshold
relative to its original full wave batch. Apply the same independent
column selection, inverse and residual checks as for a single batch.
Reconstruct dropped columns in the sector before contracting the
receive vectors and adding the interior and power checks. Split the
directions at whole physical panel boundaries so the wave cache also
works with a smaller group in a later sector. Use the factor memory
counter to reduce the group size as needed. Allow the extra work
arrays for the full operator product before selecting this size.

On the EPYC 9V74 with four workers, the
[4 GHz impedance sweeps](results/SECTORS.md) use packed files and
12-direction physical panels. For the 0.03 inverse, grouping all
181 directions and deferring merges reduced solve time from 51.70
to 15.91 s and reads from 36.955 to 6.130 GB. Total time fell from
138.86 to 91.56 s. Peak RSS grew from 716.4 to 1,071.1 MiB. The
maximum changes through the floor against dense LU on the same
mesh were 0.0005344 and 0.0004414 dB and the weak maxima were
0.005215 and 0.002029 dB. Grouping at full factor accuracy did
little for total time. Both settings default to off.

The optional `correction_cache_gb` keeps decoded blocks of the
operator needed to check the solution. Claim space only after the
projection group has been chosen. Leave room for the largest disk
transfer and a correction on 128 columns. Read the diagonal triangles
first, then packed strips and finally unpacked strips, with the
smallest arrays first in each strip category. Release the disk extent
only after a successful read. The allowance shrinks to fit available
memory. The default is no cache.

On the [same 4 GHz body](results/WARM.md), retaining 0.545 GB
of decoded arrays for the all-directions deferred case brought reads
down to 3.49 GB and solve time to 11.03 s. Peak RSS was 1,574.7 MiB
and the whole run took 80.69 s with the same discrepancies. Combining
the right factors of neighboring strips into larger arrays took 79.51 s
at 1,573.6 MiB, with worst changes of 0.0004253 and 0.002123 dB.
It also slowed two other complete sweeps. Keep individual arrays.
These comparisons measure algebraic changes on a fixed mesh.

At one internal node write A₁₂ = U₁ V₂ and A₂₁ = U₂ V₁. With child
solvers form Yᵢ = Aᵢᵢ⁻¹ Uᵢ, F = V₂ Y₂ and G = V₁ Y₁. Factor I − F G.
For a new right side the exact block correction for these represented
off-diagonals is

```text
wᵢ = Aᵢᵢ⁻¹ bᵢ
p  = (I − F G)⁻¹ (V₂ w₂ − F V₁ w₁)
q  = V₁ w₁ − G p
x₁ = w₁ − Y₁ p                x₂ = w₂ − Y₂ q .
```

For a complex symmetric system V₂ = U₂ᵀ and V₁ = U₁ᵀ.
Use Yᵢᵀ bᵢ = Vᵢ wᵢ to discard both V factors. This option averages
the two near integration orders. Check the diagonal transpose defect.
For high ranks use dense factorization of the affected subtree when
memory permits. Hierarchical precision is distinct from mixed dense
refinement. In single precision the factors represent an approximate
matrix and a projection tests the current residual against independent
uncompressed data. There is no claim of an exact full residual or of
a certified bound on the inverse. The test uses 64 signed bins. Reject
a projected relative residual above max(2e−4, 5 times rank tolerance).
The disk variant processes one sector at a time. Its anonymous file
uses a list of free intervals. Recycle the space for a strip once
its contribution to a combined block is final. If the working limit
would be exceeded, temporarily store pending outer coupling matrices.
Also allow completed leaf LU factors and inverse images to leave RAM.
Keep pivot arrays and small inner systems resident. During substitution,
reload at most one displaced array per BLAS operation and charge the
largest transfer to RAM. In the general join, a Fortran-order left
basis can be overwritten with its inverse image. Account for copies
of incompatible layouts. In the symmetric join form the first inner
product and release its basis before computing the second inverse
image. This bounds the extra tall workspace by the larger child.

An opt-in modification to the symmetric case reduces the work
inside a child application when forming Yᵢ. In the left child the
sources are on the right, so try the more distant left grandchild
first. Reverse the spatial test on the other side. Factor the
incident submatrix B as Q W to the smaller of 2e−6 and one fifth
of the requested block tolerance. Apply that descendant factor to
Q and expand with W. Compute both interface corrections p and q at
full width. If a reduction succeeds, do not reduce its descendants
again in the same substitution. If it fails, descend normally,
trying again on smaller distant submatrices. The limit and the
repeated sector trials are in [RESPONSE](results/RESPONSE.md).

The option `compress_joins` is off by default. The stored factor
sizes do not shrink. Reserve the ordinary solve workspace, one
full rectangular residual, two copies of both low-rank factors
and additional sketch and QR panels before attempting a reduction.
Skip it if this would cause a new transfer to disk. The error is
measured on B before applying the inverse. A poorly conditioned
descendant can amplify it. The direct row checks are still needed.

The separate option `factor_tolerance` keeps the original compressed
operator A until every source in a symmetry sector has been solved.
Use a private set of factors for B. For each off-diagonal strip Q V,
drop trailing rows of V with total Frobenius norm at most half the
factor tolerance times ‖V‖. Always keep at least one row and use the
matching columns of Q. Apply the factor tolerance to subsequent joins
of B. Leave dense near interactions intact in A. With x initially
zero, iterate

~~~text
x ← x + B⁻¹ (b − A x).
~~~

Use double precision for x and the subtraction and complex single
precision for the operator product. Include every row of A. Test the
two-norm of the defect relative to b separately in every column.
After the initial substitution allow up to four corrections. Refuse
if any column fails the larger of 2e−6 and 0.08 times `rank_tolerance`.
Also require the original independently integrated projection. These
checks test different errors. The full product uses compressed
interactions and the projection samples uncompressed interactions.
Neither tests geometry or current basis error.

The memory estimate adds the largest estimated sector in RAM, or an
extra strip read for disk, plus a residual workspace. The allocator
checks actual strip widths, including temporary copies when a shorter
reader overlaps a disk transfer. The [sector trial](results/STATIONARY.md)
compares a reaction correction with explicit current corrections.
The [sweep study](results/DEFECT.md) found speedups in memory at 3
and 4 GHz. With packed disk storage, repeated operator reads could
cost more than the saved factorization work.

[Sharing residual directions](results/RESIDUAL_BASIS.md) at inverse
tolerance 0.03 saved 22 of 256 correction columns for 128 right-hand
sides at 4 GHz. Test the tail of the Gram spectrum against each
column of the scaled residual. Even with this test the full operator
must be reapplied. The eigenbasis used 1,270.9 MiB peak instead of
1,186.8 MiB and was slower on both passes. Worst weak sector
changes were 0.000875 and 0.001144 dB respectively. Skipping small
individual residuals saved no columns. An additional minimum-residual
fit added an operator product. Retain all columns during correction.

[Subspace trials](results/THINNER.md) compared sorting by row
energy with rotations from the eigenvectors of VVᴴ on the 4 GHz
loaded sector. For factor tolerance 0.03, first assigning 4% of the
squared truncation budget to the tail and diagonalizing the rest
reduced the summed width from 1,551 to 1,122. Factor bytes fell only
from 279.90 to 270.27 MB. Leading rotation took 9.695 s median,
with 1,185.0 MiB peak and 0.001685 dB worst weak change, Linux EPYC
9V74, four threads. The unrotated prefix ranged from 8.393 to
20.439 s at 1,187.4 MiB and 0.0011436 dB worst weak change. The
larger runs need stable timing evidence to justify retaining private
rotated strips until the inverse consumes them.

For a [paired comparison](results/REPEATED.md), run one process per
trio and use all six execution orders. Both candidates won on elapsed
and CPU time in only two trios. Median paired wall time increased
1.43% with sorting and 16.29% with leading rotation. Keep the
ordinary prefix. The initial timing gains did not survive alternation.

If the shortened inverse needs a contiguous leading part of a block,
read only that prefix. The last partial group of a packed prefix
keeps its original scale. Keep the current write order and measure
the required width at factor time. In [14 replays](results/PREFIX.md)
this reduced the 24-bit, 0.03 factor reads from 577.264 to 536.152 MB
without changing any error measurement. The median work time ratio
of 1.007 is too small to establish a speedup. Changing the write order
and precomputing the width reduced those reads to 230.361 MB but
increased measured time. The residual still read 1,222.286 MB.

The sparse row permutations use signed lifts. Dense complex products
inside the hierarchy use SciPy's BLAS, with strides checked before
calling its Cython entry points. This avoids switching between the two
thread pools when NumPy and SciPy link different BLAS libraries.
Inputs can be submatrices of a larger array. Pass their actual leading
dimensions to GEMM. Copy unsupported strides and use ordinary Python
array multiplication if the BLAS signature is unavailable. Divide large
products along both output axes to allow stop checks. See
[the alternating-library experiment](results/COMPACT.md).

Use the smaller of the RAM limits sampled before and after surface
meshing. Hold it fixed through factor and solve workspace calculations,
selection of an in-memory or disk factor, and the final preflight.
Do not expand a running calculation into memory freed by other
programs during the remesh. A lower reading can reduce the budget.
Check disk free space independently. A dry run can report both
shortages in one response. The resource checks and geometry warnings
are emitted before assembling the first matrix block.

Reserve the persistent sweep before that calculation, including
for a single frequency. `forecast.sweep_bytes` counts the complex
output, change fields and dB changes, with additional estimates for
working direction frames, comparisons and per-frequency metadata.
These are allowances, not bounds on Python object sizes. Subtract
this reserve from the limit used by the hierarchy and add it once
to the reported per-grid estimate. The outer guard rejects a sweep
requiring over one third of the initial ceiling by itself. Surface
and volume plans use the same accounting. For the full plan,
`forecast.plan_summary` sums the solve times and reports the two
separate maxima for RAM and scratch. An air-only grid has output
storage even though no current solve is needed. Older archived plans
predate this allowance. See `checks.test_preflight` and the
[replay of changing memory ceilings](results/BUDGET.md).

The area screen counts 3.45 times interface area divided by the
square of the bulk step. It refuses estimates over 450,000 before
building the full mesh. In [the physical coating study](results/LAYER_CAPACITY.md)
the screen at 10 GHz gave 1,402,207. Meshing one sector of the
support gave a count of 2,040,588 after replication and before
extra faces at the ridges. This second estimate was 1.413% and
1.277% below the actual capped counts at 3 and 4 GHz. At 10 GHz
the model projects 49.141 GB for active work at the selected
leaf size, dropping to 13.154 GB for the smallest leaf tested.
A forecast with a small resident set does not prove feasibility.
The total predicted disk use at the selected size exceeds 317 GB,
and the four-thread forecast exceeds the time target even at a
coarser spacing. See the study for the procedure and caveats.

The forecast assumes estimated ranks. With a local scratch directory,
the planner checks the active strip, range-finding and solve workspaces
separately before considering displacement. It reports the unmodified
resident estimate if this would exceed the budget. RAM and file limits
are also checked as ranks become known. The cap on solver arrays cannot
bound process overhead, BLAS temporaries or the operating system file
cache. Read [the controlled cap experiment](results/FACTORS.md) for
column errors and both kinds of memory measurements.

Estimate remaining surface time after meshing. Charge integration for
the physical rows shared across symmetry sectors, using a partial
reduction for reciprocal operators. Count each distinct Green function
here. Dense factor work includes a cubic term per sector. Estimate
hierarchical compression and factorization by the sum of squared sector
sizes with a logarithmically growing coefficient. Charge a solve and
radiation term for each active direction and polarization. Allow extra
time for disk transfers and requested near-pair refinement. See
[the replay on measured jobs](results/FORECAST.md) and the coefficients
in `fullwave/forecast.py`. The calibration is specific to this CPU, the
observed numerical ranks and the four-thread BLAS configuration. It
cannot guarantee an end time on another machine.

For standard monostatic PEC with automatic precision, magnetic
testing, the default rank tolerance, no disk and a longest span at
least four times the second, apply a [measured time correction](results/ESTIMATES.md).
Let n be the sum of cubes of the sector dimensions divided by their
sum of squares. Multiply the baseline wall time by
`clip(c (n/6000)^p, 0.45, 1)` before charging any optional checks.
The in-memory dense fit uses c = 0.79, p = −0.18. Axial uses
c = 0.61, p = −0.37. Use the unmodified estimate for other
factorizations. The algorithm selector still uses the measured
size crossover, independent of the time fit.

### Separated physical row approximation

The optional axial and symmetric layouts align every sector to common
physical leaf boundaries. Group separated sibling source intervals on
each side if the axial gap exceeds 2.5 wavelengths. Choose pivot rows by
an interpolative decomposition of scaled sample columns. Check unseen
columns and up to 24 complete test rows per leaf. Unacceptable
interpolants trigger direct evaluation of the nearest group, then a
retry farther away. Reduce the accepted compact kernel through the
signed lifts before multiplying by the interpolant. Orthogonalize the
left factors for strip merging. A common physical basis can have more
directions than a single parity needs. For an orthonormal factor Q and
projected coefficients B, the Frobenius error in Q(B − UV) equals that
in B − UV. Try range compression on B at 0.40 times the specified
tolerance, measuring the full remaining norm. Keep QU and V when
compression succeeds. Otherwise retain the original representation or
compress the full strip. See [the projection experiment](results/FOLD.md).
The residual projection uses the
directly integrated rows, including the lower half in symmetric mode.
This still samples the residual and can miss localized errors. A
nonelongated reciprocal solve can use just the symmetric layout without
row interpolation.

When a group fails or starts too close, a single sibling can still
span many wavelengths. With at least four leaves and 32,000 physical
columns, keep the nearest quarter for direct evaluation and check
interpolation of the rest. Increase the direct portion to half and
then three quarters on failure. Require the same 2.5-wavelength
separation of the retained portion. Skip trials whose extra pivot,
projection and expansion arrays would exceed the available assembly
budget. Reduce the near portion, project the far rows through the
symmetry maps and expand them in panels. Compress the combined block
with the ordinary strip method. Include the direct control rows from
both parts in the residual check. [The strip experiment](results/SPLIT.md)
gives pilot counts, per-block errors and a fixed-mesh field comparison.

#### Short coordinates for partially separated strips

[Panel trials](results/PANELS.md) measured the effect of repeated
support across worker boundaries. Changing the order of points
within a leaf, tiling the source columns or assigning them to
separate workers can reduce the number of triangle pairs integrated.
This does not consistently reduce time. The largest improvement
from altering the representation came from avoiding expansion
of a previously interpolated part of the strip.

Write one strip as [N, L R], omitting the column permutation
when the far part comes first. N is a direct calculation. The
rows of R are the projected samples of the separated columns.
Compute C with C C* = R R* + δ I in complex double precision.
A direct QR of Rᵀ gives an alternative exact factorization with
zero shift. Seek a low-rank representation of [N, L C], then
replace the right far coordinates V by (V C⁻¹) R using an ordinary
transposed triangular solve. In exact arithmetic C⁻¹ R has operator
norm at most one and cannot magnify the compression residual.
A different basis may change the retained rank and the cost of
later solves.

One loaded 10 GHz block with 1,844 rows, 14,726 direct columns
and 44,074 distant columns took 20.820 s for full expansion and
compression and 5.612 s for the Gram method. Measured relative
errors were 9.181e−6 and 9.142e−6, with ranks 1,109 and 1,114.
These values use four threads on the Linux EPYC 9V74 with a
5,057.8 MiB process peak including the direct control. Each
candidate was reconstructed and checked in double precision.

In `fullwave.coordinates`, guard the memory to hold both near
data and the shorter search. Add a positive shift scaled by
trace(R R*) and subtract the added δ‖L‖² from the squared norm
of the input. For the error estimate, include the leakage from
forming L C in working precision, the residual of the triangular
solve and a rounding allowance for the lift. Test the restored
far part with a fresh signed projection in double precision.
Neither check bounds the field error. Do not modify
the independent physical test sketch until acceptance. Revert
to expansion if a check fails, the workspace is too small or
the compression would keep too many columns. See
[the tests](checks/test_coordinates.py).

The [complete sweeps](results/COORDINATES.md) did not reproduce
the single-panel speed advantage reliably. At 4 GHz on the loaded
skin the ordinary run and repeat bracketed both shorter searches.
On the 6 GHz metal target shortening with ordinary row partitions
took 815.24 s against 815.98 s. Changing the partition as well
took 860.65 s. The corresponding tests on the 6 GHz loaded skin
took 1673.20 and 2024.88 s. Even the unchanged search took
2041.79 or 1651.10 s depending on the run and partition.
The table gives the machine, four-worker load, RSS and every
error measure. The largest same-mesh weak change at 6 GHz was
0.005046 dB. Keep the current partitions and expansion rule.
These comparisons do not test physical accuracy.

### Processor dispatch

For standard and survey orders, a well-separated triangle pair uses the
same nine Green-function samples on all processors. Fine uses 36.
The six-point rule precomputes source quadrature positions for the group.
On x64 the portable
routine evaluates two abscissae together with SSE2. Check CPUID and the
operating system's saved register state before entering a routine built
for AVX2 with FMA or AVX-512F with FMA. For passive propagation the wider
routine carries four or eight source triangles through the same moment
calculation in parallel. Any group containing a close pair returns to
the portable code. For complex k, write Im(k)R = n log 2 + u with n
the nearest integer to Im(k)R/log 2. Form the exponential as a power
of two times the Taylor series in u through degree 13. Return zero
for Im(k)R below −708. Apply the complex factor −(1+jkR)/R² to
the wave in the gradient. Keep the scalar routines for tests.
Compare the [real](results/WIDE.md), [paired absorbing](results/MATERIAL_KERNEL.md),
[wide absorbing](results/DAMPED.md) and [fine](results/SIX.md) strip experiments.
The [x64 emulation tests](results/PORTABLE.md) exercise the packaged ELF
library with and without AVX2 on the same inputs. They include the
static-free material integrator at a separation of 1e−5 in the
panel test, as well as a complete metal solve and electric and
magnetic volume products.

The signed symmetry map has at most one output for each input index.
For small batches use the sparse row map directly. With at least
16 rows and 128 active entries, pack the sign into the high bit of
the validated source index. If outputs are clustered in the sampled
source order, gather each orbit in ascending source order. Unroll
sums of four and eight signed terms. For other orderings, stream the
active source entries and scatter to the shorter result row. Both
parts of a complex value fit in one baseline SSE2 register. The
[layout comparison](results/PROJECTIONS.md) includes the slower
intermediate variant and checks every projected entry.

#### Projecting several symmetry sectors from a single panel

The [combined trials](results/COMBINED.md) time end-to-end sweeps
and retain a run with each major change disabled. Treat small
differences in elapsed time cautiously. Even the unchanged
factorization varied between runs. Use the same process for the
[selector](results/SELECTION.md), [row window](results/WINDOWS_MAPS.md),
[sector](results/ORBITS.md) and [paired current](results/TWINS.md)
measurements. These isolate the work that changed.

For a large physical submatrix keep a column-compressed copy
of the immutable RWG map. Retain the latest source restriction
while the test rows advance. For a short test slice, sort the
selected half functions by triangle and local index. Write the
four CSR starts of every active face, repeating the starts for
magnetic currents when present. The integration kernel visits
only those faces. A cache key is a copy of the indices. Reusing
the Python array and modifying its contents must invalidate a hit.

For a single-precision axial factor, let Z be the double-precision
physical slab, P the sparse signed column lift, g the signed row
multiplier including any reciprocal weight, and i the physical
representative of reduced row a. The stored entry is

~~~text
A[a,b] = round_single( g[a] sum_{j in support P[:,b]} P[j,b] Z[i,j] ).
~~~

Keep increasing physical column order within this sum. One native
call handles all real signed lifts. Each physical row has a unique
destination within a lift. Check the disjoint destinations, strides,
dimensions, signed coefficients and index bounds before writing.
Keep the independent witness rows in double precision before the
single precision conversion. For small matrices and double
factors, keep the original separate reduction. See the
[processor checks](results/PORTABLE.md).

A reciprocal wall with identical complete electric and magnetic
maps has an additional symmetry. Away from panels supporting local
terms its normalized two-current kernel has blocks [T K] and
[K −T]. Thus a retained electric test row gives a magnetic one
by swapping its electric and magnetic source columns and negating
the latter output. Integrate any missing partner columns. Never
copy a row that shares a source triangle. Require matched material
kernels, no CFIE contribution and no adaptive near tally. Apply
this reduction only if at least a fifth of all physical entries
are saved after the extra columns are charged. Otherwise integrate
all test rows. Region operators and incomplete maps cannot take
this shortcut.

### Interpreting checks

#### A second local indicator

In [round-body calibration](results/CALIBRATION.md), keep all
pointwise flags and use changes at nearby angles to flag a visible
null. Stay on the same channel, frequency and azimuth or elevation
cut. Use

~~~text
R = half the diagonal length of the original input bounding box
δ = 1 / (m (1 + k₀ R)) radians,   m = 2 for monostatic and 1 for bistatic
E(i) = max over samples j within δ of i  |Ffine(j) − Fcoarse(j)|
~~~

Use cyclic distances in azimuth. The additional flag requires
E(i) > (1 − 10^(−3/20)) |Ffine(i)| and a return within 80 dB of
the fine peak on either grid. This asks whether a perturbation the
size of the local mesh change could move the fine return down by
3 dB. The radius estimates the angle for one radian of phase change
from the target edge including an allowance for rotation of the
polarization vectors. It does not model the actual surface error.

In `fullwave/neighbors.py` sort the possibly irregular angles and
extend azimuth by shifted copies. For each range of w samples use
two windows of size 2^floor(log₂ w), one at each end. Maxima from
successive doublings give an exact range maximum, including for
duplicates. Work is O(L log L) for L directions with O(L) memory.
The solver uses the original coordinate axes for this comparison.
The grid review recovers these masks from the saved fine field and
complex mesh change. Inspect the absolute change in a mathematical
null even when neither field clears the visibility threshold.

The [aircraft replay](results/WARNINGS.md) shows the limitation.
Both grids share the same source tessellation. Even after testing
nearby samples, the resin aircraft at 7 GHz showed a 31.1059 dB
weak discrepancy without a local flag. The individual warning tests
do not replace comparison against an independent model.

#### Sensitivity to displacement near a lobe

For an incident and outgoing ray, the change of propagation
phase under a displacement of length d is at most 2 k d. This
bounds neither the current perturbation nor a change of RCS.
A translation changes only the phase, but relative displacement
of two scattering centers can destroy a null. Examine each grid
separately. Let P be the maximum of 2 k d for the measured
surface displacement and the mesher's two-way phase for sag on a
ring, capped at one. For the same channel find the largest
amplitude B within 2π times the angular window above. Denote the
amplitude at the current look by A. Mark a visible look if

~~~text
P (B − A) > (1 − 10^(−3/20)) A.
~~~

This test vanishes for a constant magnitude and for zero motion.
It can miss uncertainty in the CAD model. It treats ring curvature
as possible even on an intentional polygon. Neither the sampled
maximum nor the window models multiple scattering. Score the
flag on both direct fields and compare its union with the
existing grid flags. In [the retrospective aircraft test](results/MOTION.md)
on PRIME AA before the paged run, this union caught all 51
in-band and 25 weak discrepancies over 3 dB. The earlier angular
test missed 25 and 4 respectively. The cost was 1,317 local
warnings on 5,177 accurate in-band returns, up from 172. This
tradeoff and the other candidates are recorded before the
paged, finned assembly and oblique trials.

The [10.25 GHz resin aircraft run](results/PRIME_AUDIT.md)
finished with 39,606 and 69,282 currents, using disk for reciprocal
factors. In the fixed-rule replay, the original angular tests missed
eight of ten in-band and one of two weak errors over 3 dB. With
the separate geometry indicator, one in-band error remained quiet.
At 6.5° azimuth and 0° elevation, VV was high by 4.4203 dB against
the published calculation. The union flagged 18 of the 593
in-band samples accurate to 1 dB. There is no independent claim
of truth for the computational reference. Against the measurement,
72 in-band samples differed by over 3 dB.

#### Interior tests and field changes

On a closed body, the exterior equivalent currents continued into its
excluded volume should cancel the incident field. Sample this identity
away from the surface, using only the current trace seen from air and
including the magnetic current where present. This is an interior
diagnostic. These check points never constrain the solution. Check
monostatic cross-polar reciprocity separately. A small residual, small
interior field or reciprocal answer can still be inaccurate. In
particular, a consistently biased shape can pass all three tests.

Holding the [same interior probes](results/TIPS.md) fixed while
grading an ogive shows the limits of this check. The worst co-polar
change against GHOST through the floor fell from 3.2145 to 0.5126 dB
with a longer graded zone. The peak inside changed only from 0.01725
to 0.01597 of the incident amplitude. Increasing the magnetic share to
one half gave a worst discrepancy of 7.0648 dB. On the cone, fitting
separate interior rows decreased the interior peak to 0.00434 but
left the weak maximum over 10 dB. Local grading brought the weak
maximum below 1 dB with a larger interior field. The full three-dimensional
meshes here follow the polygonal input around each ring. GHOST follows
the circular meridian.

A verification run computes the same requested angles on a finer
mesh, stores every signed magnitude change in dB, and reports the
complex peak-normalized change. The live test conservatively includes
a direction if either field reaches 0.01 of the fine peak. Comparable
truth tables instead classify by the reference alone. Weak changes are
retained even below the warning threshold. At a mathematical null,
the dB ratio is undefined. Prefer the absolute leakage in meters.
Neither two-grid agreement nor a small global complex error guarantees
a relative error for any particular null.

For complex fields also test
`|F₁ − F₂| / max(|F₁|, |F₂|, 10⁻¹⁵ peak)` at each sample.
Compare to `1 − 10^(−L/20)` where L = 1 dB through the main
floor and 3 dB below. A pure change in magnitude at the limit
gives exactly this ratio. A pure change in phase φ gives
`2 |sin(φ/2)|` for nonzero values above the numerical floor.
Use the local test even if the peak-normalized difference is
small. The warning includes new failures down to −80 dB. Record
all cases, including deeper ones, in the archive. The first
128 indices per flag use the flattened angular grid and the
polarization index. `fullwave.review` writes all rows by physical
coordinate. For an identically zero control use the test peak
to set the numerical floor and interpret absolute differences.

For the 4 GHz axial result on the finned body, the global
difference was 0.001416 of the fine peak. Four extra main and six
extra weak samples exceeded the local limit while passing the
magnitude check. The largest of those phase differences was
37.499°. See [the script and replay](results/COHERENCE.md).
On a requested surface verification, check actual resolution before
the second solve. For triangle t of area Aₜ and longest side ℓₜ,
report (Σ Aₜ ℓₜ² / Σ Aₜ)¹ᐟ². Tiny triangles at a rim have less
influence than they would on the unweighted mean. A new quadrature
rule alone cannot establish spatial convergence. Flag an identical
ordered triangle and label stream, no increase in panel or current
count, or no reduction in the requested or area-weighted edge length.
The ordering check uses a digest. An equivalent mesh with a different
order can therefore miss this identity check. The other comparisons
are independent of order. A graded mesh can improve a local feature
while triggering this conservative global warning. See the [scale,
spacing floor and phase regressions](checks/test_review.py).

#### Agreement before publication

Given a distinct control file with the same axes, units and physical
conventions, compare the magnitude of the actual output, after any
volume extrapolation, in every channel. The rules match the external
comparison in `fullwave.review`. In a first pass compute the peak of
the control over angles and polarizations separately at each frequency.
If a frequency vanishes, use the test peak there or one meter when
both vanish. In a second pass subtract clipped logarithms, with a
minimum amplitude of 10⁻¹⁵ times this peak. Reject any ratio outside
±3 dB, and reject a frequency with more than one in a hundred of the
samples at or above 1% of the control peak outside ±1 dB. There is no
weak-look exception for the first test. Store counts, worst locations
and maximum absolute complex errors on success. A pure phase error
can pass. The weak-look test can reject two physically negligible
signals on opposite sides of numerical noise. See
[agreement cases](checks/test_agreement.py).

### Polarization and power

For the first solved direction d retain currents for both transverse
excitations. Reconstruct them as a sum of lifted symmetry sectors.
For the cyclic solver the excitation transformation was an inverse
FFT, so recover currents with the forward FFT and signed permutations.
For CHIEF also retain the two corrected solutions by applying the
lifted update described below. A volume solve retains the two
polarizations and, where applicable, the associated wall currents.
Reevaluate the forward field at −d in the **transmit** basis. This
avoids an azimuthal sign reversal in H, even at the poles.

Write A for the forward complex amplitude matrix and F(s) for the
scattering matrix at s. Extinction, scattering and absorption are
Hermitian cross-section forms on incident Jones vectors.

```text
X = 2πj (A − Aᴴ) / k
S = ∫ F(s)ᴴ F(s) dΩ
B = X − S
```

The sign follows exp(+jωt). For a unit complex vector v the apparent
absorbed cross section is vᴴBv. Test all polarizations using the
extreme eigenvalues of B. The lossless test uses the largest absolute
eigenvalue. Passivity uses only the magnitude of a negative minimum.
Normalize both by max(‖X‖₂, ‖S‖₂). The solver warns above 1%. This is a
diagnostic threshold, with no direct conversion to a backscatter error.

Use Gauss–Legendre nodes in sin(elevation) and 2m+2 periodic azimuths
for order m. Set a to half the bounding box diagonal times k. Test
m = max(7, ceil(a + 2.6 a^(1/3) + 2)) and repeat with at least three
extra nodes and 15% higher order. A relative change of the integrated
matrix above 1e−4 raises a warning. The [power comparison](results/POWER.md)
uses another public bistatic solve, a rotated grid and four scalar
power measurements to recover both forms independently.

### Interior constraints with reciprocal factors

Optionally append the three Cartesian components of the total interior
electric field at each of a separate set of points (CHIEF). If Z is the
reciprocal matrix and the additional field is Cx + u, minimize

```text
||Zx - b||² + h² ||Cx + u||²
```

Here h is the nominal panel edge in meters. This compensates for the
length unit in the flux-tested equations. Put X = Z⁻¹ b and U = Z⁻¹ Cᵀ.
Changing variables to the boundary defect gives the small system

```text
G = Uᵀ conj(U)                   Y = Z⁻¹ conj(U)
(G + I / h²) a = C X + u         x = X - Y a
```

Because Z is transpose symmetric, CY should equal G. Check that
identity, solve the positive system by Cholesky and compute the
boundary change from √(aᴴGa). There is no need to retain X or Y for
the entire problem. For each lift P and D = PᵀP, form the columns
Uᵢ = (PᵀZP)⁻¹(CP)ᵀ and Yᵢ = (PᵀZP)⁻¹ D conj(Uᵢ). Accumulate
Uᵢᵀ D conj(Uᵢ) and project Yᵢ on all receivers and probes, then release
it. Retain the requested look directions even if the geometry admits
reflections. Fit points need not have reflected partners. This
correction still requires a numerical inverse of Z. A singular factor
or excessive projected residual causes a refusal. Use combined-field
testing when close to an ill-conditioned pole. See `checks/test_chief.py`
for independent rectangular QR tests and `checks/resonance.py` for
the discrete pole sweep. Flag a held-out discrepancy above 0.15
of incidence before the fit, a magnitude correction over 1 dB through
the 40 dB floor, or over 3 dB between 40 and 80 dB below the peak.
See [the finned body comparison](results/CHIEF.md). A small fitted
interior field did not prevent some misses at both ends of the cut.

### Optional frequency interpolation

Use this mode on combined-field PEC or eligible scalar material
boundaries. Order the requested frequencies within bands satisfying
2π n R Δf/c ≤ 2.4 with bounding radius R and an upper bound n on the
refractive index or bound wave factor. Use at most 512 consecutive
frequencies and skip bands of fewer than
28. Fit barycentric polynomials at the 11 requested frequencies nearest
Chebyshev extrema. Remove the translation phase of the bounding-box
center before fitting. Up to ten separate solves near intervening
midpoints check the complete complex grid. Also drop two interior fit
nodes and compare the reduced-order prediction at every remaining
frequency. The high-order prediction must match direct checks within
the user tolerance and the independent order within twice the tolerance.
Use a denominator floor of 1e−4 times the largest sampled magnitude.
Reject badly conditioned node sets. Keep all directly solved values.
Do a full direct frequency sweep within a band if a checked mesh
changes, a direct solution raises a numerical warning or a test fails. Unseen sharp resonances
are still possible. A full sweep with this option omitted is the
comparison of record. See `checks/test_frequency.py` for analytic phase,
fallback, ordering and complete bistatic field tests.

For non-PEC cases, read each table before selecting frequencies.
Cache those values for the sweep. Partition at each interior table
knot so that every interpolated material law is either constant or
linear within a band. Check passivity, impedance range, positive real
bulk parameters and table coverage even at skipped samples. For each
bulk medium compute

```
n = max √|ε μ|
L = min (−Im ε / Re ε − Im μ / Re μ)
```

Take extrema over all requested frequencies and materials, include
air in n and cap L at one. For a scalar sheet or impedance in air
use L = min 2 Re z/(1 + |z|²) with z in units of η₀. This is a
sampling heuristic. Bound relative slope S by the maximum of
f_high |Δv|/(Δf min Re v) over the intersecting linear segments of
each table column pair v. For a candidate band starting at f₀,
also require

```
Δf / f₀ ≤ min(0.2, 4 L, 0.1 / S).
```

Omit the slope term for constant properties. [Sphere spectra](results/POLES.md)
compare this loss rule with alternatives. Keep a direct frequency
sweep on high bulk index (above three), identical media, near-air
contrast, very small bandwidth, zero loss, a mixture of sheet or
opaque load and bulk regions, |Im z| > Re z or a nearly matched
wall. Use direct frequencies for a volume or spatial law. No sampled
test excludes an unseen pole. The material rules and their exceptions
are in `fullwave/band_laws.py`, `checks/test_material_bands.py` and
`checks/long_material.py`.

Use the highest requested frequency in each eligible band for the
mesh size, rim search and circular resolution. All Green functions,
boundary equations, material laws, angle and residual checks
still use the requested frequency. Reuse the resulting surface mesh
across the band. Do this even on direct fallback so that the mesh
does not jump with the angular or frequency check outcome. Set
`band_mesh` explicitly to use the same convention in a direct
reference sweep. The order of angles and frequencies in the file
is unchanged. Different meshes with an equal number of unknowns are
no longer accepted for interpolation based on that equality alone.

In the general surface solver, allow angular interpolation inside
an eligible band while retaining the off-grid and isolated-null
checks. Require both the largest held-out error and the angular
Fourier tail divided by the sampled peak to stay below a further
limit of `0.05 × 10⁻⁴ × frequency_tolerance`. This leaves room for
amplification by the barycentric weights at the denominator floor.
Retry an unsuccessful angular test with a new direct angular solve.
The frequency tests still run on the whole requested output grid.
This numerical safeguard is heuristic. See [all direct and reduced
sweeps](results/SPECTRUM.md) for fitting, checking and failure cases.

The [material band tests](results/MATERIAL_SWEEPS.md) score every
frequency, even those never directly solved by the interpolator.
Each piecewise tabulated law used 38 direct solves out of 97 and
kept the knot in the solve set. The maximum changes through the
floor on those two grids were below 10⁻¹¹ dB. The lossless and
strongly reactive cases fell back to all 32 frequencies. The
reactive sphere illustrates the danger of a magnitude-only check.
Against the exact series its peak-normalized complex error reached
0.1659 at the resolution tested, despite a worst power error of
only 0.171 dB. This discrepancy remains with direct frequencies.
The two nonspherical examples have a same-mesh control only.

Decide separately whether the discretization is unusually coarse.
Compute the survey bulk edge limit on the actual area and material
wavelength, with the same circular strip correction when applicable.
A custom target exceeding it generates a resolution alert even for
an accepted band, including its interpolated samples. This input
alert alone does not disable interpolation. A coarse thin-wall alert
can also pass through a band if all directly evaluated samples have the
identical geometry warning and the same nonempty wall record. Copy the
diagnostic to each interpolated frequency. A changed or absent wall
record, any additional numerical warning or a failed field comparison
requires the remaining direct solves. Resolution alerts still block
a strict run if present on the returned grid. A quiet run cannot
certify spatial accuracy.
In [two selected cuts](results/BAND_DETAIL.md), overriding the minimum
resolution to 110 gave errors over 13 dB at the two suspect directions,
despite residuals below 1e−13 and a first-direction lossless violation
below 0.5%. Comparing complex amplitudes in a second solve found all
of the co-polar misses exceeding 3 dB on those cuts. The magnitude
test alone missed some. Both tests can miss a shared bias.

### Reusing frequency-dependent matrices

The dense [operator trials](results/OPERATOR.md) compare storing
samples of fZ, reusing a previous LU with residual correction, and
interpolating the field. Multiplication by frequency removes the
explicit inverse frequency from the charge term. It does not remove
dispersion, resonances, or the oscillatory part of the kernel.
Reintegrate selected rows, and check their action on solved currents.
The sample can miss a localized error. Even with that shortcut,
storing six operator samples cost more memory than interpolating
fields on all the narrow bands tested. On the displaced box the
joint method used 162.5 MiB and 8.472 s, compared with 96.4 MiB
and 10.205 s for fields alone. Both changed every above-floor
sample by less than 1e−8 dB relative to fresh solves. On the wider
sphere band a fresh solve won. Both sphere controls have much larger
spatial errors against series. See the linked tables for hardware,
measured peaks, weak looks and commands.

Keep the field schedule optional. The joint method couples the
training and checking calculations through a shared matrix
approximation. The small gains here do not justify that risk or
its storage in the public solver. A previous LU was helpful on the
film but lost time on both spheres, even with a small iteration cap.

### Timing the factorization

Group the time between successive changes of operation in each
hierarchical factor. Charge a dense fallback with all nodes in its
subtree and count each low-rank join once. Files can be read or
written in any stage, so the transfer time only measures work between
operations. For example, a read while combining strips is part of
the combine time. A large dense block or a high-rank join near
the root can dominate even when the node count is nearly complete.
The per-sector timer excludes the outer solver's preparation of
the right-hand sides and checks after substitution.

Before a range projection and again before updating the residual,
check the cancellation callback. For a basis of k columns acting on
h rows, split a long strip into panels of at most max(1, ⌊640·10⁶/(hk)⌋)
columns. Accumulate the residual norm over the whole strip. Use the
same tiled product routine for forming the negative Woodbury product
as for other large products. A separate operation limit of about 320
million complex multiply-adds applies there and to the rectangular
updates in substitution. [The cancellation measurements](results/CANCEL.md)
compare both panel settings with the original iteration.

### Storage precision for off-diagonal work files

The [storage experiment](results/PACKING.md) compares fixed-point
groups with binary32 on the entire largest survey sector of a metal
target, including its diagonal. Use a separate scale M equal to the
maximum absolute component of each group of 32 real values, taken in
physical memory order. Encode sign and value in three bytes as the
nearest integer to (2²³−1)x/M. A group with M = 0 maps to zero.
Decode with the same scale using a double intermediate. This costs
100 bytes per group including the scale, with padding at the end.

The norm of each group is at least M. For normal values the relative
2-norm error is therefore at most
√32 / (2(2²³−1)) × (1 + 2⁻²⁴) + 2⁻²⁴, apart from double roundoff.
Accumulate the squared error of the actual float reconstruction in
double for every chunk and reject ratios above 4.1e−7 in norm or
nonfinite input. This is a local check. Matrix conditioning,
recompression, multiple writes and cancellation in the observed field
can amplify the errors. The comparison omits all other sectors.

The optional [AVX2 conversion path](results/CODEC.md) checks
operating system and processor features at the ordinary kernel
dispatch. Quantize ties away from zero. Transfer four signed
components at a time, reading or writing exactly twelve payload
bytes. Scalar code covers the final partial group and every group
on baseline x64. The vector path changes summation order for the
diagnostic norm. Decoded values and packed bytes matched the
earlier library on the comparison inputs.

### Compression of individual physical strips

In the [profile and paired searches](results/STRIPS.md) store the
rectangles before any rank reduction. Compare the approximation to
every entry in double precision. On the selected direct PEC strips,
using the eigenvectors of the full Gram matrix reduced storage from
50.91 to 36.56 MB but took 56.7764 CPU seconds against 26.1878.
On the impedance strips the change was 85.45 to 78.12 MB and
24.5592 to 99.2029 CPU seconds. Estimating the range on a signed
sketch and checking it on the full rectangle took 14.9309 and
19.6719 CPU seconds, with little storage gain. The row interpolation
trial declined every one of these direct rectangles yet appeared
faster than the method it called on fallback. The run-to-run spread
makes a complete field replay important.

A basis returned by successive projections need not be orthogonal
between batches, particularly in single precision. The largest
normalized Gram discrepancy in the direct PEC tests was 0.4157.
The solver measures the remainder on the full rectangle as it works.
The tail energy of a right factor is a cost heuristic for an
approximate inverse only. Check the resulting defect against the
original operator. Do not treat the energy heuristic as a residual
bound for the solution.

In a [single-worker replay](results/STRIP_STABILITY.md), factoring
the final basis again, projecting twice against prior blocks, and
combining the latter with a local spectral rotation all reduced
the measured orthogonality defect. On the direct impedance strips
two passes reduced it from 0.02294 to 3.138e−7. The largest relative
error of a shortened product stayed at 0.014768, storage stayed at
85.447 MB and CPU time grew from 5.0688 to 5.6717 s. The leading
directions responsible for the retained energy were much better
conditioned than the last few columns. Keep the original projection
and full operator check.

### Row interpolation in the recompression step

Separate two approximations. Axial assembly can skip physical pair
integrals after sampled checks. Recompression already has all the
matrix entries of a stack of right factors. For a wide stack A of
height h from 192 to 4096, with at least 8h columns, try a row
interpolant if the sketch, QR factors and check panels fit. The sketch
width s is the smallest integer cap from 1.25h, 1280 and 38400/√h,
rounded down. Preserve about s/4 columns at each end in separate
buckets. Mix the rest with random signs and a fresh permutation of the
remaining buckets per run. This keeps neighboring high-leverage columns
from repeatedly colliding. Use the transpose throughout the row
selection, without conjugating the outgoing phases.

For sketch S = Ω Aᵀ compute SP = QR by pivoted QR in double.
Try the smallest rank k whose trailing rows in R have Frobenius norm
below 0.62 (1−k/s) times the local relative tolerance times ‖R‖.
Require k ≤ 3s/4 and the original rank and storage limits. Form

```text
T = P [I, R₁₁⁻¹ R₁₂]ᵀ    T = U B
A ≈ U (B A[J,:])          J = first k pivots
```

Normalize T by Householder QR before measuring the residual, so that
subsequent merges see an orthonormal local basis. Reject large
coefficients. Verify all columns of the stack in panels after
normalization. A failed check leaves the stack intact and runs the
original range finder. This local Frobenius check omits errors in
earlier strip factors and later products. The independent current
check still applies.

[Stack trials](results/STACKS.md) include double recomputation after
lifting through the earlier left factors. Ordinary one-pass hashing
missed the tolerance near the diagonal by two orders of magnitude.
The protected method saved time on three blocks. On the hardest case,
the cap rejected the trial and therefore added work. Increasing it
consumed about as much CPU as the original range finder. Retain the
bounded trial. These are kernel results on two meshes of one shape.

[Real projections](results/REAL_RANGE.md) use a common real basis
for the real and imaginary columns. A row phase can help if a
wavefront travels approximately along the longest axis. On the
3 GHz sector the plane-wave version reduced projection CPU time
from 4.052 to 2.240 seconds. Both root ranks grew from 288 to
384 and factor storage grew from 146.73 to 172.62 MB. Its median
total CPU advantage at 3 GHz reversed at 2 GHz. Using the phase
of a sampled complex second moment did not produce a consistent
advantage either. Retain complex arithmetic through the factorization.

A [further attempt using contiguous column bands](results/BANDS.md)
reuses each basis found at the far end for all closer columns. The
right factor is block triangular. With a final singular value
decomposition near the diagonal, the 6 GHz example took 4.26 CPU
seconds against 13.26 and retained rank 937 against 846. It therefore
increases storage and later factorization work. A [follow-up through
the next join](results/CHAIN.md) uses physical off-diagonal strips
and scaled identity diagonal blocks. At 6 GHz using the band method
on the nearest quarter and the parent cut the total time from
18.15 to 11.67 s. The parent rank rose from 802 to 854 and peak
memory from 2,025 to 2,612 MiB. The largest relative solution error
on 181 columns was below 8e−8 in both cases. At 4 GHz the parent
rank rose more sharply, from 517 to 601. These artificial diagonals
do not reproduce the physical condition number or the cost of
applying real child factors. Keep this trial out of the default path.

On a [physical replay](results/TREES.md) at 4 GHz the first
three-band methods changed only the top block. The largest join,
of rank 1,283, occurred deeper in the hierarchy. The SVD run
increased factor storage from 627.53 to 643.22 MB. The largest
relative residual over all 128 columns was 1.30e−6 or less against
all rows of the frozen strips. These row products include the strip
compression error in the operator itself. Compare the separate
projected and unprojected residuals to see the distinction.

[A product profile](results/PRODUCT_TILES.md) on the same loaded
sector attributes 56.2% of the CPU time in factorization and
substitution to the explicit matrix product wrappers. The 713
logical multiplies include subtractions on panels of different
leading dimensions. The largest single products in this trial
form the two 1,283 by 1,283 interface matrices across reductions
of length 4,738 and 4,716. The top of the tree instead has rank
503 with reductions of length 9,454 and 9,302. Test tile choices
at both shapes. Changing the reduction order can affect a weak
reaction even when the residual remains small.

In this sector, tiling with the 384-entry reduction target
saved 18.51% of process time relative to the mean of the two
ordinary runs, themselves 12.06% apart. The largest weak response
change was 0.000498 dB. Guarded reflection of nominally symmetric
products checked all 12 affected joins within 8.17e−7 but changed
the weak response by a similar amount. Keep the unmodified
default pending repetitions at representative product shapes
and measurements on a whole sweep.

### Nested elimination on the same physical sector

Use an independent approximate factor to solve for all columns.
Pass two signed random bucket maps down the tree, adding each
sibling contribution to the interaction with the rest of the tree.
On the resulting exterior rows select a subset s that spans their
action and interpolate the remaining rows c by a matrix Z. Reserve
the second map to test the approximation. In the bilinear reaction
use an ordinary transpose. Apply the same row subtraction to the
columns. With B = A_cs − Z A_ss factor

    D = A_cc − Z A_sc − B Zᵀ
    Y = D⁻¹ B
    S = A_ss − Bᵀ Y.

Reduce the RHS by r = b_c − Z b_s and g = b_s − Yᵀ r. Send the
Schur complement S, selected physical indices and g to the parent.
Given its solution u recover x_c = D⁻¹r − Y u and x_s = u − Zᵀ x_c.
The approximation consists of dropping residual exterior interactions
of c. Correct the solution against the original strips, including all
discarded rows.

In [the 4 GHz trials](results/NESTED.md) the partial-pivot version
diverged. Even the complex pivoted QR at tolerance 0.01 missed the
required residual. The real Gram method at 0.002 kept 234.85 MB
of factors against 627.53 MB for the ordinary factor. Its maximum
error in weak sector contributions was 0.00162 dB or less. It took
28.82 CPU s compared with 21.68 CPU s for truncating existing strip
factors, and required more peak working memory. This excludes the
common assembly and is insufficient to justify switching methods.
The trial stays in `checks`.

### Lossless storage of reciprocal diagonal blocks

The reciprocal assembly path compares a diagonal block with its
transpose, checks a relative tolerance and averages both orders.
The file writer then requires exact equality across the diagonal.
Write n(n+1)/2 complex numbers per n by n block in column order.
Reflect the stored triangle without conjugation while restoring a
full Fortran-order leaf. The storage layout itself requires no
change of factorization.
If the file is full, charge the ordinary square matrix to RAM.
See [the loaded sweep](results/PACKING.md) with and without this
layout, both alone and combined with off-diagonal quantization.
The whole sweep can have slightly different roundoff under a fixed
disk cap because a different set of arrays is retained in memory.

### Symmetric diagonal factorization

On a transpose-symmetric leaf of at least 1536 unknowns try a
packed block LDLᵀ factor if the additional workspace fits. Keep
the full input until the checks pass. For a leading 256 by 256
block D, upper rectangle C and trailing block B, compute

```text
T = D⁻¹ C                   S = B − Cᵀ T
[ D    C ]   [ I  0 ] [ D  0 ] [ I  T ]
[ Cᵀ   B ] = [ Tᵀ I ] [ 0  S ] [ 0  I ]
```

The last panel can be shorter. Factor D with partial pivoting,
then update only the stored upper panels of S. Apply forward
substitution, diagonal solves and backward substitution without
conjugation. Save all D factors and T rectangles in one array
that can move to the same work file as an ordinary LU factor.
This reduces the permanent factor size. Peak memory can rise
when constructing a leaf.

For more than one propagation medium, reorder by decreasing
absolute diagonal within each group of four panels. Use double
precision in factoring D and solving for T before casting back.
When a pivot fails, its local diagonal ratio is no larger than
eight machine epsilons, or a coupling multiplier exceeds 12 in
magnitude, abandon the trial. Otherwise solve for two known
independent test columns. Check residual and solution error
against the untouched input. In single precision reject above
5e−6 or 2e−3, respectively. In double reject above 1e−11 or
1e−7. On failure use an ordinary partial-pivoted LU of the
entire leaf. The separate projected residual for the complete
current solution still applies. See [the comparisons](results/LEAVES.md)
for cases which failed, memory use, and the effect of changing
the order or precision. The two-column check can miss the largest
residual over a bigger set. The natural-order layer experiment passed
it at four threads and reached 5.8e−6 on an independent right-hand
side. Local ordering with mixed arithmetic reduced that maximum to
2.33e−6 at a cost in setup time.

### What the interior probes can miss

[The direct frequency study](results/PROBES.md) spans a discrete
cavity pole of a metal sphere. It also uses the same band for an
impedance, a solid dielectric and a physical coating. Even where
both the linear residual and the field magnitude look acceptable,
the interior diagnostic can identify a spurious solution.
Conversely, in the separate impedance minimum sweep, the small
mesh missed the complex field by as much as 38.88% despite an
interior field below a tenth of the incident amplitude. A material
or mesh warning matters even if the probe passes. Compare phase and
amplitude with an independent reference.

### Sensitivity to the control mesh

[The 1.5 GHz fin study](results/EDGES.md) replaces the common fine
mesh with a denser control. Errors in the deep HH minima at 246° and
294° now count through the floor. Both exceeded 4 dB for the
standard mesh. Changing the integration order alone barely affected
them. Blindly decreasing the target edge length was unreliable as
well. An alternative is to trace inward normal rays on the input
mesh to find opposed thin walls. Reduce the local target along
their sharp edges. Take the minimum of this size field, the
exterior clearance bound and the original size field. The best
of these trials used 0.16 wavelengths in the bulk and at most
42% of that length on the selected rims. This result is specific
to a training case. Even the two control meshes disagreed by
1.358 dB at the worst point.

The `fin_refine` test looks inward from the centroids
of air-facing closed panels for an opposing face at most 1.4
target lengths away. Apply the same angular filter as for a gap
and require the dot product of the two outward normals to be
below −0.8. Include both the source and hit panels. Select their
crease lines with dihedral changes above 24°. Use the lesser of
the other size limits and 0.42 h + 0.45 d, where d is distance to
that line set. This is a discrete search within a cone. A matching
pair is an indication of a thin wall. It can miss small features
between samples. An exterior gap uses separate outward tests.

For a wall in air without rim refinement, also screen general
triangular meshes with a target longer than 0.16 of the sizing
wavelength. Flag a crease when the sampled opposing wall is closer
than one target length. The check leaves an explicit coarse mesh
unchanged. It includes opaque metal, bare metal and the closed part
of an attached sheet model. It does not apply to penetrable layers
or to rotational meshes. The [two-platform controls](results/RELEASE.md)
show why the warning matters. On the same mesh the impedance tests
agreed to better than 0.001 dB. The changes below the floor when
compared with a finer mesh exceeded 11 dB.

[The follow-up trials](results/FINS.md) compare reduced bulk
spacing, refinement of entire thin panels and local rim sizing.
Reducing the entire face size at 3 GHz cost more currents and gave
an 8.686 dB discrepancy below the floor. Refining just the rims
kept every difference within 2.458 dB in that run. The broader
search was needed at 4 GHz to select the same face area fraction
as at 3 GHz. Four weak samples still missed by over 3 dB even
with a peak interior field below 0.081. These are comparisons to
a finer mesh of the same input, with the same modeling assumptions.

Use the rule automatically for standard bare PEC on the general
triangular path when all three mesh sizes are automatic. A request
for verification preserves the first inward search radius for the
second grid. Otherwise a change in bulk spacing could remove the
extra resolution next to a wall on the finer grid. The general rule
does not apply to the special rotational mesh.

[Independent meridian and rectangular plate tests](results/RIMS.md)
show why this is a heuristic. On the held-out spool and skirt, the
largest in-band change against GHOST decreased. On the channel the
error rose from 0.454 to 0.510 dB. The largest change on the
development fin was 0.709 dB above the floor, 2.476 dB below it.
The automatic rotational mesh missed two weak samples by over 3 dB.
The continuous and faceted shapes are slightly different.

## Independent reference for a ring with a central hole

For the [blind tests](results/BLIND.md), GHOST's magnetic annulus
control refused a closed loop away from the axis. Keep the hole and
use two additional frequency-domain solvers. In one, expand the field
in rings of electric and magnetic dipoles on either side and fit the
tangential boundary conditions. In the other, Fourier transform the
Müller trace equation in azimuth, subtract singular terms analytically
and integrate the remaining weak singularities on a graded meridian.
Use independent radiation integrals. The two solvers share plane-wave
coefficients, frames and phase translation. See the [equations,
series checks and sensitivity tables](results/ANNULUS.md).

The fine spherical tests have worst co-polar series differences of
5.63e−9 dB for dipoles and 1.73e−6 dB for traces. On the ring the
dipole fit was unstable. Adding sources near an edge could move the
far field by over 30 dB. Use the trace solution for comparison.
The last two trace results differ by up to 0.002063 dB in band
and 0.000285 dB below the floor. This measures numerical sensitivity
of the control. The 3-D mesh also facets the azimuthal direction.

## Independent aircraft holdouts

The [UT Austin PRIME trials](results/PRIME.md) use metal with open
or closed ducts and a resin body. The raw and corrected orientation
results are separate. In the supplied INP meshes the nose points
along negative x. Rotate by 180° about z to use the published look
axis. Use the frequencies and dimensions of the small models and
the tabulated equivalent RCS for the additional scaled measurements.
The three bodies at 5.12 GHz, 7 GHz and the high band all missed
the 3 dB target somewhere above the floor on a single default grid.
Six of these nine runs had no solver alert. For IVC at 7 GHz the
error against the published computation reached 8.471 dB in HH at
56.5°. The largest discrepancy below the floor was 32.186 dB for
the resin body at 7 GHz. Results against the measurements can be
worse. The UT computation itself differed by 21.795 dB at one
sample against a second physical model of IVC at 5.12 GHz. The
laboratory comparisons include possible physical and calibration
differences as well as numerical error. Raw unthresholded controls,
each look over 3 dB and exact repeat commands are linked in the
report. None of these aircraft was used to fit a discretization rule.

[Two-grid checks on the same aircraft](results/PRIME_AUDIT.md)
distinguish noticing a problem somewhere on a run from identifying
each affected direction. At 7 GHz for the resin body, the computed
co-polar fine-grid linear system residual was below 1e-5. Only two
of the co-polar samples triggered the local tests. Against the
reference computation, five of the six misses over 3 dB through
the floor were quiet. Both weak misses were quiet, including one
at 31.106 dB. On the open duct at the high band, fourteen of
seventeen misses through the floor were quiet. The second grid
uses the same input geometry. At 5.12 GHz, changing the supplied
tessellation from AA to AB reduced the fine-grid worst through-floor
resin discrepancy from 3.391 to 1.163 dB. This also changed the
solver mesh. The comparison alone cannot separate these effects.

[Repeat with fixed triangle connectivity](results/AIRFRAME.md).
Change the surface used in the final normal-offset fit from AA to
CC. At 7 GHz the IVB resin case retains 21,294 unknowns. Its worst
error through the cutoff falls from 4.0836 to 1.7731 dB. At 36.5°
the weak HH miss drops from 32.18645 to 24.81054 dB. Starting over
from CC with automatic remeshing leaves 15.3344 dB at that angle.
The open-duct IVC model at 10.24 GHz went from 18 misses above
3 dB in the top 40 dB to five with a refit and zero on CC. On
the closed-duct PEC model at 7 GHz the same procedures increased
the worst in-band error from 5.6706 to 12.3881 and 16.1205 dB.
Geometry changes clearly matter even without a new triangulation.
The finer source alone cannot guarantee the field error. Check
both the transfer of the shape to the solver mesh and the
resolution of the induced currents.
