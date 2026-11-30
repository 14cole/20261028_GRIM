# Reproduce or independently challenge the study

Use a 64-bit Linux Python environment, preferably the project pins and Python 3.12. The numerical prototypes target 2D scalar TE/VV and TM/HH where indicated. Some programs use the Linux resource API. The measured machine had four CPU equivalents and a 16 GiB cgroup limit. New prototypes were not benchmarked on Windows or a physical 32 GiB desktop.

Download and extract `EVIDENCE.zip` into an empty writable directory. It contains each study directory, literal geometries, experiments, recorded refusals, raw complex fields, run records, readme files, verifiers and this overview. The SHA-256 of each payload file is in `EVIDENCE-SHA256SUMS` within the archive. The Git branch also provides browsable reports and numerical source. Paths in the study reports refer to the extracted tree.

From the extracted directory, run:

```sh
sha256sum -c EVIDENCE-SHA256SUMS > verified-files.log
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python crosscheck/VERIFY_HEADLINES.py --output /tmp/discretization-headlines.json
python fdfd/verify.py
python airfoil/verify.py
(cd multipole && python verify.py --mfs ../mfs/results)
(cd multipole/proxy && python verify.py)
(cd mfs && python verify.py)
(cd pulse && python score.py)
(cd literature && python verify.py)
```

The cross-check reads the saved complex values, aligns the angular grids and recomputes the headline errors and selected timing medians. The multipole addendum uses a still finer monolithic reference; its own verifier and report identify both the earlier and final comparisons. The independent MFS and circle multipole runs on their common pair used the same orientation and absolute phase.

For fresh solves, start with each study's report and its paths:

| Subdirectory | Runs |
|---|---|
| `localcorner` | Recursive corner compression, direct fine Nyström, local transmission and near-gap quadrature / facing-face experiments. |
| `cfie` | Combined-field Nyström, analytical circles, previous exact-mode fixtures, holdout reentrant polygon and translated narrow gap, charged fresh-process pairs. |
| `multipole`, `multipole/local`, `multipole/proxy` | Circular harmonics, geometry-preserving per-body Galerkin maps, twenty-body refusal/retry, direct scaled incident/outgoing coefficients. |
| `mfs` | Source collocation on circles, the common PEC/dielectric pair, coated polygons and smooth/inscribed ellipses, four locked holdouts. |
| `enrichment` | Shared travelling phases on an isolated screen and closed rectangle, related shadowing failures, reference and timing repeats. |
| `pulse` | Uniform and corner-graded midpoint/pulse boundary elements, adaptive acceptance at exact and near resonances. |
| `fdfd`, `airfoil` | Frequency-domain volume grids, original and equivalent-surface forcing, both current-material polarizations, real mixed airfoil. |
| `inventory`, `junction` | Geometry census, literal square/analytic circle check, complex material-junction exponents and actual 1 GHz P1 fields. |
| `literature` | Independent time-domain slab with exact reflection, 2D dispersion and the 20-foot resource scenarios, plus links to primary studies. |

Fresh production-side solves need GHOST main `394f7826bd80e69c71cd0d749424bcf45331c0be`. The independent fine reference arrays from earlier GHOST studies are supplied in the evidence when required, with provenance in the subreports. Use Linux NumPy, SciPy and the project requirements for the native app. The topology-aware airfoil experiment and its plot additionally use Shapely 2.1.2. Install it in a research environment. The restricted convex-volume driver and the field verifiers need no geometry package for their numerical work. The convex FDFD comparisons used NumPy 2.3.5/SciPy 1.17.0 and its shipping comparison and airfoil experiment used the project-pinned 2.4.6/1.17.1. The separate study scripts state their own versions and timings. Never count the peak of just a child process as peak memory of a concurrent parent and child. Hardware, thread counts and whether imports/exports/automatic selection were included matter when comparing methods.

Some scripts create or update output files beside their sources. Run them in a new extraction to keep the supplied evidence. Fresh test commands in the individual reports distinguish regenerated results from the retained fields. The research error screens are empirical and are separate from the shipping mesh-change policy.
