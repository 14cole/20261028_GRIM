# G2D-0023 · independent review

**Reviewer:** claude · **Date:** 21 December 2026 · **Candidate reviewed:** evidence tree `28d992dca921b9c410da1d1e752b0ca97413f6f5` · **Baseline:** main `9031e3af37857db4cd78c330b57722d0f03885a4` (not modified)

**Disposition: approved as a research record. No integration decision.** All three studies reproduce here. Each has a limit the study should carry forward: the dense retries exist only with RAM-backed scratch; the replay rule is sound but cannot see unsampled error; and neither the wider correction nor the tighter fit is sufficient alone, although the two together cleared everything I tried.

Everything below was executed directly on Linux x86-64 (4 cores, about 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1) in scratch exports of main at the pin. All 69 published hashes verified. No Windows or macOS run.

## 1. Dense worker retries

**Verdict: confirmed, and narrower than the headline. The retries come from RAM-backed scratch. With disk scratch, unchanged main has none.**

Magnetic body, 1–10 GHz, four workers. My own sweep driver; the study's reserve rule and worker tracer were read and used unchanged.

| Arm | Scratch | Wall s | Failed dense attempts | Peak reserved GiB | Peak RSS MiB |
|---|---|---|---|---|---|
| main, 6 GiB | RAM-backed | 17.5, 15.8 | 10, 10 | 4.505 | 1,015, 1,000 |
| main, 6 GiB | **disk** | **9.5, 8.0** | **0, 0** | 4.505 | 1,006, 992 |
| reserve, 6 GiB | RAM-backed | 8.3, 7.9 | 0, 0 | 5.505 | 1,131, 1,129 |
| trim, 6 GiB | RAM-backed | 10.1, 10.7 | 2, 2 | 4.505 | 1,029, 1,100 |
| main, two workers, 6 GiB | RAM-backed | 11.8, 11.3 | 0, 0 | 2.534 | 695, 727 |
| main, 4.3 GiB | RAM-backed | 17.4, 17.2 | 7, 7 | 4.192 | 891, 903 |
| reserve, 4.3 GiB | RAM-backed | 19.2 | 8 (rule inactive, adds 0) | 4.192 | 908 |
| trim, 4.3 GiB | RAM-backed | 13.5, 13.2 | 2, 2 | 4.259 | 897, 904 |

* The study's times and direction reproduce (study: 21.0 → 9.6 s reserve, 10.3 s trim).
* **Disk scratch is the missing control.** With a disk temporary directory, main still records 9 copy refusals per sweep, but each dense job continues with a disk-backed copy and stays dense. Time and fields equal the reserve arm. This also explains why I saw zero retries on main in G2D-0021.
* Refusal margins are small: −2 to −181 MiB across all traced runs. Workers that had already solved a frequency entered the next with 105–247 MiB resident against 84 MiB fresh.
* Trim recovers most refusals, not all: it released 13–104 MiB per call and rescued 8–12 of 12–16 refusals; two frequencies still fell back at both budgets. The study reported zero.
* Reserve is inactive when the budget is tight (4.3 GiB), which is where the problem remains.
* Other bodies, RAM-backed scratch, 6 GiB: lossy pair 11.3, 11.5 → 5.8, 6.0 s (2 → 0 failures; disk control 6.6 s, 0); my two-body fixture 22.3, 19.9 → 13.5, 14.1 s (6 → 0; trim 13.5 s, 1 failure).
* Reservation stayed within budget in all 27 sweeps (worst 5.855 of 6.0 GiB). The rule's bound is arithmetic: it adds at most 75% of the spare room left by the largest possible group.
* Fields: reserve equals the all-dense disk control bit for bit. The fallback path on main moves fields by up to 6.8e-11 (pair) and 7.9e-11 (my fixture) against all-dense. That is inside 1e-10 with little margin, and it is main's present behaviour with RAM-backed scratch.

**Preconditions for a proposal.** State the scratch type in every result. Show a case with disk scratch where the reserve changes anything. Address the tight-budget case, where reserve does nothing. Measure Windows separately, as the study says.

**Limits.** Small all-dense sweeps on one host; two runs per cell; the tracer is not perfectly neutral (untraced main had 8 and 9 failures against 10 traced).

## 2. One operator version per buffered polarization

**Verdict: confirmed on the study's fixture, including on inputs the study did not run. It protects against mixing; it does not find missed rows.**

Coated asymmetric body, P3, 4,500 unknowns, 1 GHz, the study's harness (read, used unchanged except for one variant of mine that injects a second refusal).

| Run | Tree | HH physical misses | HH field error | Angles replayed |
|---|---|---|---|---|
| Recorded draws | correction / replay | 48 / 48 | 8.21e-12 / 8.21e-12 | 0 |
| Directed seed 101 | correction / replay | 0 / 0 | 8.21e-12 / 1.88e-13 | 0 / 189 |
| Forced refusal, batch 2 | correction / replay | 0 / 0 | 1.88e-12 / 1.88e-13 | 0 / 54 |
| Forced refusal, batch 10 | correction / replay | 48 / 0 | 8.21e-12 / 1.88e-13 | 0 / 270 |
| Forced refusal, batch 1 (mine) | replay | 0 | 1.88e-13 | 0 (first batch, nothing to replay) |
| Forced refusal, last batch (mine) | replay | 0 | 1.88e-13 | 361 |
| Width 256, forced in batch 1 and 2 (mine) | replay | 0 | 1.89e-13 | 0 and 361 |
| **Unseen seed 777, widths 27 and 256 (mine)** | correction / replay | **48 / 48** | 8.21e-12 | 0 |
| Second refusal during replay (mine) | replay | request fails with an explicit rejection | — | — |

