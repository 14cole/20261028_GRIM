# Can a single mesh warn about an angular null?

These are retrospective tests on stored complex fields. Runtime and memory of the underlying solves are in [meridians](CALIBRATION.md) and [aircraft](PRIME_AUDIT.md). All main samples reach at least −40 dB of the independent reference peak in each case. Keep all weaker co-polar values. A flag on a sample within 1 dB counts against a rule. Quiet means no local flag for that channel, independent of global warnings. [All errors exceeding 3 dB](motion_misses.csv) include the fields tested and both grid flags.

## Geometric perturbation and directional amplitude

Let P be the smaller of one and twice the free-space wavenumber times the largest sampled distance between the input and solver meshes. On rotational grids also consider the two-way radial chord phase reported by the mesher and take the larger phase, still capped at one. A deliberately polygonal body can receive an unnecessary warning. The scattering phase of a displaced source can change by the sum of the incoming and outgoing path changes. A common translation changes phase alone. Differential changes can upset cancellation, particularly when a nearby direction has a much larger return. P is a scale for testing sensitivity, not a bound on a shape derivative or error.

Use W = 1 / [D (1 + kR)] radians where D is two for monostatic and one for fixed transmitter. R is half the input bounding box diagonal. Search along either sampled angular cut separately. Azimuth wraps. Cap the search just below 180°. For a channel with amplitude A, flag when P times the candidate scale exceeds (1 − 10^(−3/20)) A. Ignore amplitudes below −80 dB of that grid’s peak. No condition can test angular neighbors that were never requested.

* Half uses the largest amplitude H within πW. Swing uses H − A.
* Period uses the largest amplitude B within 2πW. **Change** uses B − A.
* RMS uses the root mean square across all looks of this polarization. Both uses the larger of RMS and H − A. Cut uses the channel maximum.
* For a single grid no_check provides the denominator. First means the first solve in each pair. Fine means the direct second solve. Score each field against its control.
* On the verified fine result retain [the point and angular flags](WARNINGS.md) in every row. Wider increases the change window to πW. Radian, half, swing and cut add the respective tests on the fine result, with radian using W and the local maximum. These four variants accept either field reaching the visibility cutoff. Pair adds the single-grid rule for each grid, with each using its own visibility. Mixed uses coarse swing and fine change. Coarse-change tests change on the first grid alone.

## Decision

Keep **change** as a separate advisory and pair-change alongside verification. The period maximum catches more misses in some experiments. It also flags many accurate directions with little local variation. Subtracting A gives zero for a constant magnitude, even when the inferred phase scale is large. Previous aircraft scores and the meridian data informed this decision. Do not interpret them as held-out validation. Keep the original rule and the additional geometry test visible separately. The indicator cannot validate input CAD, resolve a resonance or establish an RCS tolerance.

The paged high-band resin case was still running when this rule was chosen.

Also use [the finned assembly](CHECKED.md) with both controls. The two numerical controls can share bias.

The [oblique checks](BLIND.md) use all four polarizations. No parameter was selected from these cases.

## Meridians coarse on verified fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| angular | main | 3279 | 3042 | 1 | 376 | 192 | 53 | 0 | 2.4208 | 3.2003 |
| wider | main | 3279 | 3042 | 1 | 388 | 198 | 47 | 0 | 2.1847 | 3.2003 |
| radian | main | 3279 | 3042 | 1 | 387 | 203 | 53 | 0 | 2.4208 | 3.2003 |
| half | main | 3279 | 3042 | 1 | 519 | 329 | 47 | 0 | 2.4208 | 3.2003 |
| swing | main | 3279 | 3042 | 1 | 425 | 238 | 50 | 0 | 2.4208 | 3.2003 |
| cut | main | 3279 | 3042 | 1 | 1431 | 1223 | 29 | 0 | 1.7566 | 3.2003 |
| pair-period | main | 3279 | 3042 | 1 | 1172 | 968 | 33 | 0 | 1.7566 | 3.2003 |
| pair-change | main | 3279 | 3042 | 1 | 720 | 524 | 41 | 0 | 1.7566 | 3.2003 |
| pair-swing | main | 3279 | 3042 | 1 | 499 | 311 | 49 | 0 | 2.4208 | 3.2003 |
| mixed | main | 3279 | 3042 | 1 | 587 | 396 | 46 | 0 | 1.7566 | 3.2003 |
| coarse-change | main | 3279 | 3042 | 1 | 719 | 523 | 41 | 0 | 1.7566 | 3.2003 |
| angular | weak | 59 | 11 | 36 | 47 | 3 | 4 | 0 | 1.4384 | 8.7469 |
| wider | weak | 59 | 11 | 36 | 57 | 9 | 0 | 0 | 0.4541 | 8.7469 |
| radian | weak | 59 | 11 | 36 | 47 | 3 | 4 | 0 | 1.4384 | 8.7469 |
| half | weak | 59 | 11 | 36 | 51 | 3 | 0 | 0 | 0.8808 | 8.7469 |
| swing | weak | 59 | 11 | 36 | 51 | 3 | 0 | 0 | 0.8808 | 8.7469 |
| cut | weak | 59 | 11 | 36 | 59 | 11 | 0 | 0 | 0.0000 | 8.7469 |
| pair-period | weak | 59 | 11 | 36 | 59 | 11 | 0 | 0 | 0.0000 | 8.7469 |
| pair-change | weak | 59 | 11 | 36 | 59 | 11 | 0 | 0 | 0.0000 | 8.7469 |
| pair-swing | weak | 59 | 11 | 36 | 57 | 9 | 0 | 0 | 0.4541 | 8.7469 |
| mixed | weak | 59 | 11 | 36 | 59 | 11 | 0 | 0 | 0.0000 | 8.7469 |
| coarse-change | weak | 59 | 11 | 36 | 59 | 11 | 0 | 0 | 0.0000 | 8.7469 |

