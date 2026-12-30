# R2 · The wall strips at 10 GHz

**Splitting the two 12.7 mm wall strips settled most comparisons between two and three rows at 10 GHz, yet reversing the three-row diagonals still moved 192 of 288 oblique samples by over 3 dB.**

[Unwrapped wall](strips.png) · [PO and tab option](tab_full_10.png) · [Original diagonals](normal_full_10.png) · [Reversed diagonals](reversed_full_10.png) · [Separate regions](selective_full_10.png) · [All levels](levels.csv) · [All 7,776 paired changes](movements.csv) · [Depth](bands.csv) · [Checks](check.py)

Run `bash PO_REVIEW_9/R2/run.sh` in the review checkout to rebuild the four new field solutions, starting with the archived [Round 8 runs](../../PO_REVIEW_8/R2). To check the saved data alone use `python -B PO_REVIEW_9/R2/check.py`. Codex built the four-sector, full-wave electric field integral equation solver and these tests outside GRIM. The round end operators use GHOST. All numerical references here share the equations and their implementation. No measurement or independent whole-body solve enters these counts.

## What changed

The PEC rocket is 96 × 8 inches, with a 10 inch taper aft, 24 inch tangent ogive forward and four swept fins at 12°, 102°, 192° and 282° around the +z axis. Each fin has 76.2 mm span and a 5 mm thick tip. Azimuth 0° through 355° in steps of 5° goes from +x toward +y. Elevation −60°, 0° or +60° is measured upward from the waterline, with VV and HH. This gives 432 samples, of which 288 are oblique. Symmetry repeats four 90° sectors. The coupled solver computes the 18 azimuths in the first sector directly.

The [Round 8 test](../../PO_REVIEW_8/R2) changed the band density while keeping one 12.7 mm axial row at each end. Each row spans the space between the actual fin roots and a circular interface to a round section. Here I changed only the spacing within those rows. The aft strip runs from 38.1 to 50.8 mm and the forward strip runs from 203.2 to 215.9 mm. [Mesh checks](geometry.py) keep the same 96 vertices at each interface, 168 root edges, 3,456 fin triangles and 3,024 wall triangles between the roots. [Saved surfaces](surfaces.npz) · [Geometry measurements](geometry.csv)

![Wall strips at one, two and three rows](strips.png)

The opening in the gray mesh is the first fin's footprint. The fins themselves are omitted in this diagram. Each row count is tested with both diagonal choices. The [earlier separate reversals](../../PO_REVIEW_8/R2/diagonals) distinguish the wall and fin effects on the one-row mesh. The wall quadrilaterals are planar. A fin reversal can also change the interpolation on a slightly warped quadrilateral. The longest fin edge rises from 14.435 to 21.195 mm, approximately 0.48 to 0.71 wavelengths. The longest interior wall edge stays 10.890 mm. [Band construction](mesh.py) · [Solve driver](run.py)

|Rows at each end|Step, mm|Longest strip edge, mm|Band triangles|Current unknowns|Paired results|
|---|---:|---:|---:|---:|---|
|1|12.700|14.532|6,864|10,392|[Original and reversed](paired1_full_10.png)|
|2|6.350|9.406|7,248|10,968|[Original and reversed](paired2_full_10.png)|
|3|4.233|8.112|7,632|11,544|[Original and reversed](paired3_full_10.png)|

The two end sections keep 733 meridian intervals. Retain modes through ±40 and save a second result at ±32. Use the high triangle rule from Round 8 throughout, with seven far points, 5 × 5 near, 12 × 12 singular, 5 × 5 drive and seven-point projection to the round operators. The tab levels are the [archived 153e3a44 calls](../../PO_REVIEW_8/R2/tab.py) on 14,752 triangles with automatic bounces. The tab option is **Solve the round body with GHOST**, which adds the bare-body GHOST field and subtracts the bare-body PO field from the full PO result.

## Mesh sensitivity

[Absolute changes by region](changes.csv) · [VV and HH](polar.csv) · [Changes by depth](depth_changes.csv) · [Gains and losses](diagonals.csv)

|Change|Within 0.5 dB / 288 oblique|Over 3 dB|Median / maximum absolute shift, dB|
|---|---:|---:|---:|
|One to two rows, original|40|84|1.751 / 13.430|
|Two to three rows, original|200|0|0.250 / 2.782|
|One to two rows, reversed|48|112|1.713 / 13.644|
|Two to three rows, reversed|192|8|0.242 / 4.791|
|Reverse diagonals, one row|12|196|4.890 / 17.735|
|Reverse diagonals, two rows|16|188|3.921 / 14.457|
|Reverse diagonals, three rows|24|192|4.004 / 14.807|

Going from one to three rows gained 44 oblique passes and lost 40 against the opposite diagonal. The discrepancy grew on 156. Among the three-row comparisons, 92/144 VV and 100/144 HH moved by over 3 dB. Across all elevations, shifts over 3 dB occurred on 140/368 within 10 dB of peak, 48/60 at 10–20 dB down and 4/4 at 30–40 dB down. Both mode caps gave almost identical answers on the refined grids, with no more than 0.011 dB movement at oblique angles.

## Reference and tab scores

The numerical candidate is the three-row calculation with original diagonals and modes through ±40. Each level is 10 log₁₀(4π |F|²) dBsm with F in meters. The overview tables subtract the candidate and measure depth from its sampled azimuth peak on the same frequency, elevation and polarization cut. In the paired-change tables the first calculation in each pair supplies the level and peak. The strict 3 dB test uses unrounded values and includes the weakest samples.

