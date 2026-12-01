# Accuracy and cost of using a local frame for every adaptive pair

The v1 patch selects accurate coordinate projections using the relative height of a pair. On one near-collinear pair just outside that switch, both main and v1 refuse a tractable integral. Forcing v1’s decimal precomputation for every pair reaching `thin_gap_moments` corrects all four evaluations. This is a research sensitivity. It uses the existing quadrature, `rtol=1e-9`, depth cap 24, native libraries and field solver. `trial.py` selects the arithmetic in memory.

## Integral checks

The panel pair is case `3-1` of `patchcheck/check.py`, translated to `off=3`. The 1 mm source is at 219°, both panels are reversed, and the nominal height is `7e-6` times the panel length. For real `k=81` and lossy `k=126.2-4.2j`, we requested both single-layer and normal-derivative blocks using each normal convention. On main and v1, all four refuse at depth 24 with estimated errors of `1.385e-9` through `1.951e-9`.

The all-frame trial returned all four. Direct 128×128 and 256×256 Gauss rules integrate the unsplit Hankel kernels on literal coordinates, with high-precision affine numerator coefficients. Worst relative discrepancies against the 256×256 result were `7.34e-15` on S and `1.77e-13` on K. The largest reference spreads were `2.05e-15` and `2.93e-14`. In the genuine near-overlap control, all three variants refused with estimated error `0.508` at depth 24. The independent electrostatic K00 check for this control is in `../guard/results/hard-control.json`.

## Full-job cost and coverage

Fixed Dense P3, 3 GHz, both polarizations, 180 angles, one CPU and one BLAS thread. Wall time includes starting a fresh Python interpreter, generating input and writing the fields. Peak RSS is Linux `ru_maxrss`. Raw fields, `.geo`, metadata and wall records are in `results/`.

| Geometry | Main | Selective v1 | All adaptive pairs | Coverage and fields |
|---|---:|---:|---:|---|
| Held, 8 PPW/12 layers, 621 panels | 9.13 s / 572 MiB | — | 8.42 s / 578 MiB | Eight fresh interleaved jobs; separate counted run recorded zero adaptive calls. Every field bit-identical. |
| Held, 5 PPW/8 layers, 511 panels | Refused in independent guard review | 6.13 s / 411 MiB | 6.18 s / 412 MiB | One fresh counted job per variant. Both made two calls of two pairs. Fields bit-identical to one another and the archived applied-patch solve. |

The 8 PPW timings measure host variation on an unaffected path. On the 5 PPW fixture four adaptive pair evaluations suffice. That job cannot establish the cost on a body with many close interactions.

## Mixed batch

For 64 ordinary inclined and 64 near-collinear pairs, the median wall time of eight repeated calls after warmup was 2.295 s main, 41.63 ms v1 and 42.99 ms all-frame. The last two ranges overlap (40.00–43.23 ms and 41.97–44.99 ms). The near-collinear cases dominate the advantage over main in this selected batch. Job dimensions, wavelengths and repetition counts in this test do not establish a whole-solve speedup.

Of the 128 controls, the largest main/all discrepancy in K occurred on pair 47. A separate 256×256 Gauss integration gives K-block norm `1.815e-15`, main relative error `3.69e-8` (absolute `6.70e-23`) and v1/all relative error `1.08e-13`. The reference spread is `2.15e-14` relative. The estimator tests changes on individual subintervals with an absolute floor. No field effect has been measured for this tiny term.

Removing the cutoff merits comparison with a robust scale-aware switch. The active whole-job fixture contains few adaptive pairs and the direct batch contains only two families. Real geometries with many close boundaries, multiple workers and Windows remain untested. Neither the cutoff’s reliability nor the all-frame cost is established over the supported geometry range.

## Reproduction

Use `GRIM_ROOT` for a release-tree export at `394f782` and `SURVEY` for the directory of Claude's `8a05f68` survey rebuttal with the sibling discretization study available. Use the release Python environment with NumPy, SciPy and mpmath. These commands overwrite only records in this directory's `results/`. Pin to available CPUs if conducting timed comparisons.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
for mode in main v1 all; do python pair.py "$mode"; python batch.py "$mode"; done
python runner.py
COUNT_PAIRS=1 python whole_job.py all coverage
python five.py
python batch_check.py
python score.py
```
