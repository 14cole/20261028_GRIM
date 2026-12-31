# Numerical methods and solver limits

GHOST uses boundary integral equations for 2-D cross sections and bodies of revolution. The following conventions apply when interpreting complex fields, certifying a mesh, or passing a result to Assembly. For run settings see [Running 2D solves](RUN_PROFILES.md) and [BoR computation and controls](BOR_PERFORMANCE.md).

## 2D transmission

A single dielectric body uses an exterior `D + i*k0*S` potential and an
interior single-layer potential. The exterior field projection includes both
terms. With `W = -normal_derivative(D)`, the exterior matrix blocks are
`K + M/2 + i*k0*S` and `W - i*k0*(K' - M/2)`. This removes the fictitious
Neumann resonances of the former exterior double-layer-only representation.

Closed Robin contours, including standalone PEC and IBC bodies in both
polarizations, and closed continuous regional PEC/transmission contours use side-oriented
`S + gamma*D` regional potentials (`S - gamma*D` in bounded regions, see below), including the corresponding trace jumps,
hypersingular flux terms, and exterior field projection. Dense and compressed
coefficient queries implement the same equations.

For a partial coating, the exterior contour closes through the junctions between its bare, coated and core boundaries. The exterior uses a combined potential with continuous double-layer density through each junction and separate single-layer endpoints. The bounded regions on the other side of open interfaces retain a single-layer representation. Bounded regions with holes formed by open arcs can still have representation resonances.

Along a closed PEC or impedance contour, a change of impedance flag changes the boundary law at a shared mesh node. TM nodes touching a PEC element carry the Dirichlet condition. The mesher can grade panels toward the transition and toward corners. Open chains and boundaries differing in type, materials or region keep their own nodes.

Toward a graded corner, open end or impedance transition, each panel is a fifth as long as its outer neighbor, down to 0.1 micrometers. The number of added panels follows the exponent of the field there. On a tapered impedance three panels share each fifth, because the law is sampled once per panel. Three cases halve the panels instead: a sheet that ends on a dielectric interface, a conductor where two media meet, such as the end of a layer (also at a jump of the impedance there), and bodies of revolution. The automatic mode grades its P2 and P3 elements by the same rule with one more element at each graded end. At the end of a layer it takes fifths too, down to an eighth of the smallest panel that halving leaves. Smaller ones raise the condition number, with strongly magnetic layers up to the limit of the quality gate. It clusters elements toward slight outward bends and toward the corners and junctions of dielectric interfaces where this rule adds nothing, such as the ends of a plate much thinner than the elements. `studies/corner_grading` holds the measurements.

The automatic mode compares quadratic with cubic elements on the same panels. Where they differ too much, it makes all panels smaller and refines some sides further: those whose cubic part is largest, together 60 % of the sum, and every side within 0.1 % of the last of them. Mirror images on a symmetric body therefore get the same panels. Before, rounding decided which of them was refined, so the result depended on the solver by up to 3e-5 of the peak.

From 512 panels of the usual density on, this first mesh has a quarter or an eighth of them. A smaller body keeps them all, also with panel counts of its own: a coarser mesh saves no time there, and its error can hide a small feature. If the quadratic or cubic solve of a small body fails, for example at the limit of the condition number, the pair of linear meshes is solved instead. Bodies with a tapered impedance and thin layers keep linear elements.

The difference of two runs shows the error of small features. A metal panel of 180 x 64 mm has a gap filled with a dielectric (relative permittivity 3.1-0.09j) in its upper side, and the same panel without the gap is subtracted. The largest error of this difference at angles within 20 dB of its peak, against a fine cubic mesh, was in HH:

| Gap | Frequency | Peak of the difference below the panel's | Linear pair | Quadratic and cubic |
|---|---|---|---|---|
| 1 x 22 mm | 1 GHz | 90 dB | 20.4 dB | 0.6 dB |
| 0.5 x 10 mm | 3 GHz | 91 dB | 9.2 dB | 0.1 dB |
| 3 x 22 mm | 1 GHz | 71 dB | 5.2 dB | 0.1 dB |
| 0.5 x 5 mm | 10 GHz | 81 dB | 4.0 dB | 0.3 dB |
| 1 x 22 mm | 3 GHz | 79 dB | 3.2 dB | 0.02 dB |

In VV the linear pair was off by at most 0.34 dB and the new one by 0.01 dB. Grooves of 1 to 5 mm in a round metal cylinder agree with their exact series, the plain cylinder subtracted, within 0.06 dB down to 80 dB below the cylinder (`tests/test_twod_small_bodies.py`). An effect still further below the body, such as that of the filling alone in HH, needs more than two separate runs can give.

A panel of 512 or more panels of the usual density starts from a coarser mesh. With the gap and without it, its other sides then get different meshes, and the errors of the two runs no longer cancel. A difference about 80 dB or more below the body can then be several dB off. A fixed mesh, the usual choice of the window, avoids that: it keeps every drawn point and divides the pieces between them by the panels per wavelength. With local material sizing only the materials on its own two sides set the panels of a segment, so a filling does not change the mesh elsewhere. With global sizing the shorter waves in the filling change it everywhere. Measured as above, at every 10 degrees:

| Panel | Gap | Frequency | Polarization | Peak of the difference below the panel's | Automatic | Fixed, P3, local sizing | Fixed, P3, global sizing |
|---|---|---|---|---|---|---|---|
| 400 x 60 mm | 1 x 8 mm | 3 GHz | HH | 86 dB | 0.03 dB | 0.08 dB | 0.14 dB |
| 180 x 64 mm | 1 x 22 mm | 1 GHz | HH | 90 dB | 0.5 dB | 0.3 dB | 2.9 dB |
| 620 x 95 mm | 0.5 x 10 mm | 2.97 GHz | HH | 102 dB | 3.9 dB | 0.4 dB | 0.6 dB |
| 1115 x 152 mm | 0.5 x 1 mm | 3.02 GHz | HH | 107 dB | 7.5 dB | 0.5 dB | 1.5 dB |
| 1115 x 152 mm | 0.5 x 1 mm | 3.02 GHz | VV | 82 dB | 4.0 dB | 0.01 dB | 0.03 dB |
| 620 x 95 mm | 0.1 x 4 mm | 3 GHz | HH | 130 dB | 14 dB | 2.8 dB | 11 dB |

Between these angles the error can be larger: in Automatic it is 8.1 dB at 175 degrees in the VV case. With local sizing, linear elements were off by up to 3.1 dB in the first five cases and quadratic ones by up to 1.0 dB. The groove series above agrees with the fixed cubic mesh within 0.12 % in HH and 0.03 % in VV. In 49 runs of the example drawings from 0.3 to 10 GHz its field was within 0.42 % of the peak of a mesh twice as fine. A panel of 1115 mm took 25 s and 1.7 GB for one frequency at 10 GHz, and 4 s and 0.3 GB in Automatic. With 10 panels per wavelength it took 7 s and 0.6 GB, and the differences of the table were within 1.3 dB, apart from the last one.

Regional assembly evaluates the boundary operators S, K', D and W for each wavenumber and scatters them into a dense matrix or a compressed tile. Kernel-table and far-field quadrature handle well-separated panels. Self, touching and close pairs use separate integration. An unresolved integral can refuse the solve even when the mesh was supplied explicitly.

### Separated panel integration

Each native tile uses its closest eligible pair and largest electrical
panel length to select one rule. This preserves all polynomial and W
order floors, including at least nine points for P2 and P3 W terms.
Unequal axis rules and unavailable native kernels use NumPy.

On supported x86-64 CPUs, the native kernel uses AVX for degree-12
interpolation tables and five through eight Gauss nodes. Four real lanes
evaluate the Green function and radial derivative. The polynomial and
quadrature sums retain their original order. Other cases use scalar
evaluation. The build disables floating-point contraction. Define
`GHOST_NO_AVX` at compile time to test the scalar path on an AVX machine.

The independent check in `scripts/check_twod_far_quadrature.py` scales S
and P1 W errors by the maximum reference block magnitude. It scales the
two normal derivative errors by the integral of the radial derivative
magnitude to handle cancellation. The sampled cases test the separation
boundaries, real and lossy media and P1 through P3 bases. This is a
regression check on quadrature. Mesh convergence still requires refinement.

### Experimental direct evaluation of separated dielectric flux terms

Set `GHOST_2D_DIRECT_FLUX=1` to try a different evaluation of the
hypersingular operator W on disjoint supports. The default is off. On
fine meshes the four tangential derivative terms in the weak Maue form
can nearly cancel. The resulting rounding noise can inflate numerical
rank even for two distant bodies.

Integration by parts over two complete continuous, piecewise linear
hats cancels the endpoint terms. For separated hats the integrand can
then use the radial Hessian of G directly. With r the separation,
a and b the projections of the two normals onto the separation direction,
the kernel is `-k² G a b + (G′/r) (n_obs · n_src - 2 a b)`. The native
kernel reuses the Green function and radial derivative in the same
quadrature pass. Without a compatible native kernel the SciPy path
computes these terms separately and may be slower.

The mesh must consist of closed, consistently oriented TYPE 3 P1 loops
with continuous material flags and complete source masks. For longest
panel h the experiment requires positive real wavenumber part, nonpositive
imaginary part, `0 < |k| h <= 0.05`, and attenuation below the cutoff
across the bounding box. Node pairs must be at least
`max(24, far_ratio + 2) h` apart, with a 1e-12 m floor on h for this
distance test. Selecting each node pair once across both supports keeps
all four panel contributions in the same formulation even for compact
matrix queries. The original weak treatment handles other pairs,
including singular pairs. The same switch applies to dense and compressed
assembly. It changes no compression tolerance or validation threshold.

The assembly tile boundaries and graded quadrature rules are independent
of the switch. Mixed tiles may use extra workspace for four complex
moments and a selection mask. The electrical panel limit corresponds to
about 126 panels per wavelength for a uniform mesh and real wavenumber.
The main observed benefit is removing roundoff that inflates the rank of
well-separated lists on exceptionally fine meshes. Many eligible meshes
show little speed change. Field discrepancies can increase or decrease.
Compare against same-mesh dense LU and the default method on a new
geometry. A sampled backward error leaves untested rows.

### Mixed sheet and PEC systems

On disjoint, consistently oriented closed PEC loops, both CPU backends use
the same combined potential for P1. In compressed assembly a query scatters
the primary kernel and the signed PEC source contribution into one rectangle
in the requested node order. The sparse sheet mass also carries the
orientation-independent trace jump. TE endpoint constraints are imposed
last. Both monostatic and bistatic field projection include the second
potential. The forecast reports protection for each backend.

The monostatic fallback for open contours or higher orders retains the
single-potential formulation where supported. TE contour checks still
apply. Mixed bistatic runs require P1. Compressed bistatic runs additionally
require the closed, consistently oriented conductor layout above.