For the main sensitivity screen I use the full range from minimum to maximum among 17 levels. Eight come from the four new runs at both mode caps. The other nine are the seven prior Round 8 checks and the separate wall and fin reversals. A range at most 0.5 dB qualifies a sample. The sensitivity test cannot quantify common bias or absolute uncertainty. [Screen definitions](score.py) · [Other ranges](screens.csv) · [Cut scores](cuts.csv) · [All and screened](by_run.csv)

All 144 broadside samples pass the 17-level screen. The largest range there is 0.202 dB. Zero oblique samples pass. Their smallest range is 2.208 dB. Even using only the eight newly computed levels, just eight oblique samples pass, representing two distinct directions, 45°/+60° and 75°/−60°, both VV. Within those eight, PO missed four and the option missed zero against the three-row candidate. On the same two row counts without reversing any diagonals 200 oblique samples would have qualified. That would greatly overstate what is settled.

|Az / el, pol|Candidate dBsm|Depth / range, dB|Three rows reversed dBsm (Δ dB)|PO dBsm (Δ dB)|Option dBsm (Δ dB)|
|---|---:|---:|---:|---:|---:|
|65° / 0° HH|+17.022|2.486 / 0.202|+16.850 (−0.172)|+17.538 (+0.516)|+17.920 (+0.898)|
|45° / +60° HH|−25.157|3.005 / 16.148|−35.169 (−10.012)|−29.043 (−3.886)|−27.622 (−2.465)|
|55° / +60° VV|−23.279|0.000 / 9.290|−31.675 (−8.396)|−33.251 (−9.972)|−31.198 (−7.919)|

At 45°/+60° HH the original diagonal gives −38.668, −25.239, −25.157 dBsm for one, two and three rows. The PO difference changes sign. At 55°/+60° VV the option is almost 8 dB below the candidate but only 0.477 dB above the reversed result. Neither oblique example establishes accuracy.

At broadside both tab settings missed zero. The option increased absolute difference on 120 of 144. The maximum rose from 0.559 dB to 0.898 dB. Across all samples including the unresolved ones, PO exceeded 3 dB relative to the candidate on 164/432 and the option on 148/432, with 28 gains and 12 losses. The 0–10, 10–20 and 30–40 dB depth groups contributed 128, 32 and 4 for PO, and 116, 28 and 4 for the option. Against every one of the 17 levels, PO exceeded 3 dB on 36 and the option on 32.

## A common change in the root currents

[Current spectra](currents.csv) · [The pattern](pattern.csv) · [Held-angle checks](transfer.csv) · [Code](pattern.py)

At each incidence take the complex integral of the current across each signed root edge, using the solver's common normalization. Divide by the square root of that edge's length so that a squared norm weighs a constant flux density by path length. The 168 rows are the physical root edges. The 108 columns represent 18 distinct azimuths, three elevations and two polarizations. A singular value decomposition of an array of current changes gives the one spatial pattern carrying the largest fraction of its squared norm. This quantity describes currents at the roots. Radiated power would require a separate integral of the far field.

Fit one unit pattern to the step from one to two original rows on azimuths 0°, 10°, …, 80°. Keep it unchanged and project other changes at 5°, 15°, …, 85°. As a separate check, test whether the same coordinate can account for the complex field change. For each mesh pair fit one complex coefficient times the square of that projected current change on the first nine azimuths. Squaring is a simple reciprocal model with the same directional factor on transmit and receive. It uses both solutions. It is a diagnostic only. The field score is one minus the squared residual norm divided by the squared norm of the held-back field change. Zero matches predicting no change and a negative value is worse.

![Pattern and field transfer on held-back azimuths](transfer.png)

A single pattern carries 96.0% of the squared root-current change for one to two rows with original diagonals. It changes sign almost perfectly on a quarter turn. On held angles its projection explains 96.0% of that same change, 93.8% for one to three rows and only 5.2% for two to three rows. On two distinct older grids, [finer triangle integration against coarser end spacing](../../PO_REVIEW_8/R2), the same pattern covers 97.8% of the held-angle change.

The distinction between root currents and fields matters. On held angles the single-coordinate field score for one to two rows is 57.8%, falling below zero for two to three. For reversal of just the old wall it is negative even though the root projection captures 89.9% of that current change. The current concentration identifies a numerical sensitivity. It cannot establish an internal resonance or justify removing that component.

## Cost and decision

The [single-worker runs](cost.csv) used 277.71 and 296.46 CPU seconds for two and three original rows and 291.14 and 313.43 for reversed rows. Peak process memory was 2,882, 2,980, 2,894 and 2,991 MiB respectively. The one-row original used 274.11 CPU seconds and 2,788 MiB in Round 8. Three rows cost another 22.35 CPU seconds and 192 MiB on this comparison. Elapsed times varied with shared load. The four new residuals were below 1.5 × 10⁻¹⁴. The original reduced-system condition estimate fell from 830,000 to 379,000 with three rows. The round-section estimate remained near 85 million.

Retain the end-strip check when refining the mesh. It identifies a large source of movement and gains only four net passes on the diagonal test. I would continue separate fin and wall refinements before accepting oblique levels on this drawing. No physical improvement or transfer to other bodies has been established.
