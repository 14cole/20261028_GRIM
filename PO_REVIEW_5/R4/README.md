# R4 · A 1 μm height change on the submitted joint correction

**The submission moves the 1 μm jump below the nominal cutoff, by up to 21 μm on these prisms, and the exact-cutoff probe restores agreement within 3 dB with one-solid PO while leaving ten large change errors at each bounce setting.**

[Upper bounds](bounds.csv) · [All absolute levels and signed errors](levels.csv) · [All changes and signed errors](changes.csv) · [Level counts](levels_summary.csv) · [Change counts](changes_summary.csv) · [Level counts by depth](levels_depth.csv) · [Change counts by depth](changes_depth.csv)

| Case and cut | Earlier switch, one bounce | Earlier switch, automatic | Nominal cutoff, one bounce | Nominal cutoff, automatic |
|---|---|---|---|---|
| B · 1.8 GHz · 47° | [B](B_shifted_one.png) | [B](B_shifted_auto.png) | [B](B_nominal_one.png) | [B](B_nominal_auto.png) |
| D · 3.5 GHz · 27° | [D](D_shifted_one.png) | [D](D_shifted_auto.png) | [D](D_nominal_one.png) | [D](D_nominal_auto.png) |
| E · 9.725 GHz · 39° | [E](E_shifted_one.png) | [E](E_shifted_auto.png) | [E](E_nominal_one.png) | [E](E_nominal_auto.png) |

## Where the switch occurs

[The joint submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8208618256) already notes that a step exactly at the limit can count either way. Here the effect extends below that limit. This test changes the physical shape at a fixed frequency. The [separate frequency-list test](../R3) leaves the shape fixed.