### Impedance sheets and solid dielectric bodies in 2D

For disjoint closed TYPE 3 solids and TYPE 1 electric sheets in air, each
solid carries an exterior combined potential (D + ikS) and one independent
interior single layer. Each sheet contributes S in TM or D in TE. All
exterior sources interact. Each solid uses its own interior operator, even
if several disconnected solids share the same material flag. Transmission
matches the total field and the normal derivative divided by permeability
(TM) or permittivity (TE). The sheet impedance enters through its weak mass.

At a sheet endpoint on a dielectric vertex the dielectric density stays
continuous around the loop. The two sheet lips meet the same interior
magnetic trace, so the TE magnetic jump is zero there. The TM longitudinal
current runs parallel to the junction and remains unconstrained. The sheet
and solid keep distinct basis functions. Coincident endpoints use the
touching-panel quadrature. The solver assumes no additional line source or
electrode at the junction.

There is one exterior unknown per mesh node and an extra interior unknown
per dielectric node. Trace equations and their incident loads are divided
by half the incident support length. Single-layer trial densities are
expressed in units of the air wavenumber. Both CPU paths use these same
normalized equations, including the far-field conversion back to physical
densities. Both backends assemble bounded rectangular queries. For matching
observer and source rules, the exterior S, K-prime, D and Maue W operators
share one quadrature traversal per query. The interior S and K-prime
operators share a separate traversal on each solid. The quadrature order
floor for W still applies. Unequal rules use independent operator calls.

The dense solver groups the trace and derivative tests at each physical
node in its row ordering. For adjacent TE and TM solves with the same
assembly key, the solver reuses the original coefficient buffer after TE.
It rescales the interior derivative rows of each body from 1/eps to 1/mu
and recomputes the affected sheet rows and columns. Each polarization
gets its own factorization. Compressed solves assemble their own tiles.

For the compressed solver the interior coordinates duplicate only body
nodes. The two backends share coefficient code, so agreement on a fixed
mesh checks compression. Independent cylindrical modes and mesh refinement
check the formulation.

#### Checking a sheet contact in TE

At a perpendicular card endpoint on a flat face, the static angular
problem gives `nu = (2/pi) atan(1/sqrt(eps_r))` for real positive
permittivity. The TE field error can decay as slowly as `h_min^(2 nu)`,
where `h_min` is the smallest panel at the contact. Refining the rest of
the contour can then give a small change between meshes while the contact
error persists. The usual first-order published-field estimate can be
optimistic even if the algebraic residual is tiny.

For each welded sheet endpoint on a body, the TE solver evaluates the
flat-face expression and the angular transmission problem using the actual
incident panel directions. Both use `|eps_r|`. These are screening values,
especially for lossy media, corners and oblique contacts. They provide no
error bound. If either is below 0.25 (flat-face threshold `|eps_r| > 5.8284`),
a specified-mesh solve reports `junction_limited` and a warning. See
`sheet_dielectric_junctions` for the frequency, position, permittivity
magnitude, both exponents and incident panel lengths. A certified TE or
two-channel request raises `JunctionLimitedError` before assembling that
system. The TM-only certification tests are unchanged.

On the graded mesh, a sensitive sheet contact uses a lower panel-size
limit of `max(s / 2^18, 4 nm)`, where `s` is the largest ungraded end
panel incident there. The 4 nm safety limit keeps subdivisions above the
1 nm node welding tolerance. The two polarizations share the mesh. Raising
polynomial degree alone may leave a substantial contact error.

For a diagnostic run from `tools/GHOST`, copy the bridge example to
`bridge40.geo` and replace its two dielectric rows with `1 40 0 1 0` and
`2 2 0 1 0`. Run

```text
python scripts/check_twod_sheet_contact.py bridge40.geo 1 7 46 84 171 217 --units meters
```

The script solves three monostatic TE systems with fixed bulk sizing,
removing six, three and zero local halvings at sensitive contacts. It
checks each arm for an eightfold refinement at each step. For successive
complex amplitudes `a, b, c` it reports `c - (c-b)^2 / (c-2b+a)` per angle
only when the last change is above a numerical noise floor and below 90%
of the preceding change. This Aitken estimate assumes one dominant error
term. Multiple singularities can violate that assumption. The script
reports the three raw fields separately and never certifies the estimate.
Repeat with increased bulk density and compare with an independent
solution where possible. No extrapolation is applied in normal solves.

A free sheet end remains electrically separate across an air gap. For
each frequency the TE solver checks the distance to the nearest TYPE 3
panel with flat-face `nu < 0.25`, including panel interiors and corners.
Within one fiftieth of the free-space wavelength, the solver flags the
end as junction-limited and refuses TE and paired certification. This is
a conservative proximity screen, independent of local mesh grading. It
does not imply convergence outside that distance. Specified-mesh runs
remain available. Their `sheet_dielectric_junctions` entries distinguish
`kind=air_gap` from `kind=welded` and report the measured gap, screening
distance and closest point in meters for a gap. The normal exponent is
a material screen only. There is no welded wedge exponent for a gap.

In the 1 GHz bridge comparison against an independent volume FEM solution,
the roughly 0.9% peak-normalized TE discrepancy for 1–10 micrometer gaps
applied to the low-contrast example (`eps_r = 3.4 - 0.08j`). For a real
relative permittivity of 40, discrepancies reached about 5% at 10
micrometers and 6.75% at 1 micrometer in the independent review. These
are case-specific measurements. Preserve the physical gap, refine both
facing boundaries and compare complex fields across refinements. The
welded-contact grading and extrapolation study do not apply to gaps.

### Thin dielectric layers in 2D

A `thin_dielectric` sheet of thickness `d` replaces the layer by two jumps at
its midsurface. With `u = Ez`, `alpha = eps_r`, `beta = mu_r` in HH (TM) and
`u = Hz`, `alpha = mu_r`, `beta = eps_r` in VV (TE), for a field that varies
along the layer with the spatial frequency `s`:

    jump of du/dn = -d [k0^2 (alpha - 1) + (1 - 1/beta) s^2 / (1 + p (d s)^2/12)] * mean of u
    jump of u     =  d (beta - 1) / (1 + q (d s)^2/12) * mean of du/dn
    p = Re(1 - 1/beta), q = Re(1 - beta), each kept between 0 and 1

The denominators bound the jumps for changes shorter than the thickness, as in
a slab, where `2/s tanh(d s/2)` stands for `d`. Without them the first jump
resonates at `s = 2/(d (1 - 1/beta))` for `beta > 1` and the second at
`s = 2/(d (1 - beta))` for `beta < 1`. The short elements at an open end reach
those values. The denominators change terms of the order `d^2`, which the law
neglects anyway. In the equations `s^2` is the stiffness matrix over the mass
matrix. A layer with `beta = 1` has only the first term.

The largest error of the field of 410 random strips and arcs with open ends was
compared with that of a solid slab: 0.2 to 1.3 mm thick, eps_r from 1.05 to 6,
mu_r from 0.5 to 3, with and without loss, 1.5 to 8 GHz. Its median is 0.3
percent of the strongest field in VV and 0.2 percent in HH, and it is above 2
percent in 6 and 4 of them. Most of these have eps_r close to mu_r and scatter
little. Without the denominators it was up to 14 percent, and above 2 percent in
15 and 7.

### Excitation and source geometry

For P2 and P3 elements with absolute electrical length and projected phase
span at most 3 radians, the solver integrates the degree-24 midpoint Taylor
series against the polynomial bases. The exponential remainder is bounded by
`1.5**25 / 25!` before rounding. Longer panels use the existing Gauss rule
and retain its order limit. No polynomial enrichment changes the contour.

For an explicitly known circle or arc, use
`ghost_backend.twod.curves.circular_arc_pairs` with a signed sweep and either
`segments` or `max_sagitta` in the input length units. Replace only the
intended segment's `point_pairs`. Preserve its material-side orientation.
Check complex fields at a fixed total panel count while refining the curve.
The reproducible example in `studies/surface_waves/curve_convergence.py`
compares against an analytic PEC solution. Mesh certification covers the
supplied segments and cannot bound deviations from a CAD curve.

## Dense factorization and residual storage

Dense double-precision LU factors the row/column-equilibrated matrix using
its existing condition-estimation scales. Only the owned LU buffer is scaled;
physical coefficients remain intact in RAM or the original-matrix spool.
Normal, transpose and adjoint inverse actions transform both RHS and solution,
so field evaluation and residuals retain physical units. Refinement checks both
the physical infinity-norm backward error and the equilibrated 1-norm error,
with at most five improving corrections. Both final errors must satisfy the
unchanged 1e-12 release limit.

A correction costs as much as the solve itself, so it is made only where it can
matter. If `e` is the equilibrated error and `c` the estimated condition number,
the relative error of the solution is at most about `2 c e`, both in the
equilibrated 1-norm. The target for `e` keeps this bound at 1e-9: it is
`1e-9 / (2 c)`, but not below 3e-15 and not above 1e-13. Errors of the mesh are
far larger. The target stays 3e-15 without a condition estimate, for mirror
halves, and for mixed-precision and hierarchical factors. The condition definition,
condition gate and mesh certification thresholds are unchanged. This corrects
scale-dependent early stopping and improves LU robustness without another full
matrix allocation.

### Reflection symmetry in 2D

For owned, column-major 2D systems of at least 3,072 unknowns, in-memory
double-precision CPU LU can split a reflection-symmetric system into even
and odd parts. The solver looks for a horizontal or vertical mirror through
the center of the coordinate bounds. Each position must map back to itself
after two reflections. Interface sides and co-located density blocks are
matched separately. More than one quarter of the unknowns on the mirror
would give poorly balanced blocks, so these systems keep the full LU.

Let `B = diag(1/r) A diag(1/c)` be the usual equilibrated system and `P`
the inferred permutation. The solver checks every entry of `B - P B P`
in bounded strips. A maximum absolute difference above 1e-12 rejects the
split, even when the coordinates match. Pair sums and differences divided
by √2 define orthonormal bases for the two parity spaces. Fixed points
belong to the even space. The solver factors both diagonal blocks of the
transformed system with pivoted complex128 LU. For equal halves this takes
half the LU coefficient storage and about one quarter of the arithmetic.
The original matrix, any paired polarization and RHS workspace remain live.

With floating-point quadrature the blocks provide an approximate inverse.
Both forward and adjoint condition probes use the original matrix for
verification, targeting a scaled backward error of 1e-14 with up to two
corrections. Field solves check both usual backward errors and also target
a relative residual of 8e-14 per incidence. The split requires final
equilibrated and physical backward errors at most 3e-15 and 1e-12,
respectively, and a relative residual at most 1e-12. A failed split,
probe or refinement releases the halves and retries conventional LU.
The original RAM admission and disk policy stay in force for that retry.
A disk-backed residual plan skips the split.

