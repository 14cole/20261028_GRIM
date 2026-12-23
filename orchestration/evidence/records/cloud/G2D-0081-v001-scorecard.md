# G2D-0081 · FMM inverse construction

**Decision.** Advance a restricted, independently reviewed prototype. Keep current production selection and all numerical gates. The strongest improvement comes from avoiding repeated iterations in difficult transmission systems. Simpler, smaller systems often finish faster with the existing dense solver. This is research evidence, with no product patch or release approval.

[Task](../../../assignments/G2D-0081-v001.json) · [Pins and comparison method](../../../FMM.md) · [Individual timings](G2D-0081-v001-timing.csv) · [All-row checks](G2D-0081-v001-full-audit.csv) · [Bistatic checks](G2D-0081-v001-bistatic.csv)

## Strongest scale check

On the 17,984-unknown dissimilar material pair at 20 GHz, scaled took 55.82 and 53.85 seconds. Fresh original FMM took 59.65 and forced main compressed took 129.37 seconds. The scaled midpoint saves 57.6% against main and 8.1% against original FMM. Median peak RSS for scaled was 2136 MiB compared with 2655 MiB on main. These fresh comparisons have one control apiece. Prefer them over differences computed from the earlier runs. The direct references are described below. This is a scaling screen, without a claim about Automatic at this size or performance on Windows.

The original compact solve took 14.96 s in the linear solve stage and 13.02 s in factorization. For scaled the corresponding medians were 8.86 and 14.60 s. Matrix product counts fell from 2,359 to 1,466. Stages may nest and should not be summed. Original FMM took 95.46 s in the earlier process and much less in the fresh run, so cross-session comparisons would overstate the incremental benefit of scaling.

## Timing by request

Fresh Linux processes, four cores, 361 azimuths including both endpoints, VV and HH. Seconds include Python startup and solver work. The one-time build is excluded. The GHOST timer is also in the CSV. Each row is a single frequency. The table uses the median where a setting was timed twice. Automatic uses a 5 GiB profile. The three exponent columns change only the compact study's inverse construction tolerance. Scaled uses the same 1e-8 as original FMM with adaptive row and column scaling inside the approximate inverse only. Memory is process peak RSS in MiB.

| Case | Unknowns | Automatic | 1e-8 | 1e-9 | 1e-10 | Scaled | MiB Auto / Scaled |
|---|---:|---:|---:|---:|---:|---:|---:|
| notch | 1744 | 4.57 | 5.95 | 5.73 | 6.38 | 6.01 | 320 / 297 |
| backed | 1657 | 4.32 | 7.77 | 7.62 | 7.34 | 8.20 | 285 / 356 |
| p3_insert | 1842 | 4.00 | 7.28 | 7.17 | 7.86 | 7.67 | 288 / 424 |
| gap | 1936 | 4.73 | 10.39 | 10.69 | 10.47 | 10.30 | 267 / 406 |
| skew400 | 2000 | 4.43 | 9.21 | 8.99 | 9.28 | 8.27 | 283 / 417 |
| pebbles | 4082 | 9.68 | 12.11 | 11.67 | 11.59 | 11.95 | 717 / 597 |
| widemagnet_7_6 | 5410 | 14.85 | 18.21 | 16.30 | 14.79 | 15.03 | 1107 / 686 |
| study_airfoil_3 | 8666 | 40.36 | 28.60 | 27.85 | 27.81 | 28.02 | 3203 / 1037 |
| wideprism_12_12 | 10350 | 33.58 | 33.26 | 25.75 | 24.28 | 22.62 | 1053 / 998 |

Raw rows use fmm, mid, precise and balanced for the four FMM options. The b1 order rotates by case. For the three largest, b2 reverses original and tighter order and adds the scaled variant. In b3 Automatic precedes scaled. For the smaller controls b2 runs scaled then Automatic. One matched pair on small controls and at most two timings per candidate at scale do not resolve small percentage differences. The s1 rows are earlier controls on this host, excluded from the current timing medians. In particular, earlier RC1 on the prism took 27.57 s and G2D-0077 on airfoil took 29.42 s. Cross-session comparisons have lower confidence.

