# Independent full-wave review for issue 81

These experiments by Codex live only on the review branch. No GRIM runtime code is changed. All commands assume the repository root, Linux, g++ with OpenMP, Python 3.12, NumPy 2.3.5, SciPy 1.17.0 and Matplotlib 3.10.8. Use `sh review-full-wave/run.sh B1` and substitute the experiment number where indicated. The Python scripts use cached reference data. To regenerate the BoR data, move the corresponding ref_*.csv files aside and run `sh review-full-wave/run.sh refs` from a checkout containing tools/GHOST at ababc8cf5.

## Merged builds and review record

[Full wave review record](RECORD.md) links the tested builds to the two merges, collects the open limits and compares the wait for a Full wave estimate with PO timing deferred. Run `python review-full-wave/verify_record.py` to check the pinned commits and the stored evidence.

## Full wave regression

Run `sh review-full-wave/run.sh B2check` to test the submitted solver against Mie, GHOST and double precision. Append `--fine` to require all 362 refined disk looks within 3 dB. Append `--strict` to require that of the default disk mesh too. The latter catches two known failures in 9f3ea0a01. To test a different build, set FW_TREE to its absolute checkout path. [Cases and tolerances](B2-regression.md)

## Issue 81 reports

|Check|Report|
|---|---|
|B1|[Magnetic share and interior probes](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245474843)|
|B2|[Average-field equations and small loss](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245511262)|
|B2 follow-up|[Diagnosis, interior-field remedy and controls](B2-followup.md)|
|B2 exterior|[Sharp disk and exterior resonance](B2-exterior.md)|
|B2 general 3D|[Coupled disk, ogive and four-fin rocket](B2-coupled.md)|
|B2 and B6|[Dielectric CSV, submitted solver and mixed precision](B2-dielectric.md)|
|B2, B6 and C3|[Automated checks, frequency lists and the moving disk null](B2-regression.md)|
|A1|[Whole-body and joined desktop budgets](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245512243)|
|A2|[Three independently meshed bodies](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245737229)|
|C1|[Flat faces, rims and a blind duct](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245595970)|
|C1|[Fin-foot refinement](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245696809)|
|B3|[Thin coated surfaces](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245596947)|
|A3|[Shared-kernel bias](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245650808)|
|B4|[Coating-to-metal junction](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245617445)|
|B5|[Layer model vs scalar impedance](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245598678)|
|B6|[Precision and cancellation](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245618158)|
|C2|[CAD acceptance fixtures](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245651854)|
|C3|[Two-mesh counterexamples](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245597802)|
|D1|[Window, queue and measured resources](D1.md)|
|D1.2|[Mesh replacement, switching methods and retained memory](D1-switching.md)|
|D2|[Batching and symmetry timing](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245697596)|
|D3|[Windows builds and CPU dispatch](D3.md)|

## Reading results

Each row is one look, retaining weak looks. A miss means strictly more than 3 dB in absolute value. Peak is the maximum reference across the sampled angles and both co-polarizations of the run. Weak means more than 20 dB below it. No dB floor or reference filter is applied unless explicitly stated. Console summary columns after the run name give misses, weak misses, weak total, misses with reference change at most 0.5 dB, total meeting that criterion, then the worst absolute difference with its angle, polarization, test, reference, signed difference, depth and reference change. All levels are dBsm. All cuts start at +x toward +y at zero elevation unless indicated. HH has horizontal E in the xy plane, VV has E along +z at zero elevation.

## Methods and limits

* check.py and kernel.cpp implement a new test solver outside GRIM. With exp(−iωt), lengths in wavelengths, J scaled by free-space impedance and z = Zs/η, the electric row is −T J + K M and the magnetic row is −K J − T M. T is the outgoing electric single-layer operator with its divergence term. K is its principal-value curl. A metal CFIE uses the electric row and (I/2 − n×K)J with n×ηHinc on the right. RWG testing uses the ordinary L2 mass matrix. Coatings use z/2 and 1/(2z) times local mass on the respective diagonals. Only edges with both incident triangles coated carry M. A different testing space, normalization or quadrature can change the results.
* Flat facets, double precision unless stated. Near pairs use analytic static inner moments and gradient, 12 outer by 7 inner nodes for the remainder, other pairs 7 or 3 points per triangle. T and unrotated K are averaged with their transposes. For probes the overdetermined solve is QR with 7-point source integration and a block norm of 10% of the electric block. This is a sensitivity test, especially on the thin disk where probes are too close for that rule.
* Sphere references are Codex's direct Mie series outside GRIM. Reported reference change compares orders 36 and 52. Disk references are generated by Codex using GHOST **in GRIM** at ababc8cf5, a separate Fourier solver. The adapter and reference data are outside the product. GHOST's axial +z is mapped to +x, so its meridional VV becomes global HH. The adapter conjugates impedances. Cached files alternate HH then VV at azimuths 0 through 180 by 1 degree. The finer result is used. Reference change compares mesh reference frequencies 1.5 and 3 GHz at fixed physical 1.5 GHz. These changes estimate sensitivity, not rigorous error bounds.
* Disk radius 0.58 wavelength. Thick and thin refer to axial lengths 0.18 and 0.02 wavelength. Suffixes like 0.19 denote generator spacing, not longest side. Exact dimensions, materials and probe coordinates are in the scripts.

