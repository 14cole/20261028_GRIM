# G2D-0058 · Independent Cloud review

**Approve the Windows evidence for the shared sheet memory experiment.** Keep the production policy, forecasts, and existing scheduling holds unchanged. This review checks the supplied Windows records independently on Linux. It does not repeat the desktop experiment.

[Windows report](https://github.com/14cole/20261028_GRIM/blob/eda123e1c7899a544691f2e48e5054ee13545061/README.md) · [Records](https://github.com/14cole/20261028_GRIM/tree/eda123e1c7899a544691f2e48e5054ee13545061/data) · [Accounting](https://github.com/14cole/20261028_GRIM/blob/eda123e1c7899a544691f2e48e5054ee13545061/NOTES.md) · [Recomputed metrics](results/review.json)

I checked the pinned inventory and wrote a separate [CSV reader](review.py). The first post-run exception was a reporting error. On stock ramp the solver accepted 361 inputs per channel, with 282 factor columns per channel after reconstruction. Sequence 1 exited normally and has both batches and both channels. Counting the 564 factor columns as 564 requested angles would undercount coverage. The four small cases, three compressed variants, two budgets and 722 delivered columns yield 17,328 comparisons. Every reported physical, equilibrated and complex field check passed. The worst values were 3.472e−13, 3.429e−14 and 4.684e−12. Within each budget, the paired and lighter variants have identical small solution and field hashes. The paired operator and inverse-method digests agree on all matched cases.

On the 15,220-unknown cards case I paired by round and thread count before taking the median percentage change. All twelve field hashes match. The largest reported **sampled** backward error was 2.091e−13. There is no large all-row dense reference here.

| Threads | Working set | Commit | Solver | Whole process |
|---|---:|---:|---:|---:|
| 1 | −15.76% | −15.24% | −1.45% | −0.49% |
| 4 | −10.29% | −6.77% | −2.17% | −0.57% |

All six pairs used less peak memory. Only four finished faster end to end. Treat the time change as unresolved with three pairs per budget and added setup cost. The result compares two shared assembly paths on one large sheet case. It does not establish savings against independent polarization assembly, justify a memory forecast reduction, or cover the native near-panel routine.

Recompute using Python 3 with the Windows evidence root and the G2D-0055 research folder from fb92b323c4d1e93a85647a13306e75d072e941cb as the two inputs to `review.py`. Use full CSV records and Python assertions enabled. Trust is limited to the published records, their hashes and their internal consistency.
