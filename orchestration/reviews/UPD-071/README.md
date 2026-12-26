# UPD-071: the fast multipole method (FMM) solves large bodies in GHOST 2-D

Commit `984c26f7` of the GHOST session: the submission `9c8fb8fa` and four revisions. The third gives `main`'s own Windows workflow 40 minutes in place of 20, the last one corrects a test that depended on chance. Automatic uses the FMM from 6,000 unknowns, where it used Dense up to 10,000. Compressed uses it from 1,024. It comes with three C files and six compiled libraries for Windows and Linux.

**State: right.**

## Corrected in the last revision: a test that failed about once in 25 runs

`test_a_damaged_operator_is_replaced_or_stops_the_sweep` changes one near coefficient just before a solve and expects the seal to stop the sweep. But the solution is first checked on 48 of the 900 exact rows, drawn afresh for each operator. If the changed row was among them, "The FMM solution failed the check on exact rows" came first, and the hierarchical matrix took over without a look at the seal. The result was right (1.1e-12 from Dense), but the test failed: once in the full run on Linux, and in 4 of 120 repetitions.

Now `FMMFactor.solve` looks at the seal before another operator takes over, so data that has changed in memory stops the sweep in every case. The test changes a row that the check sees and one that it doesn't. With the remedy all tests of the FMM were repeated for half an hour on Windows Server 2022 and 2025 (`again_with_remedy.py`): 335 tests, no failure. The changed test alone: 35 rounds on Linux, no failure.

## Corrected in the second revision: round bodies side by side

Two equal cylinders, about one radius apart:

| Scene | `main` before | `9c8fb8fa` and `806fd473` | `3aa35cd9` |
|---|---|---|---|
| Metal, radius 2 wavelengths, 1.3 radii apart, Compressed, quadratic elements | Result | **No result:** "The FMM solution failed the check on exact rows" | Result by the FMM |
| Metal, radius 2 to 8 wavelengths, .7 to 3 radii apart, 45 scenes with Compressed (`several_parts.py pairs`) | 45 results | 18 handed over to the hierarchical matrix, 1 without a result | 45 results by the FMM |
| Glass, 7,680 unknowns, .9 to 1.3 radii apart, as Automatic solves them (`several_parts.py large`, Windows) | Dense, 24 s | Handed over, 29 to 30 s (Linux) | FMM, 7 s, 3e-13 from Dense |
| Far field alone against the exact Green function, 119 rows of cylinders (`far_field.py`) | | 12 wrong, error up to 1e205 | At most 1e-13 |

GHOST checks the operator itself, so no wrong result came out.

**Cause.** Two rules in `tree.py` and `expansions.py`:

- *Centers.* A cluster's disk was drawn around the middle of its bounding box. For half a round body this disk is larger than that of the whole body and comes to within 1.16 times its radius of the partner. It then took 114 orders or more, where the whole body needs 44.
- *Orders.* "A parent has every order of its children", but it has to be the other way around. The parent's modes are sums over the child's modes and hold for all directions. A child on the side away from the partner got a low order, because the partner is far. Terms that should cancel were left over, and the Hankel functions amplify them.

**Correction.** The session took over both parts of `tried_orders.diff` with small changes: the disk is the smallest circle around the points, and the order of a cluster also covers what it contributes to its parents. It added a limit for the FFT between the levels, and a safety net: if a solution fails its check, the hierarchical matrix takes over, and angles that passed before stay.

## Corrected in the first revision: hairline gaps

In `9c8fb8fa` the time grew as 1/gap: two plates of 5 wavelengths, 1e-5 wavelengths apart, took 43 s in place of 1.6 s, and Cancel was heard after up to 60 s with larger ones. I had tried a cap (`tried_parts.diff`) that hands such bodies over to the hierarchical matrix. The session solved it better, in the integration itself: a substitution takes the near singularity out, so the time grows only with the logarithm of the gap, and the FMM keeps these bodies. Now every gap takes 1.2 to 1.6 s (`hairline_gaps.py`), and Cancel is heard within 0.1 s.

## What was checked in the final version

**On `main` 77b54c52 (tree `bc0124a4`, the one that is merged), 2026-12-25**

- Linux: 76 of 76 files with 844 tests. 2,327 of 2,329 recorded results are the same to the last digit. The two others are the forecast of time and memory of Compressed, which is what this update changes.
- Windows: 62 of 62 test files, the GHOST folder alone (405 tests), all probes, 7,194 random actions without an error.
- Windows, `when_it_goes_wrong.py`: missing or damaged libraries, too little memory and Cancel at any moment end as they should. Cancel takes at most 0.4 s.
- Windows, `in_the_window.py` and `several_parts.py`: a body with 6,294 unknowns solved in GRIM's window in 38 s, and round bodies side by side as with Dense.

`3aa35cd9`, merged on `main` 9a2ed205.

| Check | Result |
|---|---|
| Both revisions read, all six libraries built again from the sources with Zig 0.13.0 | Byte for byte the same |
| All tests and 14 probes: 75 files on Linux with Python 3.11, 61 test files and the probes on Windows, the GHOST folder alone on Windows (401 tests), 6,570 random actions | All pass, no error |
| 2,329 recorded results against `main` | 2,327 identical; the forecast of cost and memory changes, as it should |
| `element_pairs.py`: 3,000 random pairs of elements that nearly touch, against an own integration in extended precision. Side by side, tilted, in line, end over element, corners; gaps from .35 down to 1e-7 of the shorter one; with and without losses; linear, quadratic, cubic | At most 2e-13, for both evaluations |
| The smallest circle against an exact method, 1,450 point sets, also in line, repeated, or far from the origin | At most 1e-9 |
| `far_field.py`: 472 scenes of points, against the exact Green function | At most 2e-13 |
| `several_parts.py`: 60 pairs of metal cylinders, 5 of glass, Linux and Windows | All solved by the FMM; glass 7 s in place of 24 s |
| `hairline_gaps.py`: gaps from 1e-2 to 1e-5 wavelengths, Linux and Windows | 1.2 to 1.6 s for each, at most 6e-11 from Dense. At 1e-6 all three solvers refuse with the same message |
| `against_dense.py` on Windows: 48 random bodies | At most 1.9e-11 from Dense, nothing handed over |
| `when_it_goes_wrong.py` on Windows: missing or broken libraries, Cancel, sweeps, bistatic, 3,601 angles | All right |
| `memory_checks.sh`: address sanitizer on 14 bodies that reach the new integration, thread sanitizer on 7 kinds | No report, apart from the harmless one about `lgamma` (see below) |
| Radomes of 100 and 150 wavelengths with metal inside on Windows, against the exact series, 26,700 and 40,100 unknowns (`largest_radomes.py`) | Errors at most 2.4e-5, 280 and 650 s each |
| `very_large.py` on Windows | All right |
| Bodies that cross or touch | Refused before any solver starts, as before |

## What was checked earlier

With `9c8fb8fa`. Nothing that these checks look at has changed since, apart from the two corrections above.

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
