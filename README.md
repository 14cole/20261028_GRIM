# GHOST 2D · G2D-0038 · High-contrast mesh convergence

**Decision · Retain the current solver and every gate. Prioritize representing known curved interfaces and measuring convergence of both channels.** The large discrepancy on a sensitive asymmetric target survives a dense solve. The leading cause here is the polygonal representation of the inner material interface near a narrow physical resonance.

[Analysis and equations](PHYSICS.md) · [Reproduction](REPRODUCE.md) · [Mesh](mesh.csv) · [Frequency](band.csv) · [Parameter survey](survey.csv) · [εᵣ=800](stress.csv) · [Compression](compression.csv) · [Timing](cost.csv)

Research only, 21 December 2026. GHOST [9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST) with isolated fixture and in-memory experiments following [G2D-0037](https://github.com/14cole/20261028_GRIM/blob/99a48c74f681e7fc9ba99d8261728a10fd036d8f/README.md). No changes to main, product branches, defaults, input interpretation, forecasts or thresholds.

## What moved the answer?

The intended reference here is a **known smooth shape**. GHOST receives straight-sided approximations of it. Each VV or HH error below is the largest complex difference at any of 361 azimuths divided by the corresponding reference channel peak. The independent smooth-boundary calculation uses a separate periodic integral-equation solver checked against two cylinder series, finer reference grids, reciprocity, radiation balance and rigid motion.

For skew2 at 1.48 GHz and εᵣ=400, bisecting existing chords left about 17.2% VV error. Replacing only the inner chords with samples from the underlying curve reduced it to 4.21%. Refining only the outer curve had almost no effect. A local fit to independent frequency samples places the narrow VV response near **1479.85 MHz** with Q around 1,430. The [analysis](PHYSICS.md) describes the held-out fit, alternative explanations, and limits of the reference.

I tested two interventions separately and together. The geometry experiment offsets uniformly parameterized smooth samples along the normal to cancel the leading mean chord error. The formulation experiment reverses only the core's auxiliary double-layer coefficient. Both leave material parameters unchanged. **Do not displace user-supplied polygon vertices.** Real polygonal edges can be the design intent.

### Dense, εᵣ=400

| Treatment | Panels per boundary | VV error | HH error | Max estimated condition | Median s | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| Original P1 | 328 | 17.19% | 0.482% | 825,898 | 2.33 | 169 |
| Core sign only P1 | 328 | 17.18% | 0.682% | 44,890 | 2.33 | 169 |
| Geometry only P1 | 328 | 1.783% | 0.149% | 820,860 | 2.38 | 168 |
| Combined P1 | 328 | 0.221% | 0.132% | 44,019 | 2.44 | 169 |
| Original P1 | 656 | 4.21% | 0.133% | 1,683,615 **fail** | 6.00 | 367 |
| Combined P1 | 656 | 0.0204% | 0.0167% | 89,134 | 6.13 | 359 |
| Combined P2 | 328 | 0.0947% | 0.000388% | 147,084 | 5.49 | 370 |

At fixed 328-panel P1 size, the combined approach reduced VV error about 78-fold for **4.8% more time** with essentially unchanged RAM. Compared with the 656-panel original diagnostic it used **59% less time and 54% less peak memory** with smaller errors on both channels, narrowly so on HH. That comparison changes mesh and formulation and the large original run failed conditioning. It cannot establish a general solver speedup. On 1,312 panels the combined P1 dense result reached 2.19e−5 VV and 2.11e−5 HH in relative units.

The survey includes 11 frequency settings, four added-loss values, four further contrasts, two circle checks and a magnetic lossy lobed control. Both geometry alone and the combination reduced both errors at **22/22** settings. The sign alone reduced estimated conditioning at all 22, yet made HH worse at **22/22**. These correlated trials span three shape families. They cannot establish unrestricted applicability of the sign or the geometry rule.

### A case where the solver passes and the mesh fails

At εᵣ=800, 328-panel P1 passes the algebraic gate with HH error **50.70%** for the original and **26.94%** even with both changes. At 656 panels combined P1 still gives 3.96%. The independent 256 to 384 reference change was below 1.5e−10, and the stress comparison used 512 nodes.

With 5,248 unknowns in each dense solve, both changes active, an exploratory comparison gave the following results.

| Order and panels per boundary | VV error | HH error | Condition | Wall s | Peak MiB |
|---|---:|---:|---:|---:|---:|
| P1 × 1,312 | 3.71e−6 | 5.09e−3 | 405,628 | 22.57 | 1,044 |
| P2 × 656 | 1.91e−5 | 8.34e−6 | 631,845 | 20.33 | 1,071 |

P2 cut the worst channel error by about 267 times and wall time by 9.9% for 2.6% more RAM. VV got about five times worse. At εᵣ=400, P1 gave the smaller worst-channel error in the corresponding 2,624-unknown comparison. These are different allocations of degrees of freedom between boundary representation and basis order. Two timings per arm on the εᵣ=800 exception establish a direction to investigate. Select neither order automatically from these data.

## Compression and correction

I compared the prior weighted fit plus selective inverse correction (Wq) with a coordinated change to the column weights on every far list touching a buried minus-side density. The experiment multiplies those weights by four when the adjacent material contrast is at least eight, using permittivity for TE and permeability for TM. This [probe](scripts/pair38.py) targets the linked lists together. It leaves tolerances unchanged. No runtime selection rule was added.

* Same-geometry dense LU references and full-row checks covered 12 paired requests, 8,664 returned columns per method, including three fit seeds on each of two fixtures. Seven more controls used the modified fit. Maximum physical and equilibrated backward errors over these compressed runs were 6.02e−14 and 4.90e−13. Both fit variants still failed the condition gate on two requests. The gated results are retained as diagnostics.
* Field misses at 1e−10 fell from 298 to 288. On test24 seed 3 they fell from 16 to zero. On the two ill-conditioned 656-panel requests the counts changed from 146 to 145 and from 136 to 143. All seven additional controls cleared the field comparison. These small systems deliberately force hierarchical compression.
* At the largest combined skew2 mesh, Wq and the grouped fit differed from their matching dense field by at most 1.39e−11 and 6.16e−12 respectively. The smooth-geometry errors remained around 2e−5. More precise compression cannot close that gap.
* Four alternating timing runs per arm gave 6.45 to 6.43 s on test24 and 12.58 to 12.10 s on the combined 656-panel skew2 case. Median process peaks went from 241 to 242 MiB and 346 to 336 MiB. Keep Wq and this variation in research. This evidence is too narrow for a policy or performance claim.

## What was verified and what remains open

The [verification](scripts/tables38.py) checks all 45 timing hashes against the corresponding audit results. Seven dense fields reproduce the previous study bit for bit. Seven small [tests](scripts/check38.py) exercise geometry, order and weighting details. Diagnostic solves expose failures with strict stopping disabled. Preserve 1e−12 physical and equilibrated backward-error checks, 1e−10 same-mesh complex field comparison, 1e6 condition limit and existing resource safeguards. The smooth-reference errors measure discretization and cannot be compared directly with a same-mesh tolerance. No proposed magnitude or phase threshold was adopted.

These Linux tests stop at 5,248 GHOST unknowns. They do not establish Windows performance, automatic backend behavior on large systems, accuracy on arbitrary CAD curves, robustness at contacts and corners, or uniqueness of the changed formulation. The independent solver and the experiments were implemented by the same investigator. External mathematical verification remains pending.

1. Independently reproduce the narrow response and challenge the auxiliary sign on passive lossy or dispersive media. Check nearby frequencies, other shapes and additional internal modes before considering any sign choice.
2. Test genuine curved elements or resampling from explicit smooth source data. Compare convergence in both channels under equal cost and preserve literal line geometry. Include a case with localized curvature or a narrow gap and the εᵣ=800 adverse control.
3. Keep the current fit. Require new high-contrast cases and production-scale validation for any compression proposal. Keep desktop scheduling and existing independent work unchanged.