Set `GHOST_2D_MIRROR_LU=0` at launch to disable the optimization. The
`mirror_factors` records give the reflected coordinate, block orders,
LU coefficient bytes, largest scaled defect and any later fallback.
The factorization count includes both halves. Timing history keeps this
variant separate from whole-matrix LU and HODLR crossover measurements.

### Angular reconstruction and storage

Dense angular reconstruction uses both final tests on each physical RHS,
including weak columns. A failed column gets a direct solve and both checks
again before release. The sweep records the largest attempted reconstruction
error separately from the final accepted errors. Each sample carries the
residual of its own incident direction, shared over that cut's receivers.

Dense double-precision LU can spool an exclusively owned original matrix to
temporary disk storage and overwrite its RAM buffer with LU. Every residual
product still uses every original row; condition scaling is computed before
overwrite. Original TE coefficients needed for TM assembly are restored from
the spool into the same buffer after solving. `dense_residual_storage` accepts `auto`, `memory`, or `disk` in the
2D execution options. CPU Dense admission records one phase plan per actual
mesh, including the original/LU storage policy, RHS width, optional paired
polarization, retained workers and temporary-disk requirement. `auto` keeps
in-memory residuals when the full forecast fits. Automatic applies its 20%
headroom target before choosing this plan. When reducing the batch to at
least half the requested width brings the RAM plan within target and the
LU copy margin fits the reservation, the planner prefers that width. With no usable scratch, any fitting width is considered.
Otherwise it prices the disk-backed plan.
The selected per-mesh storage and batch plan survives nested polarization solves
and cached-forecast repricing. Execution rechecks scratch and live RAM; a missing
selected disk plan rejects that backend attempt instead of silently spending its
RAM saving. With constrained RAM and usable disk-backed scratch it prices one
owned matrix plus bounded spool buffers. If assembly already determines the
peak, the solver keeps the widest requested angle batch that fits under that
peak. Just before writing the original matrix to disk, it checks live RAM and
shrinks the actual solve batch if necessary. If a single angle no longer fits,
the attempt stops before writing the spool or modifying the matrix.
A disk plan can assemble a useful regional polarization partner when
verified scratch and the full additional matrix fit the target, including
any automatic margin. Live admission also reserves solve workspace. A live
refusal or failed paired allocation retries with a single matrix. A narrowed
RAM plan skips this optional partner.
Automatic assembly tiles are capped at 128 in a constrained plan, while the
forecast retains the conservative original assembly workspace allowance.
Explicit tile settings remain respected. Every remesh replans; submitting-host
forecasts retain both matrices because remote scratch is not yet known.

The spool reads every original row with one reusable buffer (4 MiB target,
at least 64 rows). Both the copy and spool paths recheck live RAM, including
the planned RHS workspace. An automatic disk failure can fall back to a copy
only after RAM admission. For parallel 2D frequencies sharing a scratch
directory, the scheduler budgets the forecast Dense spool sizes against free
space with the existing 64 MiB headroom. Each spool checks space again before
writing. A later mesh can need a larger file, or another application can
consume space. If a worker runs out of space or exceeds its disk quota while
creating the Dense spool, the frequency can retry in the parent after the
workers finish. An explicit `disk` request retains its storage policy on retry
and reports the error if the spool still cannot fit. The RAM forecast takes
credit for disk storage only on a verified disk-backed filesystem. A forced
disk spool still counts toward the shared disk requirement on other volumes.
Every residual product re-reads the full file, so slower or network scratch
can increase runtime. Non-owned arrays, mixed
precision, GPU and hierarchical factors keep their conservative forecasts
and existing ownership rules. Spools close on completion or failure. BoR
retains its existing policy; its shared residual spool uses the same bounded
read buffer.

## Fast multipole operator

