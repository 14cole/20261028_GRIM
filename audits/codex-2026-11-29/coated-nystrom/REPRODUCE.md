# Reproducing the coated-boundary research

Main commit 0ebf02758a37f65237cc5fbadea7dda5f31b1892 supplies the shipping GHOST backend. All prototypes and instrumentation are confined to this audit directory. Use a clean working copy for reruns, since some scripts regenerate files in named results folders and others require new output destinations.

First verify the checked-in files and extract the raw records. The dedicated verification script reads numerical data, performs comparisons and does not start a new solver job.

```bash
sha256sum -c SHA256SUMS
for f in evidence/*.tar.xz; do tar -xJf "$f"; done
python verify_evidence.py
export CHECKOUT=/absolute/path/to/20261028_GRIM
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
```

| Directory | Entry point | Contents |
|---|---|---|
| fixtures | README.md | Literal .geo inputs, CCW reference vertices, material records, generation script and dimensions |
| analytic | REPORT.md | Coated-circle complex modal reference, independent radial integration, exact limits and geometric faceting control |
| reference | README.md | Linear and quadratic GHOST meshes of the actual polygon fixtures, per-angle residuals and raw fields |
| nystrom | README.md | Prototype, physical conventions, singular quadrature, boundary equations and direct-control runs |
| adaptive | REPORT.md | Frozen mesh-selection algorithm, caps, all-angle refinements, real file import/export and extrapolated stopping-rule negatives |
| shipping | REPORT.md | Stock Automatic/Dense/Compressed with native libraries and matched-rule refinement sequences |
| physics | REPORT.md | Off-boundary identities and energy balance from solution traces |
| resonance | README.md | Exact internal mode frequencies on rectangles, refined native PEC/dielectric and analytic circle references, angular fields |
| guard | REPORT.md | Overdetermined formulation, fitted and independent check points, ablations, field errors and costs |
| guard-ordinary | REPORT.md | Fixed-mesh cost of the stabilized formulation on the two ordinary asymmetric cases |
| scale | REPORT.md | A separate 15 GHz electrical-size control, same literal polygon, 180 directions and independent cubic GHOST references |

For a full independent test, calculate the fields before reading the archived results. Use the specified contour vertices, units, signs and phase origin. On polygons choose independent mesh sequences and compare the complex fields in both polarizations. On the resonance fixture, include the exact analytic frequency and frequencies just to either side. Introduce another set of physical probe points that did not participate in solving the system. Check CPU allocation, numerical-library versions and shared-memory constraints when comparing wall time or peak process memory.

environment.json records the Linux host and the GHOST library hashes. Some scripts use taskset to pin a CPU; choose an available CPU on the reproduction machine. The measurements charge the work described in the relevant report. Python import time is generally outside wall clocks and contributes to process peak RSS. No run emulated a 32 GB Windows desktop.
