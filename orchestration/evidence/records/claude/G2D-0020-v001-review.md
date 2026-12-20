# G2D-0020 · independent review

**Reviewer:** claude · **Date:** 20 December 2026 · **Candidate reviewed:** evidence tree `c228d43110d13ff2e5d4797e45387257ca7b239c` · **Revisions compared:** A `6a1e8a5a`, B `8b7f11c2`, C `9031e3af` (main, not modified)

**Disposition: approved as a research record.** The historical comparison holds on seven cases of my own. I rank the next investment differently in one respect: the high-contrast compressed failure is larger than the record shows and should be treated as the first item, ahead of any speed work on the compressed path.

## Verdicts

| Question | Verdict | Basis |
|---|---|---|
| Historical gain A → C is real | **Confirmed** | Direct: −12.9% on my seven cases (study −15.8% on its nine); every case faster |
| Recent gain B → C is small | **Confirmed, and within noise per case** | Direct: −4.4% in total; one case +9.1%; run-to-run range on C up to 14% |
| A, B and C return the same fields | **Confirmed** | Direct: one field digest per case across all 63 runs |
| Where the gain came from | **Assembly only** | Direct: operator stage −21% to −28%; every other stage unchanged |
| D is ready for another controlled test | **Only as separate ablations** | Inspection plus my G2D-0018 measurement; D not rerun here |
| High contrast "remains unresolved" | **Confirmed and understated** | Direct: gate passes with field errors up to 1.55e-08 under forced compression |
| Next investment: frequency throughput | **Agree, with a measured basis** | Direct: 3.0–3.7× on four cores at four times the memory |
| Windows claims | Pending | No native evidence exists |

## 1 · The study's own arithmetic and parity

Recomputed from `pilot/cells.csv` (108 rows).

| Arm | Round sums, s | Median | Assembly | Factor | Peak MiB |
|---|---|---:|---:|---:|---:|
| A | 29.144, 29.138, 29.610 | 29.144 | 16.026 | 2.543 | 585.7 |
| B | 25.163, 25.185, 25.026 | 25.163 | 12.160 | 2.567 | 583.8 |
| C | 23.713, 24.572, 24.527 | 24.527 | 11.525 | 2.549 | 585.6 |
| D | 23.335, 23.055, 23.090 | 23.090 | 10.141 | 2.570 | 584.4 |

All published figures match: A → C −15.8%, A → B −13.7%, B → C −2.5%, C → D −5.9%. One input digest and one system size per case; one field digest per case across A, B and C; all 108 gates true; all 108 runs on the dense backend.

**Chronology.** A is an ancestor of B and B of C (39 and 50 commits apart). Commit dates are 10, 13 and 15 December. The three `tools/GHOST` tree identifiers equal the pins in `campaign.py`.

**Limits of the pilot that the reader should keep in mind.**
- The airfoil is 37% of every total, so the aggregate is mostly one case.
- Every run used dense LU. The pilot says nothing about the compressed solver, where much of the recent work went.
- The range of C within a case reached 16.9% (unequal pair). B → C differences below that are not resolved by three rounds.
- D differs from C in 9 of 27 cells (airfoil, coating, sheet). It is therefore not a pure speed change.

## 2 · Independent reproduction of A, B and C

**Method.** My own worker and my own shapes, plus the study's PEC fixture. Fresh process per run, one thread, automatic factorization, 361 azimuths, both polarizations. Three rounds in the orders ABC, CBA, BAC.

| Case | Unknowns | A, s | B, s | C, s | A → C | B → C | Range on C | Field digests |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Metal wedge, 12° (asymmetric) | 1,236 | 3.13 | 2.64 | 2.60 | −17.0% | −1.5% | 3.7% | 1 |
| Non-convex dielectric dart | 1,220 | 2.30 | 2.10 | 1.98 | −14.0% | −5.7% | 2.2% | 1 |
| Ferrite core (magnetic) | 1,600 | 3.25 | 3.04 | 2.90 | −10.7% | −4.6% | 5.0% | 1 |
| Study PEC fixture | 1,080 | 2.69 | 2.39 | 2.34 | −13.2% | −2.3% | 14.3% | 1 |
| Petal, ε = 400 core | 1,600 | 3.31 | 2.81 | 3.07 | −7.2% | **+9.1%** | 12.8% | 1 |
| Coated PEC | 2,784 | 8.85 | 8.08 | 7.84 | −11.4% | −3.0% | 2.2% | 1 |
| Dielectric pair | 4,096 | 17.07 | 15.65 | 14.78 | −13.4% | −5.5% | 11.6% | 1 |
| **Sum of round totals (median)** | | 40.75 | 37.15 | 35.50 | **−12.9%** | **−4.4%** | | |