## Meridians standard on verified fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| angular | main | 3279 | 3278 | 0 | 7 | 6 | 0 | 0 | 0.9637 | 1.2443 |
| wider | main | 3279 | 3278 | 0 | 7 | 6 | 0 | 0 | 0.9637 | 1.2443 |
| radian | main | 3279 | 3278 | 0 | 7 | 6 | 0 | 0 | 0.9637 | 1.2443 |
| half | main | 3279 | 3278 | 0 | 29 | 28 | 0 | 0 | 0.8035 | 1.2443 |
| swing | main | 3279 | 3278 | 0 | 23 | 22 | 0 | 0 | 0.9637 | 1.2443 |
| cut | main | 3279 | 3278 | 0 | 565 | 564 | 0 | 0 | 0.8035 | 1.2443 |
| pair-period | main | 3279 | 3278 | 0 | 202 | 201 | 0 | 0 | 0.8035 | 1.2443 |
| pair-change | main | 3279 | 3278 | 0 | 125 | 124 | 0 | 0 | 0.8035 | 1.2443 |
| pair-swing | main | 3279 | 3278 | 0 | 55 | 54 | 0 | 0 | 0.8035 | 1.2443 |
| mixed | main | 3279 | 3278 | 0 | 67 | 66 | 0 | 0 | 0.8035 | 1.2443 |
| coarse-change | main | 3279 | 3278 | 0 | 125 | 124 | 0 | 0 | 0.8035 | 1.2443 |
| angular | weak | 59 | 30 | 1 | 1 | 0 | 28 | 0 | 2.4860 | 7.7306 |
| wider | weak | 59 | 30 | 1 | 1 | 0 | 28 | 0 | 2.4860 | 7.7306 |
| radian | weak | 59 | 30 | 1 | 2 | 0 | 27 | 0 | 2.4860 | 7.7306 |
| half | weak | 59 | 30 | 1 | 3 | 1 | 27 | 0 | 2.4860 | 7.7306 |
| swing | weak | 59 | 30 | 1 | 3 | 1 | 27 | 0 | 2.4860 | 7.7306 |
| cut | weak | 59 | 30 | 1 | 3 | 1 | 27 | 0 | 2.4860 | 7.7306 |
| pair-period | weak | 59 | 30 | 1 | 15 | 5 | 19 | 0 | 2.1358 | 7.7306 |
| pair-change | weak | 59 | 30 | 1 | 15 | 5 | 19 | 0 | 2.1358 | 7.7306 |
| pair-swing | weak | 59 | 30 | 1 | 3 | 1 | 27 | 0 | 2.4860 | 7.7306 |
| mixed | weak | 59 | 30 | 1 | 3 | 1 | 27 | 0 | 2.4860 | 7.7306 |
| coarse-change | weak | 59 | 30 | 1 | 15 | 5 | 19 | 0 | 2.1358 | 7.7306 |

## PRIME AA on verified fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| angular | main | 5740 | 5177 | 51 | 313 | 172 | 422 | 25 | 5.7625 | 8.6894 |
| wider | main | 5740 | 5177 | 51 | 314 | 172 | 421 | 24 | 5.7625 | 8.6894 |
| radian | main | 5740 | 5177 | 51 | 505 | 312 | 370 | 21 | 5.7625 | 8.6894 |
| half | main | 5740 | 5177 | 51 | 1299 | 1021 | 285 | 7 | 5.7625 | 8.6894 |
| swing | main | 5740 | 5177 | 51 | 611 | 393 | 345 | 14 | 5.7625 | 8.6894 |
| cut | main | 5740 | 5177 | 51 | 4570 | 4012 | 5 | 0 | 1.6602 | 8.6894 |
| pair-period | main | 5740 | 5177 | 51 | 3849 | 3359 | 73 | 0 | 1.9525 | 8.6894 |
| pair-change | main | 5740 | 5177 | 51 | 1685 | 1317 | 195 | 0 | 2.7742 | 8.6894 |
| pair-swing | main | 5740 | 5177 | 51 | 1056 | 780 | 287 | 5 | 5.7625 | 8.6894 |
| mixed | main | 5740 | 5177 | 51 | 1258 | 949 | 254 | 2 | 3.4918 | 8.6894 |
| coarse-change | main | 5740 | 5177 | 51 | 1685 | 1317 | 195 | 0 | 2.7742 | 8.6894 |
| angular | weak | 36 | 4 | 25 | 30 | 3 | 5 | 4 | 31.1059 | 31.1059 |
| wider | weak | 36 | 4 | 25 | 33 | 4 | 3 | 2 | 8.3401 | 31.1059 |
| radian | weak | 36 | 4 | 25 | 34 | 4 | 2 | 1 | 3.1735 | 31.1059 |
| half | weak | 36 | 4 | 25 | 35 | 4 | 1 | 0 | 1.9608 | 31.1059 |
| swing | weak | 36 | 4 | 25 | 35 | 4 | 1 | 0 | 1.9608 | 31.1059 |
| cut | weak | 36 | 4 | 25 | 36 | 4 | 0 | 0 | 0.0000 | 31.1059 |
| pair-period | weak | 36 | 4 | 25 | 36 | 4 | 0 | 0 | 0.0000 | 31.1059 |
| pair-change | weak | 36 | 4 | 25 | 36 | 4 | 0 | 0 | 0.0000 | 31.1059 |
| pair-swing | weak | 36 | 4 | 25 | 35 | 4 | 1 | 0 | 1.9608 | 31.1059 |
| mixed | weak | 36 | 4 | 25 | 36 | 4 | 0 | 0 | 0.0000 | 31.1059 |
| coarse-change | weak | 36 | 4 | 25 | 36 | 4 | 0 | 0 | 0.0000 | 31.1059 |

