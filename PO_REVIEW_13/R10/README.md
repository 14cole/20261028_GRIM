# R10 · Does enforcing the radiated power identity settle order 6?

**Replacing the radiation term in the order-6 matrix gains zero passes at 3 dB and leaves the finest +60° HH pair 7.566 dB below the smooth control.**

|Far orders|±6 levels and differences|Phase error and shift|Power comparisons|Other orders fixed|
|---|---|---|---|---|
|2 and 3|[Pair](pair_Q246.png)|[Phase](phase_Q246.png)|[Power](power_Q246.png)|[Diagnostic](diagnostic_Q246.png)|
|4 and 5|[Pair](pair_Q446.png)|[Phase](phase_Q446.png)|[Power](power_Q446.png)|[Diagnostic](diagnostic_Q446.png)|

Run `bash PO_REVIEW_13/R10/run.sh` from the review checkout to rebuild matrices, power tests, tables and plots. For the saved fields alone use `python -B PO_REVIEW_13/R10/check.py`. Codex built the projection, power test and independent magnetic control outside GRIM. The smooth combined and electric controls use GHOST. These are numerical tests on a single bare hull, without a measured uncertainty bound.

## Geometry and references

Use [R1's bare 96 × 8 inch PEC drawing A](../R1) at 10 GHz, with 871 meridian intervals and 96 angular cells. There are 83,616 quadrilaterals, 167,136 currents and 1,741 unknowns per angular block. Q246 through Q546 change far integration from two to five Gauss points per coordinate while keeping nominal near and singular orders 4 and 6. Incident and receiving waves for the field comparison remain at order 4.

The nose points along +z with the origin aft. Azimuth goes from +x toward +y by 5° from 0° through 355°. Elevations are −60°, 0° and +60° from the waterline, VV and HH. All 432 samples include azimuthal repeats. The smooth hull has just six distinct channels. The nominal combined and companion electric equations use the same [1,019-interval GHOST grid](../../PO_REVIEW_11/R2). The third control is the [1,320-node magnetic solve](../../PO_REVIEW_11/R1) used in R1. [R2](../R2) separately tests a finer magnetic grid.

The pair level is 10 log₁₀(4π |F₆ + F₋₆|²) in dBsm. The diagnostic keeps every other complex contribution at [Q346](../../PO_REVIEW_12/R9) and substitutes the indicated pair before calculating the complete level. The two measures have separate smooth references. Errors subtract the smooth nominal, and shifts subtract the original calculation of the same rule. Phase differences use the principal argument of the complex ratio. Each smooth azimuth cut has constant level, so depth is measured from the highest elevation response of that polarization and quantity. Count absolute errors strictly above 3 dB before rounding.

[All levels](levels.csv.gz) · [0° cuts](cuts.csv) · [Summary](summary.csv) · [Depth](depth.csv) · [Channels](channels.csv) · [Power](power.csv.gz) · [Matrix checks](operators.csv) · [Linear solves](solves.csv) · [Radiation rules](rules.csv)

## Independent radiation integral

The negative imaginary part of the outgoing scalar Green function equals the plane-wave integral of its propagating component. For displacement **r** and wavenumber k,

$$
\frac{\sin(k|\mathbf r|)}{4\pi|\mathbf r|}=
\frac{k}{16\pi^2}\int_{S^2}\exp(i k\hat{\mathbf s}\cdot\mathbf r)\,d\Omega.
$$

For the closed surface, integration by parts of the surface divergence terms removes the longitudinal component. Adjacent panel fluxes cancel on common edges. The two transverse polarizations then give the radiation matrix in [R1's angular convention](../R1/field.py). Write M = 96 and b for the unnormalized order-6 plane-wave drive. Its first 871 entries include the same bisector phase factor as R1. The factor 1/M accounts for the unnormalized angular sum.

$$
-\operatorname{Im}Z_6 =
\frac{k}{16\pi^2 M}\int_{S^2}\sum_{p=1}^2 b_p b_p^H\,d\Omega
\quad\simeq\quad
G=\frac{k}{8\pi M}\sum_j w_j\sum_{p=1}^2 b_{jp} b_{jp}^H.
$$

The [radiation calculation](radiate.py) uses Gauss–Legendre integration in sine of elevation. Rotating by one angular cell changes the projected drive by a scalar phase that cancels in its outer product. The 96-point azimuth rule thus needs one representative azimuth. Testing a half-cell shift also checks the residual dependence on that choice. G320 uses 320 elevation nodes, azimuth 0° and panel drive order 4. G364 uses 364 nodes, 1.875° and order 5. The two settings change together. The matrices agree to 1.41 × 10⁻¹⁰ in relative Frobenius norm. The imaginary residue of each is below 9 × 10⁻¹⁶ relative. Use the real part of the positive semidefinite Gram matrix.

The [field calculation](energy.py) keeps the original real part of each Z and solves again with its imaginary part replaced by −G. For each of the three solutions x, evaluate all three quadratic forms xᴴHx with H equal to the native −Im Z, G320 or G364. These are scaled modal powers. Their ratios cancel the common normalization. The CSV's native bias compares the native form against G364 on the same current. The radiated shift compares G364 on the new and original currents. Evaluating G364 against itself gives zero bias by construction. G320 versus G364 differs by at most 1.51 × 10⁻⁹ relative on all sampled currents. Replacing G320 with G364 in the solve changes pair levels by less than 0.000005 dB and phases by less than 0.000027°.

## Power and field results

The matrix column measures the relative Frobenius discrepancy of −Im Z against G364. The next two columns give maxima of absolute percentage differences over the 432 samples. The last columns compare the original and G364 equations.

|Rule|Matrix|Original power bias|Radiated shift|Condition before → after|Pair misses before → after|Diagnostic misses before → after|
|---|---:|---:|---:|---:|---:|---:|
|Q246|0.00016408|0.16609%|0.25506%|185,937 → 621,759|0 → 72|0 → 0|
|Q346|0.000003617|0.00486%|0.00382%|2,445,700 → 2,447,704|72 → 72|72 → 72|
|Q446|0.000003614|0.01942%|0.01346%|2,478,182 → 2,487,833|72 → 72|72 → 72|
|Q546|0.000003614|0.01943%|0.01347%|2,479,598 → 2,489,258|72 → 72|72 → 72|

The largest Q546 power bias is at +60° VV. Its pair phase error rises from +171.094° to +173.576°. At +60° HH the original power bias is just +0.00312% while the pair level drops another 0.312 dB. The radiated power integrates all outgoing directions for an incident state. It places little restriction on a particular weak monostatic amplitude or its phase.

All examples use azimuth 0° and elevation +60°. The last column gives signed changes from the corresponding original field. Differences in parentheses subtract the smooth control.

|Rule, quantity|Smooth dBsm|Depth / spread dB|Original dBsm (Δ dB)|G364 dBsm (Δ dB)|Shift dB / degrees|
|---|---:|---:|---:|---:|---:|
|Q246 VV pair|−43.815|55.005 / 0.016|−46.370 (−2.555)|−52.799 (−8.984)|−6.429 / +28.332°|
|Q346 HH pair|−45.144|53.892 / 0.037|−52.532 (−7.388)|−52.613 (−7.469)|−0.081 / −0.227°|
|Q546 HH pair|−45.144|53.892 / 0.037|−52.398 (−7.253)|−52.710 (−7.566)|−0.312 / −0.872°|
|Q546 VV pair|−43.815|55.005 / 0.016|−41.878 (+1.937)|−41.867 (+1.947)|+0.011 / +2.482°|
|Q546 HH diagnostic|−47.018|64.667 / 0.146|−42.189 (+4.829)|−42.141 (+4.876)|+0.047 / +0.601°|

Each G364 pair run misses 0/144 at 0–10 dB down, 0/144 at 20–30 dB and 72/144 at 50–60 dB. On Q246 the failure is VV. The higher orders miss HH. For the fixed-remainder diagnostic every rule misses zero of 144 at 0–10, zero of 144 at 40–50 and zero of 72 at 50–60 dB. Only Q246 passes all 72 at 60–70 dB. The higher three orders miss all 72. Those 72 represent one repeated smooth channel. Q546 absolute discrepancy increases on 288 pair samples and 360 diagnostic samples. Across all rules G364 gains zero passes, loses 72 pair passes on Q246 and changes no diagnostic decisions.

## Cost and decision

G364 construction costs 47.29 CPU seconds, 47.83 elapsed and 194 MiB process peak, shared across the four real parts. G320 adds 29.33 CPU seconds, 39.60 elapsed and 189 MiB as a separate check. The follow-up process takes 8.55 CPU seconds and 612 MiB peak for all twelve solves and power contractions. The G364 solves alone take 0.45–0.54 CPU seconds each. [R1](../R1/timing.csv) reports the original matrix costs separately. The runner stores about 243 MB of temporary matrices, excluding filesystem overhead.

The power identity supplies an independent check on the radiation part. The real part, the current basis and the faceted boundary remain shared. This test leaves the large phase discrepancy in place and cannot distinguish those remaining causes. It establishes neither a physical resonance nor a GRIM defect. There is no demonstrated benefit on this hull to take to a second drawing.
