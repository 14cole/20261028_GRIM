# PR #34 — optional second Dense matrix in frequency workers: independent review

Product: `codex/ghost-dense-pool-partner-2026-12-06` at 9415747. Baseline: b541b71. Plan: `PLAN.md` (commit 2d80197,
before any measured run). Host: Linux x86-64, 4 physical CPUs, ~15 GiB, Python 3.13.18, NumPy 2.4.6, SciPy 1.17.1.
Windows, macOS and a 32 GB desktop were not available and are untested by me. Review only; nothing on main or on
Codex's branches was changed.

## Recommendation: REVISE (narrow), not because anything is unsafe

- **Worker displacement: none.** 28 real sweeps and 6,000 simulated schedules; the PR never changed the pool width,
  the submission order, the number of workers running at any submission, or what was left for the parent.
- **Fields: unchanged.** Bit-identical wherever nothing was funded; at most 3.3e-15 of peak where the second matrix
  was funded; 1.7e-12 in the one case below.
- **RAM: inside the grant in every run.** Peak rose where funding happened (largest: 5.02 → 7.18 GiB, Automatic mode).
- **Time: a real gain where funded** (last field 18–35% earlier with a recovery folder), no change otherwise.
- **One behaviour the PR does not describe, and my plan's criterion 2 counts as a fail:** in a certified Automatic
  sweep, the larger booking changed the backend the worker chose for its refined mesh (Compressed on baseline, Dense
  with the PR) at two of five frequencies. Mesh, certification, quality gate and condition numbers were the same,
  and the fields agree to 1.7e-12, so the *certification outcome* did not change — but the *backend path* did.
  The extra RAM is given to the worker as a general budget, not earmarked for the second matrix.

Why revise rather than merge: the PR text and Codex's report say certified runs "preserved mesh, quality and fields"
and present the extra booking as paying for the paired matrix only. That is true for their fixture, which never sat
on a Dense/Compressed boundary, and not true in general. The fix is small (either earmark the allowance, or state the
behaviour and add a boundary test). If you judge a Compressed→Dense switch with identical certification acceptable
as is, merging with a corrected description is defensible; that is your call, not a safety question.

## 1. What I ran

Fixture (mine): asymmetric PEC pentagon, 2.6 m span (`fixture.geo`); 180 angles, both polarizations, double precision.
Planner bookings for three workers: ordinary 0.83–2.94 GiB, with the second matrix 1.10–3.26 GiB; 7 GHz has no
optional booking. "Tight" grants fit any full group of ordinary workers but not their second matrices; "roomy"
grants fund all of them.

| Set | Frequencies (GHz) | Workers | Store | Grants (tight / roomy) | In plan? |
|---|---|---|---|---|---|
| A | 7, 9, 11, 12.5, 14, 15, 16, 17, 18 (3,050–7,797 unknowns) | 3 | recovery folder, twice | 9.9 / 10.5 | yes |
| B | same nine | 3 | fields returned in memory | 9.9 / 10.5 | yes |
| C | 9, 10, 11, 12, 14, certified, Automatic | 3 | recovery | 5.2 / 5.5 (roomy twice) | yes (frequencies fixed after probing) |
| D | 12.5 … 18 (six) | 3 | in memory | 9.9 / 10.5 | added |
| E | same nine | 4 | recovery | 12.7 / 13.3 | added |
| F | 11 … 17 (six), Automatic, uncertified | 3 | recovery | 11.6 (roomy only) | added |

Each run is a fresh process under `launch.py` (true return code, process-tree RSS every 0.1 s). The runner logs every
unit handed to the pool with its booking, and every completed frequency with its metadata. Baseline and PR alternate.
All 28 runs published, return code 0, no memory deferrals, no lost workers.

## 2. Results

Times are seconds to the first and the last completed frequency. "Assembly passes" is the operator-assembly count
per eligible frequency.