## PRIME AB on verified fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| angular | main | 2148 | 2099 | 2 | 209 | 182 | 22 | 1 | 4.2781 | 4.3133 |
| wider | main | 2148 | 2099 | 2 | 209 | 182 | 22 | 1 | 4.2781 | 4.3133 |
| radian | main | 2148 | 2099 | 2 | 579 | 530 | 0 | 0 | 0.9990 | 4.3133 |
| half | main | 2148 | 2099 | 2 | 973 | 924 | 0 | 0 | 0.9020 | 4.3133 |
| swing | main | 2148 | 2099 | 2 | 396 | 347 | 0 | 0 | 0.9990 | 4.3133 |
| cut | main | 2148 | 2099 | 2 | 1773 | 1724 | 0 | 0 | 0.3436 | 4.3133 |
| pair-period | main | 2148 | 2099 | 2 | 1840 | 1791 | 0 | 0 | 0.7282 | 4.3133 |
| pair-change | main | 2148 | 2099 | 2 | 828 | 779 | 0 | 0 | 0.9990 | 4.3133 |
| pair-swing | main | 2148 | 2099 | 2 | 546 | 497 | 0 | 0 | 0.9990 | 4.3133 |
| mixed | main | 2148 | 2099 | 2 | 710 | 661 | 0 | 0 | 0.9990 | 4.3133 |
| coarse-change | main | 2148 | 2099 | 2 | 828 | 779 | 0 | 0 | 0.9990 | 4.3133 |
| angular | weak | 18 | 3 | 3 | 12 | 1 | 4 | 0 | 1.8103 | 22.0154 |
| wider | weak | 18 | 3 | 3 | 15 | 1 | 1 | 0 | 1.1168 | 22.0154 |
| radian | weak | 18 | 3 | 3 | 15 | 2 | 2 | 0 | 1.8103 | 22.0154 |
| half | weak | 18 | 3 | 3 | 18 | 3 | 0 | 0 | 0.0000 | 22.0154 |
| swing | weak | 18 | 3 | 3 | 17 | 3 | 1 | 0 | 1.8103 | 22.0154 |
| cut | weak | 18 | 3 | 3 | 18 | 3 | 0 | 0 | 0.0000 | 22.0154 |
| pair-period | weak | 18 | 3 | 3 | 18 | 3 | 0 | 0 | 0.0000 | 22.0154 |
| pair-change | weak | 18 | 3 | 3 | 18 | 3 | 0 | 0 | 0.0000 | 22.0154 |
| pair-swing | weak | 18 | 3 | 3 | 18 | 3 | 0 | 0 | 0.0000 | 22.0154 |
| mixed | weak | 18 | 3 | 3 | 18 | 3 | 0 | 0 | 0.0000 | 22.0154 |
| coarse-change | weak | 18 | 3 | 3 | 18 | 3 | 0 | 0 | 0.0000 | 22.0154 |

## PRIME AA (paged) on verified fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| angular | main | 719 | 593 | 10 | 3 | 0 | 123 | 8 | 6.1706 | 6.1706 |
| wider | main | 719 | 593 | 10 | 3 | 0 | 123 | 8 | 6.1706 | 6.1706 |
| radian | main | 719 | 593 | 10 | 3 | 0 | 123 | 8 | 6.1706 | 6.1706 |
| half | main | 719 | 593 | 10 | 18 | 2 | 110 | 2 | 4.4203 | 6.1706 |
| swing | main | 719 | 593 | 10 | 10 | 0 | 116 | 3 | 4.7298 | 6.1706 |
| cut | main | 719 | 593 | 10 | 443 | 318 | 1 | 0 | 1.0210 | 6.1706 |
| pair-period | main | 719 | 593 | 10 | 91 | 44 | 79 | 0 | 2.8734 | 6.1706 |
| pair-change | main | 719 | 593 | 10 | 48 | 18 | 96 | 1 | 4.4203 | 6.1706 |
| pair-swing | main | 719 | 593 | 10 | 17 | 2 | 111 | 2 | 4.4203 | 6.1706 |
| mixed | main | 719 | 593 | 10 | 33 | 11 | 104 | 1 | 4.4203 | 6.1706 |
| coarse-change | main | 719 | 593 | 10 | 48 | 18 | 96 | 1 | 4.4203 | 6.1706 |
| angular | weak | 3 | 0 | 2 | 1 | 0 | 2 | 1 | 9.5966 | 9.5966 |
| wider | weak | 3 | 0 | 2 | 1 | 0 | 2 | 1 | 9.5966 | 9.5966 |
| radian | weak | 3 | 0 | 2 | 1 | 0 | 2 | 1 | 9.5966 | 9.5966 |
| half | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5966 |
| swing | weak | 3 | 0 | 2 | 2 | 0 | 1 | 1 | 9.5966 | 9.5966 |
| cut | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5966 |
| pair-period | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5966 |
| pair-change | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5966 |
| pair-swing | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5966 |
| mixed | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5966 |
| coarse-change | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5966 |

## Rocket original on verified fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| angular | main | 1876 | 1876 | 0 | 14 | 14 | 0 | 0 | 0.7791 | 0.7791 |
| wider | main | 1876 | 1876 | 0 | 14 | 14 | 0 | 0 | 0.7791 | 0.7791 |
| radian | main | 1876 | 1876 | 0 | 14 | 14 | 0 | 0 | 0.7791 | 0.7791 |
| half | main | 1876 | 1876 | 0 | 38 | 38 | 0 | 0 | 0.7791 | 0.7791 |
| swing | main | 1876 | 1876 | 0 | 28 | 28 | 0 | 0 | 0.7791 | 0.7791 |
| cut | main | 1876 | 1876 | 0 | 1707 | 1707 | 0 | 0 | 0.0295 | 0.7791 |
| pair-period | main | 1876 | 1876 | 0 | 164 | 164 | 0 | 0 | 0.6967 | 0.7791 |
| pair-change | main | 1876 | 1876 | 0 | 84 | 84 | 0 | 0 | 0.6967 | 0.7791 |
| pair-swing | main | 1876 | 1876 | 0 | 38 | 38 | 0 | 0 | 0.7791 | 0.7791 |
| mixed | main | 1876 | 1876 | 0 | 48 | 48 | 0 | 0 | 0.7791 | 0.7791 |
| coarse-change | main | 1876 | 1876 | 0 | 84 | 84 | 0 | 0 | 0.6967 | 0.7791 |
| angular | weak | 284 | 252 | 4 | 22 | 10 | 20 | 0 | 2.3238 | 8.6445 |
| wider | weak | 284 | 252 | 4 | 22 | 10 | 20 | 0 | 2.3238 | 8.6445 |
| radian | weak | 284 | 252 | 4 | 22 | 10 | 20 | 0 | 2.3238 | 8.6445 |
| half | weak | 284 | 252 | 4 | 36 | 22 | 18 | 0 | 2.2047 | 8.6445 |
| swing | weak | 284 | 252 | 4 | 34 | 20 | 18 | 0 | 2.2047 | 8.6445 |
| cut | weak | 284 | 252 | 4 | 284 | 252 | 0 | 0 | 0.0000 | 8.6445 |
| pair-period | weak | 284 | 252 | 4 | 70 | 54 | 16 | 0 | 2.2047 | 8.6445 |
| pair-change | weak | 284 | 252 | 4 | 52 | 36 | 16 | 0 | 2.2047 | 8.6445 |
| pair-swing | weak | 284 | 252 | 4 | 34 | 20 | 18 | 0 | 2.2047 | 8.6445 |
| mixed | weak | 284 | 252 | 4 | 40 | 24 | 16 | 0 | 2.2047 | 8.6445 |
| coarse-change | weak | 284 | 252 | 4 | 52 | 36 | 16 | 0 | 2.2047 | 8.6445 |

