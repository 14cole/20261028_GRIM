# R5 · Does another frequency change this one?

**Testing contact at the cutoff removed all 45 discrepancies over 3 dB on 1,512 held-out comparisons, and separating coating tables removed a smaller dependence on zero impedance.** Both changes passed the [R2 frequency checks](evidence/acceptance.json). The joint decision still jumps if the physical step crosses the cutoff.

Run `bash PO_REVIEW_3/R5/run.sh` at the review root on Linux with the GRIM dependencies. The command first runs the unchanged [strict R2 suite](../R2/README.md) in the trial process. That stage correctly reports six failures and exits 1. The script verifies that only the two frequency tests changed to passes and all seven controls still pass, then runs the remaining experiments. To redraw the charts from saved results, run `python -B PO_REVIEW_3/R5/score.py`.

[Two in-memory trials](trial.py) · [Experiments](experiments.py) · [Every comparison, gzip CSV](evidence/levels.csv.gz) · [Counts by test and polarization](evidence/summary.csv) · [Counts by depth](evidence/depth.csv)

Codex built the trials and comparison tests outside GRIM at `c7edff98ee165cc1e925faa015015b7656e497e1`. Each run uses one worker. Each trial changes only its intended calculation during the relevant experiment. Both are active in the strict suite. The comparator is the same input solved independently at the frequency of interest, or in the alternate batch described below. Its expected physical difference is exactly 0 dB. Absolute electromagnetic accuracy of either result remains unknown.

Signed changes are grouped minus base, using the same implementation on both sides. Depth is below the maximum base level across sampled azimuths at that test, elevation, frequency and polarization. Counts use absolute change strictly over the threshold and include weak samples. The R2 independence tolerance is 0.000001 dB. The CSV gives both base levels in case the trial also changes the comparator.

## Joint contact

