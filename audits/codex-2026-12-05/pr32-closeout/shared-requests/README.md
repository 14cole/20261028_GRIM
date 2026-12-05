# Two live certified Automatic requests in one Linux interpreter

On the unchanged PR head `56940a9`, submit the same five-sided conductor to two independent public `run_fresh` calls. A requests 48 GHz and a 1.25 GiB solve budget, B requests 60 GHz and 1.625 GiB. Both request disk residual storage, automatic panel density, 180 monostatic angles and both polarizations. Each has one assembly/BLAS thread; frequency_workers=1. The external Python executor supplies two concurrent requests in one interpreter. A start barrier precedes the public calls. Observers call the original GHOST functions and log real ledger registration, live matrix admission and final residual-spool admission. They never substitute a grant, admission result or exception. The packaged native far and table kernels are loaded. This Linux host imposed a four-CPU cgroup quota and 16 GiB cgroup memory maximum. We did not test concurrent application requests on Windows or macOS.

The geometry is the literal auto-density pentagon used by the earlier PR32 single-request pressure study. These are fresh field solves, with no saved fields consulted by the solver. For serial references we solve both requests in succession in a new process. For the pressure variant, request B's progress callback allocates and touches 1,232 MiB unrelated to the numerical solve after the requests share a reservation cohort. B retains the array until its own call ends. This exercises contention without altering any equation or forcing an error.

* Clean overlapping run: both independently enrolled ledgers remained live at all four regional P2/P3 matrix admissions. Each check passed on its own reservation. The raw process-level preallocation check ran zero times during overlap and four times on the serial controls. A and B certified on 470 and 586 cubic panels, respectively. All 720 complex field values were bit-identical to serial Dense on the same meshes.
* With B's allocation live, A's 1,410-unknown cubic matrix was admitted with both ledgers present, even though process RSS at its guard was about 1,400 MiB, already above A's 1,280 MiB budget. The ledger charged A about 0.499 GiB including the new array. B's allocations did not consume A's matrix allowance.
* Later, the pre-existing disk residual-spool check in A charged the occupied process. It refused on both degrees, A continued through Compressed, and B remained Dense. Both jobs certified; B was bit-identical to the clean reference and A matched the serial Dense reference within 1.42e-13 TE / 1.81e-13 TM. Repeating the same peer allocation on base `0d0ffcb` produced the same A/B backend choices and fields. PR32's diagnostics recorded the two real A refusals in its result; the raw traces show where they occurred on the base as well.
* These results distinguish matrix preallocation from later factor admission. They show the existing final spool stage can cause an unnecessary Dense fallback under shared process residency. They do not establish a whole-process cap, an unconditional right to spend the grant, or a loss of field quality.

## Reproduce

Use a GHOST Python environment. From this directory, pass absolute repository worktree paths on the two specified commits.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
python run.py "$PRODUCT" serial serial
python run.py "$PRODUCT" concurrent concurrent
python run.py "$PRODUCT" concurrent pressure --ballast-mib 1232
python run.py "$BASE" concurrent stock-pressure --ballast-mib 1232
python score.py
```

Each subdirectory contains its two complete polarization pairs and JSON with request parameters, outcomes, event time stamps, actual sampled RSS, allocation checks and load map. Exact scheduling, timings and RSS will vary. The constancy checks above are specific to the recorded runs. The reference is the same GHOST discretization and tests routing and numerical agreement rather than absolute error in a continuum solution.