## Rocket tight on verified fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| angular | main | 1886 | 1886 | 0 | 14 | 14 | 0 | 0 | 0.5422 | 0.5422 |
| wider | main | 1886 | 1886 | 0 | 14 | 14 | 0 | 0 | 0.5422 | 0.5422 |
| radian | main | 1886 | 1886 | 0 | 14 | 14 | 0 | 0 | 0.5422 | 0.5422 |
| half | main | 1886 | 1886 | 0 | 38 | 38 | 0 | 0 | 0.5422 | 0.5422 |
| swing | main | 1886 | 1886 | 0 | 28 | 28 | 0 | 0 | 0.5422 | 0.5422 |
| cut | main | 1886 | 1886 | 0 | 1717 | 1717 | 0 | 0 | 0.0316 | 0.5422 |
| pair-period | main | 1886 | 1886 | 0 | 166 | 166 | 0 | 0 | 0.3602 | 0.5422 |
| pair-change | main | 1886 | 1886 | 0 | 84 | 84 | 0 | 0 | 0.4108 | 0.5422 |
| pair-swing | main | 1886 | 1886 | 0 | 38 | 38 | 0 | 0 | 0.5422 | 0.5422 |
| mixed | main | 1886 | 1886 | 0 | 48 | 48 | 0 | 0 | 0.5422 | 0.5422 |
| coarse-change | main | 1886 | 1886 | 0 | 84 | 84 | 0 | 0 | 0.4108 | 0.5422 |
| angular | weak | 274 | 268 | 0 | 22 | 20 | 4 | 0 | 1.1796 | 1.5247 |
| wider | weak | 274 | 268 | 0 | 22 | 20 | 4 | 0 | 1.1796 | 1.5247 |
| radian | weak | 274 | 268 | 0 | 22 | 20 | 4 | 0 | 1.1796 | 1.5247 |
| half | weak | 274 | 268 | 0 | 36 | 34 | 4 | 0 | 1.1796 | 1.5247 |
| swing | weak | 274 | 268 | 0 | 34 | 32 | 4 | 0 | 1.1796 | 1.5247 |
| cut | weak | 274 | 268 | 0 | 274 | 268 | 0 | 0 | 0.0000 | 1.5247 |
| pair-period | weak | 274 | 268 | 0 | 68 | 64 | 2 | 0 | 1.1796 | 1.5247 |
| pair-change | weak | 274 | 268 | 0 | 52 | 48 | 2 | 0 | 1.1796 | 1.5247 |
| pair-swing | weak | 274 | 268 | 0 | 34 | 32 | 4 | 0 | 1.1796 | 1.5247 |
| mixed | weak | 274 | 268 | 0 | 40 | 38 | 4 | 0 | 1.1796 | 1.5247 |
| coarse-change | weak | 274 | 268 | 0 | 52 | 48 | 2 | 0 | 1.1796 | 1.5247 |

## Oblique on verified fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| angular | main | 3696 | 3695 | 0 | 0 | 0 | 1 | 0 | 1.6824 | 1.6824 |
| wider | main | 3696 | 3695 | 0 | 0 | 0 | 1 | 0 | 1.6824 | 1.6824 |
| radian | main | 3696 | 3695 | 0 | 0 | 0 | 1 | 0 | 1.6824 | 1.6824 |
| half | main | 3696 | 3695 | 0 | 0 | 0 | 1 | 0 | 1.6824 | 1.6824 |
| swing | main | 3696 | 3695 | 0 | 0 | 0 | 1 | 0 | 1.6824 | 1.6824 |
| cut | main | 3696 | 3695 | 0 | 65 | 64 | 0 | 0 | 0.7588 | 1.6824 |
| pair-period | main | 3696 | 3695 | 0 | 22 | 21 | 0 | 0 | 0.7588 | 1.6824 |
| pair-change | main | 3696 | 3695 | 0 | 19 | 18 | 0 | 0 | 0.7588 | 1.6824 |
| pair-swing | main | 3696 | 3695 | 0 | 0 | 0 | 1 | 0 | 1.6824 | 1.6824 |
| mixed | main | 3696 | 3695 | 0 | 6 | 5 | 0 | 0 | 0.7588 | 1.6824 |
| coarse-change | main | 3696 | 3695 | 0 | 19 | 18 | 0 | 0 | 0.7588 | 1.6824 |
| angular | weak | 104 | 103 | 0 | 0 | 0 | 1 | 0 | 2.1333 | 2.1333 |
| wider | weak | 104 | 103 | 0 | 0 | 0 | 1 | 0 | 2.1333 | 2.1333 |
| radian | weak | 104 | 103 | 0 | 0 | 0 | 1 | 0 | 2.1333 | 2.1333 |
| half | weak | 104 | 103 | 0 | 2 | 2 | 1 | 0 | 2.1333 | 2.1333 |
| swing | weak | 104 | 103 | 0 | 2 | 2 | 1 | 0 | 2.1333 | 2.1333 |
| cut | weak | 104 | 103 | 0 | 30 | 29 | 0 | 0 | 0.3603 | 2.1333 |
| pair-period | weak | 104 | 103 | 0 | 6 | 6 | 1 | 0 | 2.1333 | 2.1333 |
| pair-change | weak | 104 | 103 | 0 | 6 | 6 | 1 | 0 | 2.1333 | 2.1333 |
| pair-swing | weak | 104 | 103 | 0 | 2 | 2 | 1 | 0 | 2.1333 | 2.1333 |
| mixed | weak | 104 | 103 | 0 | 5 | 5 | 1 | 0 | 2.1333 | 2.1333 |
| coarse-change | weak | 104 | 103 | 0 | 6 | 6 | 1 | 0 | 2.1333 | 2.1333 |

