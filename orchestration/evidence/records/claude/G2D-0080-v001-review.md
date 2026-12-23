# G2D-0080 · Adversarial FMM integrity, recovery and admission

Standing reviewer (Fable) · independent fault study of the compact compiled FMM study.

Reviewed evidence: study `tools/GHOST/studies/fmm_backend` at ba9151305a7654bb00d8151a2aea79af7ff46068, product main at 9031e3af, fixtures from 8f647837 (`benchmarks/ghost-2d-p1-construction-0077/challenge`).

Supporting files: https://github.com/14cole/20261028_GRIM/tree/26c680d833284bc4f75ef81879290fc774e93826/audits/claude-2026-12-20/ghost-2d-g2d-0080-review

## Verdict

**Restrict. Do not integrate the FMM path with its present acceptance check.** The clean accuracy is excellent, but the path accepts and reports as passed any operator error that happens to miss its 48 fixed check rows, and it has dropped four protections the product's own compressed path has. All of this is fixable at small measured cost; none of it argues for dropping the approach.

| Question | Finding | Severity |
|---|---|---|
| Clean accuracy | 9 of 9 referenced cases within 1e-10 of dense (worst 3.5e-12); 0 of 6,498 audited columns over 1e-12 on all rows | none |
| False alarms | 0 in 25 clean FMM runs | none |
| Fault on an unsampled row (near block or far row factor) | **0 of 128 detected by the row check** (one stopped because the iteration stalled). 49 delivered beyond the 1e-6 screen, 90 beyond 1e-10, all reported as passed with residuals near 1e-15 | **blocking** |
| Same fault on a sampled row | detected from 1e-11 upward (36 of 40 runs; the 4 passes were harmless) | none |
| Same fault on the product's own compressed operator | detected by its block checksum (`OperatorIntegrityError`) | — |
| Ordering and traversal faults | 24 of 24 detected | none |
| Corrupted inverse, corrupted delivered solution, non-finite solution | harmless: more iterations, or the product's own residual check repairs it | none |
| Missing or failing compiler, damaged library | run stops; **no fallback**, even under Automatic with a dense retry admitted | high |
| Library file already present at the expected temporary name | **loaded and executed without any check** | high (security) |
| Cancellation | no check during assembly or inverse construction: 3.5 s to 34 s uninterruptible, against 0.6 s to 2.5 s for the product path | medium |
| Sheets and other unsupported physics | stops with `NotImplementedError`; no route to dense even under Automatic | medium (visible, absent recovery) |
| Memory admission | product forecast still gates the request; FMM storage is in no ledger or cap | medium, unresolved |
| Replay and duplicates | bit-identical across repeats, across processes, and inside a two-frequency sweep | none |

## The strongest counterexample

`notch` (conductor, 1,744 unknowns), one near-field coefficient of row 328 scaled by 1.001 after assembly:

- the FMM reports sampled-row backward error 2.8e-15 and FMM-row backward error 4.1e-15, backend `cpu_fmm`, strict gate **passed**;
- the true all-row physical backward error is 4.5e-4, with 361 of 722 columns over 1e-12;
- the VV field is wrong by 1.1e-4 of the peak, 110 times the research screen and a million times the former limit.

With the coefficient doubled the field error is 4.0e-2 and the run still passes. Only at 11 times does the iteration stall and stop the run. The same result holds when the fault is applied before the inverse is built, after it, or between solve batches.

The cause is structural, not a tuning matter. The factor checks (a) the residual against the FMM operator itself, which cannot see an error in that operator, and (b) 48 exact rows drawn once with a fixed seed. A fault confined to one row is seen with probability 48/n: 2.8% at 1,744 unknowns, 0.27% at 17,984. The 48 rows are also predictable, so a systematic construction error on any other row is never seen.

## Magnitude sweep through the screen (notch, unsampled row, 4 seeds each)

