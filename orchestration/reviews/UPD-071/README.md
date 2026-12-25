# UPD-071: the fast multipole method (FMM) solves large bodies in GHOST 2-D

Commit `806fd473` of the GHOST session, the revision of `9c8fb8fa`. Automatic uses the FMM from 6,000 unknowns, where it used Dense up to 10,000. Compressed uses it from 1,024. It comes with three C files and six compiled libraries for Windows and Linux.

**State: one more revision needed before the merge.** I found no wrong result. But the FMM fails on two round bodies that stand side by side, and some of these then get no result at all. I tried a correction, and it works. The revision `806fd473` has corrected the other point, hairline gaps; its new integration is being checked.

## The point to correct: round bodies side by side

Two equal cylinders, about one radius apart:

| Scene | `main` | As submitted | With `tried_orders.diff` |
|---|---|---|---|
| Metal, radius 2 wavelengths, 1.3 radii apart, Compressed, quadratic elements | Result | **No result:** "The FMM solution failed the check on exact rows" | Result by the FMM |
| Metal, radius 2 to 8 wavelengths, .7 to 3 radii apart, 45 scenes with Compressed (`several_parts.py pairs`) | 45 results | 18 handed over to the hierarchical matrix, 1 without a result | 45 results by the FMM, in two thirds of the time |
| Glass, 7,680 unknowns, .9 to 1.3 radii apart, as Automatic solves them (`several_parts.py large`) | Dense, 20 to 24 s | Handed over, 29 to 30 s | FMM, 7 s, 3e-13 from Dense |
| Far field alone against the exact Green function, 120 rows of cylinders (`far_field.py`) | | 12 wrong, error up to 1e205 | At most 1e-13 |

GHOST checks the operator itself, so no wrong result comes out. The time of the attempt is lost, and the window doesn't say so.

**Cause.** Two rules in `tree.py` and `expansions.py`:

- *Centers.* A cluster's disc is drawn around the middle of its bounding box. For half a round body this disc is larger than that of the whole body and comes to within 1.16 times its radius of the partner. It then takes 114 orders or more, where the whole body needs 44. The parent takes over all of them, and the FFT in `merges()` spreads the rounding of modes as large as 1e100 over all others.
- *Orders.* "A parent has every order of its children", but it has to be the other way round. The parent's modes are sums over the child's modes and hold for all directions. A child on the side away from the partner gets a low order, because the partner is far from it. The terms that should cancel are then left over, and the Hankel functions amplify them. With the first rule corrected alone, errors up to 7e-8 remain.

**Tried correction:** `tried_orders.diff`, Python only, no new library.

- The disc is the smallest circle around the cluster's points. Every part of a cluster then sees the cluster's partners from at least 1.49 times its own radius.
- A cluster's order follows from the smaller of two distances: to its own partners, and the parent's distance less the shift between the two centers. It never needs more than the parent's order. The parent no longer takes over its children's.

All 43 tests of the update pass with it. Large bodies take the same time and memory with it (`in_the_app.py`: radome of 6,168 unknowns 31 s in place of 33 s, coated wing of 7,344 67 s in place of 65 s, fields 5e-14 apart; `very_large.py turned`: up to 19,300 unknowns, 10 to 26 s), and `against_dense.py` finds at most 4.4e-11 between it and Dense on 62 random bodies.

**Safety net worth having:** the operator may be wrong by 5e-10 for quadratic elements, but the solution only by 5e-11. An operator in between passes the first check, and the second one ends the solve. If the solution fails, the body should go to the hierarchical matrix too, as it does when the operator or its inverse fails.

## Corrected in the revision: hairline gaps

In `9c8fb8fa` the time grew as 1/gap: two plates of 5 wavelengths, 1e-5 wavelengths apart, took 43 s in place of 1.6 s, and Cancel was heard after up to 60 s with larger ones. I had tried a cap (`tried_parts.diff`) that hands such bodies over to the hierarchical matrix. The session solved it better, in the integration itself: a substitution takes the near singularity out, so the time grows only with the logarithm of the gap, and the FMM keeps these bodies.

## What was checked

With `9c8fb8fa`. The checks of the revision follow.

| Check | Result |
|---|---|
| Whole code read, all six libraries built again from the sources | Byte for byte the same |
| All tests on Linux and Windows, the GHOST folder alone, 14 probes, 8,194 random actions | All right |
| `against_dense.py`: 48 random bodies, among them swarms, shells, layers, cavities, needles, salt water, foam, films, varying impedances | At most 1.9e-11 of the peak from Dense |
| Radomes of 24 and 100 wavelengths with metal inside against the exact series, up to 26,700 unknowns, as in the app (`../large_radomes/round_radomes.py`) | Errors 6e-6 to 5e-4, 81 to 256 s each |
| `very_large.py turned`: four bodies of 10,600 to 19,300 unknowns, as drawn and turned by 37 degrees | At most 8e-11 apart, 12 to 29 s, 550 to 1,190 MiB, less than forecast |
| `very_large.py budget`: less and less memory allowed | The same result down to 1 GiB, a clear message after 1 s below that |
| `very_large.py starved`: memory runs out in the middle | A plain "MemoryError", or a right result by the hierarchical matrix |
| `when_it_goes_wrong.py`: libraries missing, empty, cut short or of another system | The hierarchical matrix takes over, 6e-10 apart |
| Same script: sweeps, bistatic, 3,601 angles, Cancel | Frequencies the same bit for bit as alone, bistatic at most 5e-11 from Dense, Cancel within 0.2 s |
| `in_the_window.py`: a body of 6,294 unknowns in GRIM's own window | 24 to 27 s (35 s on `main`), a new status line at least every second, the saved file exact, Cancel within 2.4 s, GRIM can't be closed during the solve |
| `memory_checks.sh`: address sanitizer, 17 kinds of bodies | No report |
| Same script: thread sanitizer, 11 kinds | One harmless report: `lgamma` in `order_for` also writes a global variable of the C library that nobody reads |

## Time and memory as in the app, 4 threads (`in_the_app.py`)

| Body | Unknowns | FMM | Without | Fields differ by |
|---|---|---|---|---|
| Radome | 9,210 | 59 s, 970 MiB | 86 s, 3,061 MiB | 7.5e-12 |
| Plate with teeth | 6,282 | 33 s, 1,260 MiB | 44 s, 2,248 MiB | 3.9e-12 |
| Coated wing | 7,368 | 87 s, 1,304 MiB | 236 s, 4,721 MiB | 1.7e-8 |
| Duct (Dense both times) | 5,958 | 35 s | 32 s | 0 |

## Suggestions, not needed for the merge

- When the FMM hands a body over, only the console and the saved file's metadata say so. A line in the solver report would help.
- `test_twod_fmm` takes 510 s and `test_twod_fmm_study` 253 s on Windows, half of the whole test run. Shorter or split files would keep the checks quick.
- `build()` hands over on three kinds of errors only. Any other error ends the solve.
- OpenBLAS asks the system for a buffer per thread at its first use, and asks forever when there is no memory. One small product on each thread when the pool starts avoids that. No other solver of GHOST does it either.

## Not covered

Thin layers with a magnetic contrast are left to the other solvers, as the submission says.