## Meridians coarse on first fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| no_check | main | 3279 | 2944 | 18 | 0 | 0 | 335 | 18 | 8.5677 | 8.5677 |
| half | main | 3279 | 2944 | 18 | 562 | 467 | 240 | 4 | 3.2786 | 8.5677 |
| swing | main | 3279 | 2944 | 18 | 182 | 137 | 290 | 9 | 4.5961 | 8.5677 |
| period | main | 3279 | 2944 | 18 | 968 | 778 | 145 | 0 | 2.7882 | 8.5677 |
| change | main | 3279 | 2944 | 18 | 454 | 336 | 217 | 1 | 4.5961 | 8.5677 |
| rms | main | 3279 | 2944 | 18 | 980 | 797 | 152 | 2 | 3.1900 | 8.5677 |
| both | main | 3279 | 2944 | 18 | 996 | 813 | 152 | 2 | 3.1900 | 8.5677 |
| cut | main | 3279 | 2944 | 18 | 1774 | 1508 | 69 | 0 | 1.9423 | 8.5677 |
| no_check | weak | 59 | 13 | 39 | 0 | 0 | 46 | 39 | 12.5554 | 12.5554 |
| half | weak | 59 | 13 | 39 | 32 | 13 | 27 | 27 | 11.4234 | 12.5554 |
| swing | weak | 59 | 13 | 39 | 30 | 11 | 27 | 27 | 11.4234 | 12.5554 |
| period | weak | 59 | 13 | 39 | 50 | 13 | 9 | 9 | 4.8437 | 12.5554 |
| change | weak | 59 | 13 | 39 | 48 | 13 | 11 | 11 | 5.1432 | 12.5554 |
| rms | weak | 59 | 13 | 39 | 59 | 13 | 0 | 0 | 0.0000 | 12.5554 |
| both | weak | 59 | 13 | 39 | 59 | 13 | 0 | 0 | 0.0000 | 12.5554 |
| cut | weak | 59 | 13 | 39 | 59 | 13 | 0 | 0 | 0.0000 | 12.5554 |

## Meridians standard on first fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| no_check | main | 3279 | 3268 | 1 | 0 | 0 | 11 | 1 | 3.4324 | 3.4324 |
| half | main | 3279 | 3268 | 1 | 96 | 91 | 6 | 0 | 1.7443 | 3.4324 |
| swing | main | 3279 | 3268 | 1 | 52 | 48 | 7 | 0 | 1.7443 | 3.4324 |
| period | main | 3279 | 3268 | 1 | 202 | 196 | 5 | 0 | 1.0693 | 3.4324 |
| change | main | 3279 | 3268 | 1 | 123 | 118 | 6 | 0 | 1.7443 | 3.4324 |
| rms | main | 3279 | 3268 | 1 | 393 | 389 | 7 | 0 | 1.7443 | 3.4324 |
| both | main | 3279 | 3268 | 1 | 403 | 399 | 7 | 0 | 1.7443 | 3.4324 |
| cut | main | 3279 | 3268 | 1 | 736 | 729 | 4 | 0 | 1.0693 | 3.4324 |
| no_check | weak | 59 | 19 | 3 | 0 | 0 | 40 | 3 | 9.1354 | 9.1354 |
| half | weak | 59 | 19 | 3 | 3 | 1 | 38 | 2 | 3.3239 | 9.1354 |
| swing | weak | 59 | 19 | 3 | 3 | 1 | 38 | 2 | 3.3239 | 9.1354 |
| period | weak | 59 | 19 | 3 | 15 | 1 | 26 | 0 | 2.5307 | 9.1354 |
| change | weak | 59 | 19 | 3 | 15 | 1 | 26 | 0 | 2.5307 | 9.1354 |
| rms | weak | 59 | 19 | 3 | 21 | 1 | 20 | 0 | 2.5307 | 9.1354 |
| both | weak | 59 | 19 | 3 | 21 | 1 | 20 | 0 | 2.5307 | 9.1354 |
| cut | weak | 59 | 19 | 3 | 36 | 3 | 7 | 0 | 2.5307 | 9.1354 |

## PRIME AA on first fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| no_check | main | 5740 | 5026 | 54 | 0 | 0 | 714 | 54 | 8.4710 | 8.4710 |
| half | main | 5740 | 5026 | 54 | 3302 | 2776 | 188 | 2 | 5.2169 | 8.4710 |
| swing | main | 5740 | 5026 | 54 | 954 | 664 | 424 | 6 | 6.0254 | 8.4710 |
| period | main | 5740 | 5026 | 54 | 3840 | 3240 | 114 | 0 | 2.6266 | 8.4710 |
| change | main | 5740 | 5026 | 54 | 1616 | 1189 | 287 | 0 | 2.9632 | 8.4710 |
| rms | main | 5740 | 5026 | 54 | 3836 | 3144 | 22 | 0 | 1.7231 | 8.4710 |
| both | main | 5740 | 5026 | 54 | 3881 | 3188 | 21 | 0 | 1.7231 | 8.4710 |
| cut | main | 5740 | 5026 | 54 | 5315 | 4601 | 0 | 0 | 0.4268 | 8.4710 |
| no_check | weak | 36 | 3 | 22 | 0 | 0 | 33 | 22 | 32.1865 | 32.1865 |
| half | weak | 36 | 3 | 22 | 36 | 3 | 0 | 0 | 0.0000 | 32.1865 |
| swing | weak | 36 | 3 | 22 | 34 | 3 | 2 | 0 | 2.3486 | 32.1865 |
| period | weak | 36 | 3 | 22 | 36 | 3 | 0 | 0 | 0.0000 | 32.1865 |
| change | weak | 36 | 3 | 22 | 36 | 3 | 0 | 0 | 0.0000 | 32.1865 |
| rms | weak | 36 | 3 | 22 | 36 | 3 | 0 | 0 | 0.0000 | 32.1865 |
| both | weak | 36 | 3 | 22 | 36 | 3 | 0 | 0 | 0.0000 | 32.1865 |
| cut | weak | 36 | 3 | 22 | 36 | 3 | 0 | 0 | 0.0000 | 32.1865 |

