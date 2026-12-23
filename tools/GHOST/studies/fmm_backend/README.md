# Fast multipole backend study

An experiment, not a supported backend. It asks whether the fast multipole method (FMM) can give the 2-D solver its low memory use without the usual penalty when many angles are requested. No application code imports this folder, and nothing outside it changes.

## Answer

**Solving the angles together works, but only with a good approximate inverse.** On its own, FMM with concurrent angles stays slow, and its iteration history uses more memory than the FMM saves. With an approximate inverse built from the FMM's own pieces, every angle converges in 2–4 correction steps, 64 angles at a time. All 56 whole-solver FMM runs passed GHOST's quality gate.

Metal body, 361 angles, both polarizations, 4 threads. Memory is the peak added by the whole solve.

| Unknowns | Dense | Compressed | FMM stored | FMM lean |
|---|---|---|---|---|
| 948 | 1.9 s, 141 MiB | 3.1 s, 110 MiB | 3.9 s, 177 MiB | 4.7 s, 177 MiB |
| 2,322 | 5.6 s, 310 MiB | 8.5 s, 188 MiB | 7.6 s, 223 MiB | 9.1 s, 225 MiB |
| 4,206 | 14.6 s, 906 MiB | 20.6 s, 347 MiB | 13.6 s, 370 MiB | 16.0 s, 343 MiB |
| 6,580 | 33.8 s, 2,118 MiB | 38.5 s, 594 MiB | 21.6 s, 681 MiB | 26.8 s, 558 MiB |
| 10,374 | 91.1 s, 5,122 MiB | 77.9 s, 1,166 MiB | 50.5 s, 1,254 MiB | 56.8 s, 915 MiB |
| 20,316 | not run | 275.8 s, 2,981 MiB | 123.6 s, 3,324 MiB | 122.0 s, 2,014 MiB |

Dense at 20,316 unknowns would need about 19 GiB, extrapolating from the smaller runs. The test machine has 16 GiB.

- **FMM pays off above roughly 4,000 unknowns.** Below that, Dense is faster.
- **Against Compressed the gain is mostly time.** At 20,316 unknowns the lean form is 2.3 times faster and uses about 30% less memory.
- **It is not better everywhere.** On the dielectric and coated cases tested, at 4,600–5,900 unknowns, FMM did not beat both existing backends on either time or memory.
- **The gain comes from setup, not from the angles.** Compressed solves each extra angle slightly faster, so its disadvantage shrinks as angles are added.
- **The approximate inverse now limits memory.** At 20,316 unknowns the lean FMM operator takes 131 MiB per polarization, against 711 MiB for the Compressed operator and 6,298 MiB for a dense matrix. The inverse takes about 585 MiB with either method.

## The design that worked

1. Near interactions come from GHOST's exact oracle, evaluated once for both polarizations.
2. Far interactions use an FMM in one of two forms. *Lean* uses cylindrical waves and keeps only a generator for each translation, which is applied by FFT or expanded when needed. *Stored* keeps every translation, using kernel-independent skeletons.
3. An approximate inverse (hierarchical off-diagonal low rank, tolerance 1e-8) is sampled from those same pieces, without going back to the exact oracle.
4. Right-hand sides are solved in blocks of 64 by iterative refinement, until they meet GHOST's plain and equilibrated backward errors. No iteration history is kept.
5. Mesh, right-hand sides, right-hand-side compression, projection and the quality gate are GHOST's own.

Every solution is also checked against 48 exact matrix rows, so an error in the FMM itself cannot pass unnoticed as a small residual.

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

## Other results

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

GHOST's default is 256. For Compressed, 64 would save about 180 MiB here for about 5% more time.

### Materials and element order

361 angles, both polarizations.

