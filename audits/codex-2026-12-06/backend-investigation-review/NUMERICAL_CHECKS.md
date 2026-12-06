# Two independent numerical checks on main 414bb11

## Can an initial backward error above 1e-4 identify an unusable inverse?

A fresh algebraic counterexample uses the shipping HMatrixOperator, HMatrixSystem, HMatrixFactor, condition probes, exact-row gate and solve. The only substituted component is a coefficient oracle for an explicitly known matrix. Neither its inverse nor its residuals were injected. This is a 256-variable algebraic test of the release algorithm. The separate geometry runs exercise the public solver.

The matrix has an ordinary positive diagonal except at two coupled indices. Those indices have small diagonal coefficients and strong, complex off-diagonal coupling. Its full 2-norm condition number is 1.375 throughout. With one index in each spatial half, the diagonal blocks can be made arbitrarily ill-conditioned. The reference is double-precision Dense with the same right-hand sides.

| Small diagonal | Condition of first half | Initial backward error | After first correction | Outcome | Max solution error / peak of Dense |
|---|---:|---:|---:|---|---:|
| 1e-13 | 9.49e12 | 2.47e-4 | 2.33e-7 | solved | 1.82e-15 |
| 1e-14 | 9.49e13 | 2.01e-2 | 5.58e-4 | solved | 2.32e-15 |
| 1e-15 | 9.49e14 | 3.81e-2 | 1.23e-2 | solved | 2.55e-15 |
| 1e-16 | 9.49e15 | 4.97e-1 | 9.89e-1 | condition probe stalled | — |

On the last matrix, placing the two coupled indices in one tree leaf reduces the condition of the first half to 1.37, the first error to 1.01e-16, and gives a solution bit-identical to Dense for the four test columns. Matrix entries and right-hand sides are the same. This demonstrates one mechanism that can cause the observed stall. Whether a particular physical solve will stall still depends on its rounding, tree, probe vectors, and how refinement behaves. A threshold at 1e-4 would incorrectly discard valid cases even if applied after the first correction.

## What if just the stored far factors are rounded to single precision?

I ran a separate 12 GHz physical GHOST solve on the supplied homogeneous lossy magnetic pentagon, fixed P1, 1,579 panels, 3,158 system unknowns, both polarizations, and 180 angles. At assembly validation I rounded each low-rank far factor to complex64 and back to complex128, then replayed the unmodified exact sampled-row gate. Products, coefficients of near blocks, and sample rows remained double precision. I restored the original factors before completing the stock solve. This isolates representation rounding and avoids attributing any complex64 arithmetic effects to storage.

| Polarization | Stock scaled row error | Scaled row error after rounding | Release limit | Maximum persistent payload saving on this operator |
|---|---:|---:|---:|---:|
| TE | 1.18e-12 | 2.01e-8 | 1e-11 | 8.22 MiB |
| TM | 1.31e-12 | 2.09e-8 | 1e-11 | 8.24 MiB |

There were 25 far lists and 64 exact sample rows per operator. Uniform single-precision far-factor storage fails the existing coefficient-accuracy gate by roughly 2,000 times on this case. The restored stock factors passed and produced fields. The experiment measures coefficient validation and potential array storage only. It gives neither a rounded-field accuracy estimate nor an observed whole-process memory saving.

## Reproduce

Run from the root of a checkout of main 414bb11 containing a copy of this audit directory, with GHOST's NumPy and SciPy requirements installed.

```sh
A=audits/codex-2026-12-06/backend-investigation-review
export PYTHONPATH=tools/GHOST OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python "$A/refinement_witness.py" --out "$A/refinement_witness.json"
python "$A/far_storage_witness.py" "$A/dielectric_pentagon.geo" "$A/far_storage.json" --ghz 12
```