An elapsed penalty up to 30 seconds applies to a complete request, including startup, retries and fallback. A penalty within this window still needs a benefit. No conclusion for the total penalty across a broadband request follows from these single-frequency rows. Compile and cold-machine startup, Windows commit consumption and throughput at larger sizes remain outside these comparisons.

## Choosing between the methods

- **wideprism_12_12**. Fresh Automatic took 33.58 s. Scaled took 22.74 and 22.51 s. The scaled median differs by -10.96 s (-32.6%). Peak RSS changed from 1053 to 998 MiB. Original compact FMM took 32.92 and 33.61 s and the tighter inverse took 24.06 and 24.49 s.
- **widemagnet_7_6**. Fresh Automatic took 14.85 s. Scaled took 15.45 and 14.61 s. The scaled median differs by +0.18 s (+1.2%). Peak RSS changed from 1107 to 686 MiB. Original compact FMM took 16.80 and 19.63 s and the tighter inverse took 14.70 and 14.87 s.
- **study_airfoil_3**. Fresh Automatic took 40.36 s. Scaled took 28.66 and 27.39 s. The scaled median differs by -12.34 s (-30.6%). Peak RSS changed from 3203 to 1037 MiB. Original compact FMM took 28.15 and 29.06 s and the tighter inverse took 26.92 and 28.69 s.
- **Small controls**. Scaled finished later than Automatic on 6 of 6, with differences between +1.44 and +5.57 seconds. All were inside the request budget. Prefer a faster working method when no resource or accuracy gain justifies the delay.

Fewer Krylov products do not guarantee faster assembly or faster runs. Favor an internal trial on larger transmission systems with expensive iterations. Require headroom and a tested fallback before dispatch. The small set gives no defensible universal size cutoff. Historical RC1 and P1 comparators narrow the advantage. Preserve the existing path on simple dense problems and unsupported media.

## Why iteration cost changed

For each channel, compute r as the reciprocal of the largest absolute entry of each row among exact near blocks. Compute c analogously by column after scaling those rows. In tree order R and C are positive real diagonal matrices. Build the randomized compact inverse for B = R A C, scaling the leaf LU and both forward and adjoint level products. Approximate the original inverse by C B⁻¹ R and its adjoint by R (B⁻¹)ᴴ C. No material classifier, extra angular pilots or change to the FMM expansion. The far-field and residual operators still use A. Scaling can affect inverse approximation, solve iterations and rounding. It cannot repair a wrong electromagnetic operator. Zero and nonfinite scaling data require rejection.

Total FMM product columns and GMRES counts include both channels and condition probes. Inverse storage is summed across the two factors, which need not be resident simultaneously. It is distinct from process peak.

| Case | Products original → scaled | GMRES original → scaled | Peak rank original → scaled | Inverse MiB original → scaled |
|---|---:|---:|---:|---:|
| notch | 215 → 214 | 0 → 0 | 40 → 40 | 17 → 17 |
| backed | 322 → 222 | 0 → 0 | 74 → 76 | 27 → 27 |
| p3_insert | 282 → 178 | 0 → 0 | 90 → 101 | 37 → 41 |
| gap | 338 → 220 | 0 → 0 | 146 → 151 | 43 → 45 |
| skew400 | 1697 → 592 | 0 → 0 | 95 → 106 | 39 → 44 |
| pebbles | 766 → 508 | 0 → 0 | 71 → 75 | 83 → 86 |
| widemagnet_7_6 | 2460 → 338 | 75 → 0 | 65 → 75 | 87 → 103 |
| study_airfoil_3 | 1828 → 951 | 0 → 0 | 90 → 94 | 184 → 220 |
| wideprism_12_12 | 4763 → 562 | 261 → 0 | 80 → 94 | 179 → 217 |

## Numerical and physical checks

