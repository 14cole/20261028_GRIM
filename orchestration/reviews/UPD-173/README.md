# UPD-173: GHOST's fast method also solves long thin sheets

- **Version:** `1b92a3cf`, from the GHOST session. The owner approved it, the session says. It corrects a point from the review of [UPD-164 to 166](../UPD-166/README.md).

**State: right, and merged into `main` as `ca7253fc`.**

## What was wrong

For large 2-D bodies GHOST uses the fast multipole method (FMM). Before each solve it compares a part of the FMM's coefficients with those of its standard method. For long thin sheets in TE it refused coefficients that were right, and switched to a slower method. The results were right, too, but took longer and needed more memory.

The limits of this comparison now fit the elements and the size of the body.

| A free-standing sheet of 2 m, on 4 cores | Before | Now |
| --- | --- | --- |
| 50 GHz, cubic elements | 16.8 s, 0.7 GB | 5.8 s, 0.5 GB |
| 200 GHz, linear elements | not finished after 9 minutes, the session says | 36 s, 1.9 GB |

## Checked

The code and its tests read in full, and my own script: [limits.py](limits.py). It works out the exact coefficients with 40 digits.

| | Result |
| --- | --- |
| The FMM and the standard method against the exact coefficients, at 20 and 100 GHz | the FMM is the more exact side. Between points that lie far apart, the standard method's mean error is 20 to 83 times larger |
| 672 comparisons of coefficients that are right | none is refused. The nearest one uses 48 percent of a limit |
| Bodies up to 100 m away from the origin | none is refused. Before, up to 4 of 6 were |
| Coefficients damaged on purpose, on Linux and Windows | 311 damaged blocks were found, among them every one above two billionths of the matrix's size |
| The sheet at 50 GHz solved by the FMM and by the Dense solver | the fields differ by less than 1e-11 of the peak |

## Tests

The figures stand on the page of [UPD-171](../UPD-171/README.md#tests).