Compressed solves supported systems with a fast multipole method (FMM) from 1,024 unknowns, the same threshold as for the [hierarchical operator](#hierarchical-2-d-operator). It covers every formulation that the hierarchical operator covers. The code is in `ghost_backend/fmm`, and [the comparison with Dense](studies/fmm/README.md) holds times and memory. `GHOST_2D_FMM=0` turns it off, and Compressed then uses the hierarchical operator.

*Structure.* Unknowns are clustered by bisection until every cluster of the lowest level holds at most 90 points. Two clusters interact by translation if the gap between the smallest circles around them is at least 0.8 times the larger radius. All other pairs on the lowest level form the near field.

*Near field.* Its coefficients are stored exactly. A compiled rule integrates the same basis functions as GHOST's coefficient oracle, with a table and a series of the Green function for each medium. Where two sides nearly touch, as in thin paint or a hairline gap, a substitution in both integrals removes the near singularity, so the time grows only with the logarithm of length over gap. Free ends, junctions and the local terms come from GHOST's own formulation.

*Far field.* Each cluster radiates through cylindrical waves about its center. Their number is chosen for an accuracy of 1e-12 and also covers what the cluster contributes to the waves of its parents. Parents reuse their children's waves, so storage grows in proportion to the unknowns. A translation between two clusters is a Toeplitz matrix. Only its generator is stored, and larger ones are applied by FFT. One product serves all angles of a batch.

*Direct inverse.* The solver does not iterate from scratch for each angle. It eliminates each cluster's unknowns except a few that the rest of the body can see, level by level, to a tolerance of 1e-10. One inverse serves all angles.

*Solutions.* Each solution is corrected with its residual until its backward error is below 3e-15 or stops improving below 1e-13. If a column does not contract, GMRES finishes it. The gate of 1e-12 for the backward error is the same as for the other backends.

*Checks.* An error in the operator would not show in its own residual. Every solve therefore makes three checks before it releases a field:

- Every near coefficient is evaluated a second time, with other quadrature points and another table. The two must agree to 1e-11 of the row and column scale.
- 48 rows, 48 columns and at least one row of every cluster, drawn at random, are compared with GHOST's coefficient oracle. A row's errors must add up to less than 1e-10 of the matrix norm, and their root-sum-square must stay below 2e-12. The limits have to allow for the oracle, which is the less accurate side: in TE, the errors of its coefficients between distant places add up over the length of a free-standing sheet, to 1e-11 for 27,000 unknowns. For quadratic and cubic elements, both limits are 5e-10, because the oracle integrates them to about 4e-11 of a row's largest coefficient. At joints and free ends, they are at least 5e-10 and 1e-10 for every order.
- Checksums of everything that a product reads are taken when it is built and verified before each batch of angles is released. A change stops the solve, or makes Automatic replay the request.

*Other operators.* The hierarchical operator takes over if a check of the operator or of a solution fails, if the inverse is not usable, or if the storage limit is reached. Angles that passed their checks before are kept. It must first pass its own memory admission. The run reports the change and its reason. Thin layers with a magnetic contrast, and installations without the compiled libraries, use the hierarchical or tiled operator from the start.

*Memory.* The admission forecast follows from the cluster tree. The size of the inverse is estimated from a fit to finished ones, and the storage limit holds while the inverse is built. The FMM assembles the two polarizations one after the other. On Linux, the environment variable `MALLOC_ARENA_MAX=1` lowers the peak of either backend by a further 50 to 100 MiB, because threads then keep less freed memory.

## Hierarchical 2-D operator

This operator serves the systems that the [fast multipole operator](#fast-multipole-operator) does not cover or had to give up. For supported systems, Compressed uses either of them from 1,024 unknowns. Smaller and excluded systems use tiled storage. `GHOST_HMATRIX_MIN_UNKNOWNS` overrides the threshold, with zero disabling both. Automatic chooses between Compressed and Dense using the mesh, available resources and expected work. See [run profiles](RUN_PROFILES.md#what-is-automatic) for the selection and fallback rules.

*Structure.* Unknowns are clustered by the bisection of `spatial_order`
(the inverse tree's permutation), leaves holding about 128 distinct points
times the number of densities sharing a point. Bounding boxes are inflated by
each cluster's longest adjacent panel. At coincident interface nodes the
largest adjacent support wins. Let `d` be the distance between the inflated
boxes, `D` the smaller box diameter and `h` the longest panel of either
cluster. Boxes must have a positive gap. A pair is admissible if `D <= d`
or if all three conditions below hold.

- Both clusters have at most 1,024 unknowns.
- `D <= 2.25 d`.
- `d >= 3 h`.

This limits each additional pair to the equivalent of 16 MiB of complex
double coefficients. Large clusters use the stricter separation test to
avoid high ranks and large temporary QR workspaces. A list can still
contain several pairs. The forecast and assembly use the same partition.
Inadmissible leaf blocks are evaluated exactly by the formulation's
coefficient oracle, so near, junction, thin-gap
and acute-corner quadrature is unchanged. The admissible partners of one row
cluster form its interaction list, compressed as one low-rank block: sampled
columns (spread, random and high-weight), a pivoted-QR skeleton of the long
rows, and a least-squares fit over more samples than the rank (an
interpolating cross would fit the coefficients' rounding noise, about 3e-13
of a block, into unseen rows), validated by fresh random rows and columns,
then recompressed by QR/SVD. Rank selection operates on the dimensionless
operator `R A C`: Galerkin single-layer, double-layer and hypersingular
coefficients have length powers two, one and zero. Formulation-specific positive
row/column multipliers formed from the exterior wavenumber remove those units
(`compressed.scaling`). The target is a mean row-sum error of
`1e-12 ||R A C||_inf` per list, estimated from probes. A list with any
partner satisfying `D > d` uses 75% of that target. Column selection uses
the triangular factor and pivots of QR.

*Adaptive sampling.* Start with individually spread indices. Each pass
supplements uniform random probes with high-weight rows, scored by the
row norms of the column-normalized skeleton across targets. A failed row
test promotes its probes and adds random rows equal to half the current sample (at least six) or the full
sample size when the estimated residual exceeds 1,000 times the target,
subject to availability. This geometric growth avoids repeated QR passes
on nearly square fits. Independent column checks still follow a
successful row test. A failed column check targets rows with large errors.

When querying new skeleton and probe columns, the solver reuses entries
from the complete sampled rows at their intersections. Additional rows
are fetched in full. Probe columns join the cache only after the row
check passes.

A high predicted rank can trigger a single full evaluation of a far list.
For lists of at most 262,144 entries with a smaller dimension of at most 320,
a thin SVD of the scaled coefficients may still save storage. The discarded
singular values must have a Euclidean norm within half the list's Frobenius
target. For combined exterior junctions, both direct SVD and recompression
retain more weak singular directions by using 5% of that target instead.
This addresses the imbalance of the trace and flux equations without
tightening the fit to noisy coefficient samples. Evidence records this
fraction as `svd_fraction`. The solver keeps the exact list when factors would take as much
space, workspace is unavailable or the SVD fails to converge. The
`direct_svd_lists` count records successful reductions. Factors are unscaled
before storage, so public products, densities, physical residuals and field
normalizations retain their original units. Lists of one level are compressed
concurrently (single-threaded coefficient queries on all allocated logical
CPUs; results do not depend on the thread count), finest level first, a pilot
wave of eight lists calibrating each level's rank guess. TE and TM share one
kernel traversal when both are built together; the TM operator is kept for
its solve.

*Error measurement.* No per-row deterministic bound is claimed. Exactly
evaluated rows are retained within a 256 MiB coefficient-storage allowance.
A calibration pass uses leaf centers plus seeded extra samples to set the
scale for compression. The operator must pass the calibration check. A
second pass reuses the buffers for a fresh random validation sample drawn
after the fit, including on rebuild. A complete first pass needs no redraw.
Both passes use at least 64 rows and one per leaf where size and the byte
cap permit. When capped, the second pass samples one leaf per contiguous
stratum of leaves. It chooses one uniform row within each selected leaf,
then fills remaining slots uniformly without replacement. Paired operators
share the draw. The random check cannot change a successful fit, but it
can trigger rejection or a tighter rebuild.

Evidence records both calibration errors, the validation seed for replay,
leaf and row coverage, and the fraction of untested rows. The latter is
the miss probability for a single uniformly located bad row independent
of the draw. It does not estimate the probability of an incorrect solve.
The evidence also reports the sum of absolute row errors including the
dropped-tail allowance divided by the sampled row's own absolute sum
(including that allowance, denominator floored at `1e-300`). The
`sampled_relative_row_errors` map uses zero-based original matrix rows.
`max_sampled_relative_row_error` and `sampled_relative_row_exceedances`
summarize this diagnostic against the operator tolerance. It highlights
quiet rows that a normwise comparison can mask. The acceptance gates
below still use the physical and dimensionless operator norms.

*Retained operator integrity.* Each worker records a CRC32 of the block
coefficients and placement when it constructs a dense near block, a
dense far list or a pair of low-rank factors. The solver checks these
values before indexing, before each factorization (including optional
inverse upgrades), before a rebuild and before releasing solutions.
Buffered fields share one release check per polarization and frequency.
Streaming bistatic solves check each batch before calling the consumer.
Standalone factor solves check each return. These scans require no
additional coefficient queries. The checks cover changes to retained
blocks, including unsampled rows. The hierarchical operator records CRC32
checksums of the spatial permutation and its inverse before assembly.
It records the ordered block identities and range boundaries for products
and indexed access when it builds each index. Factorization, rebuild and
release checks verify these layouts too. CRC32 can collide and cannot
verify the original coefficients, the inverse or the accuracy of the fit.

Run evidence reports the current checks in `block_integrity` and
`layout_integrity`. The older `far_factor_integrity` field is retained for
compatibility and describes only the pre-factorization far-factor check.

A worker checksum mismatch during assembly uses the existing rejection
path. The solver can rebuild the polarizations separately or price new
tiles against live memory. Once a hierarchical operator is in use,
`OperatorIntegrityError` bypasses optional inverse fallback. Explicit
compression stops. Automatic discards the failed request, warns and
tries remaining admitted candidates before one freshly assembled tiled
replay, subject to memory admission and the usual numerical gates. The
backend selection records failed attempts and any successful
`integrity_tile_retry`. A failed replay propagates the error.
If the final retry fails, the exception reports the original integrity
failure as its cause without retaining the failed solve's traceback.

*Retained tile integrity.* In 2D, each worker computes a CRC32 over the
tile coordinates, array shapes, scalar types and coefficients of the
dense tile or both low-rank factors. The solver budgets four bytes per
tile and retains the worker value across pilot reuse and spooling.
It checks the spatial permutation, groups, lookup maps, tile order and
payloads after assembly or reload, before factorization and at the same
solution release boundaries as the hierarchical backend. Polynomial
projection rechecks the fine operator before accepting the projected
result. These checks also apply to Automatic's tiled replay. The
`tile_integrity` field records this coverage. Checksums cannot detect
an incorrect coefficient already present when a worker computes its
checksum. They do not replace numerical acceptance checks.

*Experimental sample storage.*
Set `GHOST_HMATRIX_COMPACT_SAMPLING=1` to normalize sampled complex rows
into a private buffer and allow pivoted QR to overwrite it. The default is
0. The operator records the setting as `compact_sampling`. The fit discards
intermediate arrays before recompression. Rank limits, validation and
memory admission remain unchanged. The main benefit observed was lower
peak resident memory during a large paired sheet assembly. Small problems
may see no benefit, and elapsed time can increase.

*Optional fit verification.*
The optional setting `GHOST_HMATRIX_PROJECTION_CHECK=1` checks each
compressed far list as it is generated. The default is 0. A reproducible
complex unit vector with independently drawn phases on the row cluster
projects the normalized list before and after QR/SVD, unscaling and block construction. For a direct SVD the
reference is the evaluated list. For a sampled cross approximation it is
the computed fit before recompression. The discrepancy must fit within
the allowed Frobenius tail plus a floating-point margin. A mismatch
rejects the hierarchical build. This costs additional matrix-vector
products and bounded temporary vectors without extra coefficient queries.
One projection can miss canceling errors. It cannot validate the input
to a bad fit or detect an oracle contribution that was never queried.
The normal exact-row checks and solve gates are unchanged.

After assembly the complete row errors `sum_j |A_ij - H_ij|` of these rows
must stay below `1e-11 ||A||_inf`; the dimensionless sample-row error must
also stay below `1e-11 ||R A C||_inf`, otherwise the tile operator is used. Every field solve must then pass the backend's existing
gates against the retained operator (refinement to 3e-15, 1e-12 physical
bound) and, in addition, a normwise backward error within 1e-12 of the dense
gate on the exact sample rows (measured 1e-14 to 3e-13). A failure rebuilds the
operator at a tenth of its tolerance once, then rejects the solve. Refinement
also checks the dimensionless normwise backward error using `y=C^-1 x` and
`R b`; transpose/adjoint solves exchange R and C. Exact sample-row solve gates
check both unit systems. For an angular sweep reconstructed from a smaller
basis, these checks cover every requested angle. GHOST checks the retained
operator in physical and scaled units and uses the independently evaluated
sample rows. If a reconstructed column fails, GHOST discards the angular
basis and solves that batch directly. The direct solve can rebuild the
operator once as described above.

*Factorization.* The compressed backend's inverse tree (Woodbury HODLR at
`1e-8`, refinement and GMRES) uses the retained operator without any
additional geometry queries. For off-diagonal sibling blocks up to 192 by
192, a pivoted QR may replace randomized sampling. The retained rank is
the smallest `k` with the Frobenius norm of the trailing rows of `R` within
one quarter of the inverse tolerance times the block norm. The solver forms
only the first `k` columns of `Q` and undoes the column permutation. High
ranks (over half the smaller dimension), insufficient QR workspace and
larger blocks use adaptive range sampling with ranks up to 2,048. Products
and workspace checks reuse one partition for each block. The compact
inverse retry always uses sampling. Inverse evidence reports
`direct_qr_blocks` and `range_blocks` for each build.

Single-dielectric hierarchical systems with at least
4,096 unknowns start at `1e-10`, avoiding the coarse build and subsequent
upgrade seen in the calibrated large dielectric cases. This is a performance
heuristic, not an accuracy threshold or size limit. All original refinement,
physical/scaled acceptance and condition gates still apply; insufficient storage
retains the compact `1e-6` retry. Condition estimates use exact one-pass
equilibration over the retained blocks. A factorization owns one lazily started
thread team for its range products; it joins that team on success, failure or
cancellation. Adjoint products reduce bounded batches of block contributions
in a fixed order, avoiding a complete tree's temporary outputs. Its many small
BLAS products use one thread under both automatic and numeric thread settings;
a numeric setting is a cap, not a forced team size. Assembly/range-product
workers retain the allocated CPU budget. The process-wide BLAS lock and nested
restoration apply on successful solves, failures and cancellation. Process-tree
telemetry enumerates descendants once per second and at solve start/finish;
parent RSS still samples every 50 ms. These are sampled diagnostics, so brief
child peaks can be missed. Admission and owned-worker memory checks remain live
and independent of this telemetry throttle.

The retained-storage ledger includes numeric geometry, tree and block indexes,
sample rows and their diagnostics, and norm/error vectors as well as block
coefficients. Shared buffers may be charged to both operators of a TE/TM pair;
Python containers and transient work remain in the separate RAM forecast.

*Planning.* Memory and work forecasts come from the cluster tree and
interaction lists of the actual mesh with a calibrated rank model (12 +
0.21 kD per density for lists; 0.25 kD at the inverse root and 0.09 kD below,
plus margins), so no coefficient is evaluated. Both polarizations' operators,
the inverse and concurrent assembly workspaces are priced, and the
forecast is used by the solver's admission gate, the automatic planner, the
HPC planner and the GUI setup. At the 2,048-MiB default (and at 0) the
hierarchical storage cap is sized automatically from the solve RAM limit.
The planner first prices paired TE/TM assembly including both retained
operators and its paired workspace. If that plan does not fit, it prices
separate assembly with one operator and one workspace. Each candidate fixes
its pairing decision before calculating the payload remainder; increasing
the separate plan's payload allowance cannot silently enable paired assembly.
Explicit payload limits remain unchanged, and live allocation checks still
apply. Submission forecasts retain their conservative workspace allowance.

*Coverage.* Every formulation reached through the compressed coefficient
oracles is covered: closed PEC/IBC combined potentials, single dielectric
bodies, coated and multi-region systems (both polarizations, lossy and
magnetic media, two bodies, thin gaps, acute and reentrant corners), sheets.
Thin layers keep the tile operator in VV, and in HH with a magnetic contrast (each coefficient
column is a solve with the inverse mass matrix), as do the experimental
`verified_cur` far method and the polynomial fine-to-coarse projection
(those systems are assembled on the coarse mesh directly). The fallback is
recorded as `hmatrix_fallback` in the factor evidence. A rejection followed
by successful tile admission also emits a performance warning and records
the reason in the solve information. A planned tile backend needs no warning.

The 1e-12 backward-error limit covers the retained operator and the exact
sample rows. It is a sampled check against the uncompressed system. A full
row audit can still exceed that value. The factor record includes coverage
and the observed maximum on sampled rows. This check does not bound field
or geometry error.

For mixed sheets and dielectrics both compressed backends check the
equilibrated 1-norm backward error on the retained operator using the
same per-column formula as dense LU. A value above 1e-12 triggers one
correction of the entire incident batch using the current approximate
inverse. Adjacent columns can straddle the limit on the retained and
dense matrices. The corrected result must pass physical, dimensionless
and equilibrated checks. Hierarchical solves also check exact sample rows.
Tiled solves retain their coefficient error bounds. Reconstructed columns
also receive the equilibrated check. Failed reconstructions use the
existing direct retry. Condition probes keep their existing rules.

When a finite hierarchical sheet correction still exceeds the backward-error
limit, Automatic keeps the planner's admitted retry order. If dense LU is
admitted and untried, it runs first. When dense LU is unavailable or fails
with a retryable error, Automatic can replay the entire request once with
checked tiles, including frequencies and angles already computed. Dense LU
is never added outside the planner's reservation or retried twice. The tile
path assembles each sheet polarization independently, checks live memory before allocating
tile workers, and applies the same correction and acceptance tests. Automatic
worker sizing uses one assembly worker on this retry to reserve storage for the
inverse. Explicit worker counts remain in force. The retry can cost more time
than the original solve and can still fail if the tiles or inverse do not fit.
The backend selection records the failed attempt and successful tile retry.
Explicit compression, cancellation and nonfinite residuals do not trigger this
retry.

The factor records the maximum initial equilibrated error in `sheet_before`
and the checked error in `sheet_checked_error` (including all checks after
a correction). `sheet_corrected_batches` and `sheet_corrected_columns` are
present when the correction runs. The two cached scale vectors require
16 bytes per unknown and are discarded on reassembly. These checks leave
the physical junction limits in force. Run
`python scripts/benchmark_twod_asymmetric.py sheet40 audit` from tools/GHOST
to compare the fixed high-contrast bridge mesh against dense LU.

For dielectric-only systems, a small residual on the retained operator
can coexist with a larger residual against dense assembly. With standard
compression, the two-body examples bodies600 and bodies100mm can exceed
1e-12 in full-row equilibrated error despite passing sampled checks.
Run `python scripts/benchmark_twod_asymmetric.py bodies600 audit` to
measure the discrepancy. A solve correction on the same approximate
operator cannot generally remove error in that operator.

For a 2D hierarchical solve, setting `GHOST_HMATRIX_COATING_ACCURACY=tight`
before launch requests a 1e-13 initial fit only when the regional system
contains a conductor bounded by a non-incident material. The default is
`standard` (1e-12). The tighter fit may increase kernel work, rank and peak
memory. Storage admission and validation thresholds are unchanged. Compare
the fields with dense LU on a representative smaller mesh before use.

### Potentials of coatings and other bounded regions

`GHOST_2D_COATING_POTENTIAL` defaults to `automatic`. Bodies with bounded
regions, such as radomes, foam cores and layered bodies, then have the
`reversed` potential in these regions. A lossy coating on metal keeps the
`standard` potential, with a second solve for bodies that the condition
limit refuses. Both are described below. An explicit value is used for
every body, without a second solve.

#### Experimental potentials for a closed PEC coating

Two values, `core` and `absorbing`, change the indirect representation
inside a lossy coating. They require
exactly two closed interface groups, one PEC with zero Robin coefficient
and one transmitting to the incident region. The coating must have
finite, positive-real permittivity and permeability with nonpositive
imaginary parts, Re(k) > 0 and Im(k) < 0.

- `core` changes only the coating source face at the PEC. This includes
  weak loss. It is intended to test the complementary resonances below.
- `absorbing` changes both coating faces when `-2π Im(k) / Re(k) >= 1`.
  This is a heuristic for strong attenuation per wavelength. It can miss
  a core resonance. In a local planar model at normal incidence,
  reversing the sign makes the single-layer trace and double-layer
  jump add, which can improve conditioning over a wider frequency range.

With G = i H0^(2)(kr)/4, the standard potential is S + γD with γ = s/(ik)
and s = +1 on the minus side or -1 on the plus side. Each selected
source uses -γ. The physical boundary laws and the exterior potential
are unchanged. The densities can differ, so compare the complex fields.

A spurious mode can arise in the auxiliary problem inside the excluded
core filled with coating material. With outward core normal and Robin
condition ∂u/∂n = λu, Green's identity gives
`-Im(k²) ∫core |u|² = Im(λ) ∫boundary |u|²`. For the standard core trace
λ = ik, both sides can be positive. For the reversed trace λ = -ik,
the signs force the lossy auxiliary solution to vanish. This argument
concerns the excluded core. It does not establish conditioning of the
outer face or accuracy on any particular mesh.

For a circular core of radius a the standard modal factor is
`J_n(ka) + i J_n'(ka)`. At n = 0 it has a zero near
`ka = 18.79891168 - 2.16301098i` with attenuation ratio 0.723.
The reversed factor is `J_n(ka) - i J_n'(ka)`. Smaller condition
estimates alone do not ensure smaller field errors. Check the same
polygon at higher order and refine the outline independently.

When requested, `core_coating_used` or `absorbing_coating_used` records
actual use per frequency and any use over a sweep. Check both sides of
a dispersive switch. Checkpoint identity includes the requested mode.
Open interfaces, impedance backings and nested dielectric shells keep the
standard potential with these two values. The same meshing, compression
and acceptance criteria apply in all modes.

#### The reversed potential of bounded regions

The `reversed` potential is S - γD instead of S + γD, on every contour of
every bounded region. The region that contains the outside air keeps its
potential. The physical boundary laws are unchanged. It requires that all
interfaces are closed contours, and in each bounded region Re(k) > 0,
Im(k) <= 0, and permittivity and permeability with positive real and
nonpositive imaginary parts. An open interface, as at the end of a partial
coating, or a medium with gain leaves the standard potential in place.
A single dielectric without metal has a formulation of its own and is not
affected. `reversed_potential_used` records the use per frequency and any
use over a sweep.

Two weaknesses of the standard potential raise its condition number:

- On the outer contour of a bounded region its two parts nearly cancel.
  For a circle of radius b the modal factor is `H_n(kb) - i H_n'(kb)`. At
  n = 0 it is 1/(4kb) of its parts, so the condition number grows with
  the size of the body. The reversed factor `H_n(kb) + i H_n'(kb)` stays
  near the sum of its parts for all kb and orders below kb.
- In a lossy region the holes have the false resonances
  `J_n(ka) + i J_n'(ka) = 0` that the section above describes.

The reversed potential has no false resonance in any bounded region. Let
its field vanish in the region. Outside, in the holes and beyond the outer
contour, the same potential then solves the Helmholtz equation with the
region's k and satisfies ∂u/∂n = -ik u, with the normal pointing out of
that outer domain. Green's identity over that domain gives

`-Im(k²) ∫ |u|² = -Re(k) ∫boundary |u|² - Re(k) ∫infinity |u|²`

where the last term is the radiated power in a lossless medium and is
absent in a lossy one or in a hole. The left side is not negative and the
right side is not positive, so u and with it the density vanish. The
argument holds for any shape and any number of holes. It concerns the
representation. A real resonance of the body still raises the condition
number, and the limit still stops it.

The estimate for this potential is not balanced, so the limit is as strict
as for the standard one. For round radomes with a wall of 1.5 mm and a
metal cylinder inside at 10 GHz, the condition number at 0.36, 0.72 and
1.08 m is 2.6e4, 6.4e4 and 1.1e5. With the standard potential it is 3.3e5
at 0.36 m and at least 1.5e6 at 1.08 m.

The two potentials converge to the same field. `studies/bounded_regions`
compares their errors on the same meshes and holds the other checks.

#### Second solve of a lossy metal coating

In `automatic` mode, GHOST repeats a solve with the `core` potential when
the condition limit is the only failed check and the body is a lossy
coating on metal that meets the conditions above. This applies per
frequency to certified, survey and bistatic runs. A result of the first
solve is never replaced. The limits stay the same for the second solve.
`core_coating_retry` records the first refusal, and the run report says
that the core potential gave the result.

There are two reasons for a refusal of such a coating:

- The standard potential has a false resonance at or near the frequency.
  Its field can then be wrong.
- The coating is thin or strongly magnetic. The unknowns of the coating
  and the outer region then differ in scale, and the row and column
  scaling of the estimate does not remove that. For 1 mm of ferrite on a
  200 x 80 mm metal box at 1 GHz the estimate is 8.0e6. A block balance
  as for a partial coating gives 1.0e5, and the field error is 3e-4.

The balanced estimate cannot tell the two apart for the standard
potential. In 57 runs beside false resonances of coated circular
cylinders, fields that were off by up to 5 percent of the peak had
balanced estimates below 1e6. The standard potential therefore keeps the
estimate without the balance. With the second solve, all 57 runs had
errors below 1e-3 of the peak under the unchanged limit.
The `core` potential has no false resonance in a lossy coating, and its
estimate is balanced. The `absorbing` potential also changes the outer
face, where the argument above does not hold, so it is not balanced.

### Experimental joint sheet and dielectric assembly

`GHOST_HMATRIX_SHEET_PAIR` controls sharing for adjacent monostatic TE
and TM solves on the same mixed sheet and dielectric mesh. The default
`separate` builds each operator independently. For admitted H-matrix
pairs, `memory` shares the layer queries and retains the TM operator in
RAM during TE. Each polarization still applies its own tests, material
ratios, pins and error gates. Shared sampling can change rounding and
the low-rank fit. Compare against dense LU on a representative mesh.

`disk` uses the configured temporary directory. The solver streams TM
near and far block rows up to 16 MiB during assembly. That bound covers
both factors of a low-rank row together. Larger rows stay resident until
validation finishes. The forecast includes scratch for one operator and
an extra read buffer per worker. Peak RAM can exceed separate assembly
because the joint build retains two sets of workspaces and some TM data.
The operating system may also cache the temporary file.

A rejected joint fit retries each polarization independently before
using tiled compression for any individual rejection. Insufficient RAM
for pairing or unavailable local scratch selects separate assembly.
Reload checks the live memory budget and verifies blocks with SHA-256.
Scratch errors and refused reloads discard the affected data, warn and
retry separate assembly subject to fresh memory admission. A failed
retry propagates. Cancellation still stops the solve. The private file
closes on reload or when the session discards its partner.

Run `python scripts/benchmark_twod_asymmetric.py sheet40 audit --degree 3 --sheet-pair disk`
to test independent fallback. The regression requires hierarchical TE
and checks both polarizations against full dense matrices.

From tools/GHOST, run `python scripts/benchmark_twod_asymmetric.py sheet192 audit --sheet-pair disk`.
Use `sheet384 compressed` for the larger timing case. The report identifies
the actual mode and temporary file size. Use fresh processes to compare
peak memory. An audit holds extra dense data and is unsuitable for timing.

### Experimental near-contact ordering and weighted approximation

The 2D CPU H-matrix path reads `GHOST_HMATRIX_EXPERIMENT` at launch.
The default is `standard`. The other values below are for comparative
testing. The operator records the selected mode in its evidence. Dense LU
and the tiled compressed solver retain their usual ordering and scaling.

* `contact` changes how the tree splits clusters of at least 512 unknowns.
  A narrow strip across the median must have at least 64 unknowns and
  at least 6% of the cluster **on each side** with a neighbor on the
  opposite side closer than 2% of the shorter cluster span. This distance
  is the search radius. On each side, matching neighbors must span at
  least ten radii along the cut, without a gap exceeding one radius.
  When a central half contains the strip it can become one child, provided
  neither proposed boundary also separates an extended contact. This
  avoids trading one close interface for two on stacked layers. If the
  strip is too wide, the split sorts the strip along the other coordinate.
  The half sizes remain unchanged.
  The forecast, operator and inverse use the same rule. It can reduce
  off-diagonal rank across extended facing surfaces. It can also enlarge
  the boxes for other blocks and increase assembly work. Orientation and
  grading affect when the heuristic triggers. The cuts follow the coordinate
  axes. Expect the largest changes on axis-aligned interfaces. An oblique
  interface may leave the original split unchanged.
  In contact-only mode, regional H-matrices with multiple transmitting
  interfaces and no conductors use a 1e-13 initial fit.
  The unweighted 1e-12 fit missed the full-row equilibrated criterion on
  two disjoint dielectric cases even though their fields agreed with dense
  LU. This tighter target can increase rank and work. Account for the
  fit change as well as ordering when comparing regional benchmarks.
  Weighted modes retain their own approximation policy.
* `weighted` estimates the strength of each row and column from the largest
  absolute entry in its exact near blocks after dimensionless scaling.
  For strength `s` and the largest strength `M` on that axis, the extra
  factor is `clip(0.5 sqrt(M/s), 1, 8)`. A zero strength gets 8 unless
  all strengths vanish, in which case the factors are 1. Only the far
  fits use the extra weights. Both QR and direct SVD return factors in
  physical units. The original validation scales, operator tolerance and
  solve limits remain in force. Emphasizing weak directions may cost
  extra storage or samples.
  For multiple transmitting interfaces without conductor boundaries,
  `weighted` samples co-located densities together, halves the cross-fit
  allowance and limits the discarded singular-value tail to 5% of the
  original list tolerance. This applies to the entire eligible system.
  The stricter fit can raise rank and storage even away from a gap.
  In one three-body test near 14,500 unknowns it increased elapsed time
  by 24% and peak RAM by 14% relative to the previous weighted mode.
  Lower equilibrated residuals do not guarantee more accurate fields.
  A nested TYPE 5 core with relative permittivity 25 - 1j at 1.7 GHz
  reached a VV discrepancy of 1.3e-10 relative to same-mesh dense LU.
  Check both polarizations against dense LU at representative sizes
  before relying on this opt-in mode.
* `both` applies the ordering first and computes the weights on the
  resulting near blocks. It does not use the paired sampling and tighter
  fit specific to standalone `weighted`.

With standard ordering, an axis-aligned narrow gap at a median can
separate two long, strongly coupled surfaces. Inverse rank and transient
memory can then grow faster than forecast. In a reviewed 15k-unknown
case, four-thread peak memory reached 2,347 MiB against a 1,769 MiB
forecast. Larger cases reached the rank cap before a dense retry could
fit. Treat the estimate as a planning aid. Allow headroom and compare
`contact` with `standard` on the actual geometry. No mode guarantees a
fit within the estimate.

These settings do not change the physical geometry, refine a gap or
certify the mesh. Compression validation can miss a sparse perturbation
outside its probes. Compare against dense LU on the same mesh and use a
separate refinement study to assess discretization error.

From `tools/GHOST`, run
`python scripts/benchmark_twod_asymmetric.py bridge60 audit --experiment both`.
Repeat for `standard`, `contact` and `weighted`. Use `compressed` in fresh
processes for timing and peak memory. The audit holds dense reference
data and checks all rows over 72 angles and both polarizations.
The two audit criteria are separate. Both physical and equilibrated
full-row backward errors must be at most 1e-12. The peak complex field
difference must also be at most 1e-10 of each dense channel peak.
The production sampled checks do not replace either audit.

Run `python scripts/benchmark_twod_asymmetric.py slabs4 compressed --check-contact-rank`
to compare inverse ranks on four stacked dielectric slabs. This P1 check
fails if contact ordering increases the maximum rank. Run the separate
`slabs4 audit --experiment contact` comparison for accuracy.

| Case | Geometry at 1 GHz |
| --- | --- |
| `slabs4` | Four offset dielectric slabs with 600 micrometer gaps and 5,276 unknowns |
| `bridge60`, `bridge600` | Asymmetric solids bridged by a 60 or 600 micrometer impedance card |
| `tilted60` | The 60 micrometer bridge rotated by 0.011 radians |
| `bodies600`, `bodies100mm` | Two dielectric bodies without a card, 600 micrometers or 100 mm apart |

## BoR formulations and geometry

Closed uniform IBC dispatch selects CFIE for reactive and resistive impedance.
The direct `solve_bor` API also defaults to automatic selection: CFIE for
closed opaque bodies, EFIE for open shells and transmitting sheets.
Physical resistance does not remove EFIE representation resonances. Closed
bodies with a spatially varying impedance (a PEC zone next to an impedance
band, several impedance zones, tapers) use the same CFIE. Its magnetic-field
part contains the EFIE operator acting on `M = -Zs n x J`, whose charge term
needs a continuous source: a jump of `Zs` between two elements would be a
magnetic line charge that the Gauss-point tables cannot represent. `M` is
therefore expanded in the nodal basis with the average impedance of the two
adjacent elements at each node (the convention the partial-coating bare pieces
already use), which spreads a jump over two elements and reduces to the uniform
law exactly (a uniform array reproduces the scalar result bit for bit). The
electric-field part and the far field keep the element-wise `Zs`.

For a jump between impedance laws on a closed conductor, the BoR mesher grades the generating curve toward the junction using the evaluated law at that frequency. The run record reports `graded_impedance_junctions`. Abrupt jumps can converge slowly on a uniform mesh. An explicitly selected EFIE can be sensitive to interior resonances.

Full PEC cores use a combined electric/magnetic boundary equation in the
coating medium, including corresponding cross-surface terms. In the direct
single-coating notation, the core row is
`[Tco + etaL*R*Pco, -eta0*Pco + eta0/etaL*R*Tco, -Tcc - etaL*Kcc]`,
where `R` rotates tangential test rows and `Kcc` includes the MFIE jump.
The full multilayer path uses the same core equation. On a core that is coated
in part, the bare metal has the combined equation too, in air and with the
currents of the coatings next to it. The rows of the four nodes next to a
coating stay electric: at the coating's end the rotated test function would need
the edge term of a half basis, and close to it the magnetic field is the less
accurate one. Without the combined equation, a plate 0.2 wavelengths thick and
coated on top was off by half a percent of its field at one radius and right at
another 0.01 wavelengths away, because the hollow inside resonates. The covered
part of the metal and bare metal with an impedance keep the electric equation.

A partly coated body may have any arrangement of coatings: one on another, separate areas of one
material, a filled ring, or an air pocket under a coating. The map of the drawing's regions
(`geometry/regions.py`) tells which sides bound which region. Every region that a drawing closes off
has its own unknowns, also where two regions hold the same material.

Each side is meshed for the materials next to it, as in 2D. A coating elsewhere on the body leaves the
panels of a bare side alone. Panels on the two walls of a gap may be longer than the gap is wide, and
also much shorter: pairs of short ones are integrated directly.

Preview, certified dispatch and direct full-coating APIs require every inner
interface/core to lie strictly inside its enclosing surface, without crossing
or touching it. Same-surface separated pairs route to checked near integration
when the gap is below twice the larger panel length, as well as the existing
angular-resolution threshold. Preview memory includes these geometric pair
counts; a fixed index stencil alone cannot price tight grooves accurately.

### Fastener in a flat skin

`bor/fastener.py` finds what a round fastener adds to a flat skin that has no edge, which is what
Assembly needs for a copy at a point. The drawing ends on the skin at Y = 0. GHOST carries the skin on
to four round plates, 0.2 wavelengths thick, whose skin reaches 2, 2 1/3, 2 2/3 and 3 wavelengths past the
fastener. It solves each with the fastener and with bare skin in its place, and subtracts.

The plates' edges do not cancel in that difference. A wave along the skin is weaker at the fastener
than on an endless skin, because its front edge is only a few wavelengths away, and it counts twice,
on the way in and out. The edge also returns the waves that the fastener sends along the skin. For a small
metal dome one plate is up to 6 dB off straight on, and 8 to 11 dB at 5 degrees above the skin.

Both effects follow known laws in the plate's radius `a` and the wavenumber `k`:

- **Front edge.** The factor `(1 + F)^2`, where `F` is Sommerfeld's Fresnel integral for the edge of a half
  plane, times `1/sqrt(sin(t) + 2/(pi k a))` for the round edge that gathers the wave at its axis. `t`
  is the angle from the axis. On a coating or an impedance the ground wave of that skin takes the place of the wave
  along metal. Its impedance follows from the layers for a wave along the skin, whatever the look.
- **Waves by way of an edge.** Four terms with the phases `exp(-j k a (1 - sin t))`, `exp(-j k a (1 + sin t))`,
  `exp(-2j k a (1 - sin t))` and `exp(-2j k a)`. Their sizes depend on the fastener and are not known.

At each angle a least-squares fit takes the four differences apart into the response on the endless skin
and these terms. The unknown terms are held to their usual size (8, 8, 8 and 2 times the
size of a ray from the edge), and the differences are taken to be right to 3 percent.

Along the skin itself, HH is zero, and VV too if the skin is coated or has an impedance: the wave has faded
out on its way. Straight on, V and H are the same look, and both get their mean.

**Guided waves.** A thick coating with little loss guides a wave along the skin. It comes back from the plates' edges
with a phase of its own, and none of the terms above stands for it. GHOST therefore also looks at what the fit leaves
over, at seven angles from 15 to 75 degrees, in units of the assumed 3 percent of the response. It stops with a message if
that is more than 0.7 plus 0.3 per wavelength that the fastener reaches from the middle of the skin. For a metal rivet
head 0.3 in wide and 0.08 in high at 10 GHz, solved on these plates and on four others from 3.17 wavelengths on:

| Coating | Left over | Largest change from one set of plates to the other |
|---|---|---|
| `eps_r = 3 - 0.03j`, 0.02 in | 0.13 | 0.2 dB |
| the same, 0.04 in | 0.29 | 0.6 dB |
| the same, 0.06 in | 0.63 | 1.6 dB |
| `eps_r = 8 - 0.5j`, 0.04 in | 0.53 | 1.0 dB |
| `eps_r = 3 - 0.3j`, 0.1 in | 1.3 | 8.5 dB, refused |

Large parts on bare metal leave more, although they are right: a half sphere of 0.2, 1.5 and 4 wavelengths radius
0.13, 0.61 and 1.2, all within 2.3 dB of the exact answer except for one deep null, and a post 2 wavelengths high and
0.5 wide 0.7.

**Mesh.** The drawn lines keep their points and their N. Where N is not a positive count, a line gets
small panels at its corners. The first is a tenth of the shortest line there, or of the distance to the next corner if
that is shorter, and each next one is 1.5 times as long. They are for narrow gaps. Six coated fasteners with gaps
0.012 inches wide change by up to 0.12 dB on the finer mesh at 2 GHz, where the gap is 0.002 wavelengths wide.
Without the small panels the check refuses two of them there. They also stand on the skin's side of the outermost
corner. With larger panels there, a gap 0.01 wavelengths wide that was full of `eps_r = 1.0001` was 1.5 dB off the
empty gap straight on, and up to 7 dB in the weakest looks, on a plate 0.8 wavelengths wide.

The added skin has 10 panels per wavelength in the denser medium beside it, at least 20 per wavelength in air, or the
drawn skin's N if that is negative. It is the same with and without the fastener. In the fastener's place the bare
skin keeps the panels of every face that is level with it, such as the top of a flush head or a coating that goes on
over the fastener. Small panels also stand next to the fastener and at the plate's corners, the first 0.005
wavelengths long. A coated fastener can return
less than a hundredth of what its plate returns. Without the small panels at the corners the plate's own error
was a third of such a response. Most of that error cancels, as it is the same on both plates. For this the solver
also weighs the equations of both plates by all materials of the drawing, although only one of them holds the fastener's.

Light coatings and narrow gaps are the hardest cases. At 10 GHz, up to 80 degrees from straight on, the gaps up to 85:

| Fastener | Largest difference, VV | HH |
|---|---|---|
| Metal half sphere, 0.05 wavelengths, under 1.8 mm of foam (`eps_r = 1.05`), against the exact bare one | 0.5 dB | 0.2 dB |
| Plug with 5 percent more `eps_r` in 1 mm of absorber under the same foam, against the exact one without foam | 1.3 dB | 0.7 dB |
| Ring gap 0.012 in wide and 0.06 in deep, full of `eps_r = 1`, against the empty gap | 0.3 dB | 0.1 dB |
| The same, 0.003 in wide and 0.03 in deep | 0.6 dB, 3 dB in a null 42 dB deep | 0.1 dB |

The levels of these two gaps, empty and full of a resin with `eps_r = 3`, are within 0.5 dB of an exact solution for a
ring gap in a flat metal skin at 10 GHz, but for the null.

A gap that is full of a real material is refused at low frequencies: 0.012 in wide at 3 GHz, 0.003 in wide at 5 GHz. It
can be drawn empty then if it is shallow. By the exact solution, at 3 and 5 GHz and for `eps_r` from 3 to 8, this changes
the level by up to 1 dB if the gap is a tenth of a wavelength deep in its material, and by up to 2.5 dB at 0.15. For
`eps_r = 3` a tenth is 0.14 in at 5 GHz and 0.23 in at 3 GHz. Near a quarter of a wavelength the full gap resonates, and
the empty one is more than 20 dB off.

**Curved skin.** The file also holds the impedance of the endless skin, over that of free space, for VV and HH at ten
elevations (`flat_skin_json`). With it Assembly turns a copy's response into the one on a skin that bends
(`assembly/curved_skin.py`). The fastener answers the field at its place, on the way in and out, so the response is
multiplied by `(E_bent / E_flat)^2`. `E_flat` follows from the impedance, and `E_bent` is V. A. Fock's field for a convex
surface of radius `R` with that impedance. It depends on `(k R / 2)^(1/3)` times the sine of the look's elevation above the
skin, and from 2.5 on it is that of a flat skin. Where a flat skin all but shorts the fastener out, as metal does with HH
below about 10 degrees, its own pattern is taken from the lowest look that still shows it. From 60 degrees up the
correction fades out, as a look from straight above comes from no side. For metal and five impedances, the
field in and out together is within 3.6 dB of exact cylinders from a radius of 0.16 wavelengths on, and within 1.7 dB from
0.6 wavelengths on. The flat field is up to 9 dB too strong there, or too weak without limit.

`R` is that of the skin on the radar's side: `R = (s^2 - D^2) / (2 D)`, where the skin at the distance `s` lies `D` below
the tangent plane. `s` is 0.4 times `(2 R^2 / k)^(1/3)`, over which the field settles. In 2-D solves of ten shapes with
edges, flat ends, fins and flares this put 80 percent (field across the skin) and 96 percent (along it) of the looks
within 3 dB, against 58 and 82 percent as solved. Nothing is changed where the skin rises toward the radar.

Fock's field is that of a wave that comes in square to a cylinder. In two cases the wave comes in otherwise:

- **Slim noses.** Seen from the nose, the skin of a cone or an ogive bends across the way more than along it, and the wave
  closes in from the sides. On metal VV keeps most of the 6 dB that the bend alone would take. With `T` the angle in
  radians by which the skin turns ahead of the fastener, up to where it has fallen by 0.7 of the radius across the way, and
  `R_a` that radius, the loss is multiplied by `max(0, 1 - 2 / (k R_a T))`. The 2 was chosen with other bodies than
  those below.
- **Slanted looks at a tube or a cone.** The wave runs around the tube on a screw line, which bends more than the skin
  does toward the radar, and it mixes VV and HH: P. H. Pathak, N. Wang, W. D. Burnside and R. G. Kouyoumjian, "A uniform
  GTD solution for the radiation from sources on a convex surface", 1981. So a round fastener has some cross-pol there.

A coating weakens VV along the skin, whatever bent it. With `M` the VV that Fock's field gives for the same bend on
metal, a slim nose changes `E_bent` by the same factor as `M`, and the mixing is weaker by `E_bent / M`. So bare
metal goes over into paint and into absorbers without a step.

Checked with a very small half sphere at 89 places on 16 round metal bodies, against the currents of the round-body solver.
Share of looks within 20 degrees of the nose, above the skin and within 20 dB of the strongest, that are within 3 dB:

| Skin | VV as solved | VV corrected | HH as solved | HH corrected |
| --- | --- | --- | --- | --- |
| Bare metal | 87% | 99% | 37% | 65% |
| Paint, impedance 0.03j to 0.05j | 66% | 99% | 35% | 52% |
| Coatings, 0.1 to 0.2 and 0.1+0.1j | 36% | 98% | 65% | 78% |
| Coatings, 0.1j | 27% | 85% | 33% | 38% |
| Coatings, 0.3, 0.1+0.2j and 0.25+0.33j | 17% | 88% | 72% | 80% |

From the sides VV is within 3 dB in 99.6 percent of the looks at metal, and HH in 95. From the rear, past the flat end, VV is
in 93 percent at metal and in 59 to 98 at coated skins, and HH in 41 at metal. HH that misses it is mostly too
weak, below 20 degrees over the skin, and some 14 dB under the strongest HH. On tubes shorter than about two
wavelengths HH can be up to 6 dB too strong at a slant, as the screw line needs some way to form.

With the finer mesh of the usual check, only the smallest plate is solved again. Its change is added to
all four differences, and the usual limits apply to the fastener's own response.

## TE sheets

A nonbranching transmitting sheet can carry different impedance flags on adjacent segments. Its TE trace is continuous across those segments. A TE sheet attached to a PEC body, a branching TE sheet or a free TYPE 2 conductor end is refused. Model a physical conducting fin as a closed contour with finite thickness. The desktop monostatic workflow requires both polarizations, so a TE refusal stops that workflow. A standalone TM solve can support an open conductor.

On a separated sheet and PEC scene, closed consistently oriented TYPE 2 loops can use a combined potential. Where the solver uses a single potential on a closed conductor, it reports that the conductor is not resonance-protected.

## 2-D to 3-D line phase

For current GHOST amplitude-version-2 coefficients, the convention conversion
is **TM: 180 degrees; TE: 0 degrees**. These are local section polarizations,
not fixed global radar channel names. `PSI_HH_DEG` holds the TM
setting because a 2-D file labels TM as HH; for a cylinder along global z
viewed broadside, local TM instead contributes to radar VV.

### Derivation

Both solvers use `exp(+j*omega*t)`, with outgoing `exp(-j*k*r)` and coming-from
look direction d. The 2-D kernel is `G2 = +j*H0^(2)(k*rho)/4`, and its stored
coefficient B omits that kernel prefactor. The standard outgoing 3-D scalar
kernel is `G3 = exp(-j*k*r)/(4*pi*r)`. Integrating G3 along an infinite axis
gives `-j*H0^(2)(k*rho)/4 = -G2`. This follows by substituting
`z = rho*sinh(t)` into the
[Hankel integral representation, NIST DLMF 10.9.11](https://dlmf.nist.gov/10.9.E11).
Consequently, extending the same scalar source density over length L gives
the broadside amplitude `-L*B/(4*pi)` in the infinite-cylinder approximation.

TM's scalar is axial electric field, so that minus sign is the electric-field
mapping. TE's scalar is axial magnetic field: the incident wave travels along
`-d`, while the scattered wave travels along `+d`. The Maxwell relation
`H = propagation_direction x E / eta` therefore adds another minus sign when
converting the normalized backscattered magnetic field to electric field in
the same radar basis. Thus:

```text
F_TM = -B_TM * line_integral / (4*pi)
F_TE = +B_TE * line_integral / (4*pi)
line_integral = integral exp(+2j*k*d.r(s)) ds
```

There is no complex conjugation and no additional universal 45- or 90-degree
offset. The Hankel spreading phase is already accounted for in the conversion.
The legacy defaults differ by -13.1 degrees (TM) and -9.2 degrees (TE).
Those residual rotations have no convention-based justification.

These rotations convert the stored coefficient convention. Finite-end diffraction, curvature, and coupling between the body and the feature can still affect the accuracy of a local line model.

### Slanted looks

For a look tilted by `tau` out of the plane across a straight line, the transverse
wavenumber is `k*cos(tau)`. For an infinitely long bare PEC feature the 3-D field
separates into the two 2-D problems at that wavenumber, but only on the cone of its scattered
waves, which does not point back to the radar. A slanted radar sees a straight line only
through its ends, and there the two polarizations differ. A small gap acts as magnetic dipoles along
and across the line and electric dipoles normal to the skin. With `m`, `n` and `e` for their strength across
the line, along it and normal to the skin, straight back to the radar:

```text
TM: sin^2(phi) * (m + e*sin^2(tau))
TE: n*cos^2(tau) + cos^2(phi) * (e + m*sin^2(tau))
```

For a narrow gap `n` is by far the largest. TE then falls with `cos^2(tau)`, as the 2-D coefficient
of a small gap at `f*cos(tau)` does, and TM hardly changes. `slant_correction` therefore reads TE at `f*cos(tau)`
and leaves TM:

```text
F_TE(f, tau, phi) = B_TE(f*cos(tau), phi) * line_integral / (4*pi)
F_TM(f, tau, phi) = B_TM(f, phi) * line_integral / (4*pi)
```

It interpolates the complex coefficient linearly over the response file's own frequencies. Slants that need a
frequency below the first stored one keep the first stored one.

Against exact 3-D solutions of gaps 0.5 to 3 mm wide and 60 to 120 mm long at 10 GHz, no deeper
than a sixth of a wavelength in the filling, TE is typically within 1 dB up to 45 degrees and 2 dB at 60,
and in 90 % of the cases within 3.5 and 4.5 dB. Without the correction it is typically off by 2 to 4 dB and
by 8 to 14 dB. TM of an empty gap is too weak by the factor `1 + sin^2(tau)`, 3.5 dB at 45 degrees
and 5 dB at 60; most filled gaps come closer. At `f*cos(tau)` TM would be 14 dB too weak at 60 degrees. A gap 6 mm
wide is off by 4 to 8 dB in TE at 60 degrees. Deeper gaps guide waves along their length in TE, which no line coefficient
contains. For coatings `e` is large, so neither rule is right. A flat metal strip wider than about a wavelength
returns `B_TM(f*cos(tau))` instead, so its TM reads `1/cos(tau)` too strong. The
[study of slanted looks](studies/slanted_looks/README.md) has the solutions and all numbers.

### Fade toward edge-on

A line counts only for looks above its skin. `grazing_taper_deg` can weaken it further
by `0.5 - 0.5*cos(pi*a/taper)` at `a` degrees above the skin. The default was 10 and is
now 0. Grooves around a body of revolution, solved exactly with and without the groove,
keep their VV strength 3 to 5 degrees above the skin, where the 10-degree fade made the
line model 10 to 18 dB too weak. An assembly that still asks for a fade is told at how
many looks it takes more than 1 dB. Provenance records that state no value were written
with 10 and are read that way.

### Mirror images and body estimates

Mirror images of points and lines are described with the
[Assembly tab](../../GRIM_Backend/docs/ASSEMBLY_WORKFLOW.md#points-and-lines-on-both-sides), the body
estimate from a mesh with the [PO Solver tab](../../GRIM_Backend/docs/PO_SOLVER_METHOD.md). Both are
calculated in `GRIM_Backend`, with the fields and solvers of GHOST.

### Conversion

`SeamCoefficients.convention` defaults to `native_2d_B`. Native 2-D file loaders
require the current B convention. For analytic or preconverted electric-line
coefficients, construct with `convention="electric_line"`; automatic expansion
then uses 0/0. `coefficients.as_electric_line()` changes TM's sign and marks the
result; calling it again does nothing. It retains the line-integral/(4*pi)
normalization. It does not rotate local polarizations into the radar basis.

Low-level and public field APIs use `psi_tm_deg=None, psi_te_deg=None` for
automatic conversion. Explicit numbers remain absolute rotations of the
supplied coefficients. To apply separate empirical calibration, first convert
with `as_electric_line()`, then supply the residual TM/TE rotations. Automatic
conversion and explicit conversion agree for co-pol and cross-pol fields.

GUI assemblies use the native 180/0 preset and no fade toward edge-on. Saved output
provenance records each line's input coefficient convention and applied angles.

## Certification

The certified BoR entry point checks the touching-pair integration diagnostics
on both the base and fine meshes. Failed, nonfinite or unperformed reported
self-checks reject certification even when mesh-to-mesh fields agree. Survey
solves retain their numerical warnings without claiming mesh certification.

Sharp-feature mesh grading is not a separate accuracy certificate. The 2-D
material-interface angular problem uses positive-real coefficients `1/|mu|`
and `1/|eps|`; for lossy or negative-index media this is a surrogate rather
than the full complex-material eigenproblem. BoR conical tips use the root
`P_nu_D(-cos(theta)) = 0` through the calibrated grading exponent
`min(1, 2*nu_D)`, capped at eight levels. Independent mesh-convergence checks
remain necessary for both choices.

For a homogeneous dielectric body with `|eps_r - 1|` and `|mu_r - 1|` below 0.5, the certified solve also compares the fields every 5 degrees from 0 to 180 degrees, against the complex limits. The mesh error of such a body changes its sign over the pattern, so that two meshes can agree by chance at a few requested angles. Aspects on the axis alone need no more, because the error vanishes there.

The published mesh certificate reports the change between the compared solutions. It establishes agreement at the configured tolerances for those meshes and fields. It does not bound the error against an exact field, particularly at narrow gaps, corners or deep nulls. When a refinement ratio r is available, `estimated_published_error` uses the first-order estimate `delta/(r - 1)`. The comparison gates use the measured change.

The condition gate for combined-coupling formulations accounts for the low-frequency growth of the estimate. It compares the condition estimate multiplied by `max(1e-6, min(1, k_max*L))`, where L is the half-diagonal of the mesh bounding box and k_max is the largest included region wavenumber. The raw estimate is reported as `condition_est_max`. The compared value is reported as `condition_est_gate_value`.

The estimate uses the system after row and column scaling. For partial coatings and for the `core` potential of a closed metal coating it is also balanced between the unknown blocks of the interface sides. All other systems are not balanced. Only a lossy coating on metal that the limit refuses is solved again (see "Second solve of a lossy metal coating").

A reference mesh frequency can only maintain or refine the discretization:
the single-frequency path now includes both the solve and reference frequencies
when choosing the shortest material wavelength.

The minimum-density setting requires at least four panels per wavelength. With the floor disabled, a fixed mesh can have panels beyond the calibrated `|k|L = 3` range. These panels generate a warning, and thin-gap integration refuses pairs over that limit. A small residual can still occur on an under-resolved mesh. Certification checks panel lengths for each polarization, frequency and mesh.

BoR uses graded polar quadrature for self, adjacent and junction element pairs. Each solve checks a sample of these pairs against a finer quadrature. The near-quadrature record separates sharp-pair and touching-pair checks. An included meridian angle below 0.25 degrees or an interior generatrix node on the axis is refused.

Close pairs that do not touch are integrated with twice the points until their blocks change by less than 2e-5. The principal-value blocks (MFIE, impedance and dielectric cross terms) of two elements on one flat face are exactly zero and are not integrated. On a face that is almost flat these blocks are small, and on any straight face one of their four components is zero, so that only rounding is left. A component is therefore measured against at least 1e-8 of the usual size of such a block, or more where the rounding of the coordinates reaches further.

## BoR material interfaces: weighted region equations

Each material interface combines the electric and magnetic boundary equations of its two neighboring regions. With equal weights the discrete equations on a coarse lossless interface can nearly cancel at isolated frequencies. GHOST uses unit-modulus regional weights to stabilize the discrete system. It sets `c_R = exp(-j*15 deg * rank_R)`, ranks regions by `Re(eps_r*mu_r)`, and normalizes the exterior weight to one. Both equations of each region share its weight. Equal-ranked material properties retain equal weights.

For very small contrast the scattered field is a small difference between much larger equivalent-current contributions. Relative errors can grow as `1/|eps_r*mu_r - 1|` even with a small residual. A body of air shows them directly, because it must not scatter at all.

Two properties of the currents matter there:

- **Tips on the axis:** for the azimuthal order `|m| = 1` the current may be nonzero at the end of the generatrix. The charge stays finite only if `rho' J_t + j m J_phi = 0`, so `J_phi = j m rho' J_t`, where `rho'` is the slope of the radius along the generatrix. It is 1 or -1 on a flat end and smaller on a pointed one.
- **Sharp edges:** `J_phi` is the magnetic field along the generatrix, and `M_phi` the electric field along it. Where the generatrix turns, both jump, while the basis is continuous. At each edge of a dielectric interface that turns by more than 15 degrees, the element on each side is split at 5 percent of its length from the edge. The short elements take the jump.

For cones, double cones and cylinders of 0.8 to 2 wavelengths with the automatic 20 panels per wavelength, the largest error of the field is 0.2, 0.4 and 1.0 percent of the body's strongest field at a contrast `|eps_r*mu_r - 1|` of 0.1, 0.05 and 0.02. With 30 panels it is 0.1, 0.1 and 0.3 percent. For a contrast of 0.001 use at least 40 panels or a certified solve.

At `eps_r = 3 - 0.05j` a cylinder and a cone of 0.5 and 0.7 wavelengths have an error of 0.02 percent with 20 panels per wavelength. Without the short elements that takes 80.

## Surface waves and geometry prerequisites

Mesh certification checks actual polynomial intervals per bound wavelength
for both opaque impedance boundaries (TYPE 2/4) and transmitting impedance
sheets (TYPE 1). With the `exp(+j omega t)` convention and transverse decay
`exp(-kappa y)`, opaque boundaries use
`kappa/k0 = -j eps_r Zs/ETA0` (TE) or `-j ETA0 mu_r/Zs` (TM).
The two-sided sheet operator in air instead gives `-2j Zs/ETA0` (TE) and
`-j ETA0/(2 Zs)` (TM). Thin dielectric layer models keep their separate laws.
The physical constants must satisfy `Re(kappa) > 0` and
`abs(Im(beta)) <= abs(Re(beta))`, where
`(beta/k0)^2 = eps_r mu_r + (kappa/k0)^2`. Testing these conditions before
accounting for a complex material index can select the wrong bound waves.

Automatic sizing remains capped at 16 times the material-based density.
Explicit panel requests remain explicit. A mesh that does not resolve the
bound wave can be used for a survey with an advisory, but cannot receive a
mesh-convergence certificate merely because two coarse fields agree.
The panel-rounding allowance is 5% at the nominal 20 polynomial intervals per wavelength.

Shared geometry and mesh welding now require every member of an endpoint
cluster to lie within the physical 1 nm tolerance of every other member.
Rounded spatial cells only locate candidates. Distinct points in the same
cell and chains of nearby points cannot silently collapse a longer element.
BoR junction construction follows this same tolerance; radius snapping uses
the existing numerical axis-zero tolerance rather than drawing proximity.
Both geometry validation searches bound their broad-phase work and support
cancellation. Winding area sums use coordinates relative to a contour vertex.

Direct BoR regional descriptors require one air exterior, unique valid
boundary references, opposite signs across dielectric interfaces, and one
material side for conductor surfaces. Invalid incidence is rejected before
operator construction. Dielectric IDs 900000 and above are reserved for
solver-owned virtual sheet regions; user dielectric IDs must be 1–899999.
This prevents a material definition from being silently interpreted as air.
