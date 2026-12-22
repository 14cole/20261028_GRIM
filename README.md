# G2D-0059 · Faster near-panel integration in GHOST 2D

**Research decision — retain the method for review, hold production integration.** The combined change cut median end-to-end time by **14.65% in Automatic** and **12.73% with forced compression** on the eight-family panel. Peak RAM was essentially flat. One new two-body control gained an HH field miss at the original comparison threshold. The new streaming calculation alone kept the original count on that test. The earlier shared-endpoint method reproduced the increase.

[Results by case](results/cases.csv) · [Dense audits](results/audits.csv) · [Two-body diagnosis](results/pebbles.json) · [Math](METHOD.md) · [Repeat and verify](REPRODUCE.md)

## What changed

The new C routine integrates the Green function and its normal derivative for eligible, separated near panels. It accumulates the basis integrals while traversing the same 16 × 16 Gauss nodes. This avoids full temporary grids. The earlier endpoint method handles a different class of pairs that share a vertex. The method uses the existing mesh and linear P1 basis. The research driver installs these functions in an isolated process with no product edits. There is no per-geometry selection or new user setting.

| Arm | Implementation |
|---|---|
| Stock | [Main 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST) |
| Radial | [G2D-0051 endpoint method](https://github.com/14cole/20261028_GRIM/tree/70192d4c196c2fefe194e7c378101eab000f526c) |
| Stream | [G2D-0059 freeze](https://github.com/14cole/20261028_GRIM/tree/3a45f9cccbb0ef0af99306af374fac946299fb44) on stock |
| Joint | Radial and stream, with stock fitting, reconstruction and solver controls |

## Timed comparisons

One Linux x86-64 host with four CPU lanes. Each fresh process used a single pinned CPU and one BLAS thread. Each case covered one frequency, all 361 integer azimuths including both endpoints, VV and HH, with 256 and 105 column batches. Automatic selected dense LU on all 16 primary cases. Forced compression used the hierarchical factor throughout the timed comparisons. Full time includes startup, imports and return. The separate numerical audits captured solution vectors and formed dense matrix products outside the timed runs.

| Cases | Comparison | Wall time change | Assembly change | Peak RSS change | Faster pairs |
|---|---|---:|---:|---:|---:|
| 16 primary, Automatic | Stock → joint | −14.65% | −35.55% | −0.02% | 48/48 |
| 16 primary, compressed | Stock → joint | −12.73% | −23.20% | −0.08% | 47/48 |
| 4 warped, compressed | Stock → joint | −11.57% | −19.31% | −0.21% | 12/12 |
| Same 4 | Stock → radial | −7.60% | −16.58% | +0.00% | 11/12 |
| Same 4 | Stock → stream | −2.94% | −6.48% | −0.10% | 11/12 |
| Same 4 | Radial → joint | −4.08% | −4.28% | −0.10% | 12/12 |
| 3 new larger controls, compressed | Stock → joint | −10.78% | −17.52% | −0.09% | 9/9 |

The last row includes the field exception. The incremental estimate for streaming comes from four warped cases. The four comparisons reuse the same quartets. Percentage changes are paired within a round, then median over three rounds, then within each family, then across families. Each additional geometry gets its own weight in the smaller sets. Summing all 48 process times per primary path gives 301.40 → 255.35 s Automatic and 431.56 → 370.88 s compressed. These sums include overlapping processes. They measure cumulative process wall time, distinct from the elapsed time of a scheduled sweep. Assembly is the operator stage for dense and the H-matrix assembly stage for compressed. Median factorization changes were +0.47% and −0.01%. The maximum rank, retained operator bytes, coefficient requests and solved RHS counts matched in every timed stock/joint compressed pair. No measured RAM benefit is claimed.

| Primary family | Members | Automatic wall | Compressed wall |
|---|---|---:|---:|
| PEC | Notch, fin | −13.3% | −12.5% |
| Impedance | Shield, lip | −13.9% | −12.3% |
| Open sheets | Taper, separate strips | −12.9% | −12.9% |
| Dielectric | Prism, magnetic corner | −19.0% | −15.4% |
| Coatings | Airfoil, IBC-backed body | −15.4% | −10.5% |
| Nested media | Offset core, insert | −16.5% | −11.9% |
| Multiple bodies | Narrow gap, three islands | −19.0% | −13.1% |
| Sheet and dielectric | Attached bridge, loose sheet | −13.4% | −20.4% |

The primary range was 1,331–2,127 unknowns. Removing the airfoil alone left −14.70% and −12.73%. Leaving out any entire family gave reductions of 13.87–15.43% and 12.53–12.93%. The four warped profiles had 1,589–2,500 unknowns. Three [additional outlines](scale.py) were defined after the [freeze](scope.txt) and timed without retuning. The PEC talon at 12.7 GHz saved 10.16%, the two lossy bodies at 6.35 GHz saved 10.78% and the dielectric with two impedance cards at 6.8 GHz saved 13.18% (4,082–4,172 unknowns).

[Paired data](results/pairs.csv) · [Families](results/families.csv) · [Sensitivity](results/sensitivity.csv) · [Stage totals](results/totals.csv) · [Per process](results/timed.csv)

**Measurement correction.** Two supplemental launchers briefly used occupied CPU lanes. I replaced six whole pairs and three whole quartets in their original order and retained the [24 excluded measurements](results/excluded.json). The [incident record](integrity.txt) specifies the time intervals and affected groups. The corrected harness respects an existing single-core placement. All 258 included timing runs reproduced their corresponding audited field digests byte for byte. The comparison between different methods uses numerical metrics. Timing uncertainty remains for small differences on a shared host.

## Accuracy and physics

For each monostatic run, compare all 722 columns against the original dense LU on the identical mesh with direct angular solves. Check every row against the original dense matrix, both physical and equilibrated. Limits remain 1e−12 for both and 1e−10 of the per-polarization peak for the complex field. Product quality checks stayed enabled. The dense solution tests the numerical implementation on that mesh. The series and refinement checks separately probe physical error.

* The 16 × 722 primary columns passed in each path and arm. Worst joint compressed errors were 3.11e−13 physical, 7.10e−13 equilibrated, 2.00e−11 field. Automatic reached 2.45e−13 field. All four transfer shapes passed in all four arms. Four additional four-thread compressed checks (notch, magnetic corner, nested insert, loose sheet) passed in both arms.
* [Kernel tests](results/kernel.json) included 1,536 directed pairs over real and complex wavenumbers, three length scales, two normal conventions and single-layer and double-layer masks. Worst block-relative difference against SciPy Hankel quadrature at orders 16 and 36 was 8.81e−15. Range, missing-library and inactive-path tests passed. The [stock](results/stock.txt) and [joint](results/joint.txt) suites passed 188/188 each. P2 offset and P3 fin controls bypassed both methods and matched all solution and field digests.
* The [two-interface cylinder](results/series.json) used radii 0.10 and 0.045 m, shell permittivity 3.4−0.08i and core permittivity 100 at 1 GHz. Relative field error against the modal series decreased from 1.329e−3 to 3.362e−4 to 8.455e−5 at 192, 384 and 768 sides for both paths. The observed near-fourfold reduction per doubling is a geometry and discretization result. This test also includes a separate contrast-400 control.
* [Bistatic checks](results/bistatic.json) covered 24 incidences × 360 receivers × two polarizations in each of the eight families. Peak-normalized joint versus stock difference was at most 2.48e−14. Reciprocity defects changed by at most 8.21e−15 with a pre-existing maximum of 2.54e−4. Integrated scattered power divided by extinction stayed positive and below 1.000002.
* [Deep-null checks](near_null.py) on metal, magnetic, separated and coated bodies used 15,176 complex samples per arm and path, including 603 below −80 dB. Above the cutoff, worst discrepancies were 1.16e−7 dB and 2.13e−6 degrees. Below it, maximum absolute discrepancy divided by the corresponding cut peak was 3.76e−12. These observations use the exploratory 0.00001 dB and 0.00001 degree budget. No replacement of the complex-field check is proposed.

## New field exception on two lossy bodies

The pebbles case combines a lossy dielectric and a lossy magnetic polygon at 6.35 GHz with 4,082 unknowns. The estimated condition number was 1.56e5. Stock compressed results already exceeded the 1e−10 target at 242°, 243° and 244° HH. Joint added 241° HH. The joint all-row errors passed at 1.16e−13 physical and 9.78e−14 equilibrated. The magnitude and phase differences remained small at 5.85e−8 dB and 5.97e−7 degrees. They do not waive the field comparison.

| Fixed original seed | 241° HH, relative to channel peak | Maximum field error | Misses / 722 |
|---|---:|---:|---:|
| Stock | 9.93535e−11 | 1.33927e−10 | 3 |
| Stream only | 9.94241e−11 | 1.33976e−10 | 3 |
| Radial only | 1.00748e−10 | 1.35027e−10 | 4 |
| Joint | 1.00682e−10 | 1.34930e−10 | 4 |
| Stock, angular compression off | 9.93356e−11 | 1.33925e−10 | 3 |
| Joint, angular compression off | 1.00665e−10 | 1.34921e−10 | 4 |
| Weighted stock | 1.31074e−11 | 3.86888e−11 | 0 |
| Weighted joint | 1.45350e−11 | 3.99064e−11 | 0 |
| Dense joint, direct angles | 1.03853e−12 | 2.17755e−12 | 0 |

The joint change moves the compressed result by ≤1.63e−12 of the stock peak. Relative to its own dense implementation the joint compressed result still reaches 1.34e−10. At this seed the endpoint calculation accounts for the additional crossing. Turning off angular reconstruction raised solved columns from 242 to 722 without changing the counts. Weighting changes the existing larger discrepancy. This isolates sensitivity to compression and the small assembly perturbation without proving which far blocks dominate. [Full per-arm data](results/pebbles.json) use zero-based angle and channel indices, with 1 denoting HH.

I repeated six arms at [two additional seed settings](results/seed-check.json), changing the fit seed and validation draws together. At offsets 2 and 4, stock reached 7.95e−11 and 9.29e−11, joint reached 8.00e−11 and 9.35e−11. All 12 runs passed. Joint moved the compressed fields by 1.62–1.63e−12 across all three settings. The baseline error varies much more. Weighted joint stayed below 4.00e−11 at all three settings. This is a diagnostic on a deliberately selected problem with a pre-existing weakness. No timing gain or universal fit decision follows from it.

## High-contrast controls

Stock and joint under ordinary forced compression each had **3,328 equilibrated misses** and **1,243 field misses** in 11 control runs (7,942 columns per arm). The sets can overlap. Both passed the physical residual check. The maximum equilibrated error was 6.06e−10 and the maximum field error was 7.18e−9. No control changed its count in either metric. The most difficult controls include contrast-100 and contrast-400 material interfaces. These are real limitations even when the product gate passes. Ten available automatic controls selected dense LU and passed. The 6,000-unknown skew control was tested only in compressed mode against dense direct.

A separate interaction check used the [G2D-0057 stronger nested row fit](https://github.com/14cole/20261028_GRIM/tree/620f3cb246b2b06493cd8f85acaba575be9761c0) with the combined assembly on seven controls, including three draws on contrast100. Both the previously recorded fit and the new joint variant passed 6,498/6,498 columns on matching scenes, meshes, dense reference digests and RHS batches. The joint variant reached 2.45e−14 physical, 5.42e−13 equilibrated and 7.12e−11 field. This subset omits the skew control. These [nine audits](results/guarded.json) were separate from the timing experiment and provide no end-to-end speed claim for a combined fit.

## Recommended next tests

1. Keep streaming separable from the endpoint change. Have an independent reviewer check the normal signs and guard boundaries, reproduce the two-body result with the original seeds and use additional high-contrast shapes. Preserve all tolerances.
2. Benchmark the incremental effect at 10k–30k unknowns in Windows and Linux sweeps on multiple asymmetric families. Check CPU throughput and workspace under concurrent frequencies. The larger far-field and factorization costs could dilute the observed savings.
3. Require an independent review of the solver integration, native ABI, compiler behavior, resource forecasts and recovery before any production decision. No default, production file, shipped library or backend choice changes here.

**Limits.** One host, three rounds per timed comparison, four concurrent single-core lanes in much of the campaign. Four-thread evidence covers correctness only. Different fit seeds were tested on selected controls. No Windows, macOS or GPU execution, production integration, new capacity guarantees, or broad high-order speed claim. Discretization and material-model uncertainty remain separate from assembly and linear algebra. No time or memory improvement is projected to arbitrary problem sizes.

[Compact records](results/observations.json) · [Timing correction](integrity.txt) · [File inventory](SHA256SUMS) · [Reproduction](REPRODUCE.md)
