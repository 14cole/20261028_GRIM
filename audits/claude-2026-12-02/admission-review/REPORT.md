# Independent validation of main 5fe7469 (baseline 63623b7)

Scope: validation only. Production is unchanged. Fixtures, metric and pass/fail criteria are in `PLAN.md`, committed before
PR #19 / #20 result tables were opened (commit 1ba6aad, with one amendment recorded before the cross-check).

## Decisions

| Item | Decision |
|---|---|
| 1. Concurrent Dense frequencies and shared scratch, explicit `disk` storage | **Propose a specific fix.** Reproducer and patch below. |
| 1. Same, Automatic storage | **Close.** Not reachable in my runs; reason below. |
| 2. Corrected Compressed RAM estimate and complete-job throughput | **Close.** Throughput improves; one limitation to document (time to first field). |

## Host

No physical 32 GB workstation and no Windows machine were available. Everything ran in one Linux container:
4 logical CPUs (1 thread per core, Intel Xeon 2.10 GHz), about 15 GiB RAM, detected solve budget 13.6 GiB, 46 GB free disk.
Windows and a 32 GB host are untested by me.

## 1. Dense, shared temporary disk

Fixture: conductor pentagon, fixed mesh of 10,000 panels, 2.0 and 2.2 GHz, 180 monostatic angles, both polarizations.
Each original matrix is 1,526 MiB. Scratch volumes are loop-mounted ext4 images: "tight" has 2,177 MiB free (one matrix fits,
two do not), "funded" has 4,234 MiB. Entry point: `run_fresh` exactly as `ui/solver.py` calls it (`sweep.py`), desktop CPU budget 3.

| Run | Storage | Scratch | Workers | Outcome | Wall | Fields vs serial (TE / TM) | Scratch min free | Scratch after |
|---|---|---|---|---|---|---|---|---|
| S_disk | disk | tight | 1 | finished | 191 s | reference | 651 MiB | 2,177 MiB, no files |
| C_disk, C_disk_2 | disk | tight | 2 | **aborted**, `OSError: [Errno 28] No space left on device` | 80 s | none | 0 MiB | 2,177 MiB, no files |
| Ca_disk | disk | tight | auto (2) | **aborted**, same | 81 s | none | 1 MiB | 2,177 MiB, no files |
| W_disk | disk | funded | 2 | finished | 245 s | 7.3e-14 / 7.3e-16 | 1,182 MiB | 4,234 MiB, no files |
| S_auto | auto | tight | 1 | finished, in memory | 147 s | reference | untouched | untouched |
| C_auto | auto | tight | 2 | finished, in memory | 238 s | 5.5e-14 / 1.0e-15 | untouched | untouched |
| W_auto | auto | funded | 2 | finished, in memory | 238 s | 5.5e-14 / 1.0e-15 | untouched | untouched |
| S_auto_b45, C_auto_b45 | auto, 4.5 GiB budget | tight | 1 / 2 asked | finished one at a time, in memory | 190 s | identical | untouched | untouched |
| S_auto_b35, C_auto_b35 | auto, 3.5 GiB budget | tight | 1 / 2 asked | finished one at a time, on disk | 201 / 209 s | identical | 651 MiB | 2,177 MiB |
| F_disk (main + patch) | disk | tight | 2 | finished | 332 s | 6.7e-14 / 6.4e-16 | 651 MiB | 2,177 MiB, no files |
| F_disk_2 (main + patch) | disk | tight | auto (2) | finished | 275 s | 0 / 0 | 1 MiB | 2,177 MiB, no files |

Answers for explicit `disk` storage on the tight volume:

- **Does it abort where serial finishes?** Yes, three times out of three.
- **Wait, retry or abort?** Abort. Each worker checks free space (`shutil.disk_usage`) before either has written, both pass, both write,
  and both fail mid-write in `residual_spool.py`. `compute_parallel` retries only `MemoryError` and a broken pool in the parent;
  `OSError` propagates and ends the sweep.