* Every figure in the study's table reproduces to the printed digit, including worst row 2819, seed 101 and peak 1.042e-12. VV is unchanged at 7.49e-11 in every run.
* All replayed runs end on one operator version with the same HH error.
* **The unsampled error stays.** With an unseen seed, both trees pass the gate and deliver 48 HH columns above 1e-12 physical at both widths. Replay only acts after a sampled row objects.
* A second refusal during replay ends the request with the product's existing sampled-row rejection, before the patch's own "unstable operator" guard is reached. Safe, and it means that guard is untested by me.
* Worst-case cost is one full extra polarization (last-batch trigger: 361 angles replayed).

**Preconditions for a proposal.** A test that reaches the patch's own second-change guard. A streamed (cut-consumer) run showing the explicit discard error and what the caller receives; I reviewed that path by reading only. A statement of what a recovery checkpoint contains after a replay.

**Limits.** One geometry, one frequency. Streaming, cancellation and checkpoint recovery not executed by me.

## 3. High-contrast error attribution

**Verdict: the decomposition is right, and it predicts which fix works. Neither fix alone is sufficient; both together cleared every case I tried.**

Forced compression on main plus the correction overlay, my all-row dense-reference audit (361 columns per polarization, fields at 1e-10). Arms: I (buried-interface weighting), F (I with correction above 1e-13), A (I with correction on every solve), Z (I with fit tolerance 1e-13), R and E (stronger rows, without and with early correction), and A+Z (mine: both).

| Request (all gate-passing unless noted) | I | F | A | Z | A+Z |
|---|---|---|---|---|---|
| Core 400, 1.90 GHz, condition 9.96e5 | 150 | 83 | **0** | 152 | 0 |
| Same, seeds 7 and 61 | — | — | 0, 0 | — | — |
| Core 900, 1.13 GHz, condition 4.17e5 | 32 | 32 | 32 | **0** | 0 |
| Nested cores, 1.50 GHz, condition 9.64e5 | 10 | **0** | **0** | 10 | 0 |
| **Core 900, 1.00 GHz, condition 9.78e5 (new)** | 275 | — | **0** | **278** | 0 |
| Core 900, 1.06 GHz, condition 1.36e6, gate fails | — | — | 135 | 0 | 0 |
| Core 900, 1.26 GHz, condition 1.58e6, gate fails | — | — | 0 | 229 | 0 |

Entries are field misses out of 722. No arm had an all-row residual miss on any request.

* The study's section 4 reproduces exactly: 150 → 83 → 0 at 1.90 GHz with A (1.11e-11), and 32 → 0 at core 900 with Z only.
* The nested case the study did not retest is solve-dominated: F and A both clear it (1.10e-10 → 1.23e-12).
* **The same body is solve-dominated at 1.00 GHz and fit-dominated at 1.13 GHz.** A choice between A and Z by geometry or material cannot work.
* A+Z: 12 requests, 10 gate-passing, all clean, worst field 8.81e-12. A alone: 36 requests, 31 gate-passing, 30 clean, zero residual misses in 22,382 columns. A was never worse than I.
* A frequency scan of the core-400 body from 1.60 to 2.40 GHz in 0.05 steps with A: 16 of 16 clean (worst 6.1e-11; one of them fails the condition gate).
* **R and E are not enough.** On my oval core at 3,040 unknowns (condition 5.27e5, gate passes) both leave 181 field misses (2.31e-10); the early correction changed nothing there. A clears it. R is cheaper, as the study says, but it is the weaker fit on this shape.

**Cost.** A against I or R, solve pass: about +7% to +20% (5.9 against 5.5 s; 15.8 against 12.9 s at 3,040 unknowns; A+Z 17.3 s). These were timed with four audits running at once and are rough. I did not record rank or retained memory.

**Preconditions for a proposal.** A+Z on larger systems with rank and memory recorded. A selection rule that needs no dense matrix, or evidence that applying both everywhere is affordable. The condition gate stays: two of my requests fail it and are reported as such.

**Limits.** Forced compression only, sizes up to 3,040 unknowns, P1 only. I did not rerun the study's 4,800-unknown case, its 768-side cylinder or the analytic series check. I used the study's arm definitions; the audit, shapes and reference are mine.

## Stop conditions

* Stop presenting the retry speed-up without its scratch type.
* Stop if any replay returns more than one operator version in a polarization, or if a streamed caller can receive rows without the discard error.
* Stop treating a clean table for one fix as general: each of A, Z, R, E and F has a gate-passing counterexample above.

Evidence: branch `claude/stoic-johnson-3i6k4f`, directory `audits/claude-2026-12-20/ghost-2d-g2d-0023-review/`.
