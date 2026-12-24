# Coated bodies that GHOST 2-D refuses

> **The remedy proposed below, `balanced_estimate.diff`, is not safe.** Beside some false resonances it lets a wrong field through, 3 % of the peak off. The GHOST session found this, and I confirmed it with exact solutions. UPD-047 solves such bodies in another way: [review](../UPD-047/README.md).

**On `main`, a metal body coated all around with magnetic absorber gets no result as soon as it is a few wavelengths large. The refused results are right: the condition number itself is overestimated.** This is not caused by any
update of this board. The remedy is to correct the estimate and to keep the limit, because the limit does stop wrong results elsewhere.

GHOST refuses a run whose condition number is above 1e6: "Quality gate failed: condition_est_max=... exceeds limit 1e+06". The app has no setting for it. Condition number of a metal box of 200 x 80 mm with a coating all around
(`coated_boxes.py`, one linear mesh):

| Coating | 1 GHz | 2 GHz | 4 GHz | 8 GHz |
|---|---|---|---|---|
| Iron-filled absorber, 1 mm (eps 11-0.5j, mu 2-1.6j) | 5.3e4 | 4.9e5 | **2.2e6** | **1.2e7** |
| The same, 4 mm | 3.7e4 | 4.0e5 | **2.1e6** | **6.2e6** |
| Magnetic absorber, 1 mm (eps 9-0.4j, mu 1.8-1.6j) | 4.7e4 | 3.5e5 | **1.3e6** | **6.7e6** |
| The same, 4 mm | 2.8e4 | 3.1e5 | **1.3e6** | **4.1e6** |
| Glass, 4 mm (eps 4) | 1.4e3 | 5.7e3 | 2.8e4 | |

Bold: refused. A ferrite (eps 12-0.1j, mu 8-20j) is refused from 0.6 GHz.

## Are the refused results wrong? No

Error of the refused mesh relative to the peak, against two meshes graded by hand, one with cubic and one with quadratic elements (`coated_boxes.py --error`):

| | Condition | Error VV, HH | The two references differ by | Their condition |
|---|---|---|---|---|
| Iron-filled, 2 mm, 4 GHz | 2.3e6 | 2.9e-4, 1.8e-4 | 1e-6 | 8e6 |
| Iron-filled, 4 mm, 3 GHz | 1.2e6 | 1.3e-3, 1.1e-3 | 1e-5 | 4e6 |
| Magnetic absorber, 4 mm, 4 GHz | 1.3e6 | 1.3e-3, 1.3e-3 | 7e-6 | 4e6 |
| Ferrite, 2 mm, 0.6 GHz | 2.2e6 | 3.9e-4, 9.3e-5 | 2e-6 | 2e7 |

That is the ordinary error of this mesh. It gets smaller on finer meshes, although their condition number is higher.

The steps toward the corners are not the reason: without them the condition number is the same.

A round metal cylinder with a coating has an exact solution (`coated_cylinder.py`). GHOST meets it within 0.0005 dB, also where the condition number is above the limit.

## The reason: scaling

GHOST scales the equations before it estimates the condition number. For a partly coated body one scale per row and column was not enough: "on the 3 GHz airfoil it reported 1.5e6 against 2.8e4 for the former equation although the fields agree"
(`combined_regions.py`). There GHOST also balances the blocks of the matrix against each other. A fully coated body has the same blocks but does not get the balance. `balanced_estimate.diff` gives it to every body whose regions are all protected
against false resonances:

| Box of 200 x 80 mm unless noted | Unknowns | `main` | With the balance |
|---|---|---|---|
| Ferrite, 1 mm, 1 GHz | 1,870 | **8.0e6** | 1.0e5 |
| Ferrite, 2 mm, 0.6 GHz | 1,158 | **2.2e6** | 2.5e4 |
| Iron-filled, 3 mm, 5 GHz | 3,114 | **3.6e6** | 6.5e4 |
| Iron-filled, 2 mm, 8 GHz | 4,908 | **1.1e7** | 1.6e5 |
| Magnetic absorber, 1 mm, 6 GHz | 3,214 | **3.3e6** | 6.3e4 |
| Lossy magnetic layer (mu 5-1j), 2 mm, 5 GHz | 2,936 | 7.5e5 | 4.4e4 |
| Glass, 4 mm, 4 GHz | 964 | 2.8e4 | 5.0e3 |
| Ferrite, 1 mm, 1 GHz, box of 400 x 160 mm | 3,674 | **3.8e7** | 2.8e5 |
| Ferrite, 1 mm, 1 GHz, box of 600 x 240 mm | 5,476 | **9.8e7** | 5.6e5 |