| Case | Unknowns | Dense | Compressed | FMM stored | FMM lean |
|---|---|---|---|---|---|
| Open metal cavity | 7,490 | 36.8 s, 2,713 MiB | 39.4 s, 711 MiB | 22.0 s, 717 MiB | 27.9 s, 620 MiB |
| Dielectric body | 5,912 | 19.2 s, 1,187 MiB | 24.6 s, 539 MiB | 22.1 s, 617 MiB | 28.0 s, 584 MiB |
| Coated airfoil | 4,604 | 14.1 s, 1,086 MiB | 22.3 s, 353 MiB | 20.1 s, 403 MiB | 23.4 s, 408 MiB |
| Metal body, P2 (single runs) | 4,644 | 21.0 s, 1,133 MiB | 24.2 s, 381 MiB | 17.0 s, 437 MiB | 19.1 s, 390 MiB |
| Metal body, P3 (single runs) | 5,250 | 18.1 s, 1,408 MiB | 22.1 s, 422 MiB | 18.5 s, 450 MiB | 22.6 s, 404 MiB |

FMM is clearly faster on the cavity. On the dielectric and coated bodies Dense is the fastest and Compressed uses the least memory, so FMM has no advantage there at these sizes. The largest field error in any whole-solver run was 2e-11 of the peak field, on the coated airfoil, for both FMM and Compressed.

### Accuracy setting

One polarization, 361 angles, stored form. Loosening the FMM and the stopping rule to 1e-6 saves about a fifth to a quarter of the time and almost no memory. Field errors rise from 7e-12 to 2e-7 on a metal body and from 8e-10 to 6e-6 on a dielectric one. About 2 s of each 4–6 s run is the exact near field, which no setting shortens. The settings used elsewhere in this study stop at a stricter error than this comparison does.

## Limits

- Fields were compared with Dense, or with Compressed at 20,316 unknowns. No new mesh-convergence or measured-data checks were made.
- Times come from one 4-core machine and are the faster of two runs unless marked as single. Repeats differed by up to about 40%, so treat small gaps as ties.
- One smooth metal shape was used for the size study. The cavity, dielectric and coated cases were tested at one size each.
- This is a Python prototype. Compiled code would mostly help small batches and small problems.
- The approximate inverse grows roughly with the square of the electrical size, so it will dominate further as problems grow.
- The condition estimate uses near-field scaling, so it is close to GHOST's value but not identical.
- Tapered or zoned impedances, resistive sheets and other formulations not listed above are not supported here. They raise an error.

## Recommendation

1. **Do not add plain FMM as a separate backend.** Without the inverse it is slower than what GHOST already has.
2. **Use the lean FMM as the operator inside Compressed**, for problems above roughly 4,000–6,000 unknowns. This study does exactly that: it replaces the operator, and everything around it stays the same. Most of the gain comes from no longer sampling the far field through the exact oracle.
3. **For a larger memory saving, work on the inverse next.** A form whose rank does not grow with electrical size is the natural candidate. It was not tried here.
4. Before production: support the remaining formulations, compile the translation passes, and run GHOST's full validation suite against it.

**A caution for threaded code:** SciPy's `lu_solve` briefly edits the pivot array it is given. Two threads sharing one factorization can corrupt memory, and that crashed an early version of this study. `precondition.LU` avoids it, and a test covers it.

## Run it

From the GHOST folder, with the application's Python environment:

```text
python studies/fmm_backend/run_study.py quick
python studies/fmm_backend/run_study.py size --repeats 2
python studies/fmm_backend/run_study.py tables
python -m unittest studies/fmm_backend/test_fmm_backend.py
```

`quick` takes about a minute and the tests about another. `full` took about 50 minutes. Each measurement is a separate process and they run one at a time, so leave the machine otherwise idle. The records behind this page are in `results.jsonl`; `tables` prints them in full.

| File | Contents |
|---|---|
| `fmm.py`, `toeplitz.py` | FMM tree, translation forms and products |
| `precondition.py` | Approximate inverses |
| `krylov.py` | Ways to solve many angles |
| `backend.py` | Adapter that runs the FMM through GHOST's normal entry point |
| `systems.py` | Test shapes and captured systems |
| `pipeline.py`, `strategies.py`, `run_study.py` | Measurements |
