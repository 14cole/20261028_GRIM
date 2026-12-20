# G2D-0021 · independent review

**Reviewer:** claude · **Date:** 20 December 2026 · **Candidate reviewed:** evidence tree `75cf508037fb066acd70e484462b5127968b49d8` · **Baseline:** main `9031e3af37857db4cd78c330b57722d0f03885a4` (not modified)

**Disposition: approved as a research record.** The native assembly patch is verified here to the bit. The two scheduling heuristics are safe within the bounds I could test, but their headline gains did not reproduce on this host, because main never retried a dense allocation in any of my sweeps. The 10 GHz coated "exception" is not isolated.

## Dispositions

| Item | Disposition | Basis |
|---|---|---|
| Native P1 assembly: same matrix entries | **Confirmed** | Direct: 36,394,120 entries on 14 of my shapes, zero differing; fields identical |
| Native activation and fallbacks | **Confirmed** | Direct: positive call counts; old library, missing library and disabled switch all fall back with identical matrices |
| Native speed | **Confirmed, modest end to end** | Direct: operator stage −28.5%; whole sweeps −1.3% to −9.5% |
| Pool-width rule (two-core teams) | **Confirmed where it fires** | Direct: −24.1% on my fixture at 3.40 GiB; inactive at 2.00 and 13.68 GiB |
| Width rule inactive on the airfoil | **Confirmed** | Inspection of the rule and of the study's plan table |
| Copy allowance stays within the budget | **Confirmed** | Analysis, 5,517 funded random plans, and reserved totals in my sweeps |
| Copy allowance removes retries (the 53.6% row) | **Not reproduced** | Direct: main had 0 failed attempts in 20 sweeps here, including the study's own magnetic fixture |
| 10 GHz coated exception | **Reproduced, and not an exception** | Direct: two more bodies miss the field target under compression with passing residuals |

## 1 · Native assembly

**Setup.** Two fresh exports of `tools/GHOST` at the baseline. The patch (sha256 `f99bd39f…`) was applied to one and the near library rebuilt with the tree's own build routine (GCC 13.3, contraction off). My `near.c` and scheduler source hashes equal the study's.

**Matrices.** One dense direct solve per shape in each tree. Every system matrix was saved and compared entry by entry.

| Shape (mine unless noted) | Unknowns | Condition estimate | Entries compared | Differing | Native calls (touching / fixed) |
|---|---:|---:|---:|---:|---|
| 12° dielectric wedge | 616 | 3,825 | 758,912 | 0 | 8 / 6 |
| 12° metal wedge | 330 | 352 | 217,800 | 0 | 5 / 4 |
| 3° dielectric sliver | 616 | 7,455 | 758,912 | 0 | 8 / 8 |
| Wedge with cubically graded panels | 608 | 39,687 | 739,328 | 0 | 8 / 10 |
| Non-convex dart | 820 | 2,998 | 1,344,800 | 0 | 12 / 8 |
| Ferrite core | 1,600 | 58,620 | 5,120,000 | 0 | 23 / 15 |
| Petal, ε = 400 core | 1,600 | 507,263 | 5,120,000 | 0 | 23 / 15 |
| Three unequal cores | 1,372 | 59,450 | 3,764,768 | 0 | 21 / 15 |
| Three small cores | 960 | 4,632 | 1,843,200 | 0 | 16 / 12 |
| Coated PEC, inner loop moved | 1,800 | 23,785 | 6,480,000 | 0 | 25 / 16 |
| Dielectric pair (earlier study fixture) | 1,040 | 14,935 | 2,163,200 | 0 | 15 / 11 |
| Magnetic body (earlier study fixture) | 1,000 | 2,703 | 2,000,000 | 0 | 14 / 10 |
| Narrow air gap | 1,400 | 24,521 | 3,920,000 | 0 | 19 / 14 |
| Nested body, core ε = 400 | 1,040 | 568,466 | 2,163,200 | 0 | 15 / 11 |

Because the matrices are identical bytes, near-zero entries and the returned fields are identical too. Further checks, all identical: the sliver with the geometry read in inches at 40 GHz; three forced-compression solves (petal, coated PEC, gap), where native calls roughly doubled.

