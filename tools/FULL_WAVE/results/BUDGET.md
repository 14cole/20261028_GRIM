# A changing memory budget at 10 GHz

Linux x64 on AMD EPYC 9V74 80-Core Processor, four-core quota and 4 threads. Two 360-azimuth plans for the 100 inch GRIM rocket. Each call meshed the body and prepared the solver without assembling the current matrix or solving for the fields. There is no angular error for a plan. Timings include geometry work. Peak is process high water during planning. GB is decimal.

In the [initial records](pilot10_stage.jsonl) the displayed budget came from before meshing. The work arrays were bounded using a fresh reading after meshing. With rising available memory, the estimated use could exceed the displayed limit. With falling available memory, comparing the estimates to the older limit could miss a shortage. Read the memory ceiling before and after meshing and use the smaller value throughout the plan.

The [replay](budget_replay.jsonl) supplies the original readings in their original order, then checks equality of the displayed and operational limits. This exercises both directions without trying to reproduce other processes or the state of the file cache. A new solver job will check free resources again. The retained ranks and solver memory are estimates until the run.

| Plan | Currents | Before GB | After GB | Old estimate GB | New limit GB | New estimate GB | Minimum RAM GB | Scratch cap GB | Uncapped GB |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Impedance | 474,408 | 13.743895 | 13.363184 | 13.363184 | 13.363184 | 13.363184 | 11.449138 | 27.700000 | 40.325220 |
| PEC | 300,720 | 13.412960 | 13.743895 | 13.743895 | 13.412960 | 13.412960 | 5.611046 | 27.700000 | 36.948039 |

The minimum assumes that completed factors can move to disk. A dense fallback, a larger rank or a full disk can still stop the job. The time forecast is for a complete simulation and is distinct from the measured cost of the plan.

| Plan | First s | First MiB | Replay s | Replay MiB | Forecast s |
|:---|---:|---:|---:|---:|---:|
| Impedance | 19.28 | 324.0 | 14.52 | 325.3 | 14187.54 |
| PEC | 24.71 | 257.7 | 21.60 | 261.3 | 5969.36 |

## Alerts during replay

* Impedance. Scratch cap below 40.33 GB forecast. Compressed blocks may exceed available storage
* Impedance. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* Impedance. The estimated factors exceed RAM. Completed blocks can move to disk. Large ranks or dense fallback can still exceed the working budget
* Impedance. Disk factors require 27.70 GB of free temporary space
* PEC. Scratch cap below 36.95 GB forecast. Compressed blocks may exceed available storage
* PEC. Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh
* PEC. Disk factors require 27.70 GB of free temporary space

## Reproduce

The first two commands request fresh plans and use live readings. The next commands use the archived pressure transitions. Run in tools/FULL_WAVE. To rescore from the records use only the last command.

~~~bash
mkdir -p scratch
export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
python -m checks.legacy_measure rocket 10 --plan --options '{"quality":"survey","algorithm":"symmetric","threads":4,"scratch_dir":"scratch","scratch_gb":27.7,"leaf_size":2048,"pack_scratch":true,"rank_tolerance":3e-05,"compress_joins":true}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}'
python -m checks.measure rocket 10 --plan --options '{"quality":"standard","algorithm":"axial","threads":4,"scratch_dir":"scratch","scratch_gb":27.7,"leaf_size":1280,"pack_scratch":true,"spacing":0.194}' --model '{}'
(for i in 0 1; do python -m checks.budget_replay "$i" || exit; done) >results/budget_replay.jsonl
python -m checks.budget_report
~~~