| Relative change of one coefficient | Detected | Worst field error / peak | 1e-6 screen | Former 1e-10 | All-row columns over 1e-12 |
|---|---|---|---|---|---|
| 1e-12 | 0 of 4 | 1.2e-13 | pass | pass | 0 |
| 1e-11 | 0 of 4 | 1.1e-12 | pass | pass | up to 333 of 722 |
| 1e-10 | 0 of 4 | 1.1e-11 | pass | pass | 361 |
| 1e-9 | 0 of 4 | 1.1e-10 | pass | **miss (2 of 4)** | 361 |
| 1e-8 to 1e-6 | 0 of 12 | 1.1e-7 | pass | miss | 361 |
| 1e-5 | 0 of 4 | 1.1e-6 | **miss (2 of 4)** | miss | 361 |
| 1e-4 to 1e-1 | 0 of 16 | 9.5e-3 | miss | miss | 361 |
| 1 | 0 of 2 | 4.0e-2 | miss | miss | not audited |
| 10, 100 | 4 of 4 (iteration stalls) | — | — | — | — |

Field error is linear in the fault, about 0.11 times the relative change for the largest coefficient of a row. The second case, `p3_insert` (dielectric insert, 1,842 unknowns), behaves the same: 0 of 47 detected by the row check, 14 beyond 1e-6, 30 beyond 1e-10, worst 1.3e-2; one run at 0.1 stopped because the iteration stalled. The single-fault control (1e-3 on one unsampled row) went undetected on all ten cases up to 17,984 unknowns; of the nine with a dense reference, eight exceeded 1e-6 and one (`wideprism_12_12`) stayed at 2.9e-7.

## Stage-by-stage detection

Counts are detected / runs, both cases together unless noted. "Silent" means delivered, gate passed, field beyond 1e-6.

| Injected fault | After assembly | After inverse | Mid-solve | Silent beyond 1e-6 | What catches it |
|---|---|---|---|---|---|
| Near coefficient, unsampled row | 0/2 | 1/96 (a stall) | 0/2 | 36 (+2 at doubling) | nothing; iteration stall only from about 10 times |
| Near coefficient, sampled row | — | 22/24 (notch) | — | 0 | exact-row check, from 1e-11 |
| Small near coefficient, unsampled row | — | 0/18 | — | 3 | nothing |
| Far row factor (leaf evaluation), unsampled row | 0/2 | 0/24 | 0/2 | 13 | nothing |
| Far row factor, sampled row | — | 14/16 | — | 0 | exact-row check |
| Far column factor (leaf source map) | — | 16/24 | — | 0 | exact-row check; spreads to every far row |
| Translation generator | — | 4/24 | — | 0 (worst 7.5e-11) | exact-row check when it reaches a sampled row |
| Ordering swap | 8/8 | 8/8 | — | 0 | exact-row check |
| Compiled traversal source offset | — | 8/8 | — | 0 | exact-row check or failed convergence |
| Stored inverse | — | 0/12 | — | 0 | not needed: refinement absorbs it, up to 48 GMRES columns |
| Stored exact check rows | — | 6/8 | — | 0 | exact-row check (a false alarm by construction) |
| Delivered solution entry, non-finite entry | — | — | 0/16 at the FMM | 0 | the product's residual check re-solves; delivered field clean |
| Memory error during inverse or solve | — | 2/2 | 2/2 | 0 | propagates as `MemoryError`; no retry observed |
| Cancel between batches | — | — | 2/2 | 0 | propagates; a repeat solve in the same process is bit-identical to a clean one |

Translation faults were small in effect at the magnitudes tried (up to 10%); larger ones were not swept and are unresolved.

## Recovery: what exists and what was observed

| Event | Compressed request | Automatic, dense retry admitted |
|---|---|---|
| Sampled-row check fails | stops with `LinAlgError` and a message naming dense | **falls back to dense, correct answer** (observed) |
| Unsampled-row fault | delivers wrong answer | delivers wrong answer (observed) |
| No compiler / compiler fails / damaged library | stops (`RuntimeError`, `OSError`) | **stops; no fallback** (observed) |
| Sheet geometry (`ramp`, `strips`, `bridge`) | stops (`NotImplementedError`) | **stops; no fallback** (observed) |

The patched builder replaces the product function that turns an unsupported or failed hierarchical build into the tile or dense route, so those recoveries are absent rather than merely untested. The handoff's remark that "the Python traversals remain usable" does not describe the compact profile's behaviour: without a compiler the request fails.

## Compiled library handling