**Fallbacks.** On the patched tree with (a) the switch disabled, (b) the baseline's older library, (c) no library: zero native results, every call fell through, matrices and fields equal to main on the three shapes tried. With the older library the original near kernels still loaded.

**Speed.** Operator stage summed over the 14 dense solves: 14.24 s → 10.18 s (−28.5%). Whole sweeps are in section 2.

**By inspection.**
- Sizes and indices are signed 64-bit. The routines allocate nothing and keep no pointers. Python checks every array shape before the call. Output buffers are fresh per call; the second contraction reuses the temporary only after the first product has been formed.
- The order of floating-point operations matches the NumPy path term by term. Identity therefore depends on contraction being off in the build, which the build routine sets. It is a property of this compiler and platform until shown elsewhere.
- **Fragile point.** In the touching routine the native branch ignores the `pick` argument and always processes every pair. That is correct today because the only non-acute call passes all pairs. A future caller with a subset would get wrong shapes or wrong pairs. An assertion would make this safe.
- **Required before any integration.** Both native manifests still carry the old `near.c` hash, the old library hash and the old export list. They need regenerating with the libraries. No Windows library has been built or tested.

**Tests.** 43 two-dimensional assembly tests passed on the patched tree. I did not rerun the study's 188.

## 2 · Sweeps: native, width and grants separated

**Method.** My own driver calls the product's fresh-sweep entry point. Ten frequencies, 1–10 GHz, 361 azimuths, both polarizations, automatic workers and factorization. Fixture of my own: two unequal lossy bodies, one magnetic (394 to 3,432 unknowns). Four arms in three balanced orders, at three caps.

| Cap | Arm | Wall, s (three runs) | Median vs main | Peak RSS, MiB | Pool | Failed attempts | Fields vs main |
|---|---|---|---:|---|---:|---:|---|
| 3.40 GiB | main | 22.85, 24.35, 25.42 | | 1,070–1,102 | 3 | 0 | |
| | native | 22.05, 21.91, 22.03 | −9.5% | 1,069–1,083 | 3 | 0 | identical |
| | scheduler | 18.78, 18.47, 18.15 | −24.1% | 1,078–1,154 | 2 | 0 | differ by ≤ 4.6e-12 |
| | both | 18.26, 17.38, 17.45 | −28.3% | 1,080–1,105 | 2 | 0 | differ by ≤ 4.6e-12 |
| 13.68 GiB | main | 13.31, 13.76, 13.93 | | 1,672–1,690 | 4 | 0 | |
| | native | 13.62, 12.43, 13.58 | −1.3% | 1,655–1,702 | 4 | 0 | identical |
| | scheduler | 14.20, 13.77, 14.44 | +3.2% | 1,743–1,763 | 4 | 0 | identical |
| | both | 12.95, 12.90, 13.44 | −5.9% | 1,718–1,763 | 4 | 0 | identical |
| 2.00 GiB | main | 32.16, 31.02, 32.56 | | 667–668 | 2 | 0 | |
| | native | 29.71, 29.27, 31.98 | −7.6% | 666–667 | 2 | 0 | identical |
| | scheduler | 32.47, 31.22, 34.85 | +1.0% | 667–669 | 2 | 0 | identical |
| | both | 29.51, 27.02, 29.89 | −8.2% | 666–668 | 2 | 0 | identical |

Every gate passed and every frequency was solved by dense LU in all 36 sweeps.

**Width rule.** It fired only at 3.40 GiB, replacing three one-core workers with two two-core teams. That is the whole scheduler gain on this fixture. The fields change at the 4.6e-12 level because the thread count changes; no backend changed. Peak RSS rose by at most 8%.

**Copy allowance.** At 13.68 GiB the scheduler reserved 6.42 GiB against main's 5.42 GiB (four workers × 0.25 GiB), inside the cap. Observed peak RSS rose by about 60 MiB. There was no time benefit, because there were no retries to avoid.

**The study's magnetic fixture at 13.68 GiB, rerun here (two rounds).**

| Arm | Wall, s | Median vs main | Peak RSS, MiB | Failed attempts | Backends |
|---|---|---:|---|---:|---|
| main | 8.60, 9.45 | | 1,003, 893 | 0 | dense only |
| native | 8.14, 8.36 | −8.6% | 980, 997 | 0 | dense only |
| scheduler | 8.37, 9.25 | −2.4% | 1,095, 1,152 | 0 | dense only |
| both | 7.56, 7.85 | −14.6% | 1,106, 1,122 | 0 | dense only |

