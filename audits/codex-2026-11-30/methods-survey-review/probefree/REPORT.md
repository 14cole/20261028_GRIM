# Probe-free combined-field tests on the blind square and the non-star-shaped U

The earlier Maue combined-layer prototype resolved the exact higher mode and the non-star-shaped PEC body where the deterministic extinction probes failed. Its own polygon discretization remains limiting; the U needed 512 points to reach a 1e−4 relative error. These are fixed-discretization checks on specified objects, with no general tolerance guarantee or new backend recommendation.

The file kress.py is byte-identical to the prior study at bbbccc068e1ccfda2e35becaa6731fa14bc26e18, path audits/codex-2026-11-30/discretization-frontier/cfie/kress.py, Git blob 85dda664178cc6eae222fc382e6989dbe5e6d8f9, SHA-256 4b70c981b834f1a55f85f6c916b01af57fcccbc0977d23ff71cf491c524905e0. bare.py applies its exterior combined double and single layers (D + i k S) to a bare PEC. The TM equation imposes zero total field. The TE equation imposes zero normal derivative, using the independent normal trace of the combined potential. The existing routine regularizes the hypersingular integral using Maue's tangential derivative identity. The measurement uses the original far-field normalization and phase, static diagonal corrections, quadratic grading on literal edges, and zero extinction rows. All 180 directions and both polarizations were scored with no phase fit.

| Geometry | Global nodes | TE discrepancy | TM discrepancy | TE condition estimate (1-norm) |
|---|---:|---:|---:|---:|
| Translated circle, first interior Dirichlet mode, analytic cylindrical harmonics | 64 | 4.26e−15 | 1.91e−15 | 19.3 |
| Convex square, exact (40,40) interior mode | 768 | 6.76e−6 | 9.48e−6 | 4,234 |
| Same square at +1e−5 frequency offset | 768 | 6.63e−6 | 9.45e−6 | 4,234 |
| Same square, exact frequency | 1,280 | 2.02e−6 | 3.06e−6 | 11,961 |
| U, 4.85 GHz | 256 | 3.64e−4 | 3.30e−4 | 10,435 |
| U, 4.85 GHz | 512 | 9.03e−5 | 8.38e−5 | 42,878 |

Numbers are maximum absolute complex-field differences divided by the per-channel reference peak. Refer to ../modes/REPORT.md for identical geometry, Galerkin-reference meshes, original CHIEF fields and probe placement. Between the two GHOST P3 reference grids, the square moved by 2.36e−6 TE and 9.55e−8 TM; the finest probe-free TE discrepancy is comparable with that spread. The U reference moved by 1.91e−7 TE and 9.85e−9 TM. The detuned square used one independent P3 reference mesh. On these polygons the worst linear residual was 2.44e−13. Increasing node counts improves field agreement and increases the TE condition estimate; the equation alone does not remove corner discretization error.

The largest candidate took 10.1 seconds internally and 563 MiB in this shared Linux environment, one thread. On the U at 512 nodes the values were 1.72 s / 139 MiB. Each run used one process, including geometry, both 180-angle field arrays, reference I/O and NPZ export, excluding interpreter startup. This was a correctness experiment with preset counts. General speed and peak-memory advantages require complete jobs, charged accuracy checks and comparable references.

**Decision.** This provides a concrete probe-free alternative for the TE failure and a control for future work on the close coated gap and material junction. It merits a further controlled test integrating close-face quadrature and density resolution. Qualification on open sheets, arbitrary material junctions and closely facing mixed-material surfaces remains open.

## Reproduction

Use the sibling modes/results reference directory or pass --ref-root. Set OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1 and MKL_NUM_THREADS=1. From this directory run the commands below. All arrays and independently evaluated table scores are included in results/. The smooth circle reference uses fifty cylindrical harmonics, exact PEC TE and TM coefficients and the analytic two-way translation phase.

```sh
python bare.py circle 64
python bare.py u 256
python bare.py u 512
python bare.py square 768
python bare.py square 1280
python bare.py square 768 --offset 1e-5
python verify.py
```