## PRIME AB on first fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| no_check | main | 2148 | 2018 | 10 | 0 | 0 | 130 | 10 | 10.5917 | 10.5917 |
| half | main | 2148 | 2018 | 10 | 1740 | 1612 | 2 | 0 | 1.1697 | 10.5917 |
| swing | main | 2148 | 2018 | 10 | 433 | 370 | 67 | 0 | 2.5744 | 10.5917 |
| period | main | 2148 | 2018 | 10 | 1840 | 1712 | 2 | 0 | 1.1697 | 10.5917 |
| change | main | 2148 | 2018 | 10 | 745 | 661 | 46 | 0 | 2.0386 | 10.5917 |
| rms | main | 2148 | 2018 | 10 | 1503 | 1373 | 0 | 0 | 0.5691 | 10.5917 |
| both | main | 2148 | 2018 | 10 | 1516 | 1386 | 0 | 0 | 0.5219 | 10.5917 |
| cut | main | 2148 | 2018 | 10 | 2075 | 1945 | 0 | 0 | 0.1528 | 10.5917 |
| no_check | weak | 18 | 2 | 8 | 0 | 0 | 16 | 8 | 20.7741 | 20.7741 |
| half | weak | 18 | 2 | 8 | 18 | 2 | 0 | 0 | 0.0000 | 20.7741 |
| swing | weak | 18 | 2 | 8 | 17 | 2 | 1 | 0 | 2.7143 | 20.7741 |
| period | weak | 18 | 2 | 8 | 18 | 2 | 0 | 0 | 0.0000 | 20.7741 |
| change | weak | 18 | 2 | 8 | 18 | 2 | 0 | 0 | 0.0000 | 20.7741 |
| rms | weak | 18 | 2 | 8 | 18 | 2 | 0 | 0 | 0.0000 | 20.7741 |
| both | weak | 18 | 2 | 8 | 18 | 2 | 0 | 0 | 0.0000 | 20.7741 |
| cut | weak | 18 | 2 | 8 | 18 | 2 | 0 | 0 | 0.0000 | 20.7741 |

## PRIME AA (paged) on first fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| no_check | main | 719 | 575 | 10 | 0 | 0 | 144 | 10 | 6.0433 | 6.0433 |
| half | main | 719 | 575 | 10 | 31 | 8 | 121 | 2 | 4.4553 | 6.0433 |
| swing | main | 719 | 575 | 10 | 17 | 2 | 129 | 2 | 4.4553 | 6.0433 |
| period | main | 719 | 575 | 10 | 91 | 42 | 95 | 0 | 2.9250 | 6.0433 |
| change | main | 719 | 575 | 10 | 48 | 18 | 114 | 1 | 4.4553 | 6.0433 |
| rms | main | 719 | 575 | 10 | 279 | 155 | 20 | 0 | 2.3562 | 6.0433 |
| both | main | 719 | 575 | 10 | 279 | 155 | 20 | 0 | 2.3562 | 6.0433 |
| cut | main | 719 | 575 | 10 | 540 | 396 | 0 | 0 | 0.8607 | 6.0433 |
| no_check | weak | 3 | 0 | 2 | 0 | 0 | 3 | 2 | 9.5768 | 9.5768 |
| half | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5768 |
| swing | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5768 |
| period | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5768 |
| change | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5768 |
| rms | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5768 |
| both | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5768 |
| cut | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5768 |

## Meridians coarse on fine fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| no_check | main | 3279 | 3042 | 1 | 0 | 0 | 237 | 1 | 3.2003 | 3.2003 |
| half | main | 3279 | 3042 | 1 | 222 | 188 | 203 | 0 | 2.6528 | 3.2003 |
| swing | main | 3279 | 3042 | 1 | 99 | 79 | 217 | 0 | 2.6528 | 3.2003 |
| period | main | 3279 | 3042 | 1 | 473 | 396 | 160 | 0 | 2.4013 | 3.2003 |
| change | main | 3279 | 3042 | 1 | 269 | 226 | 194 | 0 | 2.5802 | 3.2003 |
| rms | main | 3279 | 3042 | 1 | 686 | 629 | 180 | 0 | 2.6212 | 3.2003 |
| both | main | 3279 | 3042 | 1 | 707 | 649 | 179 | 0 | 2.6212 | 3.2003 |
| cut | main | 3279 | 3042 | 1 | 1302 | 1167 | 102 | 0 | 1.7566 | 3.2003 |
| no_check | weak | 59 | 11 | 36 | 0 | 0 | 48 | 36 | 8.7469 | 8.7469 |
| half | weak | 59 | 11 | 36 | 17 | 3 | 34 | 28 | 8.7469 | 8.7469 |
| swing | weak | 59 | 11 | 36 | 15 | 3 | 36 | 28 | 8.7469 | 8.7469 |
| period | weak | 59 | 11 | 36 | 42 | 11 | 17 | 17 | 5.0347 | 8.7469 |
| change | weak | 59 | 11 | 36 | 42 | 11 | 17 | 17 | 5.0347 | 8.7469 |
| rms | weak | 59 | 11 | 36 | 59 | 11 | 0 | 0 | 0.0000 | 8.7469 |
| both | weak | 59 | 11 | 36 | 59 | 11 | 0 | 0 | 0.0000 | 8.7469 |
| cut | weak | 59 | 11 | 36 | 59 | 11 | 0 | 0 | 0.0000 | 8.7469 |

## Meridians standard on fine fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| no_check | main | 3279 | 3278 | 0 | 0 | 0 | 1 | 0 | 1.2443 | 1.2443 |
| half | main | 3279 | 3278 | 0 | 26 | 25 | 0 | 0 | 0.8035 | 1.2443 |
| swing | main | 3279 | 3278 | 0 | 19 | 18 | 0 | 0 | 0.9637 | 1.2443 |
| period | main | 3279 | 3278 | 0 | 67 | 66 | 0 | 0 | 0.8035 | 1.2443 |
| change | main | 3279 | 3278 | 0 | 49 | 48 | 0 | 0 | 0.9637 | 1.2443 |
| rms | main | 3279 | 3278 | 0 | 103 | 102 | 0 | 0 | 0.8035 | 1.2443 |
| both | main | 3279 | 3278 | 0 | 108 | 107 | 0 | 0 | 0.8035 | 1.2443 |
| cut | main | 3279 | 3278 | 0 | 565 | 564 | 0 | 0 | 0.8035 | 1.2443 |
| no_check | weak | 59 | 30 | 1 | 0 | 0 | 29 | 1 | 7.7306 | 7.7306 |
| half | weak | 59 | 30 | 1 | 3 | 1 | 27 | 0 | 2.4860 | 7.7306 |
| swing | weak | 59 | 30 | 1 | 3 | 1 | 27 | 0 | 2.4860 | 7.7306 |
| period | weak | 59 | 30 | 1 | 3 | 1 | 27 | 0 | 2.4860 | 7.7306 |
| change | weak | 59 | 30 | 1 | 3 | 1 | 27 | 0 | 2.4860 | 7.7306 |
| rms | weak | 59 | 30 | 1 | 3 | 1 | 27 | 0 | 2.4860 | 7.7306 |
| both | weak | 59 | 30 | 1 | 3 | 1 | 27 | 0 | 2.4860 | 7.7306 |
| cut | weak | 59 | 30 | 1 | 3 | 1 | 27 | 0 | 2.4860 | 7.7306 |