- **What the user sees.** The raw `[Errno 28] No space left on device`. The GUI then appends "Completed frequencies are available in:
  <folder>", but that folder holds none.
- **Scratch recovery.** Complete. Free space returned to 2,177 MiB and no files were left.
- **Complete vs incomplete results.** Correctly distinguished: the run folder is marked `failed`, holds zero completed frequencies, and
  `recovery.result()` raises "This run has no verified completed frequencies to recover." Nothing wrong is published.
- **Funded control.** Finishes with two workers and matches serial to 7e-14.

Automatic storage never reached the failure. With enough RAM it keeps the residual in memory and never touches scratch. With little
RAM (3.5 GiB) it does spool, but then the pool is not funded and frequencies run one at a time. A planner scan found no budget at this
size where two disk-backed Automatic workers are funded together. Also, an Automatic disk failure falls back to a RAM copy by design.
I did not find a counterexample; I did not search other sizes exhaustively.

### Proposed fix

`proposed-fix.patch` (14 lines in `execution/frequency_sweep.py`): a worker that fails with `ENOSPC` or the spool's "Insufficient
temporary disk space" message is deferred to the parent's sequential retry, exactly as a `MemoryError` is, and counted in a new
`units_deferred_for_scratch_space` detail. Any other `OSError` still aborts.

Validated on a copy of main with the patch (`F_disk`, `F_disk_2`): the reproducer now finishes with fields equal to serial and scratch
recovered. In `F_disk` one worker won the race and one was deferred; in `F_disk_2` both failed and both were rerun by the parent.

Weaknesses of this fix:
- It is slower than serial on the tight volume (275–332 s against 191 s) because the failed attempts are thrown away.
  A scratch reservation in the planner (admit a disk-backed worker only if the sum of spool sizes fits free scratch) would avoid the
  waste; I did not write or test that.
- It has no automated test yet, and the message match is a string comparison.

Reproducer (main, about 80 s once the volume exists):

```
truncate -s 2300M tight.img && mkfs.ext4 -q -F -m 0 tight.img && mkdir tight && mount -o loop tight.img tight
python geos.py dense 10000 dense.geo
python sweep.py --root <main tree> --geo dense.geo --freqs 2.0,2.2 --storage disk --tmp tight --workers 2 --out C_disk
```

Side observation, outside the question: on this 4-CPU host, with the desktop budget of 3, two concurrent Dense frequencies were slower
than serial (238 s against 147 s in memory; 245 s against 191 s on disk).

## 2. Compressed RAM estimate and throughput

Fixture: open S-shaped thin dielectric layer with magnetic contrast, fixed mesh of 1,500 panels (3,000 unknowns), 9, 9.5, 10 and
10.5 GHz, 180 monostatic angles, both polarizations (1,440 complex fields), Compressed, budget 3 GiB, batch CPU budget 4
(`--no-interactive`).

Why this fixture: the changed forecast is the tile forecast. Under default settings bodies of 1,024 unknowns or more are priced by the
hierarchical forecast, which did not change, so only thin magnetic layers reach it. The baseline's extra charge also needs at least
2 CPUs per worker, which on this host means the batch CPU budget, not the desktop one (3 CPUs give 1 per worker).

Planner probe (`results/q2/probe_*.json`) at 3 GiB, two workers: baseline reserves 1.91 GiB per frequency and funds no pool; main
reserves 0.70 GiB and funds two. Width 3 is unfunded in both.

| Run (in order) | Version | Workers funded / active | Wall | First field | Peak process-tree RSS | Parent retries | Fields vs serial (TE / TM) |
|---|---|---|---|---|---|---|---|
| serial_main | main | 1 | 1,240 s | 317 s | 368 MiB | n/a | reference |
| serial_base | baseline | 1 | 1,253 s | 302 s | 369 MiB | n/a | 0 / 0 vs main serial |
| base_1 | baseline | none (sequential) | 1,334 s | 326 s | 369 MiB | n/a | 0 / 0 |
| main_1 | main | 2 / 2 | 844 s | 429 s | 770 MiB | 0 | 1.5e-15 / 3.2e-15 |
| main_2 | main | 2 / 2 | 861 s | 430 s | 778 MiB | 0 | 1.5e-15 / 3.2e-15 |
| base_2 | baseline | none (sequential) | 1,245 s | 301 s | 371 MiB | n/a | 0 / 0 |