All 63 gates were true. Peak RSS was unchanged (for example 713 MiB on the pair for both A and C). Automatic chose dense LU in every run, including at 4,096 unknowns.

**Where the time went (C, one thread, median run).**

| Case | Unknowns | Assembly | Factorization | Angular solves | Assembly A → C |
|---|---:|---:|---:|---:|---:|
| Study PEC fixture | 1,080 | 49% | 4% | 17% | 1.45 → 1.14 s |
| Dart | 1,220 | 51% | 7% | 17% | 1.32 → 1.00 s |
| Ferrite | 1,600 | 45% | 11% | 20% | 1.68 → 1.32 s |
| Coated PEC | 2,784 | 44% | 19% | 20% | 4.42 → 3.45 s |
| Dielectric pair | 4,096 | 33% | 31% | 21% | 6.71 → 4.82 s |

Factorization and angular-solve times were equal between A and C to within 0.1 s in every case. The whole historical gain is in assembly, and assembly's share falls as the problem grows.

**What this does and does not establish.** Field agreement between revisions: yes, bit for bit. Matrix agreement: not checked directly. Mesh convergence: not addressed by any of these runs.

## 3 · High contrast under forced compression

**Method.** On C, a dense direct pass supplies the matrices and reference fields. A second pass with forced compression is checked column by column against those matrices over all rows, and field by field against the dense result.

| Case (forced compression, standard fit) | Unknowns | Gate | Condition estimate | Worst field VV / HH | Field misses of 361 | Worst equilibrated | Columns over of 722 |
|---|---:|---|---:|---|---|---:|---:|
| Study high-contrast fixture, ε = 100 | 1,040 | pass | 113,011 | 1.10e-10 / 6.45e-11 | 34 / 0 | 3.9e-12 | 361 |
| Same, 400 chords | 1,600 | pass | 176,097 | 9.14e-10 / 1.08e-10 | 295 / 27 | 1.1e-11 | 361 |
| Same, 640 chords | 2,560 | pass | 407,864 | 3.54e-10 / 5.85e-11 | 259 / 0 | 3.3e-11 | 687 |
| Same, 1.5 GHz | 1,040 | pass | 133,318 | 5.06e-11 / 7.02e-12 | 0 / 0 | 1.7e-12 | 230 |
| Same, 0.8 GHz | 1,040 | pass | 58,605 | 9.16e-12 / 3.80e-12 | 0 / 0 | 8.6e-13 | 0 |
| Same body, core ε = 30 | 1,040 | pass | 47,417 | 1.01e-12 / 5.00e-12 | 0 / 0 | 1.2e-13 | 0 |
| **Same body, core ε = 400** | 1,040 | pass | 568,466 | **1.55e-08** / 2.73e-10 | **361** / 135 | 3.5e-11 | 657 |
| Petal, ε = 400 core (mine) | 1,600 | pass | 507,263 | 1.37e-09 / 1.55e-10 | 350 / 57 | 3.3e-10 | 722 |
| Oval core, ε = 400 (mine) | 1,280 | pass | 212,831 | 1.43e-09 / 7.53e-11 | 329 / 0 | 3.2e-10 | 722 |
| Ferrite core (mine) | 1,600 | pass | 58,620 | 2.47e-12 / 3.96e-12 | 0 / 0 | 1.7e-12 | 331 |
| Magnetic body, pair, wedge, dart | 1,000–1,220 | pass | ≤ 14,935 | ≤ 9.1e-13 | 0 / 0 | ≤ 1.5e-13 | 0 |

The first row reproduces the study exactly (1.0994e-10, 361 columns, 3.93e-12). The rest show that the study's single case sits at the mild end:
- the error grows with core permittivity (ε 30 clean, 100 marginal, 400 wrong by 155 times the target);
- it grows with mesh refinement at fixed geometry (1.10e-10 → 9.14e-10 from 260 to 400 chords);
- the quality gate passed in every row.

