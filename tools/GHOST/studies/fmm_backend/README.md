# Fast multipole backend study

**Reviewing this?** Start with [what to review in `direct`](handoff/DIRECT.md), the current version. The older [hand-off for Codex](handoff/HANDOFF.md) covers the first round and the findings in production code.

An experiment, not a supported backend. It asks whether the fast multipole method (FMM) can give the 2-D solver its low memory use without the usual penalty when many angles are requested. No application code imports this folder, and nothing outside it changes.

## Answer

**Not cleared for use.** The research board's review, [G2D-0080](https://github.com/14cole/20261028_GRIM/blob/f27a7ccaa780793d735960c22516d85d7fb8100e/orchestration/evidence/records/claude/G2D-0080-v001-review.md), concluded: "Restrict. Do not integrate the FMM path with its present acceptance check." The study has since gained a [stronger self-check](#the-self-check), which stops all 128 seeded faults that the first one missed in that review. The current version, `direct`, also answers most of the review's other points. Nobody has reviewed it yet.

**A second round made it much faster.** [Getting more out of the FMM](OPTIMIZATION.md) has the current best version, `direct`, with its measurements, higher-order elements and frequency sweeps. This page describes the first round, which led there.

**Yes, for problems above roughly 4,000–8,000 unknowns, depending on the body.** Solving the angles together works, but only with a good approximate inverse. On its own, FMM with concurrent angles stays slow, and its iteration history uses more memory than the FMM saves. With an approximate inverse built from the FMM's own pieces, every angle converges in 2–6 correction steps, 64 angles at a time.

The best version of this round runs its angle passes in C and builds a leaner inverse. 361 angles, both polarizations, 4 threads. Memory is the peak added by the whole solve.

| Case | Unknowns | Compressed | FMM, C | FMM, C, `compact` inverse | FMM, C, `smallest` inverse |
|---|---|---|---|---|---|
| Metal body | 20,316 | 307.5 s, 2,912 MiB | 110.7 s, 2,094 MiB | **99.1 s**, 1,737 MiB | 120.0 s, **1,365 MiB** |
| Dielectric body | 21,488 | 278.3 s, 3,238 MiB | 138.9 s, 2,250 MiB | **129.7 s**, 1,758 MiB | 150.2 s, **1,541 MiB** |
| Coated airfoil | 22,794 | 193.9 s, 1,924 MiB | 115.8 s, 1,972 MiB | 117.6 s, 1,954 MiB | 136.2 s, 1,955 MiB |

