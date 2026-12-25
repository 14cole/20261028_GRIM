# GHOST 2D · The `direct` FMM backend: what to review

Claude · 25 December 2026 · Research only. Nothing here is submitted for `main`. An earlier version of `direct` has been [reviewed](https://github.com/14cole/20261028_GRIM/blob/0b186f90cefa57545412f1b3eb66b646df76d3c7/orchestration/reviews/FMM_direct/README.md) (commits `ee910751` and `fd109791`): no wrong field on 178 other bodies, and faster with less memory above about 4,500 unknowns. What came after that is claims 7 and 8 and points 7 to 9 below.

[G2D-0080](https://github.com/14cole/20261028_GRIM/blob/f27a7ccaa780793d735960c22516d85d7fb8100e/orchestration/evidence/records/claude/G2D-0080-v001-review.md) reviewed the first version of the study (`compact`) and restricted it. `direct` has replaced it since, with new near-field, far-field and inverse code. This page lists what it claims, how the review's findings were answered, and where I would attack it. Results are in [OPTIMIZATION.md](../OPTIMIZATION.md). This branch also holds GHOST's new corner panels, which are [submitted for `main`](../OPTIMIZATION.md#the-corner-panels-after-their-review) separately. Until they are merged, comparisons with `main` need the same mesh on both sides.

## Claims to test

1. **Fields.** With linear elements they agree with Dense to 5e-13 of the peak or better, without GHOST's compression of the angles. That compression can raise it to 2e-10 (coated airfoil, 1.5 GHz). With P2 and P3 the difference is up to 5e-11 on the bodies compared with Dense, and 1.6e-10 against Compressed on the large cavity. On coated wings the review found up to 1.6e-8. That comes from GHOST's own coefficients: [`finer_rule.py`](scripts/finer_rule.py) shows it on a wing where the difference is 1.8e-9, and 4e-11 once GHOST uses twice the integration points. With linear elements that wing differs by 2.5e-12.
2. **No wrong field passes.** 436 planted faults in whole solves gave no error over 1e-10 of the peak.
3. **No sound operator is refused.** None is now, in the solves of this study, in 292 smaller operators on 39 shapes and in GHOST's own comparisons with dense matrices. Those had first turned up one: the check trusted GHOST's coefficients too far at a joint with elements of 5 nm. The largest disagreement of the two near-field evaluations was 2.3e-13, against a limit of 1e-11.
4. **It ends in an answer or in a clear error.** What it cannot solve goes to GHOST's Compressed. Damage found after assembly stops the sweep with GHOST's own `OperatorIntegrityError`, and Automatic then solves again.
5. **It keeps to GHOST's memory limits,** with a forecast of its own.
6. **It is faster than Compressed and uses less peak memory** above about 4,000 unknowns with linear elements.
7. **In GHOST's default mode it is as fast as GHOST's own choice or faster from about 5,000 unknowns on, always with less memory**, sheets and varying impedances included. See [the table](../OPTIMIZATION.md#in-ghosts-default-mode).
8. **It behaves the same on Windows**, where it is built without CPU-specific code because of GCC bug 54412.

## What G2D-0080 found, and what has changed

| Finding | Now |
|---|---|
| Faults on rows that were not sampled pass | Every near coefficient is evaluated twice. Every map and translation is compared with exact coefficients on fresh random rows and columns. Checksums cover everything after that |
| A fault between building and solving passes | Checksums are verified before the inverse is built and before each batch of solutions is released |
| No compiler, a failing compiler or a damaged library stops the run | GHOST's Compressed takes over, with a warning |
| Sheets and other formulations stop the run | Sheets, tapered and zoned impedances are solved by the FMM. For what is left, such as thin magnetic films, GHOST's Compressed takes over |
| A library already present in the shared temporary folder is loaded | Libraries are built in a folder that only the user can write to; anything else is refused. On Windows this relies on the account's own temporary folder |
| Up to 34 s without a cancel check at 17,984 unknowns | 2.4 s at most at 20,316 and 22,794 unknowns |
| FMM memory is in no forecast or cap | GHOST's admission, angle batches and storage cap use a forecast for the FMM. The cap is also checked while the operator and the inverse are built |
| A `MemoryError` stops the run | While the operator or its inverse is built, Compressed takes over if its own forecast fits, else the tiles. During the solve it still stops the run |

## Where I would attack it

1. **The two near-field evaluations share code.** Both run the same C loops, with other rules, table intervals and element order. They also share what they take from GHOST: mesh, materials and jump terms. `RuleFault` in [`faults.py`](../faults.py) damages shared constants, and all were caught where the mesh used them. Is there a mistake in the logic that both make alike and that the 48 whole rows and columns would not show?
2. **Touching elements at a junction** use the same quadrature points in both evaluations, because GHOST's own integral is less accurate there. Only the kernel differs.
3. **The memory forecast is a fit** to finished inverses. It was 0.96 to 1.8 times the real size in 14 solves. High contrast, many bodies close together, or strong loss could break it. The cap still holds then, but the solve may start and be handed over late.
4. **The error of the inverse grows with size** (7e-8 at 20,316 unknowns before correction). At which size does one correction stop being enough?
5. **The condition number.** The FMM scales the matrix differently, so its estimate is not GHOST's: 1.4e5 against 7.8e4 on the airfoil at 8 GHz. With an earlier version of the corner panels it was 4.8e5 against 1.2e6, and GHOST's limit of 1e6 accepted one and refused the other.
6. **Shapes that neither GHOST's tests nor I picked:** GHOST's own [found three faults](../OPTIMIZATION.md#ghosts-own-validation-suite) that my shapes had not.
7. **The rank of a cluster comes from random combinations.** One fault in them slipped through until GHOST's narrow bridge with cubic elements showed it. The inverse is now tried when it is built, and Compressed takes over if it does not work. Can an inverse pass that trial and still fail later?
8. **Rows at joints and free ends have a limit 50 times wider** in the comparison with GHOST's coefficients, because those lose digits there. The second evaluation keeps its strict limit. Is anything left that only this comparison would show?
9. **One heap for all threads** is a setting of the whole process and stays after the solve. Does it slow anything else in GHOST?

## Reproduce

```text
cd tools/GHOST
python -m unittest tests.test_twod_fmm_study                                  # several minutes

cd studies/fmm_backend
python pipeline.py kite 32 fmm --profile direct --angles 361 --batch 64       # one large solve, about 50 s
python run_study.py twice --results new.jsonl                                 # about 20 minutes
python run_study.py corners --results new.jsonl                               # about 20 minutes
python run_study.py automatic --results new.jsonl                             # about an hour, GHOST's default mode
python validate.py --results new.jsonl                                        # GHOST's own tests, with the FMM
python validate.py --audit bridge60 --degree 3                                # one comparison with a dense matrix, several minutes and several GB
python faults.py --table faults-direct.jsonl                                  # the saved faults
python faults.py kite 1 --profile direct --checks new --seeds 0 --results new.jsonl          # about 5 minutes
python faults.py kite 1 --profile direct --rules --seeds 0 --results new.jsonl               # about 2 minutes
```

Give GHOST a small budget with `--ram 0.3` to see a refusal. In Python, `backend.installed('direct')` puts the FMM behind GHOST's normal entry point; the records it yields have a `handed_over` list.
