# Where GRIM’s PO can be trusted at 6 and 10 GHz

**At 6 GHz on bare metal, no direction bin qualified for single looks.** For strong returns the [predicted level](#using-the-level-grim-displays) worked better. Only the 6 GHz bare rows have a fifth-vehicle test. Those rows are provisional while three [reference solutions](#reference-quality-and-omissions) await refinement.

Each cell reads from nose to tail in six azimuth bands **0–30, 30–60, 60–90, 90–120, 120–150, 150–180°**. P = PO, G = PO with GHOST’s round body. **S** = single look. **5, 10, 30** = shortest passing power average in degrees. **·** = neither. **!** = failed on seven fins. Passing means at least 90% within ±3 dB for reference levels ≥ −40 dBsm.

| GHz, skin | Method | Pol | El 0° | El 10° | El 20° | El 30° |
|---|---|---|---|---|---|---|
| 6 bare | P | VV | `· · 5 5 · 5` | `· · 5 30 · 30` | `· · · · · ·` | `· 30 10 30 · ·` |
| 6 bare | P | HH | `· · · · · ·` | `· · 30 · · ·` | `· · 10 30 · ·` | `· · 30 10 · ·` |
| 6 bare | G | VV | `· · 10 5 · 5` | `· · 5 30 · 30` | `· · · · · ·` | `· 30 10 30 · ·` |
| 6 bare | G | HH | `· · · · · ·` | `· · 30 · · ·` | `· · 5! 30 · ·` | `· · 30 10 · ·` |
| 6 coated | P | VV | `S 5 S 5 · 5` | `S S 5 5 5 5` | `S S 5 30 5 10` | `30 10 5 30 · ·` |
| 6 coated | P | HH | `S S S 10 5 5` | `S S S 5 5 5` | `30 S 5 30 5 5` | `S S 5 30 30 5` |
| 6 coated | G | VV | `S 5 S 5 · 5` | `S S 5 10 5 5` | `S 5 S 30 5 10` | `30 5 5 30 · ·` |
| 6 coated | G | HH | `S S S 5 5 5` | `S S S 10 10 5` | `10 S 5 30 5 5` | `S 5 5 30 10 5` |
| 10 bare | P | VV | `30 30 S 5 30 30` | `30 5 5 5 30 10` | `30 · 10 30 30 30` | `· · · 10 · ·` |
| 10 bare | P | HH | `· 30 S 5 · 5` | `· 30 5 30 · ·` | `· 5 5 30 30 30` | `30 · · 30 · 30` |
| 10 bare | G | VV | `30 30 S 5 10 30` | `· 10 5 5 30 10` | `10 · 10 30 30 ·` | `· 30 30 10 · ·` |
| 10 bare | G | HH | `· 30 S 5 · 5` | `· 10 5 30 · ·` | `· 10 5 30 10 ·` | `30 · · 30 · 30` |

The **5!** at 20° elevation and 60–90° azimuth gave 26/30 on seven fins. The 10° average gave 28/30. The coated 6 GHz and bare 10 GHz rows describe only the rocket and canards. **10 GHz coated is unscored.** [Exact counts and errors](scores.csv) · [Decisions and exceptions](verdicts.csv) · [Test on other vehicles](transfer.csv)

## Five vehicles at 6 GHz, bare metal, elevation 0°

Each plot shows VV and HH, then the estimate minus full wave. Gaps in the error trace are below the reference floor. Triangles at the frame mark errors beyond ±25 dB. The orange trace can lie under the teal one.

![Finned rocket. The nose-on error falls sharply with the round body.](codex.png)

![Four canards. The largest HH differences cluster aft of broadside.](canards.png)

![Straight wings and a tail. HH falls well below the reference in the rear quarter.](cruise.png)

![Mid wings and tail fins. Large errors on both sides of the broadside peak.](cruciform.png)

![Seven fins, held out. The two estimates often overlap, including at some deep misses.](seven.png)

## Part 1 · Seven changes on main

[Reproduction script](probes.py). These tests use constructed solids, lengths, intersection tests and symmetry. No GRIM test outputs are used as answers. Shapes are in mm unless noted. Findings describe behavior on the reviewed commit. They do not imply that the merge introduced it.

### A joined sleeve is refused as detached

**Confirmed, high confidence.** `31d744ff`, [round_body.py, lines 529–561](https://github.com/14cole/20261028_GRIM/blob/6a23cafbd41c46b788cb6f57a8884463eada69ca/GRIM_Backend/po/calculation/round_body.py#L529-L561). Run `sleeve(3,24)`. A metal cylinder 1,000 long and 80 in radius carries a sleeve from x = 200 to 800. Its inner radius is 70, its outer radius 90. Three circumferential V grooves, each 120 wide and 15 deep, are centered at 300, 500 and 700. Two closed solids suffice.

* **Exact answer** — one body. Even at each groove bottom the sleeve overlaps the cylinder by 5 mm. On each sloping side the outer radius is max(80, 75 + 0.25 × |x − center|). The cylinder is exposed within 20 mm of each center. The outer skin thus switches solids eight times, including at 200 and 800.
* **Observed** — “A round part inside or around the longest one lies apart from it. Draw them so that they touch.” The same happens with 72 sides. With two grooves it returns the correct outline, including the four crossings at 280, 320, 680 and 720.
* **Why** — `_joined` allows four iterations per solid. Each crossing uses one and a final iteration must find no further crossing. Two solids therefore admit seven switches. The bound predates this update. Three grooves are the smallest failing count for this family. No level is returned.

### Edge and symmetry checks

| Change | Independent check | Result |
|---|---|---|
| `cdbdda24` · long straight edges | A 1,200 × 240 × 6 plate with a 120-wide post through its front, centered or 215 off center. Compare a single span to 40 strips at 6 and 10 GHz. | Both square edges together must have 2 × (1,200 − 120) = 2,160 mm exposed. Both meshes gave 2,160. For a semicircular front of radius 3, in 8 or 24 steps, the weighted edge sums changed by at most 0.021% on subdivision. These sums include frequency-dependent weights. |
| `ababc8cf` · fin foot | A rising triangle touches the farthest corner of a 3–4–5 triangle. Translate and rotate both together 12 ways, then move the foot 0.001 outward. | `_Bounces._at_joint` marked all 12 contacts and none of the 12 separated cases, as expected. |
| `d897b763` · irregular round skin | Cylinder of radius 75, length 200, 21 rings. Perturb angular spacing by up to 0.46 pitch either way, seed 41. The cylinder has two rims and zero interior creases. | At 32, 60 and 72 sides, `_real_edges` removed 664, 306 and 361 interior edge pieces respectively, leaving zero. All rim pieces survived. Five alternating ring shifts on a longer 72-sided cylinder left zero interior edges as well. |

**Small residual under reflection.** In `grazing()`, mirror the same triangles in z = 0 and reverse their winding. The two co-polar complex fields in that plane must be identical. The 1,200 × 240 × 6 plate has a post from x = −150 to 160, y = −90 to 50 and z = −8 to 72. Use one bounce to isolate the edge test. At 61 in-plane angles, 6 and 10 GHz, the sharp front agrees to 5 × 10⁻¹⁴ dB. For a 3 mm radius front, eight steps, 6 GHz, HH, 42° from +x, the fields in meters are −0.00969358 − 0.00206365i and −0.00972976 − 0.00206454i. Exact level difference 0 dB, observed 0.0311 dB. With 12 steps the largest difference is 0.0272 dB. This is small compared with 3 dB. It is reproducible in the rounded-edge calculation. I cannot attribute it specifically to the equal-face test at [mesh_estimate.py:1293](https://github.com/14cole/20261028_GRIM/blob/6a23cafbd41c46b788cb6f57a8884463eada69ca/GRIM_Backend/po/calculation/mesh_estimate.py#L1293).

### Other outline and axis checks

| Change | Cases and exact answer | Result |
|---|---|---|
| `31d744ff` · intersecting solids | Radius-80 tube with a radius-100 collar, overlap 8 radially, widths 10, 60, 110 and 260. Three solid cylinders of radii 80, 85 and 90 with axial overlaps 5, 30, 180 and 300 between the outer two. | All eight followed the outer envelope, including the transitions between the outer cylinders. |
| `31a7bc50` · wider end | Two-slope cap over the tube by 35, wider in radius by 0.6, 1.5, 3, 7 or 15, then reverse end for end. The step is at x = 705, or 295 after reversal. | All ten gave the right radius and step position. |
| `ee6ac1bd` · fine meshes | 2,100 long, two slopes at the nose, a step and flare to radius 110 at the rear, 120 sides, four or six equal fins at equal spacing, 71,888 or 73,512 triangles. | Correct +x axis through (0, 253, −122) and maximum radius 110 in both. |
| `b763b246` · wing and unequal fins | Same profile, single wing spanning −900 to 830 at height 34 or one to three fins reaching 700, 609 and 518, rolled 0.2 rad. Also four and six fins. Coarse cases in mm and feet, fine in mm. | Correct axis, offset and maximum radius in all 18 combinations including the two above. No claim that every surface point was recovered on the finned meshes. |

## Part 2 · How the table did

### All directions together

Each entry gives **percent within 3 dB / 90th percentile absolute error in dB**. The last column counts single looks predicted at or above the floor among those actually below it. Those false rises are outside the requested denominator. They matter if the predicted level alone will be used. Rows pool the four original vehicles for bare 6 GHz and the two available vehicles elsewhere.

| GHz, skin, method, pol | Singles | 5° | 10° | 30° | False rises |
|---|---:|---:|---:|---:|---:|
| 6 bare P VV | 52.8 / 9.9 | 68.5 / 6.6 | 72.7 / 5.8 | 80.7 / 4.3 | 31 / 32 |
| 6 bare P HH | 49.8 / 10.2 | 63.0 / 7.4 | 67.0 / 6.7 | 72.8 / 5.8 | 14 / 14 |
| 6 bare G VV | 54.1 / 9.7 | 69.0 / 6.5 | 71.8 / 5.6 | 80.9 / 4.2 | 29 / 32 |
| 6 bare G HH | 51.2 / 10.0 | 64.4 / 7.2 | 68.3 / 6.4 | 74.0 / 5.3 | 13 / 14 |
| 6 coated P VV | 76.5 / 5.3 | 87.7 / 3.4 | 91.6 / 2.8 | 95.1 / 1.7 | 75 / 268 |
| 6 coated P HH | 80.8 / 4.5 | 93.7 / 2.5 | 96.7 / 1.9 | 98.7 / 1.3 | 45 / 211 |
| 6 coated G VV | 77.4 / 4.7 | 89.0 / 3.1 | 92.3 / 2.6 | 96.9 / 1.8 | 85 / 268 |
| 6 coated G HH | 81.4 / 4.3 | 93.8 / 2.4 | 96.5 / 1.9 | 98.9 / 1.3 | 45 / 211 |
| 10 bare P VV | 60.5 / 7.8 | 75.4 / 4.8 | 81.5 / 3.9 | 93.7 / 2.8 | 28 / 42 |
| 10 bare P HH | 59.7 / 8.7 | 71.0 / 5.6 | 76.0 / 5.1 | 86.6 / 3.5 | 18 / 25 |
| 10 bare G VV | 61.3 / 7.5 | 76.0 / 4.6 | 83.3 / 3.8 | 94.4 / 2.6 | 26 / 42 |
| 10 bare G HH | 59.7 / 8.7 | 71.9 / 5.5 | 76.7 / 5.0 | 87.3 / 3.4 | 20 / 25 |

At 6 GHz, bare metal, the **worst tenth of single looks averages about 14 dB off** for both methods in both polarizations. Even 30° averages across the whole grid miss too often. On the coated pair, both methods pass across the grid at 10° VV and 5° HH. Check individual sectors above. The shapes differ in their response. On the rocket at 6 GHz, elevation 0°, nose-on VV is −19.8 dBsm in full wave, −37.2 with P and −22.1 with G. Over the entire front 30° across elevations, G still passes only 40.5% of VV looks there.

**At 10 GHz on the bare pair**, the only qualifying single-look band was 60° through 89° at elevation 0°. P reached 58/60 VV and 57/60 HH. G reached 60/60 VV and 57/60 HH. Over all directions only 30° VV passed. The samples differ between 6 and 10 GHz, so the difference in pooled percentages cannot be assigned to frequency alone.

### Using the level GRIM displays

These are 5 dB bins given by **the estimate**. Headings are lower limits in dBsm. Read each width against its own predicted power average. For example, a 5 in the −10 column means to test the **5° mean** against [−10, −5). A single look of −8 dBsm does not tell you where its sector mean will land. Same symbols as above. **?** means the qualifying width had no eligible sample in that bin on seven fins. Blank cells have no eligible result. [All bins, including predictions below the floor](scores.csv).

```text
GHz skin   M pol  -40 -35 -30 -25 -20 -15 -10  -5   0   5  10  15  20  25
 6  bare   P VV     · 30?   ·   ·   ·   ·   5  S!   5   S   S   S  S?
 6  bare   P HH     ·   ·   ·   ·   ·   ·  30   5   S   5   S   S  S?
 6  bare   G VV     ·   ·   ·   ·   ·   ·   5  S!   5   S   S   S  S?
 6  bare   G HH     ·   ·   ·   ·   ·   ·  30   5   S   S   S   S  S?
 6  coated P VV     ·   ·   5   5   5   S   S   S   S   S   S
 6  coated P HH     ·   5   5   S   5   S   S   S   S   S   S
 6  coated G VV     ·  30   5   5   5   S   S   S   S   S   S
 6  coated G HH    30   5   5   S   5   S   S   S   S   S   S
10  bare   P VV     ·   ·   ·  30   ·   5   S   S   S   S   S   S   S
10  bare   P HH     ·   ·   ·   ·  30  10  30   S   S   S   S   S   S
10  bare   G VV     ·   ·  30   ·  30   5   S   S   S   S   S   S   S
10  bare   G HH     ·   ·   ·   ·  30  30  10   S   S   S   S   S   S
```

For a simpler rule, I learned the **lowest cutoff** in 5 dB steps at which all values at or above it, pooled, passed. These are the four-body cutoffs in dBsm and, in parentheses, the number within 3 dB over the number selected on seven fins. Keep the polarization, method and averaging width fixed.

| 6 GHz bare | Single | 5° | 10° | 30° |
|---|---:|---:|---:|---:|
| P VV | -5 (45/49) | -10 (93/95) | -15 (184/187) | -20 (431/485) |
| P HH | 0 (26/26) | -10 (91/94) | -10 (94/95) | -15 (248/248) |
| G VV | -5 (48/51) | -10 (91/95) | -15 (178/187) | -20 (452/500) |
| G HH | 0 (26/26) | -5 (50/51) | -10 (97/98) | -15 (250/250) |

**The choice depends on the question.**

* **Single looks** — only level gave any usable rule on the four drawings. The cutoffs passed on seven fins but selected just 49 or 51 of 717 eligible VV looks and 26 of 724 HH. A cutoff can conceal a bad bin. From −5 to 0 dBsm, P VV reached 144/160 on four and 17/21 on seven fins. G VV went from 143/157 to 20/23.
* **Averages** — direction gave 27/28 successful recommendations on seven fins at the first qualifying width. The exception is marked above. Of the 68 direction cells called neither, 41 actually passed at some width or as singles on the fifth. The rule was conservative. By individual level bins, 22/24 testable recommendations held across all widths including singles. Another six had no test. Pooling above a cutoff worked on 15/16 combinations but P VV at 30° and ≥ −20 dBsm fell to 431/485 (88.9%).
* **Changing the test vehicle** — seven fins shares its fuselage and seven appendages with the canards drawing. To check that advantage I held out each vehicle in turn, always learning anew from the other four. Direction transferred slightly better on seven fins by the share of testable recommendations that held. Level bins tended to hold better on the dissimilar shapes. Neither supplies a universal guarantee.

The following are **failures / tested** when each width is evaluated separately, including singles. One cell can qualify at several widths. Thresholds have one test per method, polarization and width. [Counts and coverage](transfer.csv).

| Held out | Direction | Level bin | Cutoff |
|---|---:|---:|---:|
| seven | 1/50 | 2/69 | 1/16 |
| cruciform | 67/105 | 20/83 | 10/16 |
| cruise | 22/65 | 2/75 | 6/16 |
| canards | 22/63 | 19/82 | 9/16 |
| codex | 23/61 | 0/48 | 0/16 |

### Counting rules

* I ran `estimate_body_from_mesh` from [main at 6a23cafbd41c46b788cb6f57a8884463eada69ca](https://github.com/14cole/20261028_GRIM/commit/6a23cafbd41c46b788cb6f57a8884463eada69ca), with automatic bounces and `round_body=False` or `True`. Bare PEC or [magnetic_100mil.csv](../GRIM_Backend/po/example/magnetic_100mil.csv) over everything. The G comparison includes the specified finer mesh. Its difference from P includes both effects.
* Each grid has 724 directions, VV and HH separately. CAD azimuth runs from +90° to −90° after reordering, so 0° in this report points at the nose. Elevations are 0°, 10°, 20°, 30°. The angle bins use azimuth from the nose at fixed elevation, including the lower edge and excluding the upper edge except at 180°. No folding across broadside.
* For each 5°, 10° or 30° interval, integrate linear power **4π|F|²** on the 1° grid by trapezoids, divide by the width, then take 10 log₁₀. All samples contribute before screening the reference mean. The difference of the two means in dB is the error. No phase averaging. Use every complete interval starting at an integer degree, sorted by its midpoint. This gives 176, 171 or 151 averages per elevation. Adjacent intervals overlap heavily. The fractions describe this grid. Overlapping windows cannot be treated as independent trials.
* Sector placement matters. [Fixed sectors starting at 0°](fixed.csv) give 80.2% within 3 dB for both methods in bare 6 GHz HH at 30°, versus 72.8% and 74.0% for sliding windows. A 30° window centered near broadside can owe most of its power to one sample. A successful average says little about its individual looks.
* [Scores](scores.csv) give `sample=build` or the vehicle name, `group=angle`, `level` or `all`, lower bound `start`, elevation `el` and width (0 for singles). Each eligible sample counts once. `n` counts reference levels ≥ −40, `good` counts absolute errors ≤ 3, and `pct` is 100 × good/n. `p90` is the nearest-rank 90th percentile of absolute error. `worst10_mean` averages its largest ⌈n/10⌉ values. `median_signed` retains the sign. `false_up` counts rises across the floor and `down` counts falls. `pct_with_false` adds false rises to the denominator. No clipping or rounding before decisions. No minimum bin size was imposed. A 1/1 pass is weak evidence.
* [Verdicts](verdicts.csv) pick the first passing width in order 0, 5, 10, 30. The seven-fin counts alongside it test **that same width**. The `seven` column separately gives what would have been selected from the fifth vehicle alone. Wider windows need not pass when a shorter one does.

### Reference quality and omissions

I fetched [the orchestrator branch](https://github.com/14cole/20261028_GRIM/tree/dc8b4147378e9f9a8008f0bf49727405b66c278c/orchestration/reviews) again immediately before part 2 and again through 18:51 UTC on January 2, 2027. The final comparison uses `dc8b4147378e9f9a8008f0bf49727405b66c278c`. These are numerical benchmarks. The vehicle solutions have their own errors.

* **6 GHz** — the [six supplied grids](https://github.com/14cole/20261028_GRIM/tree/dc8b4147378e9f9a8008f0bf49727405b66c278c/orchestration/reviews/po_6_to_10_ghz) and [seven fins](https://github.com/14cole/20261028_GRIM/blob/dc8b4147378e9f9a8008f0bf49727405b66c278c/orchestration/reviews/codex_full_wave/one_mirror/pec_6.npz). The bare rocket has the corrected 112,100-unknown solution. The other three original bare drawings still had the earlier files, with 58,820, 85,372 and 85,844 unknowns for canards, cruise and cruciform. Those results remain provisional, particularly near the nose. The 48-sided drawings also introduce uncertainty near weak nulls. One or two changed samples can reverse a borderline verdict.
* **Independent check** — [Codex full-wave solver](https://github.com/14cole/20261028_GRIM/tree/a1811dae6320b2eb417298e8dfd7bee7c9331fcb/tools/FULL_WAVE), seven fins, bare 6 GHz, 61,236 unknowns, two mirror parts. Mesh B (0.208 wavelength), grading 0.5, refined fins and tips, `near_tolerance=0.01` for six-point distant pairs. Of 1,441 eligible returns, 1,433 agreed within 3 dB and 1,396 within 1 dB. The first 30° gave 239/240 within 3 dB. Three weak returns rose across the floor. The worst error was 9.40 dB, at most 1.01 dB for reference levels ≥ −20 dBsm. The solver warned of residual interior field up to 0.17 of incident and geometry sensitivity at 55 samples. Substituting this check on the fifth vehicle changed none of the tested yes/no decisions at the selected widths. The one failed direction fell to 24/30.
* **10 GHz** — the two bare files were still pending in the designated folder. I found the orchestrator’s [finer rocket solution](https://github.com/14cole/20261028_GRIM/tree/dc8b4147378e9f9a8008f0bf49727405b66c278c/orchestration/reviews/full_wave_efficiency) with 327,416 unknowns, the identical 96-sided drawing and the same looks. That is the rocket reference here. I also ran the orchestrator’s [packed mirror trial](https://github.com/14cole/20261028_GRIM/tree/dc8b4147378e9f9a8008f0bf49727405b66c278c/orchestration/reviews/full_wave_long_bodies) on both 96-sided drawings. My rocket (138,888 unknowns) agreed within 3 dB on 1,385/1,385 eligible returns, worst 2.34 dB, with five false rises. My [canards solution](fields/canards_10_reference.npz) (143,504 unknowns) serves as the second reference. It has no finer check on that shape. Both used the supplied three-point correction, electric-only rows with ringing correction and the flat-triangle correction, 0.22 wavelength, one edge cut, tolerance 0.001, half storage. Both plane searches warned of an all-NaN slice, then found two planes and four parts. All output fields are finite. Neither supplementary calculation changed any GRIM file.
* **Missing** — no full-wave grids for coated cruise, cruciform or seven fins at 6 GHz, bare cruise, cruciform or seven fins at 10 GHz, or any coated vehicle at 10 GHz. I left those cells out. I did not infer 7–9 GHz behavior, compare with measurements, test the Windows UI, or change GRIM’s guide.

### Mesh and reproduction

The [brief](https://github.com/14cole/20261028_GRIM/blob/80aa7a5d03b65538fcdafc54994a37accb3aad3f/orchestration/cross_review/po_at_6_to_10_ghz.md) specifies the guide mesh for each run. I used its [meshes.py](https://github.com/14cole/20261028_GRIM/blob/80aa7a5d03b65538fcdafc54994a37accb3aad3f/orchestration/reviews/accuracy_goal/by_frequency/meshes.py) with the analytic CAD definitions. [seven.py](seven.py) omits the original +x aft fin before union. In the separate full-wave check the supplied script removes it from the faceted drawing and mirrors the retained half. All twelve PO meshes were closed single solids. The guide sizes are mesher inputs. Actual sides ran from 0.032 to 0.69 in across the meshes.

| PO runs | Size / angle / minimum in inches and degrees | Rim | Rocket | Canards | Cruise | Cruciform | Seven |
|---|---|---:|---:|---:|---:|---:|---:|
| 6 P | 0.50 / 3° / 0.15 | 60 | 40,446 | 58,374 | 60,938 | 72,060 | 56,142 |
| 6 G and 10 P | 0.45 / 2.5° / 0.10 | 72 | 58,860 | 77,568 | 82,484 | 96,134 | 75,124 |
| 10 G | 0.30 / 1.75° / 0.07 | 103 | 120,664 | 152,140 | — | — | — |

**Recount without solving.** Use Linux, Python 3.12, the versions in [requirements.txt](../requirements.txt), and a separate checkout of the orchestrator branch at the final commit above. From this repository’s root, set `BOARD` to its absolute path. The [saved complex fields](fields) contain no paths. I checked all 18 PO grids against the azimuth, elevation, channel names and complex amplitudes in their GRIM files. [verify.py](verify.py) checks the totals, unrounded decisions, the independent runs and a second integration of each grid.

```bash
export PRODUCT="$PWD" PYTHONPATH="$PWD:$PWD/tools/GHOST"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 QT_QPA_PLATFORM=offscreen
python PO_6_TO_10/score.py
python PO_6_TO_10/transfer.py
python PO_6_TO_10/verify.py
python PO_6_TO_10/figures.py
```

**Regenerate fields.** Also install gmsh 5.0.0 and manifold3d 4.0.0. Set `RUN` to an empty writable directory outside the checkout and `FULL_WAVE` to the separate Codex solver’s `tools/FULL_WAVE` directory. The two supplementary solves require GCC and patch. The following use Bash brace expansion.

```bash
python PO_6_TO_10/probes.py
python PO_6_TO_10/run.py {codex,canards,cruise,cruciform,seven}/6/bare/{P,G} \
    {codex,canards}/6/coated/{P,G} {codex,canards}/10/bare/{P,G}
python PO_6_TO_10/reference.py check "$FULL_WAVE"
python PO_6_TO_10/reference.py codex
python PO_6_TO_10/reference.py canards
```

The PO files in `RUN` ending in `_P.npz` and `_G.npz` correspond directly to those in `fields`. The trial’s `codex_10_fixed.npz` and `canards_10_fixed.npz` correspond to `rocket_check.npz` and `canards_10_reference.npz`. The independent solver writes tail first, so `independent.npz` stores the first two channels of `check.npz` reversed in azimuth within each elevation, with its unknown count.