[Stock code](../../GRIM_Backend/po/calculation/joints.py#L207-L286) bounds where contact begins by bisection and uses the upper bound to decide which wavelength rungs reach the joint. That bound can fall past a rung cutoff when another frequency extends the search. The trial preserves both endpoints of the final bracket and calls the existing contact test at each cutoff strictly inside it. If it hits, replace both the upper bound and its gap. The original stopping tolerance is unchanged. An endpoint needs no second query.

The [R8 replay](../../PO_REVIEW_2/R8/JOINT.md) uses two touching boxes with a step of 8.835 mm. For 3.4 GHz alone, the effective rim length was 0.770 mm. With 1 GHz added it became 110.000 mm on stock and 0.770 mm on trial. The [contact log](evidence/contact.csv) gives effective rim length and low-step lift, weighted across the target's interpolation rungs. Both one bounce and automatic use elevation 40°, azimuth 0° through 358° by 2°, and bare metal.

Three new shapes each join two tapered prisms along x = 0. The code shrinks or expands x linearly with y from 0 to the full width. The right prism stands higher, with its six face diagonals flipped. All meshes have 24 triangles. The cutoff is 0.1 times the longer interpolation wavelength. For each family the step offsets from its cutoff were −60, −6, −1, 0, +1, +6 and +60 μm. These shapes and thresholds were held out when writing the trial. Each test adds 1.11 GHz, keeps the maximum frequency fixed, uses one bounce and samples 0° through 350° by 10°.

| Family | Left / right length, mm | Width / lower height, mm | Width-end x scale | GHz | Elevation | Cutoff, mm | Stock VV >3 dB | Stock HH >3 dB | Trial >3 dB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A | 129 / 194 | 88 / 67 | 0.82 | 7.0 | 33° | 4.419417 | 3/252 | 15/252 | 0/504 |
| B | 274 / 156 | 119 / 81 | 0.69 | 1.8 | 47° | 17.677670 | 0/252 | 18/252 | 0/504 |
| C | 157 / 116 | 98 / 57 | 1.16 | 9.8 | 25° | 3.125000 | 3/252 | 6/252 | 0/504 |
| R8 one | 200 / 170 | 110 / 60 | 1.00 | 3.4 | 40° | 8.838835 | 12/180 | 6/180 | 0/360 |
| R8 auto | 200 / 170 | 110 / 60 | 1.00 | 3.4 | 40° | 8.838835 | 10/180 | 6/180 | 0/360 |

All 648 comparisons at offsets −6, −1 and 0 μm failed the tight independence check before the trial. The 864 other comparisons passed both times. No 3 dB losses. Across A through C, stock misses by depth were 0/297 at 0–10 dB, 6/430 at 10–20, 24/527 at 20–30, 12/236 at 30–40, 0/15 at 40–50, 0/4 at 60–70 and 3/3 at 70–80. None fell in 50–60. The largest trial difference was below 0.000000000001 dB. These deliberately selected boundary cases cannot estimate prevalence in use.

| Test | Azimuth | Pol | Base dBsm | Stock dBsm | Stock change dB | Trial dBsm | Trial change dB | Depth dB |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| A, −6 μm | 0° | VV | −32.191 | −26.255 | +5.935 | −32.191 | 0.000 | 21.410 |
| B, cutoff | 0° | HH | −46.146 | −34.129 | +12.017 | −46.146 | 0.000 | 35.762 |
| C, cutoff | 340° | HH | −80.800 | −69.364 | +11.436 | −80.800 | 0.000 | 73.140 |
| R8 one | 144° | HH | −55.175 | −60.760 | −5.585 | −55.175 | 0.000 | 43.065 |
| R8 auto | 144° | HH | −47.301 | −53.597 | −6.296 | −47.301 | 0.000 | 35.191 |

**What remains.** At −60 μm the weighted lift in A and C still differs between frequency lists by 0.00142 and 0.00160 mm, respectively. The bisection brackets can differ even when the decision agrees. These lifts had no detectable effect on the sampled levels. A short contact missed by the doubling search still gets no bracket. There is also a separate [geometry discontinuity](evidence/jump.csv). Raising the step from its cutoff to 1 μm above it changes 15/216 trial levels by over 3 dB, including B at 0°/47° HH, −46.146 to −34.130 dBsm (+12.016 dB). This comparison changes the input geometry and has no exact zero-change target.

![Held-out levels and grouped minus independent levels at three thresholds](evidence/steps.png)

![R8 repeat with one bounce and automatic bounces](evidence/repeat.png)

## Coated edges

[Stock code](../../GRIM_Backend/po/calculation/coated_skin.py#L185-L210) moves samples away from grazing a metal face when **any** column on that face has zero impedance. The trial groups columns by both faces' zero status. There are at most four groups. It calls the unchanged table builder for each group, restores the columns to their original order and retains the original fast path if status is constant.

Two held-out 12-triangle prisms use different coatings on adjoining faces. Start with a 162 × 114 × 81 mm box. In one case shear x by 0.57 times z, in the other reduce y linearly by 34% across x. Both use one bounce. The two normalized impedances at frequency f in GHz are 0.41 + 0.007f + 0.21i and 0.79 + (−0.08 + 0.012f)i. At 1.372, 2.851, 3.251, 4.593, 6.167, 8.431 and 9.773 GHz, set the first to zero on rows 1, 3 and 5, the second on 2, 3 and 6. Compare each of 16 azimuths from 0° to 332° including near grazing with the identical input solved separately at that frequency.

| Test | Samples | Stock >0.000001 dB | Trial >0.000001 dB | Over 3 dB, either |
|---|---:|---:|---:|---:|
| Skew, elevation 0° | 224 | 192 | 0 | 0 |
| Taper, elevation 16° | 224 | 36 | 0 | 0 |
| Both, no zeros or all zero | 896 | 0 | 0 | 0 |
| 501 rows, unchanged impedance | 16,000 | 15,922 | 0 | 0 |
| 501 rows, limit 500 versus 501 | 16,032 | 32 | 0 | 0 |

The last two rows use the 12-triangle 190 × 140 × 60 mm box and the file-level solver at elevation 0°, the same 16 azimuths, 1–10 GHz every 0.018 GHz. First change only the 1 GHz row of a 100 + 80i Ω file to zero, scoring the remaining 500. Then compare that mixed file under the normal 500 limit with a single batch of 501. In this second comparison the trial changes both the original single batch and its split. The independent reference in the previous row verifies agreement at the unchanged nonzero entries.

| Test | GHz | Az / el | Pol | Stock base dBsm | Stock test dBsm | Stock change dB | Depth dB | Trial base and test dBsm |
|---|---:|---|---|---:|---:|---:|---:|---:|
| Skew | 4.593 | 1° / 0° | VV | −49.694285 | −49.708591 | −0.014307 | 38.839 | −49.694285 |
| Taper | 4.593 | 90° / 16° | HH | −38.351481 | −38.354228 | −0.002747 | 11.090 | −38.351481 |
| Unchanged | 1.018 | 332° / 0° | VV | −28.040439 | −28.050344 | −0.009905 | 5.608 | −28.040439 |
| Limit | 10 | 332° / 0° | VV | −27.343835 | −27.342813 | +0.001023 | 25.366 | −27.342813 |

All trial coating differences were zero at the recorded precision. The gain is repeatability. There is no gain or loss in the count within 3 dB.

![Coated edge levels and differences over azimuth](evidence/metal.png)

## Cost and decision

[Raw times](evidence/timing.csv) are five warm single-worker solves in a fresh Linux process per cell. They include mesh construction and solving. The joint and 501-row runs also include temporary input, .grim output and reading it back. The two tapered-prism runs use the direct field API. CPU time and elapsed time are medians in seconds. Peak process memory uses Linux maximum resident size in MiB. Other work shared the host, so elapsed times varied substantially.

| Solve | Stock → trial CPU s | Extra CPU s | Stock → trial wall s | Stock → trial peak MiB |
|---|---:|---:|---:|---:|
| R8, 180 azimuths, two frequencies, one bounce | 1.110 → 1.060 | −0.050 | 2.500 → 1.591 | 105.9 → 103.8 |
| Taper, mixed, 16 azimuths, seven frequencies | 0.091 → 0.121 | +0.030 | 0.229 → 0.147 | 96.7 → 96.6 |
| Same, no zeros | 0.090 → 0.089 | −0.001 | 0.222 → 0.256 | 98.3 → 98.2 |
| Mixed, 16 azimuths, 501 frequencies | 1.602 → 1.570 | −0.033 | 2.081 → 3.932 | 179.1 → 177.3 |

No reliable speed or memory saving follows from these runs. The mixed seven-frequency case used about 30 ms more median CPU time. Each extra status group repeats table setup. The trial also holds the output table while generating one subgroup. A full 40-angle, 500-frequency complex128 correction table occupies about 89.7 MiB, and the extra subgroup can approach that size. These small fixtures did not exercise that maximum.

**Prioritize the contact query.** It recovered 45 held-out and 34 original comparisons within 3 dB and lost none. Retain the geometry-jump test separately. Group the coating tables if consistent per-frequency answers justify the additional setup on short mixed sweeps. Its largest observed benefit here was 0.014307 dB.
