# Physical check of quadratic and cubic convergence in Automatic

Subject `414bb11`, with unmodified numerical algorithms and full certification. The decision to try four hosted fixtures is recorded in `PLAN.md` at `ad4cee1`. The local strip and 15 GHz channel were extra tests. Wall time and whole-process-tree RSS come from an external monitor; time includes the interpreter start. Each run used a fresh process, both polarizations, 180 monostatic angles and a 13 GiB grant.

From the repository root, reproduce a hosted case with the pinned NumPy and SciPy versions in the workflow. For example:

    OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 python audits/codex-2026-12-06/degree-direction/run.py taper 23 347

For the 15 GHz asymmetric channel, set `D=audits/codex-2026-12-06/degree-direction` and run from the repository root:

    mkdir -p output
    OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 python "$D/measure.py" output/channel python "$D/observe_refine.py" "$D/cert.py" . "$D/results/channel15/case.geo" 15 output/channel --budget 13

The local 302 GHz strip used the same `measure.py` and `cert.py` entry points, with no inner observer. The geometry is in `results/local_strip12/case.geo`. The raw products save the complex fields in both channels. Endpoint hashes from the observed runs serialize each panel's endpoints and primitive identity so that polynomial degree does not affect the hash.