- **Throughput.** Main is 37% faster in the first pair and 31% faster in the reversed pair. Repeat spread is 2% for main and 7% for
  the baseline, so the gain passes the plan's criterion.
- **Time to first field.** Worse on main: 430 s against 301–326 s. Two frequencies share four CPUs, so each takes longer.
- **Memory.** Peak 0.78 GiB for the whole process tree, well inside the 3 GiB budget. Main's 0.70 GiB reservation is itself about
  twice what one worker used; the baseline's 1.91 GiB was about five times.
- **Retries and failures.** None. No worker was lost and no frequency fell back to the parent.
- **Numerical quality.** All runs passed; largest residual 4.2e-13 in every run. Serial fields are bit-identical between versions.

Not done:
- The first fixture (6,000 panels, 11 GiB budget, where the planner difference is 5.61 against 4.40 GiB) did not finish one frequency
  in 97 serial minutes and was abandoned (`results/q2_6000`). The result above is therefore at a small size.
- The control (a mixed body priced by the hierarchical forecast) did not produce fields. Planner: both versions reserve the same
  1.69–1.72 GiB per frequency at 6 GiB. Runs: all three stopped after about 50 s at GHOST's quality gate (condition estimate
  1.07e6–1.26e6 against a limit of 1e6). Baseline and main behaved identically up to that point (same pool, same 2.4 GiB peak, same
  condition estimate), so the control shows identical admission but gives no timing or field comparison. My fixture choice, not a defect.
- On the desktop CPU budget of this host the two versions plan identically, so a desktop user of a 4-CPU machine sees no change.

## Cross-check against PRs #19 and #20

- **Shared scratch.** Neither PR, nor the Codex evidence branch (`codex/ghost-admission-evidence-2026-12-02`), contains a concurrent
  shared-scratch run. `NUMERICAL_METHODS.md` says explicit `disk` "propagates the disk error" and that scratch checks "cannot guarantee
  future free space". That is accurate for one frequency. It does not say that concurrent frequencies can abort a sweep that would
  finish serially, which is what I measured. No disagreement with a Codex number; a gap in coverage.
- **Compressed reservation.** PR #20 reports 2.048 → 0.837 GiB per frequency with two workers at 3.6 GiB and four CPU slots. Mine is
  1.91 → 0.70 GiB at 3 GiB. Both differences are 1.21 GiB (two tile processes × 496 MiB × 1.25). Agreement.
- **Compressed throughput.** PR #20's real sweep "stopped after confirming real worker overlap" and claims no throughput figure. My
  complete jobs add one: 31–37% faster, with slower first publication. No disagreement.
- **First publication.** PR #19 reports the Linux 1–10 GHz first publication moving from 70.5 to 118.9 s. My Compressed result shows
  the same direction for the same reason.
- **Dense concurrency speed.** PR #19's Linux pairs are within a few percent either way. My 10,000-unknown Dense pair was clearly
  slower concurrently on 4 CPUs. Different size and CPU count; I did not investigate further.

## Reproduce

```
cd audits/claude-2026-12-02/admission-review
MAIN=<export of 5fe7469> BASE=<export of 63623b7> TIGHT=<tight mount> BIG=<funded mount> bash run_q1.sh
MAIN=... FIX=<main + proposed-fix.patch> TIGHT=... bash run_q1_fix.sh
MAIN=... BASE=... bash run_q2.sh
python plan_probe.py --root <tree> --geo results/q2/thin.geo --freqs 9,9.5,10,10.5 --budgets 3 --factorization compressed --basis 1 --cores 4 --widths 2,3
python score.py
```
