# Plan: independent review of PR #34 (optional second Dense matrix in frequency workers)

Written and committed before any measured run of mine.
Product: `codex/ghost-dense-pool-partner-2026-12-06` at 9415747. Baseline: b541b71. Both from `git archive` exports.

Read before writing this plan: the PR title and description (which include Codex's result prose: timings, 1.4e-15,
"nine to six assembly calls"), the full product diff, the PR's test file, and the surrounding scheduler source.
NOT opened: anything on the evidence branch (REPORT.md, scripts, raw data). I open it only after my own runs are done.
Mechanics probes already made (not evidence): the planner's bookings for my fixture on both trees, and one 4-frequency
smoke run of my runner on the PR tree to confirm it works.

Host: Linux x86-64, 4 physical CPUs, ~15 GiB container, Python 3.13.18, NumPy 2.4.6, SciPy 1.17.1.
Windows, macOS, 32 GB desktop: not available, not tested.

## Fixture (mine)

`fixture.geo`: asymmetric PEC pentagon, 2.6 m span. Nine unevenly spaced frequencies
7, 9, 11, 12.5, 14, 15, 16, 17, 18 GHz (about 3,000 to 7,800 unknowns), 180 angles (0..358 step 2), both
polarizations, factorization=dense, double precision, frequency_workers=3 -> three waves or more.
Planner bookings (GiB, 3 workers): ordinary 0.83 .. 2.94, three largest sum 8.05; with the second matrix
1.10 .. 3.26, three largest sum 8.87. 7 GHz has no optional booking.

Grants:
- TIGHT 9.9 GiB (8.4 for solves after 3 x 0.5 for interpreters): fits any three ordinary workers, cannot fund the
  three largest second matrices.
- ROOMY 10.5 GiB (9.0 for solves): funds every second matrix.

Runs, each a fresh process under `launch.py` (true return code, process-tree RSS every 0.1 s), baseline and PR:

| Id | Store | Grant | What the PR is expected to do (from reading the diff) |
|---|---|---|---|
| R-tight | recovery folder | 9.9 | fund nothing; bookings identical to baseline |
| M-tight | fields returned in memory | 9.9 | fund only a final group, after charging retained fields |
| R-roomy | recovery folder | 10.5 | fund all eight eligible frequencies |
| M-roomy | in memory | 10.5 | fund only a final group |
| C-tight | recovery, certified entry, 5 frequencies 7..14 GHz, grant chosen the same way | — | certification outcome unchanged |

Order: baseline and PR alternate; R-tight and R-roomy are run twice per tree to measure run-to-run spread.
If the fifth (certified) configuration cannot finish inside 40 min per run it is cut down, and I say so.

My runner logs, in the parent only: every unit submitted to the pool (time, frequency, booking), every completed
frequency (time, worker booking, backend, panels, residual, quality gate, stage call counts), and the sweep's own
execution record (workers, maximum active, peak reserved, deferrals).

## Questions and pass criteria (fixed now)

1. **Displacement.** For each run pair: same worker count, same maximum active workers, same submission order,
   no frequency left for the parent, no memory deferral that baseline does not have. Any difference = FAIL.
   Also: no submission may be delayed behind a completion it did not wait for on baseline (compare the number of
   units running at each submission).
2. **Fallback and certification.** Same backend, panel count, degree, quality-gate result and warnings per frequency;
   in C-tight the same mesh steps and certification flags. Any difference = FAIL.
3. **Fields.** Per frequency and polarization, max |PR - baseline| / max |baseline| <= 1e-10. Larger = FAIL.
   (Bit identity is reported where it holds but not required: paired assembly may reorder arithmetic.)
4. **RAM.** PR process-tree peak <= grant in every run, and the scheduler's peak reservation <= grant. Above = FAIL.
   The increase over baseline is reported in any case.
5. **Time.** Time to first field and to last field, PR vs baseline. A PR run slower on last field by more than the
   measured repeat spread plus 5% = finding. A speed-up is claimed only if larger than the repeat spread.
6. **Does it do what it says.** Bookings observed in the submit log match the expectations in the table, and funded
   frequencies show one operator assembly instead of two. A mismatch is a finding (not automatically a fail).

## Scheduler simulation (second, independent line)

Real runs sample a handful of schedules. To test "ever displaces a worker" more widely I drive
`compute_parallel` on both trees with a fake pool and a virtual clock: random bookings (ordinary and optional),
3 to 6 workers, 4 to 14 frequencies, random completion times, with and without retained results, random grants around
the funding boundaries; same seeds on both trees. Only the planner forecast, the pool and `wait` are replaced.
Invariants: identical submission sequence (frequency, virtual time, number running), identical completed/pending
sets, every PR booking is either the ordinary or the optional one, peak reservation <= grant. >= 2,000 scenarios per
store mode. Any violated invariant = FAIL for question 1, with the seed reported.

## Then

Cross-check Codex's evidence: read their REPORT and raw data; recompute their field differences and timing ratios
from their raw files; check whether their two-worker cases could have exercised displacement at all.

Recommendation rule: MERGE if 1-4 pass in real runs and simulation and the evidence cross-check finds no material
error. REVISE if any of 1-4 fails. Findings under 5 or 6, or gaps in the evidence, are reported and weighed explicitly.

Review only: no product change, main and Codex branches untouched.
