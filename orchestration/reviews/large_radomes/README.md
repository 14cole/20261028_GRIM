# GHOST 2-D refuses large radomes although their results are right

Found on 2026-12-24 while reviewing the FMM study. It concerns `main` as it is, and no update caused it.

**A radome with metal inside gets no result from about 1 m at 10 GHz on.** GHOST refuses it with "condition_est_max exceeds limit 1e+06", after several minutes of computing. The results are right: against the exact series the error is about a hundredth of a percent.

`round_radomes.py CHECKOUT 6,12,24,36 metal` solves round radomes with a metal cylinder inside as the app does, but with the limit lifted, and compares the complex field with Mie's series (40 digits):

| Diameter at 10 GHz | Wall | Condition number | In the app | Largest error |
|---|---|---|---|---|
| 0.18 m | 8.4 mm, eps 3.2-0.03j | 5.1e4 | accepted | 4.8e-3 |
| 0.36 m | the same | 1.3e5 | accepted | 7.9e-4 |
| 0.72 m | the same | 4.9e5 | accepted | 1.6e-4 |
| 1.08 m | the same | 9.3e5 | accepted | 6.3e-5 |
| 0.18 m | 1.5 mm, eps 4.4-0.07j | 2.0e5 | accepted | 6.1e-3 |
| 0.72 m | the same | 9.3e5 | accepted | 4.7e-4 |
| 1.08 m | the same | 2.0e6 | **refused** | **1.3e-4** |

The number grows with the size of the body, while the error falls. So the limit says nothing about the accuracy of these bodies. The same happens with a flat metal plate inside (wall 6 mm, eps 3.2-0.03j): accepted at 0.72 m, refused at 1.0, 1.1 and 1.4 m.

I offer no remedy. The one that I proposed for [coated bodies](../coated_bodies/README.md) let a wrong result through, so raising or correcting the limit needs the same care here: bodies with a real or a false resonance and drawings with mistakes have to stay refused. A changed limit is the owner's decision.