FMM times are the faster of two runs, from before the new self-check, which adds 6–8% at these sizes. Compressed was run once on the first two bodies. On the coated airfoil its time comes from an earlier session, because it failed in both runs of this one (see [Compressed can fail at random](#compressed-can-fail-at-random)).

- **With the `compact` inverse it is 1.6–3.1 times faster than Compressed** at these sizes, and all fields agree to 8e-12 of the peak or better.
- **It uses 40–46% less memory on the metal and dielectric bodies**, or 52–53% less with the `smallest` inverse, which takes about a fifth longer.
- **It saves no memory on the coated airfoil.** Exact near-field blocks dominate there: 381 of the operator's 495 MiB per polarization, with both polarizations held at once.
- **Below about 4,000 unknowns, Dense is faster.**
- **The gain comes from setup, not from the angles.** Compressed solves each extra angle about as fast.

All 91 FMM runs of the whole solver passed GHOST's quality gate. That alone does not prove a field is right, because the gate cannot see an error in the FMM operator. The self-check is there for that.

## The design that worked

1. Near interactions come from GHOST's exact oracle, evaluated once for both polarizations.
2. Far interactions use an FMM in one of two forms. *Lean* uses cylindrical waves and keeps only a generator for each translation, which is applied by FFT or expanded when needed. *Stored* keeps every translation, using kernel-independent skeletons.
3. An approximate inverse (hierarchical off-diagonal low rank, tolerance 1e-8) is sampled from those same pieces, without going back to the exact oracle.
4. Right-hand sides are solved in blocks of 64 by iterative refinement, until they meet GHOST's plain and equilibrated backward errors. No iteration history is kept.
5. Mesh, right-hand sides, right-hand-side compression, projection and the quality gate are GHOST's own.

Every solution is also tested on whole rows of the exact matrix, which are different in every run.

### The self-check

The study's first check looked at 48 rows, always the same ones. G2D-0080 placed 128 faults on other rows, and the check found none of them. [G2D-0079](https://github.com/14cole/20261028_GRIM/blob/b44721918d44b1ba6837a1f6f434912110691202/research/g2d-0079/REPORT.md) found the same gap with damaged far blocks: 7 of 24 passed. No undamaged problem gave a silently wrong field in either review.

The new check, in `integrity.py`, asks two questions.

1. **Was the operator built right?** Before it is used, it is compared with GHOST's exact coefficients:
   - one random row of every leaf, against its whole near field and a few columns of each cluster it interacts with;
   - at least 48 whole rows and 48 whole columns, with more added until the maps of every leaf are seen.

   This reaches every near block, every translation and every map that a translation uses. The draw is new for every operator, and its seed is reported.
2. **Is it still the same?** Every stored array gets a checksum from the thread that builds it, and so do the compiled passes. All of them are verified before the inverse is built and again before each batch of solutions is returned.

A mismatch stops the solve with an error. If a stored array has changed, Automatic discards the operator and solves again, with Dense if it fits.

**With G2D-0080's own harness**, on the same two shapes ([328 runs](faults-g2d-0080.jsonl)): all 128 of those faults are now stopped, and so are the other 145 that changed the operator. No run returned a wrong field; the largest error was 4e-12 of the peak. On all ten shapes of that review, the undamaged operator passed and a near coefficient changed by 0.1% was stopped; that fault used to pass on all ten. I did not repeat the damaged-block test of G2D-0079 with its harness.

**With my own faults**, on a metal and a dielectric body ([`faults.jsonl`](faults.jsonl), whole solves, compared with Dense). "Wrong field" means an error over 1e-10 of the peak that was returned as a pass:

| Fault | Runs per check | First check: stopped, wrong field | New check: stopped, wrong field |
|---|---|---|---|
| Changed after it was built, or during the solve | 75 | 28, 18 | **75, 0** |
| Built wrong: a map, translation, index, or a row or two columns of a near block | 150 | 77, 39 | **128, 0** |
| Built wrong: one near coefficient | 20 | 0, 16 | **0, 16** |

The 22 faults in the second row that neither stopped the solve nor spoiled it moved the fields by 8e-12 or less. A test also changes every stored block of two small operators in turn, by 0.1%. Each one is caught unless the operator's error stays below the check's own limit of 1e-11.

**Still not caught: a wrong value from GHOST's own coefficient code.** The third row shows it. The check gets its exact coefficients from the same code, so it sees a single wrong near coefficient only if that lies in a row or column it drew and comes out differently the second time. This is about the version of this page. [`direct`](OPTIMIZATION.md#safeguards) computes its near field twice and catches such a value. It is not special to the FMM. When that code returned one wrong value once, Compressed stopped none of 12 runs and the FMM 3 of 12, with fields wrong by up to 3e-2 of the peak in both.

**What it costs.** 6–12% of the whole solve, and at most about 100 MiB of peak memory. 361 angles, both polarizations, `compact` inverse, single runs:

| Case | Unknowns | Whole solve | Comparison | Checksums |
|---|---|---|---|---|
| Metal body | 2,322 | 8.9 s | 0.8 s | 0.2 s |
| Coated airfoil | 4,604 | 21.8 s | 1.5 s | 0.5 s |
| Metal body | 20,316 | 76.6 s | 4.2 s | 1.5 s |
| Dielectric body | 21,488 | 94.0 s | 3.7 s | 1.8 s |
| Coated airfoil | 22,794 | 88.0 s | 4.7 s | 2.4 s |

The fields are identical to the last bit with and without it. No sound operator was rejected: on every shape tried, the error stayed at least 7 times below the check's limits. For six shapes that was measured over every coefficient, not only over a draw. GHOST's own test shapes later [turned up one](OPTIMIZATION.md#what-it-found), with elements of 5 nm at a joint, and the limit is wider there now.

## Compiled passes and smaller inverses

`native.c` runs the multi-angle FMM passes and the inverse's sweeps on GHOST's existing threads, using SciPy's own BLAS. Setup stays in Python. A build without CPU-specific instructions was as fast as one tuned to the test machine. 361 angles, both polarizations, single runs:

| Case | Unknowns | Dense | Compressed | FMM, Python (lean) | FMM, C |
|---|---|---|---|---|---|
| Dielectric body | 11,048 | 115.7 s, 3,883 MiB | 90.1 s, 1,310 MiB | 82.2 s, 1,094 MiB | 49.2 s, 1,011 MiB |
| Coated airfoil | 8,666 | 52.7 s, 3,615 MiB | 56.4 s, 680 MiB | 59.2 s, 640 MiB | 37.8 s, 651 MiB |

Building the inverse, not storing it, sets the peak memory. That is why `compact.py` changes how it is built:

| Variation | Outcome |
|---|---|
| Compress and factor one level at a time, use every core on the largest blocks, return freed memory between levels | **Used (`compact`).** At about 20,000 unknowns, 7–18% less total time and 17–22% less peak memory on metal and dielectric; no gain on the coated airfoil |
| Also let the FMM regenerate the largest level from selected rows and columns | **Used (`smallest`).** Halves the stored inverse on metal and dielectric; correction steps take 1.4–2.4 times as long as with `compact` |
| Regenerate the largest two levels | A third of the stored inverse on metal at 10,374 unknowns, but solves took eight times as long |
| Store the low-rank factors in single precision | About 40% smaller, but the peak memory did not change in the one whole solve compared (coated airfoil, 8,666 unknowns). Metal needed 8 correction steps instead of 2; the dielectric and coated bodies needed no more |

The last two rows, apart from that whole solve, come from solves of a single polarization that are not in `results.jsonl`.

## Compressed can fail at random

This concerns GHOST as it is today, not the FMM. On the coated airfoil at 22,794 unknowns, three of five Compressed solves stopped with `MemoryError: Compressed operator exceeded its retained-storage cap`.

GHOST checks a compressed matrix on rows drawn with a new random seed each run, and rejects it if any sampled error exceeds 1e-11. A few rows of this matrix have errors up to 4e-11, while the worst in a sample is typically about 2e-12. One fixed matrix was rejected with 17 of 60 seeds. After a rejection GHOST rebuilds in its tiled format, and here that exceeds the 2 GiB storage cap part-way through. That cap is the default of a direct library call, which this study uses. The GUI and run scripts size it from RAM, and with that setting the same rebuild finished on this machine, using 5.6 GB. At 4,604 unknowns the same airfoil passed with all 40 seeds tried.

The project had already found and diagnosed this fault on 21 December, and traced it to one badly fitted block. It also tried repairing that block and tightening the fit. The runs here are an independent confirmation, made before those records were read. `acceptance.py` repeats the check. The [hand-off for Codex](handoff/HANDOFF.md) links the earlier work and explains when the tiled fallback fails as well.

## What was tried

| Variation | Outcome |
|---|---|
| One angle at a time | Works; 17–18 times slower per angle than batches of 256 |
| One angle per thread | About 1.3–1.5 times faster than one at a time |
| Angles in batches through one FMM pass | **Used.** Most of the gain is reached at 64 |
| Solve only the independent incident fields | No faster than batches at these sizes |
| Reuse a subspace from earlier angles | 6–7 times slower than batches; missed its target in one of two cases |
| GMRES without a preconditioner | Three of four cases not converged after 200 steps |
| GMRES with a block-diagonal preconditioner | 47–197 steps (median); 40–225 MiB of history for 32 angles |
| BiCGStab with a block-diagonal preconditioner | Little memory, but three of four cases failed |
| Block GMRES with a block-diagonal preconditioner | Best option without a strong inverse; still 7–22 times slower than refinement |
| Factored near field as preconditioner | 13–199 steps, one case not converged, and more memory than the hierarchical inverse |
| Hierarchical inverse in single precision | Half the memory; 4–39 steps with refinement |
| Hierarchical inverse in double precision, plus refinement | **Used** |

## Results of the Python version

These measurements led to the design above. They use the Python passes and the original inverse, so the C version should now do better.

### Problem size

Metal body, 361 angles, both polarizations. *Stored* and *lean* are the two FMM forms described above.

| Unknowns | Dense | Compressed | FMM stored | FMM lean |
|---|---|---|---|---|
| 948 | 1.9 s, 141 MiB | 3.1 s, 110 MiB | 3.9 s, 177 MiB | 4.7 s, 177 MiB |
| 2,322 | 5.6 s, 310 MiB | 8.5 s, 188 MiB | 7.6 s, 223 MiB | 9.1 s, 225 MiB |
| 4,206 | 14.6 s, 906 MiB | 20.6 s, 347 MiB | 13.6 s, 370 MiB | 16.0 s, 343 MiB |
| 6,580 | 33.8 s, 2,118 MiB | 38.5 s, 594 MiB | 21.6 s, 681 MiB | 26.8 s, 558 MiB |
| 10,374 | 91.1 s, 5,122 MiB | 77.9 s, 1,166 MiB | 50.5 s, 1,254 MiB | 56.8 s, 915 MiB |
| 20,316 | not run | 275.8 s, 2,981 MiB | 123.6 s, 3,324 MiB | 122.0 s, 2,014 MiB |

Dense at 20,316 unknowns would need about 19 GiB, extrapolating from the smaller runs. The test machine has 16 GiB. At that size the lean FMM operator takes 131 MiB per polarization, against 711 MiB for the Compressed operator and 6,298 MiB for a dense matrix. The inverse takes about 585 MiB with either method.

### Number of angles

Metal body, 4,206 unknowns, both polarizations, batches of 64. Single runs.

| Angles | Dense | Compressed | FMM stored | FMM lean |
|---|---|---|---|---|
| 1 | 8.9 s | 16.1 s | 9.6 s | 12.6 s |
| 37 | 10.3 s | 16.5 s | 9.9 s | 12.6 s |
| 181 | 11.9 s | 17.6 s | 11.1 s | 16.2 s |
| 721 | 25.1 s | 24.4 s | 17.8 s | 23.2 s |
| 1,441 | 36.1 s | 31.7 s | 30.0 s | 40.0 s |

Peak memory does not grow with the number of angles for any backend. At this size, Compressed overtakes the lean form somewhere between 721 and 1,441 angles.

### Batch size

Metal body, 6,580 unknowns, 1,441 angles, both polarizations.

| Angles per batch | Compressed | FMM lean |
|---|---|---|
| 16 | 67.4 s, 611 MiB | 85.6 s, 557 MiB |
| 64 | 51.1 s, 591 MiB | 49.0 s, 556 MiB |
| 256 | 48.4 s, 775 MiB | 50.7 s, 627 MiB |

GHOST's default is 256. For Compressed, 64 would save about 180 MiB here for about 5% more time. It is not free, though: on the coated airfoil, GHOST's angular compression was 20 times less accurate with batches of 64 than with 256 (3.8e-11 of the peak against 1.9e-12, measured with Dense).

### Materials and element order

361 angles, both polarizations.

| Case | Unknowns | Dense | Compressed | FMM stored | FMM lean |
|---|---|---|---|---|---|
| Open metal cavity | 7,490 | 36.8 s, 2,713 MiB | 39.4 s, 711 MiB | 22.0 s, 717 MiB | 27.9 s, 620 MiB |
| Dielectric body | 5,912 | 19.2 s, 1,187 MiB | 24.6 s, 539 MiB | 22.1 s, 617 MiB | 28.0 s, 584 MiB |
| Coated airfoil | 4,604 | 14.1 s, 1,086 MiB | 22.3 s, 353 MiB | 20.1 s, 403 MiB | 23.4 s, 408 MiB |
| Metal body, P2 (single runs) | 4,644 | 21.0 s, 1,133 MiB | 24.2 s, 381 MiB | 17.0 s, 437 MiB | 19.1 s, 390 MiB |
| Metal body, P3 (single runs) | 5,250 | 18.1 s, 1,408 MiB | 22.1 s, 422 MiB | 18.5 s, 450 MiB | 22.6 s, 404 MiB |

FMM is clearly faster on the cavity. On the dielectric and coated bodies Dense is the fastest and Compressed uses the least memory, so the Python version has no advantage there at these sizes. The largest field error in any of these runs was 2e-11 of the peak field, on the coated airfoil, for both FMM and Compressed. Dense itself may be the source: on the airfoil at 3 GHz the Dense reference was later found to be off by up to 3.8e-11, through GHOST's angular compression ([hand-off](handoff/HANDOFF.md), section 2.5).

### Accuracy setting

One polarization, 361 angles, stored form. Loosening the FMM and the stopping rule to 1e-6 saves about a fifth to a quarter of the time and almost no memory. Field errors rise from 7e-12 to 2e-7 on a metal body and from 8e-10 to 6e-6 on a dielectric one. About 2 s of each 4–6 s run is the exact near field, which no setting shortens. The settings used elsewhere in this study stop at a stricter error than this comparison does.

## Limits

- Fields were compared with Dense, or with Compressed above about 11,000 unknowns. Three bodies up to 11,048 unknowns were later checked on every matrix row, and their fields agree with a refined dense solution to 7e-14 or better. No new mesh-convergence or measured-data checks were made.
- Times come from one 4-core machine and are the faster of two runs unless marked as single. Repeats differed by up to about 40%, and the machine's speed drifted between sessions, so compare times within a table rather than between tables, and treat small gaps as ties.
- One smooth metal shape was used for the size study. The dielectric and coated bodies were tested at three sizes each and the cavity at one.
- All runs reported here were made on Linux. The board later compiled and ran the study on Windows for one case of 17,984 unknowns, and its fields agreed with Dense to 1.2e-11 ([G2D-0078](https://github.com/14cole/20261028_GRIM/blob/73724a9bbb9d0891df3ed951a99fd39c50985cd1/orchestration/evidence/records/windows/G2D-0078-v001-duet.md)).
- Some low-frequency problems that Dense solves were refused with an error: 7 of 17 in G2D-0079. The translations overflow when far boxes are very close in wavelengths. GHOST's Compressed takes over in such cases now.
- The stored inverse still grows roughly with the square of the electrical size. `smallest` halves it but does not change that growth.
- The condition estimate uses near-field scaling, so it is close to GHOST's value but not identical: 113,111 against 77,772 on the largest coated airfoil.
- The versions of this page do not support tapered or zoned impedances or resistive sheets. [`direct`](OPTIMIZATION.md#in-ghosts-default-mode) does. GHOST's Compressed solves what is left, such as thin magnetic films.

## Recommendation

1. **Do not add plain FMM as a separate backend.** Without the inverse it is slower than what GHOST already has.
2. **Once the remaining gaps found by G2D-0080 are closed, use the compiled FMM as the operator inside Compressed**, with the `direct` inverse of the [second round](OPTIMIZATION.md) and above roughly 4,000–8,000 unknowns. This study does exactly that: it replaces the operator and inverse, and everything around them stays the same.
3. **Use `smallest` only when memory would otherwise run out.**
4. **Compare against RC1, not only today's main.** On the coated airfoil RC1 already removes the random rejection. On the large metal and dielectric bodies it currently needs more time and memory than main. The [hand-off](handoff/HANDOFF.md) has the measurements.
5. **To save memory on coated bodies, keep only one polarization in memory at a time**, as Compressed already does. The second round does this.

Before production, it needs:

- the steps that [G2D-0080](https://github.com/14cole/20261028_GRIM/blob/f27a7ccaa780793d735960c22516d85d7fb8100e/orchestration/evidence/records/claude/G2D-0080-v001-review.md) lists;
- shipped libraries listed in GHOST's `NATIVE_LIBRARIES` manifests like the existing kernels.

Three points of the earlier list are done for `direct`: [an independent review](https://github.com/14cole/20261028_GRIM/blob/0b186f90cefa57545412f1b3eb66b646df76d3c7/orchestration/reviews/FMM_direct/README.md), [a run on Windows](OPTIMIZATION.md#on-windows) and [GHOST's own validation suite](OPTIMIZATION.md#ghosts-own-validation-suite).

**A caution for threaded code:** SciPy's `lu_solve` briefly edits the pivot array it is given. Two threads sharing one factorization can corrupt memory, and that crashed an early version of this study. `precondition.LU` avoids it, and a test covers it.

## Run it

From the GHOST folder, with the application's Python environment:

```text
python studies/fmm_backend/run_study.py tables
python studies/fmm_backend/run_study.py quick --results new.jsonl
python studies/fmm_backend/run_study.py size --repeats 2 --results new.jsonl
python studies/fmm_backend/run_study.py large --results new.jsonl
python studies/fmm_backend/run_study.py inverse --repeats 2 --results new.jsonl
python studies/fmm_backend/run_study.py direct --results new.jsonl
python studies/fmm_backend/run_study.py order --results new.jsonl
python studies/fmm_backend/run_study.py twice --results new.jsonl
python studies/fmm_backend/run_study.py corners --results new.jsonl
python studies/fmm_backend/run_study.py automatic --results new.jsonl
python studies/fmm_backend/run_study.py leaner --results new.jsonl
python studies/fmm_backend/validate.py --results new.jsonl
python studies/fmm_backend/faults.py --table studies/fmm_backend/faults.jsonl
python -m unittest tests.test_twod_fmm_study
```

`tables` prints the saved results behind this page, from `results.jsonl`. The others measure again and add to `new.jsonl`. Without `--results` they skip whatever `results.jsonl` already holds and add any missing run to it. `quick` takes about a minute and the tests several. `full` took about 50 minutes, `large` about 25 and each round of `inverse` about 35. The C passes need a C compiler; they are built on first use into a temporary folder that only your account can write to. Each measurement is a separate process and they run one at a time, so leave the machine otherwise idle.

| File | Contents |
|---|---|
| `fmm.py`, `toeplitz.py` | FMM tree, translation forms and products |
| `precondition.py` | Approximate inverses |
| `compact.py` | The leaner inverse, with optional regenerated levels |
| `native.c`, `native.py` | Compiled passes and their builder |
| `quadrature.*`, `farfield.py`, `skeleton.*` | The second round: near field in C, batched far-field setup, direct inverse |
| `orders.*`, `frequencies.*` | The second round: element order and corner grading, frequency sweeps. [Corner grading](../corner_grading/README.md) has its own study |
| `krylov.py` | Ways to solve many angles |
| `backend.py` | Adapter that runs the FMM through GHOST's normal entry point |
| `integrity.py` | The self-check: checksums, the comparison with exact coefficients, and the second evaluation of the near field |
| `limits.py` | Memory forecast for `direct`, GHOST's limits while it is built, and what is handed to Compressed |
| `faults.py`, `faults.jsonl`, `faults-direct.jsonl` | Damages the operator on purpose, and what happened |
| `validate.py`, `validation.jsonl` | Runs GHOST's own tests and its comparisons with dense matrices with the FMM in place of Compressed |
| `faults-g2d-0080.jsonl` | What the new check did with the faults of the review's own harness |
| `systems.py` | Test shapes and captured systems |
| `acceptance.py` | Repeats GHOST's random check of a Compressed matrix |
| `pipeline.py`, `strategies.py`, `run_study.py` | Measurements |