For B2 use `sh review-full-wave/run.sh B2`, then `sh review-full-wave/run.sh sensitivity` to repeat the higher far-pair quadrature comparison. For B3 use `sh review-full-wave/run.sh B3`. Sphere suffix m is the number of subdivisions along each base icosahedron edge. The coated sphere radius is 0.44 wavelength. Complex impedances are in ohms with exp(−iωt), so positive imaginary is capacitive. B2 disk labels all, half and two refer to a 100 ohm full skin, +x half with metal elsewhere and +x half beside 650 ohms. React and opposite are 5+150i and 5−150i. Hi and lo are 2000 and 5 ohms. B3 coats only the +x face or both end faces with 100 ohms, retaining a metal rim.

For B6, run `sh review-full-wave/run.sh B6 && sh review-full-wave/run.sh null`. The comparison is single versus double LU **on the same double-assembled operator**, including in the sliver stress. The B6 and null reference-change column gives the difference between double precision and a mixed-precision correction, using a double residual and single LU factors. This is a reproducibility check on the solution of a discrete system. Neither is a physical reference. For C1 the duct is a blind recess on the +x face and rim indicates an extra near-edge ring with local side-wall subdivision. For B4 the run label is the trial resistance on the nominal PEC half in ohms. For B5 labels give dielectric shell thickness in wavelengths.

The synthetic CAD experiment C2 and the vehicle mesher use the Python package triangle 20250106. For C2 run `sh review-full-wave/run.sh C2`. Coordinates in that file are in wavelengths. Recommendations are based on the known construction. Only orientation, incidence, vertex links, lengths and the altitude ratio are computed. For A3 run `sh review-full-wave/run.sh A3` against the B2 data.

## Vehicle checks

Install triangle 20250106 in addition to the packages above. Use `sh review-full-wave/run.sh A2` for new solves or `cd review-full-wave && python A2.py` to recompute comparisons from stored levels. The first command also compares the reflection reduction with a full matrix solve at 0.75 GHz. For the foot refinement use `sh review-full-wave/run.sh roots`. To replay the timing tests use `sh review-full-wave/run.sh D2` with an otherwise idle CPU. Timing varies with hardware and load.

The independent code uses the nominal dimensions from the body definitions in issue 81 comment 8244360513. I reviewed the cost table and chose the numerical method before extracting the geometry. I did not run or reuse the trial solver or mesher. I modeled the bodies parametrically, mapping a triangulated strip onto a revolved profile, using explicit fin surface patches with shared root nodes. This approximates the surface and junctions differently from a Boolean on the trial CAD tessellation. The 84 inch canard and 96 inch straight-wing cases use 1.5 GHz. The 96 inch tail-fin rocket uses 3 GHz and a 12° offset about +x. Data alternate HH and VV, with azimuth 0–180° by 1° inside elevation 0, 10, 20 and 30°. A mesh name contains the side limit in wavelengths then the factor applied to target spacing on the shared fin root. A changed boundary can also retriangulate neighboring faces.

The vehicle tests use the same independently written kernel across meshes, with 5% magnetic, double precision LU and four reflection parities. For these rows only one representative of each symmetry orbit is assembled and no post-assembly transpose averaging is done. A2 uses the 0.20 mesh as the reference. The reference-change column compares 0.24 and 0.20. These are correlated numerical comparisons, not independent truth. Use only the 0.30 rows for scoring. The 0.24 rows record the reference comparison itself. The roots experiment compares two additional trials at similar numbers of edges to that same pair. The D2 timing harness compares equivalent operators, using double assembly and complex64 LU. The reported reference change is the direct complex64 vs direct complex128 difference.

From the review-full-wave directory, `python counts.py` regenerates coverage.csv. Nose and tail mean within 30° of ±x. The conditional sample uses absolute reference change ≤0.5 dB. `python verify.py` checks CSV arithmetic, counts, duplicate looks and image integrity. `python inputs.py` exports the coarse meshes and a sphere as binary STL in inches to scratch/window and reads them back to check closure.

For B1 and B3, `sh review-full-wave/run.sh fin` tests a rectangular fin of thickness 0.02 wavelength, span 0.46 and chord 0.74, attached to a 0.16 by 0.24 support of the same length. The bare case compares shares and probes. The coating cases apply 100 ohms to +z only or to both broad faces, with all other surfaces PEC. The cut is at 10° elevation. The comparator and reference-change estimate use the same external kernel at maximum sides 0.06036 and 0.07509 wavelength. For metal both reference meshes use 5% magnetic. Run labels begin with generator spacing, 0.19 or 0.125, corresponding to longest sides 0.24459 and 0.16863 wavelength. The two reference arrays for each material case are in fin_reference.npz.
