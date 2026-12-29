# PPT open review

These companions to [report 1's scripts](README.md) use only generated inputs.
Run beside a checkout named `grim` with its requirements installed in `venv`.
Use a fresh directory for each revision. The main reference is
`a3a89518d3c79275488bc00805383ca669cab78a`. Comparisons use
`c01fce4956cd1e054f7c2d7628c564fad48a9765` and
`84de28d3aabb80bf952ceaa43546cb0824f97a60`.
No edits to these checkouts are needed.

```sh
export QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p scripts/out2
export MPLCONFIGDIR="$PWD/scripts/out2/mpl" XDG_CACHE_HOME="$PWD/scripts/out2/cache"
for script in hertz matching selections choices late checks pictures
do
    REVIEW_OUT=out2/$script venv/bin/python scripts/$script.py
done
```

Keep generated files and logs private. Read printed observations and FAIL lines
as described in README.md. A failure is a disagreement with the prediction.
In particular `late.py` deliberately simulates a future mode with missing marks,
and `checks.py` and `pictures.py` use stand-ins for PowerPoint on all platforms.
These two programs inject failures only in their own processes and scratch files.

| Script | Comparison or control |
|---|---|
| hertz | 50 vs 500 Hz separation around 10 GHz. Check the serialized frequencies before comparing restored choices, levels, notices and reloaded selections. |
| matching | Two arithmetic routes to the same 101 values, a GHz control, float32 angle storage, both Wrap conventions and a two-to-one match in both dataset orders. Align is a comparator. Expected counts come from the input sequences. |
| selections | All angles vs nine of them on a polar chart. Check the live data, plan and colored pixels at 270° against a radial offset. Then remove only the opening sample at the first frequency of a closed sweep. |
| choices | Analytic synthetic flash, shadow and null. Equal samples vs half-adjacent-arc weights on two fully covered circles. A three-look nose peak with different sector origins. |
| late | Force a small request onto the asynchronous path. Rename before and after Qt publishes each result. Remove all source marks in memory after the controls. |
| checks | Generic layout names, actual preview bounds, existing file with both answers, another writer before the worker checks the path, denied cleanup, simulated unwrapped titles and 960/958/720 pt templates. |
| pictures | One temporary read refusal and a later write refusal vs just the latter. Failed recapture, all options off, group, placeholder, linked picture, skipped shape and position-only edits. |

To check the five submitted fixes, run `transfer.py`, `gaps.py`, `office.py`,
`edges.py` and `freq.py` on the submission. The separate issues P2, P9 and
P10 also print in edges.py.

## Test sensitivity

In addition to the above directories, make a **full** checkout named `lab` at
the main reference, with its tests. Use a clean tree. No source in lab is
edited. Each suite invocation runs in a different temporary copy of lab, with
one change from the dictionary in breaks.py or no change for baseline.

```sh
venv/bin/python scripts/breaks.py baseline
venv/bin/python scripts/breaks.py sign unit index edge percentile order notice mark shared_rank threshold warning blank
venv/bin/python scripts/sensitivity.py
```

Set WORKERS=1 for a sequential run. Default concurrency is three private
copies. Allow several minutes per run on Linux. Inspect the return code, test
count, failing names and final status printed per copy. The full logs are
under scripts/out2. Each run must discover 77 tests at the main reference.
A zero test return code on a changed copy means the change escaped detection.
The separate sensitivity run predicts answers on four powers at two
frequencies, then checks that ten of the edits really change their respective
observations. The two source-tracking edits are exercised by the figure tests.
These targeted internal checks use an in-memory fixture independent of the
CSV window probes.

## Timing

Run alone after the other programs exit.

```sh
REVIEW_OUT=out2/benchmark venv/bin/python -u scripts/speed.py
```

Four synthetic CSVs each have 3,600 azimuths and 24 frequencies. Load time
is outside the timers. Each page includes a canvas draw. Preview cache and
worker experiments are separate, temporary substitutions in this process.
The cache keeps at most 32 plot assets at constant renderer settings.
Export comparisons read all file bytes, including legends and the manifest.
A width change and a different frequency must change the images. Worker
timings include staging and final output. The first pool run includes spawn.
The event gap measurement uses a 5 ms polling loop to estimate the time left
on the UI thread. Do not copy that loop into an application. Cancellation
is injected at a batch boundary. No COM is used for timing.
Set GRIM_FAST_SMOKE=1 only to verify the harness with 360 looks and one trial.

## Additional submission 361c02f9

Also tested `361c02f916503f8d12e2eef9a15dc191ebc9bd89` separately when it
became available. Run `hertz.py`, `matching.py`, `selections.py`, `freq.py`,
`transfer.py` and the following two in the same environment.

```sh
REVIEW_OUT=out2/reference venv/bin/python scripts/reference.py
REVIEW_OUT=out2/companions venv/bin/python scripts/companions.py
```

In reference.py start with the sparse row above the dense one. Select only
the dense dataset, choose the second and third cuts, then add the sparse row.
The first-frequency substitution check uses 500 Hz separation. Moving dense
above sparse changes only row order. The second experiment reselects every
listed frequency after reordering three datasets, then restores the order.
The 11 GHz anchor must stay present throughout.

In companions.py inspect the live Plotting lines first. Compare a polar
sector alone and paired with a full circle. For rectangular transfer compare
two unsigned circles with unsigned plus signed. The script counts visible
coordinates from the plan and fixed x limits and records the warning text.