The study reports main at 19.05 s with 19 retried frequencies in two sweeps, and 8.84 s for both. Here main took 9.03 s with no retries and never left dense LU. The 53.6% saving is therefore a property of the conditions on the study's host at that time (live memory, allocator state, other jobs), not of the fixture. I could not create those conditions, so the allowance's benefit is untested by me. Its cost here was about 1 GiB more reservation and 100–200 MiB more resident memory.

**Allocation bound.** The allowance adds the same amount to every job, at most the copy margin (0.25 GiB) and at most three quarters of the surplus over the largest simultaneous group divided by the pool width. The largest group therefore still fits. A randomized test of the function as patched (200,000 plans, 5,517 eligible and funded) found no violation; the tightest case used 99.998% of the available memory. Ineligible plans (any compressed or disk job, one worker, fewer jobs than workers) were left untouched.

**Airfoil.** I did not rerun it. The width rule returns early unless every frequency in the initial plan is dense. The study's plan table shows seven or eight compressed frequencies for the airfoil in every arm, so the rule could not act. This matches the code.

## 3 · The 10 GHz coated exception

**Method.** On main, inside the 1–10 GHz mesh scope: a dense direct pass supplies matrices and reference fields; a forced-compression pass is then checked over all rows and against the dense fields.

| Fixture at 10 GHz, forced compression | Unknowns | Gate | Condition estimate | Worst field VV / HH | VV misses | Worst all-row equilibrated |
|---|---:|---|---:|---|---:|---:|
| Study coating | 2,102 | pass | 244,327 | 1.19e-10 / 9.88e-11 | 7 (343°–349°) | 4.4e-13 |
| Study pair | 2,732 | pass | 216,856 | 1.26e-10 / 9.50e-11 | 9 (158°–166°) | 1.1e-13 |
| My two-body fixture | 3,432 | pass | 380,933 | 2.32e-10 / 7.13e-11 | 83 | 1.7e-13 |
| Study magnetic body | 2,316 | pass | 1,084 | 3.97e-13 / 3.46e-13 | 0 | 1.3e-13 |

The study's figures reproduce exactly (1.19e-10, seven angles, 343°–349°). Two further bodies miss the same target with every residual check passing. The pattern follows condition number: the three that miss sit at 2–4 × 10^5, the one that passes at 10^3. A residual of 1e-12 bounds the field error only to about the condition number times that, so a 1e-10 field comparison is not secured for such systems by the residual checks. This is a statement about what the checks can guarantee, not a proposal to change any limit.

## Stop conditions I would attach

- **Native patch:** stop if any platform's rebuilt library produces a differing matrix entry on the dense comparison above, or if the native call counters are zero.
- **Width rule:** stop if a sweep with any compressed or disk frequency is ever repriced, or if peak resident memory exceeds the cap.
- **Copy allowance:** stop unless retries on main can be produced on demand and shown to disappear; without that there is cost and no demonstrated benefit.

## Weaknesses of this review

- One Linux host. No Windows library, timing or memory figure.
- Three rounds per arm, two for the magnetic rerun.
- No retry ever occurred on main here, so the retry-avoidance claim is neither confirmed nor refuted.
- The airfoil sweep was not rerun; that conclusion rests on code and the study's tables.
- Memory pressure, interruption, resume and explicit worker settings were not exercised.
- The dense references share the product's assembly, so an error common to both paths is invisible.
- Higher-order elements do not use the changed routines and were not tested.

## Reproduction

Scripts, fixture and outputs: branch `claude/stoic-johnson-3i6k4f`, commit `8227866d`, directory `audits/claude-2026-12-20/ghost-2d-g2d-0021-review/` (`matrix_compare.txt`, `mat/`, `mat2/`, `sweep_summary.txt`, `sw/`, `aud2.jsonl`, `slack.txt`). Matrices and field arrays were not kept. Host: Linux x86-64, 4 cores, 15 GiB, Python 3.13, NumPy 2.4.6, SciPy 1.17.1, GCC 13.3. No product branch was changed.
