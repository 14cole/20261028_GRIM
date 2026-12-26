# UPD-069: large radomes with metal inside get their result

Commit `2c6ae724` of the GHOST session. GHOST refuses a system whose condition number is above 1e6. A radome with metal inside reaches that from about 1 m at 10 GHz, although nothing is wrong with it. Now such a body is solved a second time with another formula inside its closed regions (radomes, foam cores, layers). The limit stays, and a body that got its result before keeps it unchanged.

**State: right. No wrong result was found.**

## How it was checked

| Script | What it does | Result |
|---|---|---|
| `second_solve.py CHECKOUT round` | 36 round bodies with random walls, cores and foam, against my own exact series | 36 second solves; error 1.2e-4 of the peak at the median, 5.4e-4 at most |
| `second_solve.py CHECKOUT shapes` | 25 boxes, ogives, wedges and L-shapes with metal inside, against finer meshes graded by hand | 3.0e-5 at the median, 3.2e-4 at most |
| `second_solve.py CHECKOUT resonant` | 24 bodies right beside sharp resonances | 13 refused, 12 solved a second time, error at most 2.1e-3 |
| `second_solve.py CHECKOUT mistakes` | 19 drawings with a mistake: contours the wrong way around, metal in the wall, a hole that crosses itself or is missing … | 13 are refused as before. None gets a wrong result through the second solve. A drawing that is wrong but possible (a full body in place of a radome) is solved as drawn, as before |
| `other_ways.py CHECKOUT` | Dense with one and three threads, compressed and hierarchical with threads and processes, a sweep in which one frequency is refused, bistatic, survey, Cancel, a stopped run that goes on | All give the same field; the other frequencies stay the same bit for bit; Cancel takes 0.3 s |
| `../UPD-071/in_the_app.py` (its radome of 1.1 m at 10 GHz) | As the GHOST tab solves it | Certified, 9,210 unknowns, 120 s. Without the update it is refused (condition number 2.0e6) |
| `../coated_bodies/limit_check.py` and `false_resonances.py` | Bodies with a high condition number, and the resonances for which the limit is there | Nothing wrong passes the limit |
| All tests and probes on Linux, with UPD-066 and UPD-067 | | 71 of 71 files, 681 tests (13 new); 2,329 recorded results identical |
| All tests and probes on Windows | | 57 of 57 and 14 of 14 files; the GHOST folder alone 280 tests |

I read the whole change with its proof and its tests. The formula uses S - γD in place of S + γD in all bounded regions. It has no false resonance there, whatever the materials.

## Later

The new formula could also be used from the start, not only after a refusal. The errors would be about four times smaller at the median, but every result with a radome or a layer would change slightly. That comes as an update of its own.