| Set, grant | Funded by PR | Schedule same | Assembly passes base → PR | Worst field difference | Tree peak GiB base → PR | First field base → PR | Last field base → PR |
|---|---|---|---|---|---|---|---|
| A tight 9.9 (run 1) | none | yes | 2 → 2 | 0 (bit-identical) | 5.59 → 5.59 | 133 → 130 | 306 → 294 |
| A tight 9.9 (run 2) | none | yes | 2 → 2 | 0 | 5.60 → 5.61 | 138 → 160 | 311 → 327 |
| A roomy 10.5 (run 1) | all 8 eligible | yes | 2 → 1 | 3.3e-15 | 5.59 → 5.75 | 124 → 93 | 285 → 202 |
| A roomy 10.5 (run 2) | all 8 | yes | 2 → 1 | 3.3e-15 | 5.60 → 5.74 | 144 → 105 | 310 → 233 |
| B tight 9.9, in memory | none | yes | 2 → 2 | 0 | 5.60 → 5.59 | 126 → 124 | 280 → 273 |
| B roomy 10.5, in memory | none | yes | 2 → 2 | 0 | 5.59 → 5.59 | 142 → 134 | 327 → 319 |
| D tight 9.9, in memory | last unit only (12.5 GHz) | yes | 2 → 1 on that unit | 1.2e-15 | 5.59 → 5.59 | 133 → 124 | 250 → 229 |
| D roomy 10.5, in memory | last unit only | yes | 2 → 1 on that unit | 1.2e-15 | 5.59 → 5.59 | 123 → 123 | 228 → 224 |
| E tight 12.7, 4 workers | none | yes | 2 → 2 | 0 | 7.01 → 7.00 | 111 → 112 | 208 → 212 |
| E roomy 13.3, 4 workers | all 8 | yes | 2 → 1 | 3.3e-15 | 6.55 → 7.14 | 107 → 84 | 208 → 157 |
| F roomy 11.6, Automatic | all 6 | yes | 2 → 1 | 3.3e-15 | 5.02 → 7.18 | 107 → 81 | 192 → 141 |
| C tight 5.2, certified | none | yes | same | 0 | 1.24 → 1.23 | 20 → 20 | 57 → 58 |
| C roomy 5.5, certified (run 1) | all 5 | yes | fewer | **1.7e-12** | 1.25 → 1.51 | 19 → 18 | 56 → 57 |
| C roomy 5.5, certified (run 2) | all 5 | yes | fewer | **1.7e-12** | 1.18 → 1.55 | 20 → 18 | 56 → 56 |

Run-to-run spread, same code and grant: baseline last-field times for the nine-frequency, three-worker case were
280–327 s across six runs (about ±8%). So the tight-grant differences are noise, and the roomy-grant gains
(202–233 s against 285–310 s) are real.

Against the plan's questions:

1. **Displacement — pass.** Identical worker count, maximum active workers, submission order and
   running-at-submission in all 14 pairs. Simulation below agrees.
2. **Fallback and certification — fail as written, on backend only.** Section 3.
3. **Fields — pass** (limit 1e-10; worst 1.7e-12).
4. **RAM — pass.** Tree peak and the scheduler's peak reservation were below the grant in every run. Peak
   reservation rose from 9.55 to 10.37 of 10.5 GiB (A), 12.25 to 13.26 of 13.3 (E), 8.81 to 11.51 of 11.6 (F).
5. **Time — no slowdown found; gain where funded.**
6. **Does what it says — two differences from what I expected from the text:**
   - In memory, with more frequencies than workers, units are launched one at a time as workers free up, so only the
     very last unit can ever be funded, and only if it is eligible (in B the last unit is 7 GHz, so nothing was).
     The same nine frequencies at the same 10.5 GiB grant finish at about 202–233 s with a recovery folder and
     319 s in memory. Correct and safe, but the in-memory gain is close to nil for multi-wave sweeps.
   - In Automatic mode the optional booking is much larger than in fixed-Dense mode for the same frequency
     (14 GHz: 2.67 against 2.13 GiB; ordinary 1.98), and the measured process-tree peak rose 43%. Within the grant.

## 3. The backend switch (certified, Automatic, roomy grant)

| Frequency | Refined mesh | Baseline: backend of the refined step | PR, funded | Certified | Condition number base / PR | Field difference TE, TM |
|---|---|---|---|---|---|---|
| 11 GHz | 1,195 panels, cubic | Compressed | Dense | yes / yes | 2657.2393550517 / 2657.2393550505 | 5.5e-13, 1.7e-12 |
| 14 GHz | 1,520 panels, cubic | Compressed | Dense | yes / yes | 3352.6917403159 / 3352.6917403154 | 1.2e-12, 1.4e-12 |

- 9, 10 and 12 GHz: Dense on every step in both; fields differ by at most 1.7e-14.
- Cause: the worker runs with its booking as its whole RAM budget, and the certified controller picks a backend for
  each refined mesh against that budget. 1.11 → 1.23 GiB (11 GHz) and 1.21 → 1.41 GiB (14 GHz) was enough to move
  the refined mesh from Compressed to Dense. The PR at the tight grant (same code, ordinary bookings) picks
  Compressed exactly as baseline does, so the booking is the only cause.
- Reproduced exactly in a second pair. Published `linear_backend` changes from `cpu_hmatrix` to `cpu`. Wall time is
  the same (56–57 s).
- Not explored: whether a larger booking can ever lead a certified worker somewhere slower or to a different
  certification result. I found no such case; I tested one geometry and five frequencies.

Smallest ways to close it (for the author; I changed nothing):
- pass the partner allowance to the worker separately, so backend selection for later meshes still uses the
  ordinary booking; or
- keep the behaviour, say so in the PR and in RUN_PROFILES.md, and add a certified regression test at a
  Dense/Compressed boundary.

## 4. Scheduler simulation

