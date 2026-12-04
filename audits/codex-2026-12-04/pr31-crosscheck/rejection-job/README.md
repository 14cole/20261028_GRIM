# Published diagnostics from a real Dense rejection

Product commit `56940a9`. Run from this directory with Python, NumPy, SciPy and GHOST's native CPU libraries; pass a checkout of that commit as `TREE`.

```sh
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python job.py "$TREE" clean.json --control
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python job.py "$TREE" occupied.json
OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python job.py "$TREE" occupied-reopened.json --recover
python score.py
```

The 60 GHz conductor pentagon ran certified Automatic at a 1.5 GiB grant, two assigned CPUs, explicit disk residuals, 180 monostatic angles and both polarizations. The normal planner selected Dense before Compressed on quadratic and cubic meshes. The control and both occupied runs reported mesh certification and passed the quality gate on the same 586-panel cubic mesh.

The occupied jobs kept a touched NumPy array allocated before starting the request, bringing RSS to 1,524 MiB at entry out of a 1,536 MiB grant. This deliberately exercises high starting process residency. No exception injection, solver replacement, custom ordering or bypass was used. The 1,172-unknown quadratic and 1,758-unknown cubic Dense matrices cost 0.020 and 0.046 GiB; the corresponding grant headroom was 0.012 and 0.000 GiB. Ordinary Dense refused before allocation on both meshes. Compressed published 180 fields in each polarization. Max absolute field difference divided by peak reference magnitude against the clean Dense run was 1.01e-13 VV and 2.10e-13 HH. The checked-out product's normal `RecoveryRun.open(folder).result()` retained both full Dense diagnostic records, and each rejection appeared exactly once in the text report. The clean control had zero rejection records.

`score.json` records these results, including whole-process peaks. The grant applies to the solver's reservation; total Compressed process RSS also includes the unrelated 1,451 MiB array and reached 1.66 GiB. The exercise does not establish a process-wide maximum. Single-host Linux functional check. Timings are incidental; the clean run and reopened run overlapped on the host.
