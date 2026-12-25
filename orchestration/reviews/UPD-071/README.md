# UPD-071: the fast multipole method (FMM) solves large bodies in GHOST 2-D

Commit `9c8fb8fa` of the GHOST session. Automatic uses the FMM from 6,000 unknowns, where it used Dense up to 10,000. Compressed uses it from 1,024. It comes with three C files and six compiled libraries for Windows and Linux.

**State: one revision needed before the merge.** I found no wrong result. But where two sides nearly touch, the FMM can take minutes in place of seconds, and Cancel is heard late.

## The point to correct: hairline gaps

Two metal plates of 5 wavelengths, one on the other, time for one polarization on one thread (`hairline_gaps.py`):

| Gap in wavelengths | At 10 GHz | Dense | Hierarchical | FMM | FMM with `tried_parts.diff` |
|---|---|---|---|---|---|
| 1e-2 | 0.3 mm | 1.6 s | 2.3 s | 1.6 s | about 2 s |
| 1e-3 | 30 µm | 1.5 s | 2.2 s | 2.0 s | about 2 s |
| 1e-4 | 3 µm | 1.6 s | 2.4 s | 6.1 s | about 2 s |
| 1e-5 | 0.3 µm | 1.6 s | 2.6 s | **43 s** | about 2 s |

With plates of 30 wavelengths and a gap of 1e-5 a solve took 265 s on Windows, and **Cancel was heard after up to 60 s**.

**Cause:** `bisect()` in `fmm_nearfield.c` cuts both sides into parts about as long as the gap, so the time grows as 1/gap. The other solvers integrate over such a gap in closed form.

**Tried correction:** `tried_parts.diff` stops after 4,000 parts for one pair of elements and hands the body over to the hierarchical matrix, as the FMM already does for bodies it doesn't cover. All gaps then take about 2 s, and the fields agree with Dense to 5e-11. It needs new libraries for both systems, new manifests, and a test.

## What was checked

| Check | Result |
|---|---|
| Whole code read, all six libraries built again from the sources | Byte for byte the same |
| All tests on Linux and Windows, the GHOST folder alone, 14 probes, 8,194 random actions | All right |
| `against_dense.py`: 48 random bodies, among them swarms, shells, layers, cavities, needles, salt water, foam, films, varying impedances | At most 1.9e-11 of the peak from Dense |
| Radomes of 100 wavelengths with metal inside against the exact series, 26,700 unknowns (`../large_radomes/round_radomes.py`) | Errors 6e-6 and 2.4e-5, 190 s each |
| `very_large.py turned`: four bodies of 10,600 to 19,300 unknowns, as drawn and turned by 37 degrees | At most 8e-11 apart, 12 to 29 s, 550 to 1,190 MiB, less than forecast |
| `very_large.py budget`: less and less memory allowed | The same result down to 1 GiB, a clear message after 1 s below that |
| `very_large.py starved`: memory runs out in the middle | A plain "MemoryError" each time, no wrong result |
| `when_it_goes_wrong.py`: libraries missing, empty, cut short or of another system | The hierarchical matrix takes over, 6e-10 apart. Nobody is told |
| Same script: sweeps, bistatic, 3,601 angles, Cancel | Frequencies the same bit for bit as alone, bistatic at most 5e-11 from Dense, Cancel within 0.2 s |
| `memory_checks.sh`: address and thread sanitizers | No report for three kinds of bodies |

## Time and memory as in the app, 4 threads (`in_the_app.py`)

| Body | Unknowns | FMM | Without | Fields differ by |
|---|---|---|---|---|
| Radome | 9,210 | 59 s, 970 MiB | 86 s, 3,061 MiB | 7.5e-12 |
| Plate with teeth | 6,282 | 33 s, 1,260 MiB | 44 s, 2,248 MiB | 3.9e-12 |
| Coated wing | 7,368 | 87 s, 1,304 MiB | 236 s, 4,721 MiB | 1.7e-8 |
| Duct (Dense both times) | 5,958 | 35 s | 32 s | 0 |

## Suggestions, not needed for the merge

- `test_twod_fmm` takes 510 s and `test_twod_fmm_study` 253 s on Windows, half of the whole test run. Shorter or split files would keep the checks quick.
- `build()` hands over on three kinds of errors only. Any other error ends the solve.
- OpenBLAS asks the system for a buffer per thread at its first use, and asks forever when there is no memory. One small product on each thread when the pool starts avoids that. No other solver of GHOST does it either.

## Not covered

Thin layers with a magnetic contrast are left to the other solvers, as the submission says.