`sim_scheduler.py` drives the real `compute_parallel` of each tree with a fake pool and a virtual clock (only the
forecast, the pool, `wait` and the retained-bytes meter are replaced). 3,000 random scenarios per store mode, same
seeds on both trees: 3–6 workers, 4–14 frequencies, random bookings, completion times, result sizes and grants around
the funding boundaries (a quarter exactly on a boundary).

| Store | Scenarios | PR funded something | Funded all / some | Order, timing, width, completed-set differences | Booking not ordinary-or-optional | Peak reservation over grant |
|---|---|---|---|---|---|---|
| recovery | 3,000 | 1,145 | 1,145 / 0 | 0 | 0 | 0 |
| in memory | 3,000 | 1,913 | 186 / 1,727 | 0 | 0 | 0 |

This matches the code: recovery funding is all-or-nothing against the largest possible group; in-memory funding
happens only when everything left can start at once and is launched in the same pass. Not simulated: worker
MemoryError deferrals, scratch-backed units sharing the pool, a broken pool.

## 5. Cross-check of Codex's evidence

I opened the evidence branch (2aabf6a) only after sets A, B, D, E and C had finished; set F and the certified repeat
were already designed and running. Archives were extracted into an empty directory and read with `python -I`.

- **Their headline table reproduces from their raw files** (`results/codex_recomputed.txt`): all six hosted cases of
  run 47718395678 — wall times, tree RSS, assembly calls 2→1 and 9→6, bookings, widths, field differences
  (0, 1.3e-15, 1.4e-15), commits b541b71 / 9415747. I recomputed the field differences from their `fields.npz`.
- An earlier hosted run in the same archive (47718266169) has different timings (e.g. Windows funded 33.0 → 22.4 s);
  the report uses the later, complete run and says so. Timings are single runs.
- **What their cases could not show:**
  - Two workers and three frequencies: one unit follows the first two. No case has three or more workers.
  - Their certified airfoil used Dense on every step in both trees, so it could not expose the backend switch.
  - Their in-memory case funds the last of three units; with more waves the same rule funds only the last unit.
- Their tight-grant result (ordinary bookings, bit-identical fields) agrees with mine at three and four workers.
- Their report asks for review of wider pools and in-memory accumulation; both are covered above. A scratch-backed
  or Compressed worker sharing the pool with an eligible Dense worker is **not** covered by me either.

## 6. Weaknesses and disclosures

- Before the plan I had read the PR description, which contains Codex's result prose, and the full diff.
- Sets D, E, F and the certified repeat were added after the first results; C's frequencies were fixed after probing
  the planner (the plan named "5 frequencies 7..14 GHz"; I used 9–14 and Automatic mode because fixed-Dense certified
  workers have no optional booking on this fixture).
- The first baseline run (A tight, run 1) overlapped a 30-second simulation job; its timing is slightly inflated.
- One geometry (a conductor). No dielectric, no scratch-backed frequency, no mixed precision in real runs.
- Sizes are modest (up to 7,797 unknowns; actual memory about 60% of the bookings), so no run was near real RAM
  exhaustion. The RAM pass is "within the grant", not "survives a machine at its limit".
- The certified case is small (under a minute). The backend switch is established; its cost or benefit at
  production sizes is not.
- The PR's own tests and the full GHOST suite were not rerun by me.

## 7. Not checked

Windows, macOS, 32 GB desktop; more than four workers in real runs; scratch-backed or Compressed units sharing the
pool; worker MemoryError deferral with a funded booking; BoR; mixed precision; dielectric geometries.

## 8. Reproduce

```
A=audits/claude-2026-12-06/pr34-dense-pool-partner
# S: scratch dir with `git archive b541b71` extracted as $S/mainb5 and `git archive 9415747` as $S/pr34
python $A/probe_plan.py $S/pr34 $A/fixture.geo 3 11 dense 7,9,11,12.5,14,15,16,17,18      # bookings
S=$S $A/run_matrix.sh mainb5.recovery.10.5.1 pr34.recovery.10.5.1                          # one pair (~5 min each)
S=$S $A/batch2.sh ; S=$S $A/batch3.sh ; S=$S $A/batch4.sh                                  # the rest
python $A/analyze.py $S/p34/runs mainb5.recovery.10.5.1 pr34.recovery.10.5.1
# simulation
for t in mainb5 pr34; do python $A/sim_scheduler.py $S/$t memory 0 3000 $S/$t.memory.jsonl; done
(cd $A && python sim_compare.py $S/mainb5.memory.jsonl $S/pr34.memory.jsonl $S/pr34)
# Codex's numbers from their archives extracted under $S/cx34
python -I $A/check_codex.py $S/cx34
```

## 9. Raw data (`results/`)

| Path | Content |
|---|---|
| `runs/<tree>.<store>.<grant>.<tag>/` | events (submissions, completions), run record, launch record, RSS trace, fields |
| `analysis.txt` | the full pairwise comparison for all 14 pairs |
| `sim/` | simulation outputs for both trees and the comparison summaries |
| `codex_recomputed.txt` | Codex's hosted cases recomputed from their raw files |
