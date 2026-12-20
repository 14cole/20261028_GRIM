# G2D-0016 · Is the condition estimate safe near a hard cutoff?

**Keep the current production path under review.** A second, wider estimate is worth independent testing. No block estimator here is an upper bound.

[Comparisons](condition.csv) · [64 probe sequences per borderline system](streams.csv) · [Retrospective policies](policy.csv) · [Code](src/condition.py) · [Probe variation](src/reseed.py)

## Decision-changing observations

This audit used 13 mesh and frequency combinations and two polarizations, 26 dense systems in total. Each reference uses all columns of the inverse of the same equilibrated system in double precision. On the 0.85 GHz petal sweep the full VV condition increased across the threshold. The standard estimate went back below the threshold on the last three meshes. This explains why the original material survey over-counted eligible geometries.

| Panels per loop | Standard estimate | Full scaled condition | Consequence |
|---:|---:|---:|---|
| 688 | 849,547 | 901,104 | Below cutoff |
| 704 | 923,088 | 923,088 | Below cutoff |
| 736 | 967,097 | 967,097 | Below cutoff |
| 752 | 989,114 | 989,114 | Below cutoff |
| 760 | 1,000,133 | 1,000,133 | Above cutoff |
| 768 | 953,344 | 1,011,132 | Missed crossing |
| 784 | 974,117 | 1,033,151 | Missed crossing |
| 800 | 994,908 | 1,055,184 | Missed crossing |

On the eccentric 2,208-panel system used for G2D-0015 the maximum estimate was 769,122 and the full condition was 883,024. Both are below 1,000,000. The HH channel itself had condition about 207,020. The observed HH field failures therefore remain relevant.

## Probe effort and accuracy

Block widths change only the diagnostic in this study. Timings are CPU seconds over all 26 inverse-norm estimates, measured with the underlying LU already available. Each alternative ran once per system, in fixed order. The timing sums omit assembly, factorization, process cost and other parts of production diagnostics. The full reference took 249 CPU seconds for the inverse-column sweeps. Timings vary with case mix and host load.

| Probe width | Underestimated by over 10⁻⁸ relative | Worst underestimate | Missed crossings | Probe CPU sum |
|---:|---:|---:|---:|---:|
| 2 (standard) | 11/26 | 20.62% | 3 | 4.78 s |
| 4 | 2/26 | 25.59% | 0 | 4.23 s |
| 8 | 1/26 | 1.12% | 0 | 4.42 s |
| 16 | 2/26 | 1.12% | 0 | 5.57 s |

On the 768- and 800-panel VV matrices, 64 probe streams each gave **49, 15, 0 and 0** missed crossings at widths 2, 4, 8 and 16. These are repeated directions on two selected systems. They are not independent estimates of a population failure rate. The stream sweep applies an explicitly stored scaled inverse and its adjoint to speed up the diagnostic. For stream zero the four estimates agree with the corresponding LU-backed run within 10⁻⁸ relative. The solver uses a fixed stream. Varying it is an adversarial test.

A retrospective recheck with eight vectors when the standard estimate was in [900,000, 1,000,000] called the second probe on six of 26 systems. Taking the larger estimate caught all three missed crossings and cost a modeled 5.27 CPU seconds total for the estimates. A 960,000 lower bound missed one crossing. This sample does not justify adopting any cutoff. In particular, an estimate below 900,000 offers no proof that the true condition lies below one million. Wider probes need not give a larger estimate. The four-vector and sixteen-vector counterexamples in the table make that distinction important.

## Scope of the reference

For the solver's row and column divisors r and c, B = diag(1/r) A diag(1/c). The audit applies B⁻¹ = diag(c) A⁻¹ diag(r) to blocks of 128 coordinate vectors, takes the largest absolute column sum and multiplies by the solver's scaled matrix norm. The residual of the maximizing inverse column in the scaled system was below 9 × 10⁻¹¹ in 1-norm on every system. This is a full numerical evaluation with the solver's own LU and scaling, not an exact-arithmetic proof or an independent solver. The estimates were extra measurements. The caller received its original condition estimate and solver fields.

Next test a monotone recheck on unfamiliar geometries, dispersive materials, compressed and tiled solve operators and multiple BLAS implementations. Audit both new refusals and missed crossings. Test time, peak workspace and accounting under a constrained budget before any implementation proposal.
