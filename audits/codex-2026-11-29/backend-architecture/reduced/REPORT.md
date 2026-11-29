# Frequency-local current subspaces on a fixed GHOST mesh

Five direct anchor solves across 2.4–2.8 GHz produced a shared 96-dimensional current space within each polarization. At two held-out frequencies all 720 angle/polarization cases passed the three existing linear residual thresholds on the original 512-dimensional equations. Three anchors on the same band and the same two test frequencies passed zero cases at rank 96. A compact current representation can work on a local band. Its reliability varied enough that anchor spacing, output agreement and training singular values alone cannot certify a solve.

## Experiment

The geometry was an asymmetric, smooth lossy dielectric cross-section in meters with relative permittivity 3.10 − 0.35i and relative permeability 1.25 − 0.05i. Its discretization had 256 straight panels with P1 densities, 256 nodal exterior density coefficients and 256 nodal interior coefficients for each of TE/VV and TM/HH. The 180 incident/monostatic directions were 0°, 2°, …, 358°. Sixteen separate double-precision Dense frequency runs produced 5,760 full-equation reference columns. All direct runs passed the production quality gate with condition estimation enabled. Across every frequency and polarization the ordered node coordinates and element endpoint indices matched byte for byte. The dielectric formulation puts the two densities in the same first-half/second-half order for both polarizations. Geometry, units, phase origin and incident directions remained fixed throughout. There was no translation or interpolation of coefficients between meshes.

For each band and polarization, the experiment concatenated the normalized direct current vectors for every incident angle at the training frequencies. A complex singular value decomposition gave an orthonormal basis U for that polarization, shared across angles and frequencies in that band. Each test frequency was strictly inside its training interval and was excluded from that basis. With A and B assembled at the test frequency, the reduced method solved the tall least-squares problem minimizing the Frobenius norm of (A U Z − B) after row equilibration, using pivoted QR. It reconstructed currents as U Z. Every test used the original held-out right-hand sides and the original full operator. Each source frequency was solved independently for the reference, including frequencies used only for testing in the corresponding experiment.

The three checks were relative two-norm residual ≤ 1e−6, physical normwise backward error ≤ 1e−12 and equilibrated normwise backward error ≤ 1e−12. The script formed A(UZ) − B directly, using the row and column scaling from the production condition estimator. It also applied GHOST's full exterior far-field projection at that frequency and compared with the raw complex public export. Neither magnitude nor phase was fitted. Peak-normalized field error is max over angles of |Fᴿ − Fᴰ| divided by max over angles of |Fᴰ|, taken separately per channel and frequency. Current error is the worst column's relative Euclidean error. These are comparisons against a fixed discretization. Neither mesh convergence nor agreement with a physical experiment was evaluated.

## Results

Each row reports the worst error over two held-out frequencies, both polarizations and all angles. The three- and five-anchor rows for 2.4–2.8 GHz share exactly the same test frequencies.

| GHz, training → held out | Rank of 512 | Columns passing / 720 | Relative residual | Equilibrated backward error | Current error | Complex field error |
|---|---:|---:|---:|---:|---:|---:|
| 2.4, 2.6, 2.8 → 2.45, 2.65 | 96 | 0 | 1.3e−6 | 4.6e−9 | 9.0e−7 | 3.6e−9 |
| Same | 384 | 0 | 2.7e−7 | 8.4e−10 | 2.1e−7 | 2.0e−10 |
| 2.4, 2.5, 2.6, 2.7, 2.8 → 2.45, 2.65 | 96 | 720 | 2.3e−10 | 9.89e−13 | 1.1e−10 | 2.7e−13 |
| 2.49, 2.50, 2.51 → 2.495, 2.505 | 96 | 644 | 4.0e−10 | 1.6e−12 | 2.6e−10 | 3.9e−12 |
| Same | 192 | 720 | 1.9e−10 | 8.0e−13 | 2.0e−10 | 1.0e−12 |
| 2, 7, 12 → 4.5, 9.5 | 96 | 0 | 5.4e−2 | 8.7e−4 | 2.5e−2 | 1.1e−2 |
| Same | 384 | 0 | 8.1e−5 | 1.2e−6 | 1.2e−4 | 1.2e−7 |

For the five-anchor band, increasing the rank to 128 lowered the worst equilibrated backward error to 7.20e−14. At rank 81, selected by the commonly used 1e−10 relative training singular-value threshold for both polarizations, zero of 720 passed. Full-rank controls passed on every angle in every band, with worst equilibrated error 6.15e−16. Scoring 2.5/2.7 GHz as additional independent test frequencies for the three-anchor 2.4–2.8 GHz case gave the same failure through rank 384. Ranks between the reported tested values were not searched exhaustively.

## Work and practical implications

The method needs the full held-out matrix in this version. It costs approximately O(n²r) to apply that matrix to r basis vectors, O(nr²) to factor the reduced least-squares system, O(nrm) to solve and reconstruct m right-hand sides, and O(n²m) to verify every reconstructed column with a fresh matrix product. Sampling and certifying a full Dense anchor retains the existing O(n³) factorization and O(n²m) batched solve. The experiment also computed the full direct answer at each held-out tone as an independent oracle. A deployed method could omit that oracle if it provided its own trustworthy condition estimate, residual checks and fallback.

At five anchors the current snapshots take 7.03 MiB per channel before SVD and the rank-96 basis takes 0.75 MiB per channel in complex double precision. A 512-square complex matrix takes 4.00 MiB per channel before any other allocations. These are component sizes. This experiment retained all captured direct reference matrices and fields for offline cross-checking, so its process peak would misrepresent the working set of a production implementation.

At 2.65 GHz on this host, the two production assembly calls took 0.622 seconds together, including reuse of exterior/interior quadrature across polarizations. Creating the Dense factor and solving all 180 columns with its checks took 42.96 ms for VV and 41.69 ms for HH. The corresponding rank-96 projected solve, original-equation check and far-field projection took 27.8 ms and 27.9 ms. The two five-anchor training SVDs took 0.700 seconds together, on top of computing the direct anchors. These are single stage timings from an instrumented run. The reduced method borrowed the reference's equilibration and did not independently certify conditioning, so these timings cannot support a production speedup claim. At this size both full assembly and independent conditioning would still matter.

Keep the prototype as a restricted research option for users with many closely spaced frequencies on a single fixed mesh. Before implementing it, a fair comparison requires actual production-sized sweeps, neighboring-frequency anchor selection with exact failure fallback, an independent condition estimator and whole-job timings that charge training, validation and rejected approximations. The evidence supplies no improvement for a single frequency, generic 2–15 GHz sweeps or RAM-limited whole-matrix assembly. Changed meshes, material resonances, coated/PEC compositions, multiple regions, unfixed panel numbering and three-dimensional geometries remain untested.

## Reproduction and evidence

Use the unmodified production tree from main 0ebf02758a37f65237cc5fbadea7dda5f31b1892 and a Python environment containing NumPy, SciPy and GHOST's dependencies. The script creates its output directory. Set all backends to a single thread and pin to an available logical CPU if pinning is supported.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  python trial.py /path/to/20261028_GRIM rerun
python summarize.py rerun/results.json > rerun-summary.json
```

The results/ directory contains the generated geometry, 16 original public .grim exports, per-frequency timings and per-rank maxima in results.json, and per-angle complex prototype fields in heldout-fields.npz. NPZ keys encode the training plan, frequency in GHz, polarization and basis rank. summary.json extracts the comparisons shown above. The reproduction command changes only the named output directory and installs temporary Python instrumentation around production assembly and solves.
