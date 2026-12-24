# Coated metal bodies beside false resonances

GHOST refuses a run whose condition number is above 1e6. For metal coated all around with a lossy absorber this also refused right results, because the estimate does not balance the unknowns of the coating against those of the outer region. This study looks at whether balancing the estimate is safe.

**It is not, for GHOST's usual coating potential.** That potential has false resonances in a lossy coating. The balance lowers the condition number beside them as well, and wrong results pass. GHOST therefore solves a refused body a second time with the `core` potential, which has no such resonance, and balances only that estimate (`NUMERICAL_METHODS.md`, "Second solve after a condition refusal").

57 coated cylinders, each at a relative distance of 3e-6 to 3e-2 from a false resonance, solved as the app does with linear panels:

| | Results under the limit of 1e6 | Largest error, relative to the peak |
|---|---|---|
| Usual potential, as before | 23, refuses 34 | 8.5e-4 |
| Usual potential with the balanced estimate | 52 | 5.1e-2 |
| With the second solve | 57 | 8.5e-4; the 34 new results 1.4e-4 |

The truth is the same polygon with cubic elements and the `core` potential. The largest error of the usual potential without a refusal, 8.5e-4, is also caused by a resonance nearby. The change leaves it as it was, because it replaces no result.

`python studies/coated_bodies/resonances.py CHECKOUT` repeats this in about two minutes with four processes. `resonances.jsonl` has the values of each body.