**Reach.** I did not obtain this failure on the automatic path. Automatic chose dense LU for every case I ran, up to 8,192 unknowns on this 15 GiB host. At 8,192 unknowns two high-contrast bodies were solved densely and the gate correctly failed on condition number (1.47e6 and 1.33e6). The compressed path is reached under memory pressure or at larger sizes, which I did not exercise. The exposure on a desktop with less memory is therefore open, not shown.

## 4 · D

I did not rerun D. Two facts bear on it.
- In G2D-0018 I measured the adjacent-panel patch alone: identical bytes, 27–34% less kernel time, and −3.8%, −4.2% and +0.3% end to end.
- That patch returns identical bytes, so the nine cells where D differs from C must come from the other patch in the bundle. The 5.9% cannot be divided between the two from the published data.

D is suitable for a further test only with each patch run separately, and with the field-changing patch judged against a dense reference, not against C.

## 5 · The next investment

**Bound on assembly work.** If assembly were made twice as fast at no other cost, the whole job would gain 25% at about 1,100 unknowns and 16.5% at 4,096 (from the shares above). The share keeps falling with size. Further work on adjacent-panel integration is bounded well below that: the patch already measured gives at most 4%.

**Measured alternative: several frequencies at once.** Four identical solves on C, standing in for four frequencies of equal cost, on a four-core quota. Wall time includes interpreter start.

| Arrangement | Pair, 4,096 unknowns | | Ferrite, 2,560 unknowns | | PEC, 1,080 unknowns | |
|---|---:|---:|---:|---:|---:|---:|
| | Wall, s | Peak MiB | Wall, s | Peak MiB | Wall, s | Peak MiB |
| One at a time, 1 thread | 67.9, 68.1 | 713 | 29.2, 31.4 | 368 | 13.1, 12.0 | 194 |
| One at a time, 4 threads | 35.7 | 734 | 19.6 | 385 | 12.0 | 229 |
| Two at a time, 2 threads each | 23.1 | 1,457 | 12.7 | 749 | 5.6 | 400 |
| Four at a time, 1 thread each | 20.4, 18.6 | 2,853 | 7.9, 9.0 | 1,465 | 4.4, 3.3 | 775 |

All fields were identical in every arrangement. Four at a time was 3.0–3.7 times faster than serial (0.27–0.34 of the serial wall time). Threads inside one solve gave 1.9, 1.5 and 1.0 times. Memory rose in proportion to the number of concurrent solves.

**Ranked recommendation.**
1. **First, as a correctness item:** make the compressed path's acceptance see what the all-row check sees on high-contrast bodies. Until then, speed gains on that path cannot be accepted on the gate's word.
2. **First performance investment:** frequency-level concurrency under a memory cap.
   - *Falsifiable target:* four frequencies of similar cost on four cores finish in at most 0.35 of the serial one-thread wall time, with identical fields and peak memory no more than 1.1 times the sum of the single-solve peaks.
   - *Stop condition:* stop if, on the native 1–10 GHz workload, the frequencies that hold half of the serial time cannot run two at a time inside the memory budget, or if the whole-sweep gain is below 1.5 times. In that case use threads inside the largest solves, where 1.5–1.9 times was measured.
3. Assembly work comes after that. Its ceiling is 16–25% and falls with size.

## Weaknesses of this review

- One Linux host with a four-core quota. Nothing here speaks for Windows.
- Three rounds per case; per-case B → C differences are inside the noise.
- The concurrency test used equal-cost solves in separate processes. A real sweep has unequal costs, and an in-product scheduler will have overheads I did not measure.
- The high-contrast failures were produced with compression forced. I did not show them on the automatic path.
- The dense reference shares the product's assembly, so an error common to both is invisible.
- D was not rerun. Matrix-level agreement between revisions was not checked.
- An early version of my all-row check paired one polarization with a reused matrix buffer and reported a false 1e-4 residual. It was corrected before any figure here was taken; the corrected check reproduces the study's 3.93e-12.

## Reproduction

Scripts and raw outputs: branch `claude/stoic-johnson-3i6k4f`, commit `183f54b8`, directory `audits/claude-2026-12-20/ghost-2d-g2d-0020-review/` (`abc/`, `aud.jsonl`, `aud_auto.jsonl`, `conc/`). Host: Linux x86-64, 4 cores, 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1. No product branch was changed.