The dense reference is a direct LU on the identical discretization with uncompressed excitations. The field discrepancy is the maximum absolute complex difference divided by the dense peak of the frequency and channel. Across 59 successful timing records including historical comparators, worst discrepancy was 9.06e-12. The 1e-6 preference is solely an engineering screen. All former 1e-10 misses are retained in the CSV. The study uses a 1e-12 backward-error check, with tighter internal iteration targets, and the production strict quality gate stays on.

Separate instrumented runs captured 11,552 columns over 16 comparisons on 11 meshes, with a fresh dense solution and matching mesh, excitation and solution hashes checked before applying the dense matrix to every column. Worst physical backward error was 4.97e-15, equilibrated 4.94e-15, complex field 9.05e-12. The residual checks use the production physical infinity norm and equilibrated one norm. The fresh dense calculation and stored timing references differed by at most 6.53e-14 of peak. The scaled skew400 case lost some field agreement despite reduced work. A same-mesh test leaves discretization error to be measured separately.

The bistatic panel covers a conductor, a magnetic body, a coated body and a pair, with 67,080 field values including 673 below −80 dB. Worst complex error there was 6.5e-14 relative to the corresponding peak. Above the cutoff the maximum differences were 3.78e-09 dB and 4.78e-09 degrees. Phase near zero has no reliable relative interpretation. The maximum energy-ratio extrema shift was 1.95e-14, with reciprocity defect up to 4.37e-07. Energy is compared to dense and may be below unity in lossy media. These are finite controls, with no general proof of accuracy.

For cyl384, series error in VV and HH was 0.000297 and 0.000336 with scaling, versus 0.000297 and 0.000336 for dense. The reference is the pinned concentric-cylinder series with 24 and 32 orders checked for agreement.

For cyl768, series error in VV and HH was 7.42e-05 and 8.45e-05 with scaling, versus 7.42e-05 and 8.45e-05 for dense. The reference is the pinned concentric-cylinder series with 24 and 32 orders checked for agreement.

The [13-direction seed-3 checks](G2D-0081-v001-few.csv) cover 12 runs over 6 shapes. Worst field difference was 1.45e-11 against the corresponding subset of the full dense reference. The number of angles and seed both change relative to the main sweep.

## Reliability and scope

The original operator tests 48 exact rows and measures the other residuals against its retained operator. This cannot certify unobserved rows. A previous post-factor injection outside the sample changed the field by about 6.46e-8 without a rejection. Any undetected corruption is a reliability issue regardless of the engineering screen. Integrity checks through release, explicit memory admission and cancellation handling are required before deployment. The study swaps a process-level assembly function. Production dispatch cannot depend on this technique. The sails sheet control raised NotImplementedError in both the intermediate and scaled arms. A separate clean Automatic request used dense LU in 16.62 s with 896 MiB RSS. This tests an available alternative, without claiming automatic recovery inside the study. Route unsupported cases to the established solver before starting expensive work.

The isolated algebra harness compared 56 forward or adjoint products and 28 external adjoint identities for nonsymmetric complex operators spanning up to 12 decades of scaling on each side. Maximum discrepancies were 6.09e-16 and 1.10e-16. All three invalid datasets were refused. No stored operand was modified.

Host was Linux x86-64, Xeon Platinum 8573C, four CPU quota, 16 GiB cgroup, Python 3.13.5, NumPy 2.4.6 and SciPy 1.17.1. Same-host historical controls were collected earlier. RAM available to the run was lower than the cgroup maximum. Timed jobs were serialized. Concurrent physical checks are excluded from performance comparisons. No scaling forecast or default changes are justified. The next decision requires independent review, native desktop timing, material coverage, a safe unsupported path and broad multi-frequency evidence.

## Interpreting the numerical screen

As a stricter cross-check, the [pointwise table](G2D-0081-v001-pointwise.csv) uses each angle's own nonzero dense amplitude. Worst across the tabulated monostatic comparisons was 3.94e-10 on pebbles VV at 226 degrees. There were 0 misses above 1e-6 and 0 exact zeros excluded. This check uses the same sweeps more than once, so counts are not independent trials. Phase is not scored against a zero field. Bistatic null neighborhoods use the absolute criterion relative to peak. The numerical agreement budget cannot serve as a mesh accuracy guarantee.

