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

The remesher marks rims, sharp dihedrals and block seams before refinement.
It splits long edges, collapses independent short edges subject to a link
and orientation test, improves triangle quality by diagonal swaps, then
relaxes points and projects them to the input skin or its sharp lines.
A bounding volume hierarchy accelerates projections. Directional checks
reduce jumps across thin sections. A large angle deficit protects a cone
tip and reduces target spacing nearby. Projection and the symmetry check
are sampled numerical safeguards. They do not establish a Hausdorff bound.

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

The supplied assembly example is scaled uniformly from its 60-unit span
to a length of 100 inches. There is no independently known exact field
for that rocket. Score agreement separately from absolute accuracy.
Use the unscaled supplied reference bodies for comparisons with Mie
and GHOST. The first sweep included light development activity and the
first cross-compile on the same host. Use the suite in isolation for
timing replication.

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
| Discontinuous elements | Driving the jump below 1e−4 with a broken half-function penalty took a condition number above a million compared with 35.2 for exact connectivity. Keep conforming fluxes, repair the geometry first. This was only a penalty trial, not a full nonmatching DG method. |
| Near integration | At a gap of 0.02 base lengths the tensor rule of order 5 missed by 0.479 in relative Frobenius norm. Graded testing with analytic source moments missed by 0.000105, dropping to 0.00000106 at order 8. The same tensor rule at unit separation missed by only 2.76e−8. Switch by separation and electrical size. |
| FE with boundary integral | Radial condensation at ε = 12 missed by 15.6 dB with 12 cells and 0.13 dB with 192 cells. This is a useful independent check. A conforming 3-D volume mesh would be needed to generalize it. |
| Frequency shortcuts | For the dielectric trial, even a cubic spline at every fourth point missed by 15.97 dB. Testing midpoints exposed this failure. Use separate solves for requested frequencies. A nearby factor did precondition the small test, with 24 to 80 GMRES iterations total over eight incident waves. |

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
the measured resident sets before judging actual memory use. No full
nonmatching discontinuous Galerkin, hierarchical butterfly, multilevel
multipole or 3-D finite-element code is implied by the prototype rows.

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
field. The homogeneous surface equation here assumes positive real
parts, passive loss and isotropic bulk parameters. For close-to-air
material, subtraction of equivalent currents can magnify relative
errors. The shortest material wavelength controls the common mesh.

At each geometric edge represent its incident panels as directed links
between region names. Build the fundamental cycles of a spanning forest.
They give a basis of the nullspace of the signed incidence matrix. Thus
every regional current has zero net edge flux. Remove PEC links for the
magnetic basis. An independently specified sheet on a material interface
splits the electric link at a conductor node, giving J₊ and J₋, and
Δ = J₊ − J₋. A resistive film keeps one M. With R M = z Δ add z L/2
on Δ and −L/(2z) on M. These are the remaining half jumps. A perfect
film drops that magnetic link and the resistive terms, keeping the two
independent electric traces. A free sheet in air uses the simpler
jump-current equation above.

For actual shells the layer list runs from PEC outward. Form a common
least-squares miter v from the covered face equations n·v = 1 at each
vertex. Move the vertex to x + d v for cumulative depth d. Reject a
fold, a long miter beyond the chosen limit or a self-intersection.
On a uniformly coated body the noncyclic mesher transports v by
barycentric interpolation from the original metal mesh. A common fit
prevents unrelated chord errors from closing a thin layer. For differing
stacks split the vertical riser at the union of interface heights of
its two neighbors and split its endpoints at all incident heights.
Create a panel only for two different media. A miter is a geometric
choice. A physically rounded tip should be drawn with its actual
interfaces if this construction changes the part appreciably.

The code paths are in `fullwave/boundary.py`, `regions.py`, `screens.py`,
`assembly.py` and `native/fields.c`. Use `python -m unittest
checks.test_boundary checks.test_regions checks.test_stacks
checks.test_screens checks.test_dual checks.test_joint_symmetry` for
small sign, basis, loading, interface and geometry controls.