Only the estimate changes, no field. Solved as the app does with today's limit, all eleven bodies of `limit_check.py --sound` are certified, with the same errors as without a limit (at most 1.1e-3 of the peak), also with the compressed and the
mixed-precision solver.

Together with the finer corners of UPD-032 (with both remedies from its review) all eleven are certified as well. Then the errors of the seven coated boxes are 2 to 56 times smaller than on `main`.

With the patch 20 of the 21 files with 2-D tests pass. `test_cylinder_convergence_and_condition` compares two of these numbers and wants the experimental potential to be 5 times better than the standard one. With the balance both numbers are lower
and the factor is 4.6 instead of 15, so this test needs a new factor.

With ferrite the balanced number still grows with the size of the body, so a body of about one metre at 1 GHz would reach the limit again. The experimental potential that `main` already has for lossy coatings
(`GHOST_2D_COATING_POTENTIAL=absorbing`, off unless asked for) removes the growth: 7.2e3 instead of 8.0e6 for the box of 200 mm and 1.1e4 instead of 3.8e7 for the one of 400 mm, both without the balance. It solves other equations, so making it
automatic changes a default of the solver. The owner decides about that.

## Why the limit should stay

`false_resonances.py` looks for results that are certified and wrong, in two set-ups whose equations have false resonances:

| | Condition on `main` | Error without a limit | Today's limit |
|---|---|---|---|
| Glass skin around a metal block and foam, at the resonance (1.9512 GHz) | 3.3e9 | the two meshes disagree, refused | refused |
| 3e-6 beside it | 1.3e8 | **certified, 6.9e-3 of the peak**, 180 times the usual error | refused |
| 1e-5 beside it | 3.8e7 | certified, 2.0e-3 | refused |
| 1e-4 beside it | 3.7e6 | certified, 1.9e-4 | refused |
| 1e-3 beside it | 4.1e5 | 1.3e-4, as usual | passes |
| Round core with a lossy layer, at the resonance in NUMERICAL_METHODS.md | 3.3e10 | **certified, 0.075 dB** instead of below 0.0001 dB | refused |
| 1e-5 beside it | 2.5e8 | certified, 0.001 dB | refused |

So the comparison of two meshes alone does not catch everything, and a limit of 1e9 would let the result with 180 times the usual error through. With `balanced_estimate.diff` the skin keeps its numbers, because one of its regions is not protected. The round
core reads 8.1e8 at the resonance and 5.6e6 beside it, so today's limit still stops both.

A higher limit has another effect. At low frequency GHOST compares the condition number times a factor that goes down to 1e-6. Today that allows 1e12, with a limit of 1e9 it would allow 1e15, which is beyond double precision.

Fourteen drawings with a mistake (`limit_check.py --faulty`: doubled, overlapping or touching bodies, sides too short, wrong direction, a gap of a micrometre) do not need the limit: the geometry checks refuse them, or the result is right.

A metal cavity with a narrow slit has a real resonance. There condition numbers up to 7e7 come with right results (error 6e-4 of the peak). Today's limit refuses them, but only within 0.01 % of the resonance frequency.

## Suggestion

1. Give fully coated bodies the balanced estimate, as in `balanced_estimate.diff`, and keep the limit of 1e6.
2. If very large bodies with ferrite matter, a later update can choose the `absorbing` potential automatically. It needs its own check of the errors and the owner's agreement.

The owner had agreed to a higher limit (2026-12-24). With the balance it is not needed.

## With a higher limit

Before the reason was known, the six refused boxes were solved as the app does, linear and automatic, with a limit of 1e9 (`coated_boxes.py --raised`): all twelve runs pass GHOST's own comparison of two meshes. Their error is at most 7e-4 of the
peak, and at most 0.06 dB within 40 dB of it. Their condition numbers are 1.1e6 to 3.4e6.
