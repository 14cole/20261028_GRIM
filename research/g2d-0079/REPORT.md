# G2D-0079 · Opus · Independent validation of the compact FMM

**Recommendation: advance the FMM as research, restricted.** I could not make it return a silently wrong field on any undamaged problem. Two gaps need fixing before integration: it stops on
low-frequency problems that Dense solves, and its check of 48 exact rows can miss a damaged part of the operator.

Research evidence only. Nothing here approves a release, and timings below are not performance evidence.

## Results

| Question | Finding |
|---|---|
| Accuracy | 69 cases, both channels. All 49 accepted FMM solves are within the 1e-6 limit. Worst difference from Dense: 2.8e-9 |
| Former 1e-10 limit | One FMM case exceeds it (`low_solo_0.001`), and there Dense is the less accurate one. Forced Compressed exceeds it in 20 of 57 |
| Exact physics | 37 cases could be compared with an exact series. FMM error is never more than 1e-12 of the peak above Dense's. The mesh sets the error, not the FMM |
| All-row backward error | At most 7.5e-15, physical and equilibrated, over 164 channel and setting combinations. The limit is 1e-12 |
| Low frequency | **Gap.** FMM refuses 7 of 17 cases that Dense accepts. It raises an error and returns no field |
| Damaged operator | **Gap.** 7 of 24 damaged blocks passed unnoticed, with field errors up to 1.2e-4 |
| Sharp resonances | GHOST's condition limit refuses all eight cases on or beside a resonance, for every solver. With it off, FMM and Dense still agree to 3.4e-9. Just inside the limit they agree to 2.7e-13 |
| Unsupported | The free sheet stops with `NotImplementedError` |

Every number comes from `results/`. `runs.jsonl` holds each case and `statistics.txt` the totals.

## Strongest counterexamples

**1. Low frequency.** `low_pec_0.01` is two metal cylinders with 2,800 unknowns and a condition number of only 1.1e4. Dense solves it. The FMM stops with "did not reach its backward error".

`Multipole._shift` evaluates the Hankel function before the mode scaling that would keep it in range. When two far boxes are very close in wavelengths, that value overflows and the product becomes non-finite.

| Case | Closest far boxes (wavelengths) | Overflowing translations | FMM |
|---|---:|---:|---|
| `low_trio_0.01` | 0.0063 | 0 of 124 | accepted |
| `low_trio_0.003` | 0.0019 | 10 of 124 | refused |
| `low_pec_0.01` | 0.0019 | 6 of 178 | refused |
| `low_solo_0.001` | 0.00065 | 0 of 80 | accepted |
| `low_solo_0.0001` | 0.000065 | 40 of 80 | refused |

Overflow occurs in all 7 refused cases and in none of the 3 accepted cases examined. Box size, distance and expansion order are known before any solve, so it can be predicted. A mesh built for a high frequency and
reused far below it is the likely trigger. Very fine local detail could do the same. Smaller leaves make it worse: at leaf 40, four more cases failed.

**2. The row check.** In `trio_60` I scaled the contribution of one far block and solved normally.

| Relative damage | Accepted | Worst field error of an accepted solve |
|---|---:|---:|
| 1e-3 | 4 of 12 | 1.2e-4 |
| 1e-6 | 3 of 12 | 2.0e-7 |
| 1e-9 | 12 of 12 | 2.0e-10 |

At the two larger levels, damage was caught exactly when a checked row coupled to the damaged block. The README says an FMM error "cannot pass unnoticed". That is too strong, and the hand-off already says so.
G2D-0080 found the same gap independently using single coefficients. This is injected damage. I found no such fault in an undamaged run.

Rows spread evenly would cover far more. This counts far blocks that no checked row can see, for three random draws:

| Case | Far blocks | 48 random rows | One row per leaf box | Four per leaf box |
|---|---:|---:|---:|---:|
| `trio_60` | 74 | 7, 4, 0 | 3, 2, 3 (16 rows) | 0, 0, 0 (64 rows) |
| `trio_10ghz` | 264 | 43, 56, 47 | 5, 7, 11 (32 rows) | 5, 6, 5 (128 rows) |
| `test_duet_10` | 196 | 21, 11, 12 | 0, 0, 0 (32 rows) | 0, 0, 0 (128 rows) |
| `test_duet_20` | 354 | 72, 79, 75 | 0, 0, 0 (64 rows) | 0, 0, 0 (256 rows) |

One row per box is not enough where a box spans several bodies. Rows should be chosen per box and per region. Even then, a fault confined to one unchecked row stays invisible, so the checksum proposed in G2D-0080 is still needed.

## Hypotheses I tried to confirm

| | Outcome |
|---|---|
| H1 resonance amplifies error | True but harmless. Error rises with condition number and reached 3.4e-9 at a quality factor of 1.6 million, where the solve is refused anyway |
| H2 low frequency | **Confirmed** as overflow. Loss of accuracy before overflow is small: at most 3.5e-11 against the refined solution |
| H3 FFT translations lose digits | Not seen. At 20 and 40 GHz (16,332 and 32,661 unknowns), 160 random exact rows agree to 3.2e-13. This is a sample, not a full check |
| H4 strong absorption overflows | Not seen, with permittivity up to 5 − 2000j. The condition limit refuses that last case for every solver |
| H5 hidden common bias | Not seen. Dense and FMM converge together to the exact series |
| H6 gaps, thin coatings, corners | Not seen, with gaps down to 0.001 wavelengths |

## Where the error comes from

Each case with a split was solved three ways: a refined LU of the exact matrix, a refined LU of the FMM's own matrix, and the FMM's solver.

