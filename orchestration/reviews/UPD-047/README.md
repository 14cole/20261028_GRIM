# UPD-047: metal bodies with a lossy coating all around get their result

**Right, and better than what I had proposed.** A coated body that GHOST refuses for its condition number is solved a second time with the `core` potential, which `main` already has. The limit of 1e6 stays. Results that `main` gives do not change.

**The owner agreed on 2026-12-24** that GHOST uses the `core` potential by itself where it would otherwise refuse a coated body. They were asked this in the session's own conversation, and I read the question and the answer there.

## My earlier remedy was not safe

[`balanced_estimate.diff`](../coated_bodies/balanced_estimate.diff) corrects the condition number of every coated body and leaves the equations alone. The session objected: beside false resonances of the usual potential the corrected number falls below the limit
although the field is wrong. That is true. I checked it with another method than the session's, the exact series of a coated cylinder (`exact_cylinders.py CHECKOUT`: 40 bodies, 30 of them at a relative distance of 1e-6 to 1e-1 from a false resonance, 10 random
strong absorbers, each run as the app does):

| | Results | Refused | Largest error, relative to the peak |
|---|---|---|---|
| `main` | 19 | 21 | 2.5e-3 |
| `main` with my remedy | 33 | 7 | **3.2e-2**, at a condition number of 4e5 |
| UPD-047 | 40 | 0 | 2.5e-3 for the 19 of `main`, 1.1e-3 for the 21 new ones |

I had tried two false resonances, and both stayed above the limit. This one does not: eps 3.709-1.002j, mu 1.769-0.2008j, 0.068 radii thick, 1e-4 beside the resonance.

## Checked

- **The reason why `core` has no false resonance** (NUMERICAL_METHODS.md) holds: with the reversed sign the energy balance of the auxiliary problem inside the metal allows only the zero solution when the coating has losses.
- **Every way of solving** (`other_ways.py CHECKOUT`): a box of 400 x 160 mm with 1 mm of ferrite, solved dense with one and three threads, hierarchical and compressed. All use the second potential, and their fields agree within 5.4e-9 of the peak. Helper processes get
  the potential with the prepared data, so they use it as well.
- **Weakly absorbing coatings** (`weak_loss.py CHECKOUT`): an old pull request of the retired board ([74](https://github.com/14cole/20261028_GRIM/pull/74)) wanted to leave `core` out of them. That isn't needed. In 40 cylinders with loss tangents of 1e-7 to 3e-2 and an index up to 11, `core` is as
  close to the exact series as the usual potential (largest error 1.6e-3 for both), with condition numbers about ten times lower. None of them was refused, so the second solve isn't used there anyway.
- **What should be refused stays refused** (`../coated_bodies/limit_check.py CHECKOUT --faulty 1e6` and `false_resonances.py CHECKOUT`): 14 drawings with a mistake end as on `main`. The glass skin and the coated core beside their false resonances keep condition numbers above the
  limit, so the usual potential still can't give a wrong result there.
- **Sound bodies** (`limit_check.py CHECKOUT --sound 1e6`): all 11 are certified, on `main` 5. Largest error 1.1e-3 of the peak, condition numbers of the new ones at most 5.5e4.
- **All tests**: 67 of 67 files pass on Linux and on Windows, GHOST's own 260 tests on Windows as well. 2,329 recorded results are identical to those of `main`, none changed. `exact_cylinders.py` gives the same picture on Windows (48 bodies, none refused, none wrong).

## Known, not part of this update

Coated metal with a surface impedance and several nested layers can't use the `core` potential. Where `main` refuses such a body, it stays refused.
