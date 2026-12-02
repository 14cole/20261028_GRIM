# Validation plan: Dense scratch-disk concurrency and the Compressed RAM estimate

Target main `5fe7469`; baseline for the memory changes `63623b7`. Production is not changed.
Written after reading the production code and the `63623b7..5fe7469` diff, and before opening PR #19 / #20
descriptions, result tables or any Codex evidence.

Host: whatever this container provides (recorded in the report from `nproc`, the memory cgroup, `df`). No physical
32 GB workstation and no Windows machine is available to me; both are untested.

Entry point for every sweep: `ghost_backend.execution.fresh_sweep.run_fresh(solve_monostatic_rcs_2d, ...)`, the call the
desktop makes, with a run-owned recovery folder (`RecoveryRun.create`) so completed frequencies are saved as the desktop
saves them. Each job runs in a fresh Python process; a sampler records the process tree (count, summed RSS) every 50 ms.

Field metric everywhere: max over angles of |F - F_ref| / max |F_ref| on the complex co-polarised amplitudes, TE (VV) and
TM (HH) separately, 180 monostatic angles (2 degree step).

## 1. Dense: shared temporary disk

**Fixture.** One conductor polygon (unequal sides, about 1 m perimeter) with explicit panel counts, linear basis, mesh
grading off, so that two frequencies (2.0 and 2.2 GHz) use the identical mesh of about 10,000 unknowns. One matrix is
16 N^2 bytes (about 1.5 GiB). Dense factorization, double precision.

**Scratch.** A loop-mounted ext4 image used as `temporary_directory` (a tmpfs is refused by GHOST as RAM-backed).
Tight volume: free space F with M + 64 MiB <= F < 2 M (target F about 1.4 M). Funded control: F >= 2.5 M.
Free space and directory listing are recorded before, every 50 ms during, and after each run.

**Runs** (each for `dense_residual_storage` = `disk` and = `auto`):
- S: tight volume, `frequency_workers=1` (serial). Must finish; its fields are the reference.
- C: tight volume, `frequency_workers=2` (and `'auto'` if it differs).
- W: funded volume, `frequency_workers=2`.
- For `auto` I first scan RAM budgets with the planner to find whether any budget both funds two workers and gives
  them disk plans. If none exists, that is reported as the finding for Automatic, and C/W are run at a budget that
  funds two workers and at one that forces the disk plan.

**Recorded.** Outcome per frequency (completed in a worker, retried in the parent, lost); exception type and text reaching
the caller; whether GHOST waited, retried or aborted; recovery-folder status and which frequencies it holds; whether a
returned or recovered result marks incomplete frequencies; scratch free space after the run and any leftover files;
wall time.

**Criteria.**
- Close: C completes every frequency, with fields within 1e-10 of S, scratch space fully recovered, no leftover files.
- Document a limitation: C does not complete but stops with a message that names temporary disk space, loses no
  completed frequency, marks the incomplete ones, recovers the scratch space, and a serial rerun finishes.
- Propose a fix: C aborts (or returns wrong or unmarked results, or leaks scratch space) where S finishes, and the
  message or the saved state would mislead a user. The reproducer is the C run.
- W must complete with fields within 1e-10 of S, else the fixture is invalid.

## 2. Compressed: RAM estimate and throughput

**Fixture.** My asymmetric mixed-material body (`../../claude-2026-12-01/sparse-assembly/shapes.py: mixed`: conductor with
a notch, two lossy coatings with a seam, detached bar of a third material), written as explicit one-panel primitives
from my placement rule at the top frequency, so the mesh is identical for every frequency and both versions.
Compressed factorization, cubic or linear basis as needed to exceed 4,096 unknowns (the tile-process threshold), four
frequencies near 20 GHz, 180 angles, TE and TM.

**Budget.** With the planner (`frequency_sweep._plan`) of each version I record the per-frequency reservation at pool
widths 2..4 and choose `ram_budget_gib` inside the window where baseline funds no pool (one frequency at a time) and
main funds at least two workers. If no such window exists on this host for this body, the run is reported as a
control and I try one other body before giving up.

**Runs.** Baseline and main, `frequency_workers='auto'`, same budget, to completion; order baseline-main then
main-baseline. Serial reference: main with `frequency_workers=1` at the same budget, and baseline likewise.

**Recorded.** Complete-job wall time; time to first saved frequency; pool width funded and maximum active workers (from
metadata and from the sampler); peak process-tree RSS; frequencies retried in the parent; worker failures; residuals and
quality-gate result per frequency.

**Criteria.**
- Fields: every version/mode within 1e-8 of the serial reference of the same version, and main serial within 1e-8 of
  baseline serial. Larger: numerical finding, reported regardless of speed.
- Peak process-tree RSS must stay within the budget (plus the 0.5 GiB per interpreter the scheduler itself reserves).
  Exceeding the budget by more than 10% is a finding against the corrected estimate.
- Throughput improves if main's complete-job time is lower than baseline's in both orders by more than 5% and more
  than the spread between the two repeats. Otherwise "no measurable improvement"; if main is slower in both orders by
  the same margin, that is a regression to report.
- Decision: close (improves or neutral with correct fields and memory inside budget), document a limitation, or
  propose a fix with the reproducer.

## 3. Cross-check

Only after the above: read PRs #19 and #20 and Codex's tables, compare with my numbers, explain disagreements.

## Amendment, recorded before opening PR #19 / #20 result tables

- Question 2 fixture resized. The 6,000-panel thin layer (12,000 unknowns, budget 11 GiB) did not finish its first frequency in
  97 minutes serially on this host (run folder kept in `results/q2_6000`), so six complete jobs were not feasible. The fixture is now the
  same S-shaped thin magnetic layer at 1,500 panels (3,000 unknowns), same four frequencies, budget 3 GiB, batch CPU budget 4.
  Planner probe (`results/q2/probe_*.json`): at 3 GiB the baseline reserves 1.91 GiB per frequency at width 2 and funds no pool;
  main reserves 0.70 GiB and funds two. Metric and pass/fail criteria are unchanged.
- Question 1 gained two fix-validation runs (`F_disk`, `F_disk_2`: main plus `proposed-fix.patch`) and an Automatic-storage pair at a
  3.5 GiB budget (`S_auto_b35`, `C_auto_b35`).