The submitted [contact search](https://github.com/14cole/20261028_GRIM/blob/47475c6356cc33a910cb4a419c90cafe2df011e0/GRIM_Backend/po/calculation/joints.py#L266-L300) probes at doubling distances. When it finds coverage, it bisects the interval until the width is at most one quarter of the geometric tolerance, then takes the **upper** bound. A true step just below the cutoff can produce an upper bound just above the cutoff. At B, increasing the step from 17.656670 to 17.657670 mm moves this bound from 17.656875 to 17.683750 mm. Both actual heights are below the nominal 17.677670 mm cutoff. The solver changes the effective upper rim from 20.459 to 119 mm.

The [trace](diagnostic.py) locates the transition by integer-micrometer binary search on the rim length, without looking at field results. Its test is whether the weighted upper rim exceeds half its physical length. The [fixture](fixtures5.py) records the selected offsets for repeat runs. The trace checks both endpoints and the unfiltered contact bound returned on the vertical face. The reported step is relative to the longer of the two interpolation rungs times 0.1. Its weight differs by case.

| Case | Nominal cutoff, mm | Submitted switch offsets, μm | Bisection tolerance, μm | Upper bound below / above, mm | Rim before / after, mm |
|---|---:|---|---:|---|---|
| B | 17.677670 | −21 → −20 | 26.875 | 17.656875 / 17.683750 | 20.459 / 119 |
| D | 8.838835 | −6 → −5 | 13.009 | 8.833366 / 8.839870 | 6.435 / 71 |
| E | 3.125000 | −1 → 0 | 4.000 | 3.124000 / 3.128000 | 1.062 / 27 |

## Setup and numerical uncertainty

Codex ran the external comparison and built the full-wave reference outside GRIM. The tested PO revisions are [c7edff98](https://github.com/14cole/20261028_GRIM/tree/c7edff98ee165cc1e925faa015015b7656e497e1) and [47475c63](https://github.com/14cole/20261028_GRIM/tree/47475c6356cc33a910cb4a419c90cafe2df011e0). The independent controls are a 28-triangle single exterior on the submitted PO and the [R3 exact-cutoff probe](../R3/probe.patch) applied to scratch copies of the submitted code. The main PO test uses two closed PEC prisms with 24 triangles, flipping the right block's face diagonals. Each job uses just the tested frequency. Azimuth is 0° to 350° every 10°, from +x toward +y. Elevation rises from the waterline. Each cut has 36 VV and 36 HH samples.

Start from x intervals [−a, 0] and [0, b], y from 0 to w, and z from 0 to h on the left and to h plus the step on the right. Multiply x by a factor varying linearly from 1 to the listed scale across y. B and D repeat [Round 4 R3](../../PO_REVIEW_4/R3). E is a new control at the high end of the requested frequency band. The dimensions and frequency were fixed before looking at its fields.

| Case | a / b / w / h in mm | Scale | Full-wave triangles at nominal pair | Full-wave triangles at earlier pair |
|---|---|---:|---|---|
| B | 274 / 156 / 119 / 81 | 0.69 | 2,024 / 3,440 | 2,024 / 2,700 |
| D | 97 / 84 / 71 / 40 | 1.15 | 2,080 / 3,316 | 2,080 / 2,668 |
| E | 39 / 25 / 27 / 12 | 0.78 | 1,368 / 2,560 | 1,368 / 2,560 |

The full-wave solver uses the whole exposed surface of the stepped conductor, without internal contact faces. It uses [Codex's earlier Galerkin triangle kernels](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup/maxwell), double precision, RWG bases and dense direct solves. The electric field integral equation (EFIE) on the finer mesh is primary. The screened levels have at most 0.5 dB range across the EFIE and equal-weight combined field integral equation (CFIE) on both meshes. A screened change requires both levels to pass. The change range spans the four paired differences. This sensitivity estimate cannot rule out shared error. Absolute error is unknown. There are no measurements.

The nominal pair uses offset 0 and +1 μm. At B and D it reuses the archived reference arrays. This run checks the archived geometry, directions, frequency and PO levels against new computations. The earlier pairs and all of E have new full-wave solves. Match each height to its own reference. E shares offset 0 between its two pairs. Count that level once, giving 11 distinct heights across the three shapes, 792 levels and 432 paired changes at each bounce setting. These deliberately selected boundary cases do not estimate how often a jump occurs on arbitrary parts.

A level error is PO minus fine EFIE in dB. A change is higher step minus lower step at one look. The error of a change is PO change minus EFIE change. A miss exceeds 3 dB in magnitude. Depth is below the fine EFIE peak over azimuth at fixed case, height, frequency, elevation and polarization. Changes use the lower step's depth. Black crosses on the plots denote unscreened levels. Shading spans ±3 dB. The bottom row shows each method's change. In the level CSV the field columns are in dBsm and in the change CSV they are in dB. The suffix `_vs_union` compares each two-solid model with the submitted one-solid PO. Submitted gains and losses use c7edff98 as the baseline and probe gains and losses use 47475c63.

## Physical response at the relocated switch

In these one-bounce examples the model issue is clear even after allowing for numerical spread. The references agree on the tiny physical response, including its sign. The new high-frequency shape shows the largest PO jump within 10 dB of the reference peak.

| Case · az / el · pol | Height, mm | Fine EFIE, dBsm | 47475c63, dBsm | Signed error, dB | Depth, dB | Reference range, dB |
|---|---:|---:|---:|---:|---:|---:|
| B · 0° / 47° HH | 17.656670 | −30.80574 | −46.0662 | −15.2605 | 19.663 | 0.474 |
| B · 0° / 47° HH | 17.657670 | −30.80587 | −34.1044 | −3.2986 | 19.663 | 0.474 |
| D · 160° / 27° HH | 8.832835 | −32.92505 | −34.7187 | −1.7936 | 21.900 | 0.389 |
| D · 160° / 27° HH | 8.833835 | −32.92540 | −30.3766 | +2.5488 | 21.901 | 0.389 |
| E · 180° / 39° HH | 3.124000 | −32.56221 | −40.7189 | −8.1567 | 7.542 | 0.403 |
| E · 180° / 39° HH | 3.125000 | −32.56140 | −55.9007 | −23.3393 | 7.541 | 0.403 |

| Case | Submitted change, dB | Fine EFIE change, dB | Range of four reference changes, dB |
|---|---:|---:|---:|
| B | +11.96178 | −0.000131 | 0.000081 |
| D | +4.34202 | −0.000350 | 0.000090 |
| E | −15.18179 | +0.000806 | 0.000171 |

Across the six height pairs the largest fine EFIE response was 0.00714 dB. The maximum across all four solutions was 0.08798 dB at an unscreened weak level on D. Absolute reference spreads reached 22.45 dB on D. Keep the screen even though paired changes largely cancel these errors.

![The 9.725 GHz control at the earlier switch](E_shifted_one.png)

## What the exact-cutoff probe changes

**Decision.** Use the cutoff probe to improve contact classification and keep both 1 μm pairs in regression tests. Correcting the numerical contact decision brings back the hard transition shared by one-solid PO. Absolute accuracy still needs a separate physical treatment.

| 1 μm change errors over 3 dB, each bounce setting | Samples | c7edff98 | 47475c63 | With probe | One solid |
|---|---:|---:|---:|---:|---:|
| Earlier position | 216 | 0 | 10 | 0 | 0 |
| Nominal cutoff | 216 | 10 | 0 | 10 | 10 |

Each set of ten contains nine HH and one VV. All ten exceed 3 dB against each of the four reference changes. In the screened subset, six of 180 miss with one bounce and five of 180 with automatic bounces at the active switch. For the earlier position on E the submitted code misses 2/72 changes and the probe 0/72. At the nominal cutoff the counts reverse. The one-bounce change on E at the nominal cutoff is −15.190 dB with the probe and −14.501 dB with one solid.

The submitted two-solid PO differs from its one-solid control by over 3 dB on 18/792 levels at each bounce setting. With the added probe that drops to zero. The largest difference across both settings falls from 15.295 to 1.097 dB. The two-solid probe and the original c7edff98 levels agree to 0.000001 dB here. This applies only to these single-frequency inputs.

| Absolute level misses, [totals](levels_totals.csv) | Samples | c7edff98 | 47475c63 | With probe | One solid | Probe gains / losses vs submission |
|---|---:|---:|---:|---:|---:|---:|
| One bounce | 792 | 261 | 259 | 261 | 261 | 9 / 11 |
| Automatic | 792 | 234 | 241 | 234 | 236 | 20 / 13 |
| One, screened | 663 | 191 | 188 | 191 | 191 | 5 / 8 |
| Automatic, screened | 663 | 173 | 173 | 173 | 175 | 12 / 12 |

Among screened levels, four gains and six losses with one bounce and ten gains and ten losses with automatic bounces hold against every reference solution. At the E control alone, screened misses with the probe change from 50 to 49 of 171 with one bounce and from 47 to 43 of 171 with automatic bounces. On B one bounce they increase from 59 to 65 of 224. [Change totals](changes_totals.csv) separate the two positions. Per-polarization and depth files above give each cut.

| Depth, dB | Levels | One, submitted → probe | Auto, submitted → probe | Changes | Change misses one / auto, either method |
|---|---:|---|---|---:|---|
| 0 to <10 | 270 | 65 → 67 | 52 → 52 | 148 | 3 / 1 |
| 10 to <20 | 418 | 134 → 138 | 134 → 133 | 230 | 3 / 5 |
| 20 to <30 | 80 | 44 → 40 | 39 → 33 | 42 | 4 / 4 |
| 30 to <40 | 20 | 12 → 12 | 12 → 12 | 10 | 0 / 0 |
| 40 to <50 | 4 | 4 → 4 | 4 → 4 | 2 | 0 / 0 |

## Cost

[PO totals](cost_summary.csv) · [Old](old_cost.csv) · [Submitted](submitted_cost.csv) · [With probe](probe_cost.csv) · [One solid](union_cost.csv)

Each method used a separate Linux process for 22 cuts on a shared host, one worker, both polarizations per cut. The extra probe took 14.60 CPU seconds versus 10.77 for the submission, about 174 ms extra per cut. Peak RSS was 111.1 vs 110.8 MiB, too close to distinguish. Elapsed totals were 37.07 vs 21.46 seconds under variable host load. The PO timing includes shape construction, edge detection and the field calculation. It excludes imports, application of the temporary patch and output. The 14 new full-wave systems used 217.57 CPU seconds and 331.66 elapsed, peak RSS 1,146.8 MiB, excluding compilation, geometry creation and output.

## Repeat

Run `bash PO_REVIEW_5/R4/run.sh` from the review branch root on Linux with the project's Python environment, NumPy, SciPy, Matplotlib 3.7+, pandas, Git and g++. The script checks the baseline backend and tools, fetches pinned objects if necessary, extracts the submitted revision to scratch space and builds the external kernels in scratch space. The [contact trace](diagnostic.py), [new references](full.py) and [PO replays](replay.py) write their outputs only here. The probe changes a class in memory during its comparison. No GRIM source changes. To rebuild just the tables and figures from saved fields, use `python -B PO_REVIEW_5/R4/score.py`.

The NPZ files store complex amplitudes in meters, with azimuth increasing and polarization VV then HH. Full-wave arrays have an equation axis first (EFIE then CFIE), one elevation and two additional cross-polar components after the co-polar columns. The new full-wave filenames give case, signed offset in μm and grid index. At B and D index 3 is the additional 2,700- or 2,668-triangle grid, between indices 1 and 2 in density. The [reference log](reference_cost.csv) identifies the actual grid and points to the archived or new file. Each PO array key gives case, signed offset and bounce setting. All levels are 10 log₁₀(4π |F|²) dBsm.
