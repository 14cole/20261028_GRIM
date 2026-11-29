# Running the backend experiments

Use a Linux x86-64 checkout of 14cole/20261028_GRIM at 0ebf02758a37f65237cc5fbadea7dda5f31b1892 as the production reference. The research branch contains the same production sources. The experiments use NumPy and SciPy and the dependencies needed to import GHOST. Recorded library versions, shared object digests, CPU and cgroup limits are in environment.json.

The source files and reports are directly readable in Git. The files under evidence/ hold the exact geometry, field arrays and raw measurements for each study in a lossless tar archive. From the directory containing this document, verify and unpack them into a working copy before running the individual comparisons. The extracted directories have the names expected by the scripts.

```bash
sha256sum -c SHA256SUMS
for archive in evidence/*.tar.xz; do tar -xJf "$archive"; done
export CHECKOUT=/absolute/path/to/20261028_GRIM
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
```

| Directory | Numerical question | Start here |
|---|---|---|
| alternative | Can a different discretization directly solve a single frequency on exact straight edges? | README.md |
| nystrom-crosscheck | Does a finer native reference and a translation preserve the complex field comparison? | README.md |
| tolerance | What happens to speed and RAM when both methods must meet tighter error thresholds? | REPORT.md |
| transmission | How well does a different full-wave representation enforce both dielectric interface conditions? | REPORT.md |
| angular-modes | Can 181 or 360 physical incidences be represented with fewer angular solves than GHOST's existing QR? | REPORT.md |
| frequency-assembly | Can a sweep reuse matrix construction at held-out frequencies? | REPORT.md |
| continuation | Does reusing a previous LU pay after all residual evaluations and fallbacks? | REPORT.md |
| reduced | Does a low-dimensional current space at neighboring frequencies pass the original equations? | REPORT.md |
| adjoint | For two fixed receivers, can an adjoint replace many forward right-hand sides? | README.md |

Each directory supplies its own command with the relevant inputs and flags. Some scripts regenerate files in their current directory. To preserve the published evidence, run them in a fresh copy. Select an available CPU where the scripts show a pin or allow a CPU environment variable. The original single-thread experiments used different logical CPUs and could overlap on the same 4-core allocation. Pair timings within a study; absolute times from different studies have different measurement boundaries.

For an independent rerun, generate the geometry and fields first, then use the archived arrays for cross-comparison. Preserve the complex amplitudes, angle order, phase origin, frequency, polarization, literal edges and public normalization. Equation residual tests on an approximate matrix, convergence of fields across meshes, and agreement with analytic fields answer different questions. The study uses each where applicable.
