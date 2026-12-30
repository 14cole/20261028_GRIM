# R4 · Separate bare-hull and fin-induced discrepancies

**On 1,116 screened oblique samples the field change caused by fitting the fins contributed the larger complex discrepancy on 900 reduced and 916 denser samples, yet a common bare-field shift reversed the sign of one close design comparison.**

[Individual levels, signed differences and phases](levels.csv.gz) · [Each reference grid](controls.csv.gz) · [Pooled counts](pooled.csv) · [By drawing](summary.csv) · [Elevation and polarization](cuts.csv) · [Depth](depth.csv) · [Reference sensitivity](sensitivity.csv) · [Paired changes](pairs.csv.gz) · [Common bare field](common.csv) · [Cost and mesh](timing.csv)

Run `bash PO_REVIEW_10/R4/run.sh` in this checkout. It computes three additional bare controls and replays the archived results. The offline check is `python -B PO_REVIEW_10/R4/check.py`. Codex built both full-wave solvers and all these comparisons outside GRIM. GHOST supplies the round end operators in the coupled solver and a separate smooth control. No measurements set an absolute uncertainty bound.

## Matched controls

The 96 × 8 inch PEC hull points along +z. [A](../../PO_REVIEW_9/R1/README.md) carries four swept fins of span 76.2 mm at 12° plus quarter turns. [B](../../PO_REVIEW_9/R4/README.md) shifts the roots to 19°, lengthens the span to 93.13 mm and changes sweep, tip offset and thickness. Azimuth goes from +x toward +y at 0° through 355° in 5° steps. Elevations are −60°, 0° and +60° from the waterline, VV and HH. Four symmetric sectors repeat, yielding 108 distinct samples per drawing and frequency.

|Drawing|Reduced band triangles, finned / bare|Denser band triangles, finned / bare|Whole D panels, finned / bare|
|---|---:|---:|---:|
|A|3,136 / 1,792|4,896 / 2,720|40,320 / 37,920|
|B|3,360 / 1,792|5,168 / 2,720|40,920 / 37,920|

The reduced and denser coupled runs use 367 or 550 end intervals and modes through ±16 or ±24. For each frequency, band density and drawing, the bare run fills the four root footprints while retaining the same wall azimuths, original diagonals, end operators and seams at 38.1 and 215.9 mm. The [new B controls](matched.py) cover reduced 3 GHz and denser 3 and 5 GHz. Other bare runs come from [Round 9 R3](../../PO_REVIEW_9/R3). The separate quadrilateral solver computes the filled shell before opening the footprints and connecting the fins, retaining every discrete angular harmonic.

The reference is nominal whole-surface D. Use all six whole grids at 3 GHz and the [four finer grids for A](../../PO_REVIEW_9/R1/refined/README.md) and [B](../../PO_REVIEW_9/R4/refined/README.md) at 5 GHz. A level passes the screen if its whole-surface range is at most 0.5 dB, without using the coupled estimates. These are Round 9 controls, kept fixed to diagnose the reported exceptions. Further refinement is a separate test.

## What the split measures

Define T and H as the coupled finned and bare amplitudes and R and P as the corresponding whole-surface amplitudes. They share an aft origin and are complex fields in meters. All subtractions precede conversion to dBsm.

- The total discrepancy is e = T − R.
- The bare discrepancy is b = H − P.
- The increment discrepancy is i = (T − H) − (R − P). This includes changes in the current everywhere on the vehicle when the fins are added.
- The identity e = b + i gives |e|² = |b|² + |i|² + 2 Re(b i*). A negative cross term means the errors partially cancel.

The tabulated increment projection is 100 × Σ Re(i e*) / Σ |e|². It splits the cross term equally and can be negative or exceed 100% when the components cancel. This describes disagreement between two numerical solvers. It cannot identify which one caused the error or isolate a current on one part of a fin. The table uses root-mean-square amplitudes in mm.

|Samples|Grid|Total|Bare|Increment|Increment projection|Larger increment, VV / HH|
|---|---|---:|---:|---:|---:|---:|
|1,116 screened oblique|Reduced|0.896|0.482|0.763|71.8%|424 / 476|
|1,116 screened oblique|Denser|0.680|0.270|0.612|82.6%|512 / 404|
|576 broadside|Reduced|9.420|9.297|1.662|2.9%|0 / 0|
|576 broadside|Denser|9.080|9.073|0.828|0.5%|0 / 0|

Of 556 VV and 560 HH screened oblique samples, 740 reduced and 664 denser cases retain the larger increment on every control. The bare discrepancy is larger on every control in 112 and 180 cases respectively. Others depend on the grid. At broadside, a large absolute field makes a small phase offset conspicuous in mm even though the largest level error is 0.031 dB or less. The broadside terms dominate a pooled squared field error and can obscure the oblique behavior.

|Drawing, GHz|Complex amplitudes|Reduced levels|Denser levels|Whole reference with smooth bare field|
|---|---|---|---|---|
|A, 3|[Components](complex_A_3.png)|[Signed](reduced_A_3.png)|[Signed](coupled_A_3.png)|[Signed](common_A_3.png)|
|A, 5|[Components](complex_A_5.png)|[Signed](reduced_A_5.png)|[Signed](coupled_A_5.png)|[Signed](common_A_5.png)|
|B, 3|[Components](complex_B_3.png)|[Signed](reduced_B_3.png)|[Signed](coupled_B_3.png)|[Signed](common_B_3.png)|
|B, 5|[Components](complex_B_5.png)|[Signed](reduced_B_5.png)|[Signed](coupled_B_5.png)|[Signed](common_B_5.png)|

