# UPD-121: unused code and finished leftovers removed

- **All tabs:** `d8d2a3c4`, on top of `main` ca7b7a77. Made by the orchestrator session at the owner's request of 2026-12-27.

**State: right.** Nothing that the program does has changed. 143 files, 12,427 lines out, 63 in.

## What is gone

| Part | Lines |
|---|---:|
| 196 functions, classes and methods that no part of the program, no test and no study names, and the imports that only they needed | 4,250 |
| The finished study of the fast multipole method and its test (64 files). The method itself is in GHOST and stays | 5,280 |
| Two ISAR modules that no tab and no test used, `bpde.py` and `repeats.py` | 2,500 |
| The second copy of `airfoil.geo` in the top folder | 393 |

The owner had been told 187 functions. The newest `main`, with UPD-112 to 120, had nine more.

The study `corner_grading` took three bodies from the old study. They are now drawn in its own `corners.py`. CEM Tools, `rotate_geo.py` and `inspect_ss.py` stay, as proposed to the owner. All that is gone stays in the git history before `d8d2a3c4`.

## How it was found

`reach.py` in [structure](../structure/README.md) lists every definition that no other code names, in the program, the tests and the studies, also in texts such as `getattr` names and the names of Qt slots. 26 are left on purpose: [keep.txt](../structure/keep.txt) and [keep_for_probes.txt](../structure/keep_for_probes.txt) say why.

## Tests

| Check | Result |
|---|---|
| Linux | 92 of 92 files. 2,313 recorded results, all identical to `main`. Of 1,020 tests only the 11 of the removed study are gone |
| Windows | 78 of 78 test files, 14 of 14 probes. GHOST's folder alone: 421 tests right |
| Random use on Windows | 7,249 actions without an error |
| My scripts for real windows, on Windows | Right. The four mouse checks that never work on the test machine are the known ones |
| Spelling, line ends, imports of missing names | Nothing found |
