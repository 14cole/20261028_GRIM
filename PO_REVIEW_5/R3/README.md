# R3 · Submitted joint correction and the actual cutoff

**The submitted correction eliminated frequency-list shifts in 7,776 comparisons, but its search skipped nine of ten geometrically present contacts in a separate boundary test. An extra probe at every possible cutoff recovered eight, including all seven new misses.**

[Trial diff](probe.patch) · [All levels and signed changes](evidence/levels.csv) · [Summary](evidence/summary.csv) · [Every cut](evidence/cuts.csv) · [Depth](evidence/depth.csv) · [Timing](evidence/timing.csv)

This checks [the joint submission on issue 81](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8208618256), commit [47475c63](https://github.com/14cole/20261028_GRIM/tree/47475c6356cc33a910cb4a419c90cafe2df011e0). Its PO directory is identical at c44a60f4. Codex built the regression, geometry reference and trial outside GRIM. The submission runs unmodified from a Git archive. The trial applies the diff to two scratch files and substitutes a class in memory. The [prior combined trial](../../PO_REVIEW_4/R5) on c7edff98 supplies an additional baseline.

## Three separate questions

* **Repeatability.** A fixed frequency run alone and in a list has expected difference zero, with 0.000001 dB tolerance. On the cuts below, both submitted and trial versions produced exactly the same displayed and stored levels alone and grouped. The result covers these geometries. It does not prove general independence.
* **Geometric decision.** For the controlled parallel faces, contact exists within reach if the first point of coverage lies within that distance and the gap within the solver's play. We can check this directly with prism coordinates. The submitted search missed two distinct cases below. Checking every possible cutoff in addition to the doubling probes fixes both when coverage reaches the cutoff itself.
* **Physical accuracy.** The submitted and trial versions differ by up to 12.017 dB on a standalone cut. Restoring a contact decision does not establish which field is closer to reality. No absolute electromagnetic uncertainty estimate is available from this regression. The separate height study compares physical changes against full wave.

## Replaying both Round 4 checks

The [first set](../../PO_REVIEW_4/R1) repeats all 3,456 comparisons, including the tapered prisms, the R8 low step and the 1 mm pilot lip. The [second set](../../PO_REVIEW_4/R5) repeats 2,160 comparisons on an unblocked step and four partially shadowed versions. The [input builders](fixtures.py) are copied from those reviews to avoid importing their trial implementations. The archived comparisons include 99 contact shifts over 3 dB on c7edff98 and 310 smaller shadow shifts above 0.000001 dB after the first Round 4 fix alone. This submission removes both on these fixtures.

The new submission still changes which result is held fixed. On 2,304 contact samples it differs from the archived standalone levels by over 0.000001 dB, including 99 over 3 dB (48 VV and 51 HH). The proposed extra probes recovered the archived standalone levels to within 0.00000001 dB on all 5,616 samples. The two versions agree on every shadow sample. Neither gained or lost a 3 dB **batch** comparison against the other.

| PEC case | Triangles | GHz | Az / el / pol | Submitted dBsm | Extra probes dBsm | Trial minus submitted dB | Depth dB |
|---|---:|---:|---|---:|---:|---:|---:|
| B+0 | 24 | 1.8 | 0° / 47° HH | −34.129 | −46.146 | −12.017 | 23.750 |
| Pilot lip | 24 | 3.4 | 16° / 40° VV | −44.769 | −39.327 | +5.442 | 31.918 |
| R8 automatic | 24 | 3.4 | 144° / 40° HH | −53.597 | −47.301 | +6.296 | 41.501 |
| Hold2 shadow | 36 | 3.4 | 55° / 16° VV | −44.330 | −44.330 | 0.000 | 43.467 |
| New thin lip, −100 μm | 24 | 4.0 | 125° / 19° HH | −48.155 | −50.735 | −2.581 | 39.821 |

Depth is below the submitted standalone azimuth peak for that geometry, frequency, elevation and polarization. All cuts use azimuth from +x toward +y, elevation up from the waterline, VV and HH, and one bounce except R8 automatic. The 99 standalone changes over 3 dB in the contact set break down by successive 10 dB bands as 0/668, 29/1,151, 20/1,195, 37/384, 10/51, 0/0 and 3/7. All batch differences are zero across the same bands. The curves show the standalone results and the signed changes. The identical batch measurements are in the level file.

![Tapered step, pilot lip and shadow control versus azimuth](evidence/replay.png)

## Which contacts were missed?

[Submitted search](evidence/submission_contact.csv) · [Added probes](evidence/trial_contact.csv) · [Test code](contact.py)

The correction in [Joints._feet](https://github.com/14cole/20261028_GRIM/blob/47475c6356cc33a910cb4a419c90cafe2df011e0/GRIM_Backend/po/calculation/joints.py#L267-L300) always doubles its search distance, even past the final reach, then discards anything found beyond it. This makes the early search independent of the rest of the sweep. Two ways of losing real contact remain.

1. **Short lip.** The 1 mm pilot spans 8.835 to 9.835 mm from the upper edge. At 3.4 GHz the longer interpolation cutoff is 8.838835 mm. Directly querying coverage there returns true. The doubling distances on either side are 5.92 and 11.84 mm. Both miss and the search returns infinity. This leaves the entire upper rim at 110 mm. With the extra probe the effective weighted rim is 0.770 mm. [Submitted rim lengths](evidence/submission_cost.csv) · [Trial rim lengths](evidence/trial_cost.csv)
2. **Bisection.** With a full-height left block at 2.8 GHz the step starts at 12.498 mm and the cutoff is 12.500 mm. The contact is continuous beyond the cutoff. The upper endpoint returned by bisection is 12.501375 mm. The code clips this to infinity in the standalone run and compares it against 12.500 mm in the longer run. Both reject the contact. Testing the actual endpoint catches it.

The trial retains the doubling probes and adds every possible interpolation cutoff up to the maximum reach, including unrequested rungs. Extending the sweep can then only append probes. The [direct controls](contact.py) call the solver's coverage predicate at the cutoff and compare its search with analytical coverage along the midpoint of the right block's upper leading edge. The predicted hit for these parallel prisms is step ≤ cutoff and gap ≤ 0.001 times assembly extent. Direct coverage at the cutoff also requires that the lip extend to it. All 17 controls confirm the latter predicate. The no-contact cases stayed clear in both methods.

**Limit.** The narrow strip from 7.5 to 8.1 mm lies between the extra probes at 6.250 and 8.839 mm. Both versions miss it. The trial reduces misses from nine to one on 17 geometric checks including that case. A search that needs to detect any length of coverage would need to test the intervening intervals.

## New field checks

Two closed PEC boxes (24 triangles) with reversed face diagonals between parts form each case. The 15 new shapes were chosen to test the cutoff directly. For each row take heights 100 and 2 μm below and 2 μm above the listed cutoff. The left prism ends at the shoulder height. The right one rises the listed step above it. The left lip is the thickness extending down from the shoulder. Dimensions are in mm.

| Family | Left / right lengths | Width / shoulder | Lip / gap | Cutoff | GHz | Elevation | Decisions missed, submitted → trial |
|---|---|---|---|---:|---:|---:|---:|
| plain | 135 / 183 | 121 / 53 | 53 / 0 | 12.500 | 2.8 | 37° | 1 → 0 |
| thin | 205 / 140 | 129 / 45 | 0.65 / 0 | 8.839 | 4.0 | 19° | 2 → 0 |
| near | 175 / 182 | 83 / 57 | 1.05 / 0.08 | 6.250 | 6.3 | 54° | 2 → 0 |
| apart | 175 / 182 | 83 / 57 | 1.05 / 0.80 | 6.250 | 6.3 | 54° | 0 → 0 |
| short | 220 / 119 | 145 / 62 | 0.35 / 0 | 4.419 | 8.8 | 29° | 2 → 0 |

Each cut has 72 azimuths at 5° intervals. The target runs alone and as the middle entry of a five-frequency list with 1, 1.35, 9.2 and 10 GHz. Of 2,160 comparisons, zero shifted above tolerance under either implementation. The added probes changed 1,008 standalone values above tolerance and zero by more than 3 dB. The maximum was 2.581 dB. The separated control exceeded the configured play of 0.358 mm and stayed unchanged. The 0.08 mm gap is within play. Its expected coverage follows that convention.

![Full block, thin lip and within-play gap versus azimuth](evidence/fresh.png)

## Cost and repeat

For the 90 replay solves, total CPU increased from 39.67 to 65.86 s, elapsed from 39.87 to 102.56 s, peak process RSS 111.32 to 111.01 MiB. The 30 new field calls used 22.32 to 29.80 CPU seconds, 60.48 to 76.48 elapsed seconds and 105.49 to 106.96 MiB peak. One solver worker on a busy shared host. Timings cover mesh construction, direction generation, edge search and field calculations. RSS is the process high-water mark. The extra probes have a measurable CPU cost. Treat them as a geometric correction to evaluate against physical results.

The unchanged strict acceptance suite passes nine of 15 tests on [the submission](evidence/strict/observations.json) and [the trial](evidence/strict_trial/observations.json), including the joint, outline and all seven controls. Edge detection, mixed metal, Plotting transfer, diagonals, reflection and rotation still fail.

From the review checkout with Linux, Git, the [Round 3 dependencies](../../PO_REVIEW_3/R2) and Matplotlib 3.7+, run `bash PO_REVIEW_5/R3/run.sh`. The first run may fetch the submission by hash. The wrappers check the six expected failures and the application import paths. Rebuild the tables and plots from the saved fields with `python -B PO_REVIEW_5/R3/score.py` and verify the archived claims with `python -B PO_REVIEW_5/R3/check.py`.
