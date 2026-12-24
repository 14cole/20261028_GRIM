# Coated bodies that GHOST 2-D refuses

**On `main`, a metal body coated all around with magnetic absorber gets no result as soon as it is a few wavelengths large. The refused results are right.** This is not caused by any update of this board.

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

That is the ordinary error of this mesh. It gets smaller on finer meshes, although their condition number is higher. In double precision a condition number of 1e7 costs about 1e-9.

The steps toward the corners are not the reason: without them the condition number is the same.

A round metal cylinder with a coating has an exact solution (`coated_cylinder.py`). GHOST meets it within 0.0005 dB, also where the condition number is above the limit.

## With a higher limit

The same six boxes solved as the app does, linear and automatic, with a limit of 1e9 (`coated_boxes.py --raised`): all twelve runs pass GHOST's own comparison of two meshes. Their error is at most 7e-4 of the peak, and at most
0.06 dB within 40 dB of it. Their condition numbers are 1.1e6 to 3.4e6.

## Suggestion

Raise the limit for solves in double precision, or judge the product of condition number and remaining error. The comparison of two meshes stays. The compressed and the mixed-precision solver need their own check, because a high
condition number costs them more. This changes a default of the solver, so the owner decides.
