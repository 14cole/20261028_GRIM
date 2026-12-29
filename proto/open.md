# Second review, open stage

Use the setup in [reproduce.md](reproduce.md) with the same unmodified source archive, working from the review root. Copy this branch’s ref, cases and proto directories alongside src. Use a new out directory to avoid overwrite questions. Do not start the full GRIM window.

For the supplementary cases and the four first-use exercises, run the following commands. The two T2 columns labeled reference in [the page results](../cases/t2_page_results.csv) enclose the maximum. The witness column contains a separate direct solve at a known in-box point. Frequencies are discrete. The 32 Off Angle cases change the permittivities to preserve a common quarter-wave condition at the tested angle. The fixed 50/50 blends use two constituent values scaled to 90% and 110% of the certified S0–S5 samples.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export XDG_CACHE_HOME="$PWD/home" MPLCONFIGDIR="$PWD/home/mpl"
refenv/bin/python ref/open.py
refenv/bin/python ref/pole.py
refenv/bin/python ref/damaged.py
refenv/bin/python ref/t2_angle.py
refenv/bin/python ref/t6_separate.py
venv/bin/python proto/open_review.py
venv/bin/python proto/open_repeat.py
venv/bin/python proto/damaged.py
venv/bin/python proto/t2_angle.py
venv/bin/python proto/t6_separate.py
refenv/bin/python proto/p4_binary.py
venv/bin/python proto/t12_ui.py
venv/bin/python proto/t12_fault.py
python3 proto/view.py
```

The map generator reads [the full one-degree data](../cases/t1_angles_full.csv.gz) and creates out/coated_sections.html. To regenerate that CSV from the raw body runs, follow reproduce.md and run the following two steps last. The earlier commands without --all preserve the smaller blind-stage table.

```sh
venv/bin/python proto/t1map.py --all
venv/bin/python proto/t1publish.py --all
```

The separated-sphere check uses the same 0.33 in thickness and property contrasts as the blind-stage deep minimum. Two independent periodic boxes each hold 36 randomly placed spheres. Analytic gaps exceed the voxel diagonal at both mesh sizes. The two phase coefficients in each field have equal complex argument. The real finite-volume problem therefore scales to the complex solution. This is a quasistatic cell limit and uses the trace average, with the represented volume fraction recomputed at each resolution. No experimental data enter.

T12 uses visible controls at 1550 by 1000 in offscreen Qt on Linux. Indices are platform dependent. The reference job descriptions and ingredient CSVs are committed. The fault control loads a copy of the CSV writer using the wrong power of ten, leaving the solver and the archived source alone.

For the earlier branch use [first.md](first.md). After preparing the scratch directory in step 5, run `venv/bin/python proto/first_focused.py` for the two GUI mutations on their individual regressions. They are quicker than the legacy complete suite. Use [the mutation plan](../cases/t11_plan.md) and [its extension](../cases/t11extra_plan.md) to replay T11. Both operate on a separate source copy. Selected tests and independent response probes give a lower bound on the harmful mutations, since a missed change could affect other inputs.