| Case | Mesh error against exact physics | FMM operator alone | FMM operator and solve | Dense, unrefined |
|---|---:|---:|---:|---:|
| `trio_60` | 9.2e-6 | 1.8e-14 | 1.9e-14 | 4.2e-14 |
| `trio_120` | 1.1e-6 | 3.0e-14 | 3.1e-14 | 4.9e-14 |
| `nest_80` | 4.3e-6 | 2.9e-14 | 3.0e-14 | 1.8e-13 |
| `loss100` | 2.5e-5 | 2.0e-14 | 2.0e-14 | 1.9e-13 |
| `low_trio_0.01` | 4.7e-7 | 3.1e-12 | 3.1e-12 | 1.0e-12 |
| `cavity_near` | no series | 2.8e-13 | 5.0e-13 | 8.9e-14 |

Where the FMM's error is above rounding, the operator sets it. The iterative solve rarely adds anything visible, and no split needed GMRES.

**Convergence.** `trio` at 30, 60 and 120 panels per wavelength gives 7.7e-5, 9.2e-6 and 1.1e-6, about eight times better per doubling, for Dense and FMM alike.

**Expansion tolerance.** At 1e-6 the FMM's own checks refused all four cases tried. Their operators alone would have cost up to 1.8e-5. At 1e-8 all four passed, with errors up to 1.0e-7. The default of 1e-12 has ample margin, and 1e-14 gains nothing. This sweep used leaf 40, where the two low-frequency cases overflow at 1e-12 and 1e-14.

## Signal level

| Level below peak | Samples | Largest dB change | Largest phase change (degrees) |
|---|---:|---:|---:|
| 0 to 20 dB | 30,980 | 2.5e-8 | 1.1e-7 |
| 20 to 40 dB | 1,029 | 2.4e-10 | 2.8e-9 |
| 40 to 60 dB | 9 | 2.3e-10 | 2.1e-9 |

No exact zeros and no non-finite fields were delivered. Only nine samples lie below 40 dB, so very deep nulls are not tested.

## A side finding in GHOST's Dense solver

On `low_solo_0.0001`, a 0.15 m magnetic cylinder at 0.0001 GHz with a raw condition number of 9e7, production Dense passes its gate with an error of 8.3e-7 against the exact series. Compressed, and a refined solve
of the same matrix, are both within 3.2e-9. Dense is therefore not a safe reference at very low frequency. No change is proposed here.

## Largest case

`test_duet_20` has 17,984 unknowns. Dense for both channels together was refused by GHOST's memory admission, so I solved one channel per process with admission still on.

- **VV:** FMM and Dense differ by 1.5e-11 of the peak.
- **HH:** they differ by 7.8e-13.

G2D-0081 reports 1.7e-11 and 1.1e-11 for the same case. I have not traced why the HH values differ. Both are far inside the limit. The result is in `results/test_duet_20.json`.

## Reference and mesh checks

- The series handles nested, eccentric, lossy, magnetic, conducting and impedance cylinders. Without GHOST it reproduces reciprocity, energy balance and translation to 7e-15.
- Stock Dense's matrix and the exact coefficient source agree on 24 random rows of every split to 8.2e-13.
- `gapb`, `gapc`, `low_pec` and three `low_trio` cases have no converged series, so their physical error is **unresolved**. Dense comparisons still apply.
- At first `contrast400` and `contrast1000` stalled near 2e-5 and 3e-5. My mesh builder had held the small metal cylinder at 24 to 30 sides. With it refined, Dense converges to 4.0e-7 and 1.8e-7 (`extra/`).

## Changes from the frozen plan

- [The plan](https://github.com/14cole/20261028_GRIM/blob/56807315c51b9bf44cf285ca9066f684769dcb2b/research/g2d-0079/FREEZE.md) was pushed before the frozen runs, and before I read the study's README, hand-off or any G2D-0080 or 0081 result. I read those after every frozen solve had finished, but before the final splits.
- The first split script exceeded a coefficient query limit on larger cases. I replaced it and reran every split. Cases and decision rule did not change.
- The damage, overflow and row coverage tests were added afterwards.
- An earlier board update said 68 cases. The correct number is 69.

## Limits

- One Linux machine with 4 cores. Runs shared it, so walls and memory in `runs.jsonl` are not benchmarks. The 30-second allowance was not assessed.
- Automatic was not tested as a separate arm. In three trials it chose Dense directly, so recovery from an FMM refusal was **not** observed here.
- Series cases are cylinders. Sharp shapes have only dense references.
- Bistatic fields, and with them reciprocity and energy balance of the FMM's own output, were not tested.
- Faults were injected in one case and one channel.

## Authorship

The study was written by another Claude session. This session wrote none of it but is related to its author, as is the reviewer of G2D-0080. The series, cases and error split are new work. Cloud should review independently.

## Before integration

1. Scale the Hankel terms before they overflow, or detect the condition from the tree and use Dense. `low_pec_0.01` and `low_trio_0.003` are the regression cases.
2. Choose exact check rows per box and region, and add the operator checksum from G2D-0080.
3. Send sheets and other unsupported problems to the existing solver before assembly.
4. Use a refined dense reference when judging low-frequency accuracy.

## Reproduce

Set `G79_SRC` to `tools/GHOST` at `ba9151305a7654bb00d8151a2aea79af7ff46068`, `G79_FIXTURES` to the challenge folder at `8f6478376bc6a66de6f991c66d46ccfffc4390fb`, and `PYTHONPATH` to `scripts/`.

```text
python scripts/solve.py cases/low_pec_0.01.json dense out-dense     # accepted
python scripts/solve.py cases/low_pec_0.01.json fmm out-fmm         # refused
python scripts/overflow.py cases/low_pec_0.01.json                  # why
python scripts/fault.py cases/trio_60.json out-fault                # the row check
python scripts/batch.py WORK 4                                      # everything, about two hours
```