## Large dissimilar pair

The extra 20 GHz test_duet_20 check used 17,984 unknowns, a magnetic lossy body and a different lossy dielectric. It compares the previously saved original compact study and forced main compressed run to a fresh, separately assembled direct LU for each channel. The destructive LU factors one channel at a time. The scaled overlay is tested separately. Automatic was not timed on this case. The direct oracle uses matching mesh hashes and the same coefficient and projection laws. It does not measure continuum error or provide a full residual audit.

- VV worst discrepancy of original FMM vs dense was 1.724e-11, main compressed vs dense was 8.161e-10. A seven-direction triangular re-solve on the same LU shifted by at most 1.27e-15.
- HH worst discrepancy of original FMM vs dense was 1.097e-11, main compressed vs dense was 6.01e-10. A seven-direction triangular re-solve on the same LU shifted by at most 2.4e-15.

The two compressed requests previously took 94.21 s for original FMM versus 152.27 s for main in the same Linux environment, one pair, excluding interpreter startup. The direct reference is an independent accuracy instrument. Its elapsed time is not a comparable solver benchmark.

## Short requests

Each of these runs used 13 directions. Timings are single observations with the scaled arm first and a different inverse seed from the main panel. They cannot establish a general crossover.

| Case | Original FMM seconds | Scaled seconds | Largest field error of either |
|---|---:|---:|---:|
| backed | 6.04 | 5.77 | 2.08e-14 |
| gap | 8.68 | 8.33 | 1.32e-13 |
| p2_notch | 4.52 | 4.95 | 9.71e-15 |
| skew400 | 6.56 | 6.70 | 1.45e-11 |
| wideprism_12_12 | 20.26 | 17.95 | 5.71e-14 |
| xfer_loss | 5.70 | 5.99 | 1.25e-12 |

### Large comparison by channel

[Raw table](G2D-0081-v001-duet.csv). Each request returns both channels, so its time appears on both rows. The first main and fmm pair (s1) is historical. Current-host order was scaled, original FMM, forced main compressed, scaled. One fresh control run per method cannot resolve small differences.

| Method | Channel | Seconds | Peak MiB | Relative to peak | Pointwise max | Above 1e-10 of peak | Above 1e-6 of peak |
|---|---|---:|---:|---:|---:|---:|---:|
| main earlier | VV | 153.53 | 2688 | 8.16e-10 | 1.01e-08 | 144 | 0 |
| fmm earlier | VV | 95.46 | 2130 | 1.72e-11 | 3.35e-10 | 0 | 0 |
| balanced current | VV | 55.82 | 2139 | 2.24e-11 | 3.42e-10 | 0 | 0 |
| fmm current | VV | 59.65 | 2094 | 1.72e-11 | 3.35e-10 | 0 | 0 |
| main current | VV | 129.37 | 2655 | 8.16e-10 | 1.01e-08 | 144 | 0 |
| balanced repeat | VV | 53.85 | 2133 | 2.24e-11 | 3.42e-10 | 0 | 0 |
| main earlier | HH | 153.53 | 2688 | 6.01e-10 | 3.91e-09 | 65 | 0 |
| fmm earlier | HH | 95.46 | 2130 | 1.1e-11 | 1.52e-10 | 0 | 0 |
| balanced current | HH | 55.82 | 2139 | 1.12e-11 | 1.53e-10 | 0 | 0 |
| fmm current | HH | 59.65 | 2094 | 1.1e-11 | 1.52e-10 | 0 | 0 |
| main current | HH | 129.37 | 2655 | 6.01e-10 | 3.91e-09 | 65 | 0 |
| balanced repeat | HH | 53.85 | 2133 | 1.12e-11 | 1.53e-10 | 0 | 0 |
