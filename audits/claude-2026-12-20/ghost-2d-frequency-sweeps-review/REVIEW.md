# Independent review · GHOST 2D frequency sweeps (drafts #78 and #79)

Date: 2026-12-20. Reviewer branch: `claude/stoic-johnson-3i6k4f`. Nothing was merged, approved, pushed to a product branch or triggered on CI.

## Verdicts

| Draft | Commit | Verdict | Blocking findings |
|---|---|---|---|
| #78 Retry only the failed frequency in direct Automatic sweeps | `65cfab47e2a0a523c5dc50fed76f513116fd3ec7` | **Sound. No loss of delivered data, no channel mixing, no bypassed refusal found.** Two medium findings to fix or accept before merge. | none |
| #79 RAM-aware scheduling for dense frequency sweeps | `8c343ea738e8a641ecd64e946611808c2e3b58e6` | **Safe under every CPU and RAM grant I could produce.** Faster or equal in every timed pair; memory stays under the budget. The 32 GHz agreement drop is not caused by the draft. | none |

Base for both: `9031e3af37857db4cd78c330b57722d0f03885a4`. Combined tree: `65cfab47` plus the diff `9031e3af..8c343ea7` (applies cleanly); 203 tests pass on it.

## What was run, and where

- Host: Linux x86-64, 4 cores (one thread per core, one socket), about 15 GiB RAM, Python 3.13, NumPy 2.4.6, SciPy 1.17.1, psutil 7.2.2.
- **No Windows or macOS run was executed by me.** Windows numbers below are inspection of the workflow data committed at `3db3a91064e6b43c9718f8504f25b54b462a2c75` (`results/windows-workflow-data-inspected.txt`).
- Four detached worktrees (base, #78, #79, combined). Product code was not edited; my scripts wrap functions in memory to inject failures and to record plans.
- Volume: 207 direct-API recovery scenarios, 962 plan-only probes, about 170 timed or accuracy sweeps through `run_fresh`.
- CPU grants: real 4, 3, 2 and 1 cores (`taskset`). A grant with fewer physical than logical cores (4/2, 3/2, 2/1) is **emulated** by overriding the planner's physical-core count; the hardware still has one thread per core. I could not set a cgroup quota.

---

## Draft #78 — recovery

Fixture: rotated dielectric pair, two frequency-dependent material tables, request order 1, 0.8, 1.3, 0.9, 1.15 GHz (nonmonotone), 36 angles, about 1170 unknowns so that the compressed retry is a real hierarchical solve. Run with separate meshes per frequency, with the adaptive profile, and with a common mesh reference at 1.3 GHz.

### 1. Injected failure in the second polarisation

| Check | Result |
|---|---|
| Clean sweeps, five mesh settings | #78 bit-identical to base in all five |
| Failure in first, middle, last frequency | only that frequency is retried (12 channel solves instead of base's 12, 16 and 20) |
| Request order | preserved in every run |
| Unaffected frequencies | **bit-identical** to the clean run, both channels, in all 12 injection variants |
| Retried frequency | both channels come from the same retry; no mixing of a first-attempt TE with a retried TM |
| Base for comparison | replays the whole request and returns all five frequencies from the compressed backend |
| Dense audit, all rows, direct incident columns, same mesh | dense blocks 4e-16 physical, 1e-16 equilibrated; retried compressed blocks at most 1.3e-13 physical, 2.9e-13 equilibrated (limit 1e-12); 0 columns over the limit; 0 blocks without a matching reference |
| Field against dense LU, per polarisation | clean runs 0; retried runs at most 2.5e-12 VV, 1.6e-12 HH (limit 1e-10) |

### 2. Exhausted recovery, interruption, callbacks, memory

| Scenario | Outcome in #78 |
|---|---|
| Recovery exhausted at first, middle, last, two, all-but-last frequencies | `IncompleteSweepError`; partial result holds only whole VV+HH pairs of the other frequencies, bit-identical to the clean run; `incomplete=True`; quality gate `passed=False`; failure list and requested list present |
| Exhausted at every frequency | `IncompleteSweepError` with `partial_result=None` |
| Strict gate on, exhausted middle | same exception, gate fails |
| `MemoryError`, `OSError`, `ValueError`, `TypeError`, `FloatingPointError`, `ZeroDivisionError`, `KeyboardInterrupt`, `InterruptedError` in a channel | propagate unchanged, no partial result (same types as base) |
| Integrity replay succeeds on the second try | result returned, frequency marked retried, both failed attempts recorded |
| Integrity replay fails | `OperatorIntegrityError` raised, no partial result; also when it is the final frequency |
| Abort at first, middle, last frequency, and after an exhausted frequency | `InterruptedError`, no partial result |
| Callback raises at a per-frequency report (first, middle, last) | `LinAlgError`, `BackendNumericalError`, `MemoryError` become `RuntimeError('Frequency progress callback failed.')`; other types propagate; never mistaken for a numerical failure, never retried |
| Pickle and deep copy of `IncompleteSweepError` | failures and partial result survive |

Retained results: the loop charges twice the product's own byte estimate, which was 3 to 9 times the pickled size of the same result (for example 545,936 bytes estimated against 117,171 pickled). The live limit never fell below the initial budget on this host, so the branch where live memory is the binding limit was **not exercised**.

### 3. Boundaries

| Path | Routed through the new loop? | Fields against base |
|---|---|---|
| Single frequency, clean and with injection | no | bit-identical |
| Fixed dense, fixed compressed, clean and with injection | no | bit-identical; same exception |
| Certified, clean and with injection | no | bit-identical |
| Bistatic, fixed dense | no | bit-identical |
| Bistatic with the Automatic profile | no | same existing refusal in both trees |
| Two-frequency Automatic | yes | clean run bit-identical |

### Findings for #78

**F78-1 · medium · whole-request validation now fails late.** A request whose last frequency lies outside the material table (2.6 GHz against a 0.5–2.5 GHz table) is rejected by base before any solve. #78 solves the four earlier frequencies (8 channel solves) and then raises the same `ValueError`, discarding the work. No wrong data is returned and the refusal is not bypassed, but a long sweep can now run for its full duration before reporting an input error that base reports immediately. Suggested fix: run the request-level checks for all frequencies before the loop.
Reproduce: `rec.py TREE range-last OUT disp=1 size=70 fs=1,0.8,1.3,0.9,2.6` on base and on #78.

**F78-2 · medium · new late memory refusal in a narrow budget band.** 40 frequencies × 361 angles, 256 unknowns, smallest admissible budget 0.30 GiB:

| Budget GiB | Base | #78 |
|---|---|---|
| ≤ 0.28 | refused before any solve | refused before any solve |
| 0.31 | completes all 40 | `MemoryError` after 8 frequencies, nothing returned |
| 0.34 | completes all 40 | `MemoryError` after 36 frequencies, nothing returned |
| 0.37 | completes | completes, bit-identical |
| 0.40 | all dense | four frequencies switch to the compressed backend (gate passes) |
| ≥ 0.45 | completes | completes, bit-identical |

This is the new retained-result accounting doing what it says; base has none on this path. The cost is that the refusal arrives after most of the work and exposes no partial result. Either estimate the retained size at admission and refuse up front, or accept this as intended. Owner's call.
Reproduce: lines `ret-*` of `s/lr2.txt` and `s/lr3.txt`.

**F78-3 · low.** A fatal error or a cancellation after one frequency has already exhausted recovery discards the failure list as well as the completed pairs. Consistent with "fatal means nothing is exposed", noted for completeness.

**F78-4 · low.** The failure text inside the partial result ends with "Select Automatic, or Dense explicitly, to retry" although the run was Automatic and dense had already failed. The text is inherited from the single-frequency path.

**F78-5 · information.** A progress callback that raises inside a channel solve is swallowed (same in base); one that raises at the new per-frequency report aborts the sweep. Progress stays monotone; #78 emits 405 reports where base emits 400.

---

## Draft #79 — scheduling

### 1. Plans by CPU grant

Plan-only probes of the nine benchmark cases (`results/scheduling-plans-by-cpu-grant.txt`):

| Grant (logical/physical) | Tails | Original six-frequency lists | Control |
|---|---|---|---|
| 4/4 real | all four → sequential | **all four → sequential** | pool kept |
| 3/3 real | all four → sequential | all four → sequential | pool kept |
| 2/2 real | only foil-tail → sequential | pool kept | pool kept |
| 1/1 real | sequential in both trees, decision not consulted | same | same |
| 4/2 emulated | all four → sequential | pool kept | pool kept |
| 3/2 emulated | all four → sequential | pool kept | pool kept |
| 2/1 emulated | pool kept | pool kept | pool kept |

The emulated 4/2 row matches the recorded Windows plans exactly: tails switch, original lists and the control keep the pool, baseline pools of 3, 3, 3 and 2 workers, and identical unknown counts (818/1082/1468/4192 for the pair). New relative to the Windows record: on four real cores the original lists also switch.

### 2. Timing, memory, cutoffs

Each pair ran alone on the host, base and draft alternating. Median wall time; memory is the peak unique set size of the process tree.

| Case | Grant | Base → draft plan | Wall s base → draft | Memory MiB base → draft |
|---|---|---|---|---|
| pair-tail | 4/4 | pool 3 → sequential | 19.2 → 12.1 (−37 %) | 761 → 831 |
| trap-tail | 4/4 | pool 3 → sequential | 24.3 → 14.5 (−40 %) | 856 → 919 |
| blob-tail | 4/4 | pool 3 → sequential | 45.8 → 23.2 (−49 %) | 971 → 1384 |
| foil-tail | 4/4 | pool 2 → sequential | 44.7 → 32.6 (−27 %) | 2084 → 2871 |
| pair | 4/4 | pool 3 → sequential | 29.0 → 24.5 (−16 %) | 789 → 840 |
| trap | 4/4 | pool 3 → sequential | 37.2 → 26.5 (−29 %) | 856 → 919 |
| blob | 4/4 | pool 3 → sequential | 59.7 → 36.6 (−39 %) | 977 → 1399 |
| foil | 4/4 | pool 3 → sequential | 147.5 → 81.3 (−45 %) | 1973 → 2977 |
| control | 4/4 | pool 2 → pool 2 | 7.7 → 7.6 | 417 → 423 |
| four tails | 3/3 | pool → sequential | −30 % to −49 % | as above |
| four originals | 3/3 | pool → sequential | −19 % to −47 % (one pair each) | as above |
| foil-tail | 2/2 | pool 2 → sequential | 84.9 → 52.2 (−39 %) | 1981 → 2822 |
| four tails | 4/2 emulated | pool → sequential | −31 % to −45 % | as above |

Linux and the Windows record agree in direction and size (Windows: −23 % to −42 % on the tails, private memory +39 % foil-tail, +28 % blob-tail).

**Memory.** The sequential path used up to 51 % more process memory (foil 1973 → 2977 MiB; blob-tail 971 → 1384 MiB). The largest share of its budget was 65 % (foil, 2977 MiB of 4.5 GiB). The increase coincides with the optional paired-assembly reservation, which the draft prices against the budget before choosing the sequential path (12 sequential decisions in my scans carried a paired reservation).

**Cutoff search.** A budget scan (17 budgets × 11 sweeps × two grants × both trees, plus explicit worker counts) found 23 plan changes. I timed the ones closest to the two decision thresholds:

| Sweep | Budget GiB | Isolated share (threshold) | Priced team cost / isolated cost | Wall s base → draft |
|---|---|---|---|---|
| trapezoid, 15 frequencies | 2.5 | 0.56 (0.50) | 0.93 | 51.2 → 50.0 (−2 %) |
| trap | 2.5 | 0.75 (0.50) | 0.68 | 25.7 → 22.0 (−14 %) |
| pair | 2.2 | 0.86 (0.50) | 0.59 | 25.4 → 22.7 (−11 %) |
| pair, 22 frequencies | 2.2 | 0.83 (0.50) | 0.61 | 79.6 → 68.1 (−14 %) |
| blob | 3.4 | 0.47 (0.25) | 0.54 | 57.6 → 30.9 (−46 %) |
| foil | 4.5 | 0.34 (0.25) | 0.73 | 147.5 → 81.3 (−45 %) |

**No slowdown counterexample was found.** The nearest case is break-even. The cost model assumes linear thread scaling, which is optimistic (four threads gave about 1.6× on the pair), but the pool it replaces idles its other workers while the isolated job runs, so the comparison still favours the team.

Other paths:

| Path | Result |
|---|---|
| Explicit worker count (1–4), all 11 sweeps | plan identical to base; the decision is consulted only for `auto` |
| Scratch-backed plans (15 probes; foil-tail at 3.1 GiB run for real, 0.87 GB scratch reserved) | plan and result unchanged; the draft declines |
| Thread override of 1 | pool kept |
| Budgets too small for a pool (163 probes) | sequential in both trees, identical |
| Genuine budget refusal (0.05 GiB) | identical `MemoryError` in both trees before any solve |
| Compressed or mixed pool plans | **not observed**: at these sizes base leaves the pool before it would select a compressed worker. That guard is covered only by the draft's unit test |
| Deferred work | **not exercised**: no run in either tree deferred a unit |

Observation, not a defect: the choice is not monotone in the budget. The pair tail is sequential at 2.2–2.8 GiB, a 2-worker pool at 3.1, sequential at 3.27, a 3-worker pool at 3.4. Each step follows a change in funded worker count.

### 3. Dense agreement of the rotated pair at 32 GHz

Reproduced: draft 4.2e-11 (VV) and 2.0e-11 (HH) against the reference, where base shows 8.8e-14. **The cause is the BLAS thread count, not the scheduler.**

| Run at 32 GHz (4192 unknowns, condition estimate 8.1e5, backend `cpu` in all) | VV error | HH error | dB | degrees |
|---|---|---|---|---|
| Base pool, 1 thread per worker | 0 | 0 | 1e-15 | 5e-15 |
| Base sequential, 1 thread | 0 | 0 | 1e-15 | 5e-15 |
| **Reference itself, rerun with 2 threads** | 4.3e-11 | 2.8e-11 | 7.8e-08 | 1.7e-07 |
| **Reference itself, rerun with 4 threads** | 4.2e-11 | 2.0e-11 | 4.1e-08 | 1.2e-07 |
| Base sequential, 4 threads (`workers=1`) | 4.2e-11 | 2.0e-11 | 4.1e-08 | 1.2e-07 |
| Base pool, 2 threads per worker (budget 2.2 GiB) | 4.9e-11 | 1.5e-11 | 5.4e-08 | 9.7e-08 |
| Draft sequential, 4 threads | 4.2e-11 | 2.0e-11 | 4.1e-08 | 1.2e-07 |

The benchmark reference runs with one thread. A base pool worker also runs with one thread, so it repeats the reference's arithmetic bit for bit; the earlier "1e-13" agreement measured that coincidence, not accuracy. Any run with another thread count, base included, lands at about 5e-17 × condition number.

Across 22 frequencies of the pair the error tracks the condition estimate (1.9e4 → 1e-13 … 8.1e5 → 4e-11). Other geometries:

| Geometry | Condition estimate | Worst error VV / HH with 4 threads | Deepest sample relative to peak |
|---|---|---|---|
| Rotated pair 28–34 GHz | 5.8e5–9.4e5 | 4.3e-11 / 2.8e-11 | 1e-3 |
| Gap pair 4–14 GHz | 2.7e5 | 4.3e-12 / 2.7e-12 | 2e-3 |
| Magnetic pair 3–12 GHz | 4.3e5 | 7.7e-13 / 2.8e-12 | 2e-3 |
| Airfoil 0.7–2.45 GHz | 3.5e4 | 4.7e-14 / 7.6e-13 | 2e-3 |
| Tilted 4–11.25 GHz | 4.0e4 | 5.7e-13 / 3.4e-13 | 6e-4 |
| Sheet 1–3.75 GHz | 2.5e4 | 3.3e-14 / 3.0e-14 | 1e-2 |
| Trapezoid 40–60 GHz | 1.6e3 | 4.3e-15 / 3.5e-15 | 2e-4 |
| Blob 5.6–7.6 GHz | 8.6e2 | 9.8e-16 / 1.5e-15 | 9e-3 |

Every value is inside the limits (1e-10 field, 1e-5 dB, 1e-5 degrees). The margin on the pair is about a factor of 2. The existing condition gate bounds it: at 36 GHz the estimate reaches 1.06e6 and both trees refuse the sweep.

Suggestion for the benchmark, not for the scheduler: run the reference with the same thread count as the candidate, or state the criterion relative to the condition estimate. As written, a candidate could fail the 1e-10 criterion near the condition gate for reasons unrelated to the change under test.

Weaknesses of this part: the deepest sample in any fixture was 2e-4 of the peak, so the benchmark's below-80 dB branch (1e-4) was never populated, and no fixture had strongly unequal channel peaks (HH/VV between 0.9 and 1.1).

### 4. Combined tree

| Check on `65cfab47` + #79 diff | Result |
|---|---|
| Direct API: clean, injected, exhausted, integrity failure, certified, single | identical to #78 alone, bit for bit |
| `run_fresh` on the pair tail: sequential by #79 | the #78 loop is **not entered** (0 calls); `run_fresh` solves one frequency per call |
| `run_fresh` with a dense failure at 32 GHz | that frequency retried on the hierarchical backend; same as #79 alone |
| `run_fresh` with recovery exhausted at 32 GHz | `LinAlgError`, same as #79 alone; no `IncompleteSweepError` on the desktop path |
| Test suite | 203 passed (194 + 9) |

No interaction found. The two drafts stay on separate paths: #78 only acts on a direct multi-frequency Automatic call, and `run_fresh` never makes one.

---

## Limits of this review

- No Windows, macOS, SMT or cgroup-quota host. Physical-core counts below the logical count are emulated.
- The live-memory branch of the #78 budget scope, deferred pool work, and compressed or mixed pool plans were not exercised.
- Failures were synthetic (raised after the real channel solve); no naturally singular system was used.
- Timing pairs are 2 per case on the main grant and 1 on several secondary ones; differences under about 5 % are within noise.
- Scheduling field arrays (about 9 MB) are not committed; the JSON records and all recovery fields are.

## Reproduce

Layout expected by the scripts: `R/s` (this folder's `s/`), `R/mat`, `R/geo`, and worktrees `R/t/base`, `R/t/p78`, `R/t/p79`, `R/t/both`.

```
git worktree add --detach R/t/base 9031e3af37857db4cd78c330b57722d0f03885a4
git worktree add --detach R/t/p78  65cfab47e2a0a523c5dc50fed76f513116fd3ec7
git worktree add --detach R/t/p79  8c343ea738e8a641ecd64e946611808c2e3b58e6
git worktree add --detach R/t/both 65cfab47e2a0a523c5dc50fed76f513116fd3ec7
git diff 9031e3af 8c343ea7 | git -C R/t/both apply --3way

# recovery (#78): lr1..lr6, three at a time
bash R/s/rrun.sh R/s/lr1.txt 3 R/out/r ; python3 R/s/ran.py R/out/r ; python3 R/s/ran2.py R/out/r
# single findings
python3 R/s/rec.py R/t/p78 range-last R/out/r disp=1 size=70 fs=1,0.8,1.3,0.9,2.6      # F78-1
grep ret- R/s/lr2.txt R/s/lr3.txt                                                      # F78-2

# scheduling (#79)
bash R/s/plans.sh R/out/pl ; python3 R/s/pan.py R/out/pl
bash R/s/scan.sh  R/out/sc ; python3 R/s/san.py R/out/sc
bash R/s/timed.sh R/s/lt1.txt R/out/t  ; python3 R/s/tan.py R/out/t detail     # alone on the host
bash R/s/timed.sh R/s/lt3.txt R/out/t3 ; python3 R/s/tan.py R/out/t3
bash R/s/timed.sh R/s/lt2.txt R/out/acc ; bash R/s/timed.sh R/s/lt5.txt R/out/t5
python3 R/s/acc2.py R/out/t5 R/out/acc R/out/t3
bash R/s/timed.sh R/s/lt4.txt R/out/t4                                          # combined tree
```

Tables are in `results/`, raw records in `raw/` (`recovery-json`, `recovery-fields`, `scheduling-json`).