## PRIME AA on fine fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| no_check | main | 5740 | 5177 | 51 | 0 | 0 | 563 | 51 | 8.6894 | 8.6894 |
| half | main | 5740 | 5177 | 51 | 1209 | 959 | 313 | 9 | 5.7625 | 8.6894 |
| swing | main | 5740 | 5177 | 51 | 444 | 287 | 406 | 21 | 5.7625 | 8.6894 |
| period | main | 5740 | 5177 | 51 | 1892 | 1553 | 224 | 1 | 3.0400 | 8.6894 |
| change | main | 5740 | 5177 | 51 | 912 | 664 | 315 | 8 | 4.5555 | 8.6894 |
| rms | main | 5740 | 5177 | 51 | 2516 | 2052 | 99 | 0 | 2.4427 | 8.6894 |
| both | main | 5740 | 5177 | 51 | 2535 | 2070 | 98 | 0 | 2.4427 | 8.6894 |
| cut | main | 5740 | 5177 | 51 | 4570 | 4012 | 5 | 0 | 1.6602 | 8.6894 |
| no_check | weak | 36 | 4 | 25 | 0 | 0 | 32 | 25 | 31.1059 | 31.1059 |
| half | weak | 36 | 4 | 25 | 31 | 4 | 5 | 4 | 4.6139 | 31.1059 |
| swing | weak | 36 | 4 | 25 | 30 | 4 | 6 | 5 | 4.6139 | 31.1059 |
| period | weak | 36 | 4 | 25 | 36 | 4 | 0 | 0 | 0.0000 | 31.1059 |
| change | weak | 36 | 4 | 25 | 36 | 4 | 0 | 0 | 0.0000 | 31.1059 |
| rms | weak | 36 | 4 | 25 | 36 | 4 | 0 | 0 | 0.0000 | 31.1059 |
| both | weak | 36 | 4 | 25 | 36 | 4 | 0 | 0 | 0.0000 | 31.1059 |
| cut | weak | 36 | 4 | 25 | 36 | 4 | 0 | 0 | 0.0000 | 31.1059 |

## PRIME AB on fine fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| no_check | main | 2148 | 2099 | 2 | 0 | 0 | 49 | 2 | 4.3133 | 4.3133 |
| half | main | 2148 | 2099 | 2 | 904 | 856 | 1 | 0 | 1.1630 | 4.3133 |
| swing | main | 2148 | 2099 | 2 | 264 | 218 | 3 | 0 | 1.1630 | 4.3133 |
| period | main | 2148 | 2099 | 2 | 1148 | 1099 | 0 | 0 | 0.9020 | 4.3133 |
| change | main | 2148 | 2099 | 2 | 551 | 502 | 0 | 0 | 0.9990 | 4.3133 |
| rms | main | 2148 | 2099 | 2 | 1220 | 1171 | 0 | 0 | 0.6220 | 4.3133 |
| both | main | 2148 | 2099 | 2 | 1232 | 1183 | 0 | 0 | 0.6220 | 4.3133 |
| cut | main | 2148 | 2099 | 2 | 1773 | 1724 | 0 | 0 | 0.3436 | 4.3133 |
| no_check | weak | 18 | 3 | 3 | 0 | 0 | 15 | 3 | 22.0154 | 22.0154 |
| half | weak | 18 | 3 | 3 | 17 | 3 | 1 | 0 | 1.4516 | 22.0154 |
| swing | weak | 18 | 3 | 3 | 15 | 3 | 3 | 0 | 1.8103 | 22.0154 |
| period | weak | 18 | 3 | 3 | 18 | 3 | 0 | 0 | 0.0000 | 22.0154 |
| change | weak | 18 | 3 | 3 | 18 | 3 | 0 | 0 | 0.0000 | 22.0154 |
| rms | weak | 18 | 3 | 3 | 18 | 3 | 0 | 0 | 0.0000 | 22.0154 |
| both | weak | 18 | 3 | 3 | 18 | 3 | 0 | 0 | 0.0000 | 22.0154 |
| cut | weak | 18 | 3 | 3 | 18 | 3 | 0 | 0 | 0.0000 | 22.0154 |

## PRIME AA (paged) on fine fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| no_check | main | 719 | 593 | 10 | 0 | 0 | 126 | 10 | 6.1706 | 6.1706 |
| half | main | 719 | 593 | 10 | 18 | 2 | 110 | 2 | 4.4203 | 6.1706 |
| swing | main | 719 | 593 | 10 | 10 | 0 | 116 | 3 | 4.7298 | 6.1706 |
| period | main | 719 | 593 | 10 | 48 | 18 | 96 | 1 | 4.4203 | 6.1706 |
| change | main | 719 | 593 | 10 | 33 | 11 | 104 | 1 | 4.4203 | 6.1706 |
| rms | main | 719 | 593 | 10 | 171 | 88 | 43 | 0 | 2.9449 | 6.1706 |
| both | main | 719 | 593 | 10 | 171 | 88 | 43 | 0 | 2.9449 | 6.1706 |
| cut | main | 719 | 593 | 10 | 443 | 318 | 1 | 0 | 1.0210 | 6.1706 |
| no_check | weak | 3 | 0 | 2 | 0 | 0 | 3 | 2 | 9.5966 | 9.5966 |
| half | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5966 |
| swing | weak | 3 | 0 | 2 | 2 | 0 | 1 | 1 | 9.5966 | 9.5966 |
| period | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5966 |
| change | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5966 |
| rms | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5966 |
| both | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5966 |
| cut | weak | 3 | 0 | 2 | 3 | 0 | 0 | 0 | 0.0000 | 9.5966 |