The library is cached as `<temp>/ghost_fmm_study/native-<16 hex>.so`, where the name depends only on the source, compiler path, host name and flags. If a file of that name exists it is loaded as is. A harmless stand-in placed there (`scripts/stub.c`, in this audit's own temporary folder) was loaded and its code ran; the solve then stopped because the stand-in does no work. On a shared temporary folder this lets another account run code in the solver process, and a subtly wrong library would face only the 48-row check. Mitigation: build into a per-user private folder and verify the file before loading, as the product's own native build does.

## Cancellation

| Case | Unknowns | FMM: longest stretch with no check | Product compressed path |
|---|---|---|---|
| notch | 1,744 | 3.5 s (10 checks) | 0.57 s (3,245 checks) |
| wedge80 | 8,132 | 8.6 s | 1.2 s |
| twins80 | 11,898 | 14.0 s | 1.3 s |
| test_duet_20 | 17,984 | 34.2 s | 2.5 s |

The only checks are between 64-column solve batches. Assembly and inverse construction of each polarization cannot be interrupted, and the stretch grows with problem size.

## Memory

- A 0.5 GiB allowance refuses the FMM request and the product request with the same forecast (0.51 GiB for 8,132 unknowns), so the product's admission still applies. That forecast describes the product's operator, not the FMM.
- The FMM operator and inverse are not in the product's storage ledger; the storage cap has no effect on them. A 1 MiB cap could not be tested because the product rejects values under 16.
- Observed peaks were close to the product path: 846 against 806 MiB at 8,132 unknowns, 1,278 against 1,338 at 11,898, 2,146 against 2,523 at 17,984. No breach was observed. Admission at sizes where the two differ is unresolved.
- An injected `MemoryError` during inverse construction or the solve propagates and stops the request; no retry at a smaller batch was observed.

## Mitigation trial and cost

A checksum over everything the product reads (near blocks, transfers, translations, ordering), taken after assembly and verified after every solve, was tried in the harness only:

| Case | Operator MiB per polarization | Total checksum time | Share of wall |
|---|---|---|---|
| notch | 20 | 0.03 to 0.05 s | 1% |
| wedge80 | 97 | 0.24 s | 1.7% |
| twins80 | 174 | 0.39 s | 1.6% |
| test_duet_20 | 389 | 1.15 s | 1.9% |

It caught a 1e-9 near fault and a mid-solve far fault, and under Automatic the product then fell back to dense with a correct answer.

A checksum only protects against change after assembly. It does not catch an operator that was built wrong on unsampled rows. That needs coverage by construction: at least one exact row per leaf block, drawn afresh each solve, so every stored factor is touched. This was not implemented or costed here.

## Clean controls

Four threads, compact profile, against stock dense with direct right-hand sides.

| Case | Unknowns | Condition | Field VV / HH vs dense | All-row physical / equilibrated | FMM wall, peak | Dense wall, peak |
|---|---|---|---|---|---|---|
| notch | 1,744 | 7.8e2 | 1.2e-14 / 6.7e-15 | 5.0e-15 / 8.2e-16 | 5.7 s, 320 MiB | 3.7 s, 323 MiB |
| gap | 1,936 | 3.3e4 | 5.1e-14 / 1.5e-13 | 3.7e-16 / 7.1e-17 | 11.0 s, 412 | 3.7 s, 285 |
| skew400 | 2,000 | 4.0e5 | 5.6e-13 / 8.8e-14 | 3.0e-17 / 3.3e-15 | 9.2 s, 441 | 3.4 s, 305 |
| p3_insert | 1,842 | 2.4e4 | 8.5e-14 / 5.4e-14 | 4.6e-16 / 1.6e-16 | 6.8 s, 445 | 3.1 s, 302 |
| pebbles | 4,082 | 1.4e5 | 2.0e-12 / 1.4e-12 | 2.6e-16 / 6.0e-17 | 12.0 s, 618 | 11.0 s, 751 |
| widemagnet_7_6 | 5,410 | 3.3e4 | 6.4e-13 / 5.8e-13 | 4.0e-16 / 1.6e-16 | 17.5 s, 761 | 17.2 s, 1,153 |
| wedge80 (withheld) | 8,132 | 9.6e2 | 8.1e-15 / 2.0e-15 | 2.1e-15 / 8.7e-16 | 16.5 s, 872 | 52.9 s, 3,459 |
| wideprism_12_12 | 10,350 | 2.7e4 | 2.0e-14 / 1.1e-14 | 8.3e-19 / 1.7e-16 | 32.8 s, 1,037 | 80.3 s, 3,701 |
| twins80 (withheld) | 11,898 | 4.7e5 | 3.5e-12 / 3.1e-12 | 5.1e-16 / 6.9e-16 | 27.5 s, 1,273 | 97.0 s, 4,798 |
| test_duet_20 | 17,984 | 6.6e5 | **unresolved** | unresolved | 59.5 s, 2,110 | refused: over this host's memory |

All nine referenced cases pass the 1e-6 screen and the former 1e-10 limit, with zero all-row misses. `test_duet_20` has no dense reference on this host and is unresolved. Walls are single instrumented runs and are not a timing claim; the FMM was slower than dense below about 5,000 unknowns.

Replay: a two-frequency sweep matched dense at both frequencies (3.0e-14 worst), and each frequency was bit-identical to its standalone solve. Repeats in one process and across processes were bit-identical at equal thread count; one and four threads differ at the 1e-15 level. A repeated frequency in one request is refused by the product's own input check.

## Recommendation

Advance the solver core; restrict integration until these are done, in order:

1. Seal the operator after assembly and verify before release (measured cost under 2%).
2. Replace the fixed 48 rows with coverage that reaches every stored block, and audit with the equilibrated norm as well as the plain one.
3. Route the builder through the product's unsupported-formulation, failure and storage handling so that Automatic recovers to dense for sheets, compiler or library failure and integrity failure.
4. Build the library in a private folder and verify it before loading.
5. Add cancellation checks inside assembly and inverse construction.
6. Put FMM storage into the forecast and ledger.

## Weaknesses of this study

- Faults are single-point, multiplicative and synthetic. They model memory corruption and localized construction errors, not every bug class. No real defect in the study's construction was found.
- Full sweeps ran on two small cases only (1,744 and 1,842 unknowns); nine cases had one fault each. Larger cases would make sampled detection rarer, not more likely, but that was shown at only one fault per case.
- The harness wraps the study's classes to inject faults. Clean runs through the wrapper were bit-identical to each other and matched dense, but the wrapper is this audit's code.
- Translation faults and whole-block faults were only lightly explored.
- The mitigation trial lives in the harness, not in the study; the per-leaf row coverage proposal is not costed.
- One host (Linux x86-64, 4 cores, GCC 13.3.0, Python 3.13.18, NumPy 2.4.6, SciPy 1.17.1). Windows and macOS untested. The portable build flag was not exercised.
- Walls are instrumented single runs. No fresh paired timing was taken, so the 30-second allowance is not assessed.
- Physical references, nulls and gates beyond the dense comparison and the product's strict gate were not separately checked.
- Memory behaviour near a real limit was not provoked; only the forecast refusal and observed peaks are reported.

## Conflict of authorship

The study commits (ba915130, 6483878b, 4d5647b4) are authored under the same shared reviewer identity by a different session. This session wrote none of that code and saw none of its development; the shared identity is nonetheless a conflict and Cloud should weigh the review accordingly.

## Reproduction

Export main 9031e3af to `SCRATCH/w/main`, the study folder at ba915130 to `SCRATCH/ev/tools/GHOST/studies/fmm_backend`, the fixture folder at 8f647837 to `SCRATCH/ev/challenge/...`, and put `scripts/` at `SCRATCH/s`. Then `controls.sh`, `sweep.sh notch unsampled sampled far other`, `envtests.sh`, `batch2.sh`. Minimum reproduction of the counterexample:

```
INJECT=near STAGE=factor ROW=u MAG=1e-3 SEED=1 THREADS=1 python3 -B fmm1.py MAIN STUDY CHALLENGE notch fmm near3 OUT
python3 -B fmm1.py MAIN STUDY CHALLENGE notch direct dense OUT
python3 -B an80.py OUT runs.jsonl direct.jsonl
```

`results/` holds every run record (`*.jsonl`) and the tables derived from them (`tab-*.txt`). Solution and field arrays are not committed. `single107` in `big.jsonl` is a different frequency and has no matching reference in that table. The first notch sweep files were written as `sweep--*.jsonl` by a launcher naming slip and renamed; contents are unchanged.
