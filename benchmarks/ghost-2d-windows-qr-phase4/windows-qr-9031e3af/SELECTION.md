# Which change is ready for automatic use?

[Executive report](README.md) · [Paired outcomes](tables/population.md) · [Field counterexamples](COUNTEREXAMPLES.md) · [Cost](PERFORMANCE.md)

**I would continue the support QR review as a separate change. I would hold both a universal weighted fit and a combined automatic release.** The candidates solve different numerical problems. The available evidence does not justify a new user-facing setting.

## Assess the two decisions separately

| Decision | What succeeds | What still needs to be resolved |
|---|---|---|
| Use the exact support of the projected excitation when proposing an angular basis | The largest inactive-row error disappears on the original coating. Both improved fits pass the six P1 coatings at both budgets. Both fits avoid the 8–10 GHz HH retries on the airfoil. Full-support cases keep their numerical results. | The improvement in the retained system can expose field or equilibrated failures masked by ordinary QR. There are 17 newly failing positions with weighted fitting and 42 with tight in the matched comparisons. A passing native check does not certify all three independent criteria. |
| Use weighting to approximate the physical operator | It fixes the two full-support body pairs even though no projected row is removed. It is considerably less expensive than tight on the 5,832-unknown coating. | It can harm the field and increase coefficient work, ranks or storage. Its 1 GHz successes do not extend to all mesh densities, polynomial degrees and frequencies. Some failures are present even in a direct solve. |
| Always switch to tight when weighting appears unsafe | Tight clears the difficult skew P3 physical miss and the skew, high-contrast P1 field miss. It also passes the original higher-order P2 coating. | Tight fails some inputs that pass with weighting. It also fails some inputs where weighting fails. The two methods can fail on different angles within a single input. |

A direct retry can remove an angular error. It still solves with the same approximation of the physical operator unless the solver rebuilds. The 640-subdivision P1 coating has 21 weighted HH E violations under both direct and support paths. With the [recorded validation draw](REBUILD.md), the existing rebuild clears the physical error but leaves 25 HH E misses under ordinary QR. At 205° on the skew P3 mesh the operator term accounts for nearly all of the failed physical residual. Each needs an operator-level response.

## What an automatic fit selector could achieve here

The matched comparison covers 154 distinct requests and 111,188 columns with support QR enabled. Of these, 146 actually use reduced QR on H-matrices. The other eight use the tiled backend, pass both ways and contribute no misses. Limiting the comparison to the 146 active requests leaves all four counts below unchanged. The [inventory including repeats](tables/fit-limits.md) contains 162 trials. Its 154 active H-matrix trials include eight repeats, so this count is different from the 154 distinct requests here. It deliberately includes failures. The counts below bound what can be accomplished by choosing between these **two recorded answers**. They give no inference about how often a production request will fail.

| Selection thought experiment | Columns still over one or more limits |
|---|---:|
| Always use the recorded weighted result | 8,175 |
| Always use the recorded tight result | 5,543 |
| Know both errors, then choose the fit with fewer failed angles per request | 4,279 |
| Count the overlap of the two failure sets, position by position | 3,896 |

The final row is a diagnostic lower bound. **Never splice coefficients, fields or angular bases across operator versions.** Even that bound leaves substantial failures. Of the 154 requests, 18 fail under both fits. A selector limited to these options cannot make all requests pass. The [paired population](tables/population.md) counts a column once even if two metrics fail. Counterexamples with newly failing P or F on columns already outside E still matter.

## Next experiments for the facilitator

1. **Qualify support QR at fixed fit.** Use the [32-angle primary request](PRIMARY.md#a-short-regression-test), a full-support control, a sample with a retained tiny nonzero entry, a live rebuild and the [32-angle regressions](tables/witnesses.md). Record actual reductions, version invalidation, first and second batch errors and the final complex field. Keep the exact support test, existing path when unsuitable, cancellation checkpoints, all original checks and the final complete-batch retry. Never apply a magnitude cutoff to the support mask.
2. **Detect inaccurate operators independently of the angular residual.** Test whether a scale-aware indicator of block error can predict missed physical rows and E violations before release. Challenge it with the actual 281 × 1,125 far block on the skew input, the neighboring refinement counts on the P1 square and the magnetic controls. Include the cost of the test, false alarms, rebuilding and repeating the solve. A maximum rank or a clean random sample alone is insufficient.
3. **Measure field sensitivity.** Use the skew P1 frequency sequence and the P3 short requests where backward errors pass. Compare any proposed field estimator with independent full-angle dense outputs, including angles that only fail under one fit. A full residual alone does not bound the requested field tightly enough on these cases. Retain both the same-mesh numerical audit and [physical references](PHYSICS.md).
4. **Evaluate safe recovery and its cost on held-out requests.** Keep the current resource and cancellation safeguards. If a future policy needs to change the operator, discard the incompatible basis and re-evaluate the affected request consistently. Validate any more accurate reference path independently and account for its real peak commitment, working set, scratch and time. If the accuracy cannot be established within the existing budget, report that qualification is unresolved.

These are evaluation priorities. No selector, changed forecast, new tolerance or corrective algorithm is part of this study. The study does not choose fits from a geometry name, a material label, a symmetry or a list of known troublesome angles.
