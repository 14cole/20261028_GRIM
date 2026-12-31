# Separating integration from current refinement

[Current coordinates and residuals](../R1/method.md) · [Quadrature and local block checks](../R2/integration.md) · [Signed incidence assembly](correct.py) · [Interaction tests](interaction.py)

Repeat every R1 trial on the same original tapered drawing A. These are 21 projections for each integration choice. The physical surfaces and signed edge arrays agree exactly. The mixed triangle-to-round operators, round ends and drives stay fixed to roundoff. R2 independently checks the change in the assembled band.

|Label|Integrator for the triangle band|
|---|---|
|base|R1 uses 7, 25 and 144 points for the three rules.|
|higher|R2 uses 12, 36 and 256 points, keeping pair classification fixed.|
|direct|Start from higher. Substitute R2's independently integrated blocks for all 13,104 self terms and 19,560 distinct shared-edge pairs, including both directions.|

The direct substitution retains higher integration on shared vertices and disjoint pairs. It leaves testing and excitation outside this band unchanged. This last test uses the saved local blocks of R2. Recompute those with the R2 runner to repeat the block integration itself. R6 independently rebuilds the higher-order matrix for its full rerun.

Construct a signed incidence matrix B mapping each global edge coefficient to its local outward flux on each of its adjacent triangles. Assemble the difference D of all local 3 × 3 blocks in triangle-local order. Use an ordinary transpose for the reciprocal off-diagonal block. Contract Bᵀ D B, check transpose symmetry and the fourfold sector reduction, then insert the sparse update into a private copy of each higher sector before applying the current basis. This assembly is independent of R2's per-block sign multiplication. Replay all three endpoint fields and all their complex root vectors against R2. Use the unaltered operator for the next projection.

## Reading the comparisons

* [Higher](levels.csv.gz) and [direct](direct/levels.csv.gz) list trial minus F871 in dB, peak depth, the four reference levels, signed complex amplitudes and current discrepancies. The earlier eight-control range and component screen refer to the same original taper. Follow the R1 definitions for all level, step, timing, endpoint and screen files.
* [Higher minus base](integration.csv.gz), [direct minus base](direct/base.csv.gz) and [direct minus higher](direct/higher.csv.gz) hold each current space fixed. Here the reference column is the earlier integration result and the depth uses that cut peak. Gains and losses count changes in 3 dB passes against F871. The two signed errors refer to F871. The root change divides the complex difference norm by the earlier norm.
* [Steps under all three rules](interaction.csv.gz) hold a pair of current spaces fixed. For each rule take second minus first, using all 168 root currents. The range is the largest minus smallest of the three signed dB steps. The flip3 column reports a change in the 3 dB verdict on the step itself. The all_large count requires a step over 3 dB with the same sign for each integration. Depth uses the first space with direct blocks.
* For **base_amp_dominates**, compare the magnitude of the complex amplitude change along the direct refinement step with the larger of the two magnitudes of the direct minus base integration changes at its endpoints. Count cases where refinement has the larger effect. Repeat in the full complex root-vector norm for **base_root_dominates**. The higher columns replace base with higher in the same tests. This compares sensitivities at two resolutions, without division by a near-zero return.

Costs in the direct timing file include loading and projecting the corrections in the full sweep. The higher assembly is shared. The recorded peak includes R2's four endpoint solves in the assembly process. The shared CPU and elapsed build figures subtract their time. These timings describe the experimental workflow. They exclude plot generation, the earlier reference runs and recomputing the archived blocks.

## Does one current pattern explain the integration shift?

The large T8 sensitivity motivated this diagnostic after the level results were available. It is an exploratory test. The [calculation](pattern.py) retains the first quadrant only and uses every polarization and elevation. Fit 54 columns at 0°, 10°, …, 80°. Evaluate 54 separate columns at 5°, 15°, …, 85°. Each column of X is a difference of 168 complex junction fluxes at the same incident look. Compute its leading left singular vector u on the fit columns only. Evaluate ‖X − u(uᴴX)‖ / ‖X‖ on the other columns. Rotate the vector by matching the physical edge midpoints at quarter turns and resolve its squared norm into the four Fourier sectors. The invariant fraction measures the part unchanged by a 90° rotation.

For a reciprocal monostatic calculation a rank-one complex symmetric change of the inverse matrix has form αvvᵀ. Its contribution to the complex return for drive d is proportional to (vᵀd)², and the corresponding current change is proportional to v(vᵀd). If the root trace preserves a nonzero component of that pattern, the projection q = uᴴX on each column should satisfy ΔE ≈ c q² for a common complex scalar c. The transpose in the reciprocal return explains why this is a complex square. Fit c by complex least squares on the 54 fit columns. Compare against a separately fitted c′ |q|² that discards phase. Test both expressions on the 54 held columns using a relative complex two-norm over the entire held set.

Repeat on direct minus higher and direct minus base. In locked rows keep u from higher minus base, fitting only the new scalar on the fit columns. Unlocked rows fit a new vector and scalar. The leading fraction always describes the best fit on that pair of integration choices. Alignment measures the absolute inner product between that fitted direction and the direction used. See the [summary](pattern.csv) and [complex changes](pattern.csv.gz).

This calculation uses the actual change of junction currents at each test look. It tests whether a single pattern can account for the change, with no use of that look's far field in the fit. It cannot predict the true field from one run. The reciprocal rank-one model is a sufficient explanation for the observed relationship. It does not prove a single pole, distinguish an internal resonance from a discretization artifact, or authorize deleting a current mode.