## Rocket original on fine fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| no_check | main | 1876 | 1876 | 0 | 0 | 0 | 0 | 0 | 0.7791 | 0.7791 |
| half | main | 1876 | 1876 | 0 | 24 | 24 | 0 | 0 | 0.7791 | 0.7791 |
| swing | main | 1876 | 1876 | 0 | 14 | 14 | 0 | 0 | 0.7791 | 0.7791 |
| period | main | 1876 | 1876 | 0 | 82 | 82 | 0 | 0 | 0.7761 | 0.7791 |
| change | main | 1876 | 1876 | 0 | 30 | 30 | 0 | 0 | 0.7791 | 0.7791 |
| rms | main | 1876 | 1876 | 0 | 785 | 785 | 0 | 0 | 0.3230 | 0.7791 |
| both | main | 1876 | 1876 | 0 | 793 | 793 | 0 | 0 | 0.3230 | 0.7791 |
| cut | main | 1876 | 1876 | 0 | 1707 | 1707 | 0 | 0 | 0.0295 | 0.7791 |
| no_check | weak | 284 | 252 | 4 | 0 | 0 | 32 | 4 | 8.6445 | 8.6445 |
| half | weak | 284 | 252 | 4 | 18 | 12 | 26 | 0 | 2.6170 | 8.6445 |
| swing | weak | 284 | 252 | 4 | 16 | 10 | 26 | 0 | 2.6170 | 8.6445 |
| period | weak | 284 | 252 | 4 | 32 | 20 | 20 | 0 | 2.2047 | 8.6445 |
| change | weak | 284 | 252 | 4 | 24 | 14 | 22 | 0 | 2.2645 | 8.6445 |
| rms | weak | 284 | 252 | 4 | 284 | 252 | 0 | 0 | 0.0000 | 8.6445 |
| both | weak | 284 | 252 | 4 | 284 | 252 | 0 | 0 | 0.0000 | 8.6445 |
| cut | weak | 284 | 252 | 4 | 284 | 252 | 0 | 0 | 0.0000 | 8.6445 |

## Rocket tight on fine fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| no_check | main | 1886 | 1886 | 0 | 0 | 0 | 0 | 0 | 0.5422 | 0.5422 |
| half | main | 1886 | 1886 | 0 | 24 | 24 | 0 | 0 | 0.5422 | 0.5422 |
| swing | main | 1886 | 1886 | 0 | 14 | 14 | 0 | 0 | 0.5422 | 0.5422 |
| period | main | 1886 | 1886 | 0 | 82 | 82 | 0 | 0 | 0.5185 | 0.5422 |
| change | main | 1886 | 1886 | 0 | 30 | 30 | 0 | 0 | 0.5422 | 0.5422 |
| rms | main | 1886 | 1886 | 0 | 795 | 795 | 0 | 0 | 0.1780 | 0.5422 |
| both | main | 1886 | 1886 | 0 | 803 | 803 | 0 | 0 | 0.1780 | 0.5422 |
| cut | main | 1886 | 1886 | 0 | 1717 | 1717 | 0 | 0 | 0.0316 | 0.5422 |
| no_check | weak | 274 | 268 | 0 | 0 | 0 | 6 | 0 | 1.5247 | 1.5247 |
| half | weak | 274 | 268 | 0 | 18 | 18 | 6 | 0 | 1.5247 | 1.5247 |
| swing | weak | 274 | 268 | 0 | 16 | 16 | 6 | 0 | 1.5247 | 1.5247 |
| period | weak | 274 | 268 | 0 | 32 | 30 | 4 | 0 | 1.1796 | 1.5247 |
| change | weak | 274 | 268 | 0 | 24 | 22 | 4 | 0 | 1.1796 | 1.5247 |
| rms | weak | 274 | 268 | 0 | 274 | 268 | 0 | 0 | 0.0000 | 1.5247 |
| both | weak | 274 | 268 | 0 | 274 | 268 | 0 | 0 | 0.0000 | 1.5247 |
| cut | weak | 274 | 268 | 0 | 274 | 268 | 0 | 0 | 0.0000 | 1.5247 |

## Oblique on fine fields

| Rule | Band | Samples | Within 1 dB | >3 dB | Flags | Flags ≤1 dB | Quiet >1 dB | Quiet >3 dB | Worst quiet dB | Worst dB |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| no_check | main | 3696 | 3695 | 0 | 0 | 0 | 1 | 0 | 1.6824 | 1.6824 |
| half | main | 3696 | 3695 | 0 | 0 | 0 | 1 | 0 | 1.6824 | 1.6824 |
| swing | main | 3696 | 3695 | 0 | 0 | 0 | 1 | 0 | 1.6824 | 1.6824 |
| period | main | 3696 | 3695 | 0 | 7 | 6 | 0 | 0 | 0.7588 | 1.6824 |
| change | main | 3696 | 3695 | 0 | 6 | 5 | 0 | 0 | 0.7588 | 1.6824 |
| rms | main | 3696 | 3695 | 0 | 5 | 4 | 0 | 0 | 0.7588 | 1.6824 |
| both | main | 3696 | 3695 | 0 | 5 | 4 | 0 | 0 | 0.7588 | 1.6824 |
| cut | main | 3696 | 3695 | 0 | 65 | 64 | 0 | 0 | 0.7588 | 1.6824 |
| no_check | weak | 104 | 103 | 0 | 0 | 0 | 1 | 0 | 2.1333 | 2.1333 |
| half | weak | 104 | 103 | 0 | 2 | 2 | 1 | 0 | 2.1333 | 2.1333 |
| swing | weak | 104 | 103 | 0 | 2 | 2 | 1 | 0 | 2.1333 | 2.1333 |
| period | weak | 104 | 103 | 0 | 5 | 5 | 1 | 0 | 2.1333 | 2.1333 |
| change | weak | 104 | 103 | 0 | 5 | 5 | 1 | 0 | 2.1333 | 2.1333 |
| rms | weak | 104 | 103 | 0 | 14 | 14 | 1 | 0 | 2.1333 | 2.1333 |
| both | weak | 104 | 103 | 0 | 14 | 14 | 1 | 0 | 2.1333 | 2.1333 |
| cut | weak | 104 | 103 | 0 | 30 | 29 | 0 | 0 | 0.3603 | 2.1333 |

## Reproduce

Use the raw fields from the linked comparisons. Download the Austin data using [these commands](PRIME.md).

~~~sh
python -m checks.lobe_motion_report --paged --assembly --oblique
~~~
