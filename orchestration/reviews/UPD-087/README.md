# UPD-087: Dense skips the second solve where it can't matter

Commit `0d9816e0` of the GHOST session, on `main` 0647eefb. The owner chose this idea on 2026-12-25.

**State: right.**

Until now GHOST's Dense solver solved every system a second time to correct the first solution, unless that was already accurate to 3e-15. Now it takes the condition number into account, which it estimates anyway, and leaves the second solve out if the error of the solution stays below 1e-9. The errors of a mesh are 1e-4 to 1e-3, far larger.

## What changes for a user

- Dense runs of larger bodies with many angles end earlier (14 to 26 percent less time in my three bodies with 720 angles, 7 to 19 percent in the session's). Small bodies rarely needed the second solve before.
- Results stay the same: all 2,330 recorded ones are identical, and the largest difference in my cases is 6e-12 of the peak.
- Automatic still takes the fast multipole method from 6,000 unknowns. The session measured that limit again.

## What was checked

| Check | Result |
|---|---|
| The change read completely, with the way it estimates the condition number | Sound. The error and the condition number belong to the same scaled system, so the bound holds. The estimate can be about 3 times too low, which 1e-9 leaves room for |
| Mirror halves, mixed precision and the hierarchical factor | Keep the old target of 3e-15, as they must: they don't have this condition number |
| `old_and_new.py`, seeds 1 to 4: 125 bodies that the author didn't pick (gaps, swarms, shells, layers, cavities, needles, films, bodies of 1e-5 wavelengths), with linear, quadratic and cubic elements, 64 to 3,904 unknowns | 32 second solves before, 8 now. Fields differ by at most 5.8e-12 of the peak. The quality gate says the same for every body |
| `old_and_new.py ... worst`, seeds 11 to 13: 95 bodies whose first solution gets an error by lot that the new rule just accepts | At most 1.1e-10 of the peak. The relative residual stays below 3e-11. Its limit is 1e-6 |
| Bodies with a condition number above 1.7e5 | Both rules have the same target there. Very small bodies can be off by up to 4e-7 of the peak at that target, before and now alike |
| `time_saved.py`: 720 angles, both rules in turn, four processors | Metal, 4,552 unknowns: 17.6 s before, 15.0 s now (14 percent less). Metal, 2,378 unknowns: 6.9 s before, 5.1 s now (26 percent less). Glass, 4,756 unknowns: 17.0 s before, 12.6 s now (26 percent less). Fields equal to 3e-12 of the peak |
| All tests and probes, together with UPD-088 | Linux 82 of 82 files, Windows 68 of 68 and 14 of 14. The GHOST folder alone passes on Windows (417 tests) |

    old_and_new.py CHECKOUT [SEED [BODIES_PER_KIND [KIND,KIND [worst]]]]
    time_saved.py CHECKOUT [PANELS [ROUNDS]]
