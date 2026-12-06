# Physical check of quadratic and cubic convergence in Automatic

Subject `414bb11`, with unmodified numerical algorithms and full certification. The decision to try four hosted fixtures is recorded in `PLAN.md` at `ad4cee1`. The local strip and 15 GHz channel were extra tests. Wall time and whole-process-tree RSS come from an external monitor; time includes the interpreter start. Each run used a fresh process, both polarizations, 180 monostatic angles and a 13 GiB grant.

From the repository root, reproduce a hosted case with the pinned NumPy and SciPy versions in the workflow. For example:

    OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 python audits/codex-2026-12-06/degree-direction/run.py taper 23 347

For the 15 GHz asymmetric channel, set `D=audits/codex-2026-12-06/degree-direction` and run from the repository root:

    mkdir -p output
    OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 python "$D/measure.py" output/channel python "$D/observe_refine.py" "$D/cert.py" . "$D/results/channel15/case.geo" 15 output/channel --budget 13

The local 302 GHz strip used the same `measure.py` and `cert.py` entry points, with no inner observer. The geometry is in `results/local_strip12/case.geo`. The raw products save the complex fields in both channels. Endpoint hashes from the observed runs serialize each panel's endpoints and primitive identity so that polynomial degree does not affect the hash.

## Ordering result on the five new elongated conductors

All five certified in Automatic. In each, Compressed failed on the quadratic mesh, Dense recovered it, and Compressed failed again on the cubic mesh with the same panels. Each hosted trace records the explicit condition-probe exception and the panel endpoint digest.

| Fixture | Frequency (GHz) | Panels on initial mesh | Complete stock job (s) | Peak GiB | Time in failed first cubic Compressed attempt (s) |
|---|---:|---:|---:|---:|---:|
| Strip 12°, local | 302 | 3,840 | 252 | 7.25 | no channel timer |
| Strip −18° | 345 | 4,380 | 335 | 9.44 | 55.1 |
| Strip 21° | 330 | 4,192 | 633 | 8.77 | 42.0 |
| Tapered hexagon 23° | 347 | 4,170 | 218 | 8.71 | 46.9 |
| Tapered hexagon 50° | 309 | 3,714 | 275 | 7.10 | 56.4 |

The 21° strip required one further cubic mesh. The charged time column identifies work spent in the first failed cubic call. No end-to-end candidate speedup was measured on these five. The positive sample covers elongated conductors, with one frequency per placement. It does not establish a universal relationship between a quadratic and cubic solve.
