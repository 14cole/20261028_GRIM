# Current interpolation and independent checks

[Solver](trial.py) · [Flux maps](flux.py) · [Corner and refinement tests](audit.py) · [Results](audit.csv) · [Geometry](geometry.csv)

![Flux directions and integrated divergence on the first projected fin patch](patterns.png)

Q shows the effect of one outward unit of boundary flux. The other panels show changes that carry no flux across the patch boundary. Normalize each slope and final pattern to a largest absolute triangle divergence integral of one. Arrows indicate direction only. Values are rounded independently.

## A current on each patch

The unknown on an edge is the integrated outward normal component of surface current. On a shared edge the two outward fluxes have opposite signs. Preserve the original 168 junction fluxes, every other patch boundary flux and all the wall and seam coordinates. Only the four fluxes inside each fin patch change.

Number the four corners in boundary order with indices modulo four. On [Round 14's two surfaces](../../PO_REVIEW_14/R2), the center is one of the closest points on opposite diagonals. Let those points have fractional coordinates u and v along 0→2 and 1→3. Project along the normal to both diagonals. Both centers project to the same point O. The four projected triangle area fractions fᵢ sum to one. Their areas are strictly positive here.

On child i let qᵢ be the outward flux on the boundary from i to i+1. The flux on the edge from i+1 to O is rᵢ. The third edge carries −rᵢ₋₁. Then qᵢ + rᵢ − rᵢ₋₁ is the integrated divergence. Put d = Σ qᵢ. A radial current proportional to position relative to O carries fᵢ d through each boundary edge and zero through each radial edge. Remove that part first.

The four remaining boundary fluxes sum to zero. Integrate them around the boundary to obtain a stream function ψ, using ψᵢ₊₁ − ψᵢ = qᵢ − fᵢ d. Any additive constant cancels. Choose ψ at O by averaging linear interpolation down both diagonals. The weights at the four corners are (1−u, 1−v, u, v)/2. Set rᵢ = ψ(O) − ψᵢ₊₁. This defines **Q**, with no free interior flux. Its divergence integral on each triangle is fᵢ d. On the projected patch it reproduces a constant current plus a uniform radial dilation. It generally approximates other linearly varying currents.

Carry these signed fluxes to the actual triangles and use a Rao–Wilton–Glisson basis there. This is the affine flux-preserving Piola map on each child. Divergence fractions apply on the projection. The physical current vectors depend on the surface. The interpolation specifies fluxes on triangulated patches and uses no bilinear surface kernel.

## Let the current adjust

The following spaces are fixed by patch geometry alone. Each is tested in the same four-triangle equations per surface.

* **L** adds one local circulation to Q. Increasing all four rᵢ equally leaves every child divergence unchanged.
* **G** adds two charge slopes to Q. For projected triangle centroids cᵢ and weighted mean c̄ = Σ fᵢ cᵢ, require divergence increments fᵢ (cᵢ − c̄) · a. Each of the two components of a is free. Recover radial flux increments by cumulative sums around the patch and remove their mean. Orthonormalize these two columns.
* **D** adds both the circulation and the slopes to Q. Choose the last independent radial flux pattern perpendicular to those three columns. It also changes the child divergences.
* **X** leaves all four radial fluxes unrestricted.

For each of four cyclic sectors, lift reduced currents into the unrestricted sector with a sparse map V. After eliminating the round ends, solve Vᴴ B V y = Vᴴ b. Recover the physical current from V y and use the original complex radiation functional. Each new coefficient is independent within its sector. This retains global coupling among all interior modes. A local solve on one patch would omit interactions. The projected residual tests stationarity against the allowed currents. The larger residual measured against all X rows depends on the normalization of the edge basis.

## Geometry and algebra checks

Relabel each quadrilateral in all four cyclic orders with both windings. Reverse radial signs when reversing orientation. Test the Q map directly and compare the orthogonal projectors for the L, G and D enrichments. Verify the divergence shares for all four exterior unit fluxes. Integrate the outward flux of random complex affine radial currents along all eight projected edges and check the four interior predictions. Independently compare the space of divergence increments to direct integration of linear functions. [Results](audit.csv) include every patch of A on both grids and a second swept geometry B. No B field solution enters this experiment. The separate sector test verifies that the physical flux map preserves each sector. The two nine-cell X fields and root vectors also have a [prior solve](../../PO_REVIEW_14/R2) for replay.

The 12-cell mesh uses the same generator as the nine-cell mesh. Each fin has 42 spanwise strips and 54 tip patches. The checks invert the winding reversals of the side and end strips, recover both grids from the same root and tip coordinates, and confirm identical tips and root edges. The largest corner discrepancy from the common ruled surface is below 5 × 10⁻¹⁴ m. Linear interpolation between corresponding root and tip points defines a common bilinear surface for each strip.

For one four-corner patch, the projected triangle pair and projected bilinear surface cover the same convex quadrilateral. Two convex combinations of the corners with the same projection have weight difference proportional to (1−u, −(1−v), u, −v). The positive and negative sums of that vector have magnitude one. The absolute proportionality factor is at most one because both combinations are convex. Thus the distance between the two physical points is at most the distance between the closest points on the diagonals. Applying this bound on each grid through the common bilinear surface gives a two-sided geometric distance below 4.252 µm, including the generator rounding. This is a distance between surfaces. It supplies no bound on the scattered level.

## Working memory

For the finer mesh [windows.py](windows.py) stores the round-to-triangle Green coefficients in two overlapping windows. The mixed term of order h uses absolute orders |h|, |h−1| and |h+1|. Retain indices 0…20 first and 19…41 second. Both passes evaluate the original kernel through the full order. The tabulation, row interpolation and angular cutoff stay the same. The extra pass limits peak memory.

An independent calculation of a 50 × 11 sample table checks orders 0 through 41 with near and far samples. Compare every lookup as used by positive and negative modes against direct tabulation. The normalized maximum absolute difference is stored as `window_check` in [A_S.npz](A_S.npz).

## Reading the diagnostics

In [timing.csv](timing.csv), `residual` is the relative Frobenius residual of the reduced solve and `projected` comes from retesting the unrestricted system's residual with Vᴴ. Both divide by the reduced drive norm. The `rich` entry uses the unrestricted residual divided by the unrestricted drive norm. These three columns use the largest ratio across the four sectors. Each sector includes all incident directions and polarizations. The `commute` column checks the largest absolute entry of the difference between the two orders of prolongation and sector reconstruction.

The [audit](audit.csv) reports the largest absolute discrepancies in the matrix and subspace tests. The affine test divides the largest error by the largest directly integrated test flux. The two X replay tests divide by the largest magnitude in the matching Round 14 archive. These test the implementation and the consistency of the stored data. They cannot determine the physical error.