## Weak levels

A signed difference subtracts R in dBsm, phase is arg(T/R), and depth is below R's peak on the corresponding azimuth cut. The “matched” diagnostic uses T − H + P and leaves only the increment discrepancy. The “smooth” diagnostic uses T − H + G with direct GHOST on the smooth hull at 16 requested meridian intervals per wavelength. Both are diagnostic substitutions.

|Drawing, GHz, az / el, pol|D dBsm|Depth / range dB|Reduced dBsm (Δ dB / phase)|Denser dBsm (Δ dB / phase)|Reduced Δ dB, matched / smooth|
|---|---:|---:|---:|---:|---:|
|A, 3, 70° / −60° VV|−30.492|13.540 / 0.395|−31.476 (−0.984 / −5.08°)|−30.918 (−0.426 / −2.79°)|−0.330 / +0.141|
|A, 5, 65° / −60° VV|−39.115|21.456 / 0.580|−42.932 (−3.817 / −35.73°)|−41.418 (−2.302 / −19.59°)|−1.647 / −0.467|
|B, 5, 60° / −60° VV|−37.053|21.755 / 0.239|−39.890 (−2.837 / −26.93°)|−38.871 (−1.818 / −10.89°)|−1.842 / −1.084|

At those two 5 GHz VV looks, |P| + |R − P| exceeds |R| by 19.94 dB and 18.27 dB respectively. Both reduced discrepancy components reinforce each other on all four grids. On A the bare and increment magnitudes are 1.071 and 0.833 mm against D. On B they are 1.065 and 0.898 mm. The larger component switches when integration order or angular density changes. With the denser coupled run the increment is larger against all four controls on both drawings.

The A reduced result is 3.508–4.088 dB low across those four grids and outside the 0.5 dB screen. The B result is 2.837–3.075 dB low. B exceeds 3 dB before rounding against two of the four controls, by 3.075 and 3.004 dB. The count on 1,728 samples against D is zero misses at depths under 10 dB (1,444 samples), zero at 10 to under 20 (244) and four at 20 to under 30 (40), all from that one A look. The denser grid and both diagnostics have zero misses against D in each depth group. At the 1,692 screened samples neither substitution gains or loses a 3 dB pass. Smooth makes the absolute level error larger on 680 reduced and 852 denser samples. Its screened count above 0.5 dB falls from 144 to 124 and from 80 to 68 respectively.

## One sign reversal

At 5 GHz, 30° azimuth, −60° elevation HH, D gives −28.414 dBsm for A and −28.157 for B. Their depths are 3.292 and 11.083 dB and their ranges are 0.071 and 0.117 dB. The [Round 9 comparison](../../PO_REVIEW_9/R6/README.md) ranks B higher even when every grid on A is paired with every grid on B, by +0.257 to +0.445 dB.

|Field|A dBsm (Δ dB)|B dBsm (Δ dB)|B minus A, dB|
|---|---:|---:|---:|
|Whole D|−28.414|−28.157|+0.257|
|Reduced|−28.211 (+0.203)|−28.368 (−0.211)|−0.157|
|Denser|−28.266 (+0.148)|−28.495 (−0.338)|−0.229|
|Whole D − its bare field + smooth GHOST|−28.418 (−0.004)|−28.539 (−0.382)|−0.121|

For this sensitivity test only, shift the **reference** on each drawing by G − P. The two bare P fields coincide to numerical precision. At nominal D the smooth shift is 0.548 mm. The two complete amplitudes have phases of −138.98° and +162.29°, so the same vector has different projections on them. The matched B minus A result becomes −0.121 to −0.052 dB over four whole meshes and three GHOST settings. Every one of the twelve combinations reverses the sign. Conversely substituting P into both triangular results gives positive changes on all four matched controls, +0.145 to +0.232 dB reduced and +0.094 to +0.181 denser.

Among 420 eligible single looks at 3 GHz and 408 at 5 GHz, only this repeated HH case reverses under every reference substitution. Another repeated 5 GHz comparison, 35°/0° HH, reverses in six of twelve tests, with overlapping raw level ranges. This is evidence that a common bare-field discrepancy can affect design ordering. Substitution leaves the original fin-induced current response intact, so it cannot determine the physical sign.

## Cost and decision

The three missing bare runs took 11.46, 32.74 and 38.91 CPU seconds with process peaks of 298, 623 and 624 MiB. Across both drawings and frequencies, reproducing all matched triangular bare controls would add 46.33 CPU seconds to the 86.39-second reduced runs or 138.43 seconds to the 348.29-second denser runs. Sequential peak memory stays at 603 and 1,474 MiB respectively. The direct [smooth controls](../../PO_REVIEW_9/R3/timing.csv) at the highest setting cost an additional 64.69 CPU seconds across both frequencies, shared between drawings, and peak at 1,087 MiB. The matched diagnostic also requires access to the whole-surface bare result.

Keep the substitutions as diagnostic checks. The oblique comparison supports work on the coupled response to fitting the fins. For close rankings, check complex agreement on the bare hull as well as mesh convergence of the final levels.
