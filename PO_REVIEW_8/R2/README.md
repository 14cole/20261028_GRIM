# R2 · Full-size 10 GHz reference

**All 144 broadside samples passed the 0.5 dB numerical screen and both tab settings passed 3 dB there, while none of the 288 oblique samples was settled well enough to score physical accuracy.**

[Tab levels and signed differences](tab_full_10.png) · [Band and diagonal](band_full_10.png) · [Integration, end mesh and modes](integration_full_10.png) · [Earlier results](earlier_full_10.png) · [All samples](levels.csv) · [Mesh sensitivity](sensitivity.csv) · [Cost and conditioning](timing.csv) · [Depth](bands.csv) · [VV and HH cuts](cuts.csv) · [Scores](by_run.csv)

Run `bash PO_REVIEW_8/R2/run.sh` from this checkout. Codex built the coupled full-wave solver outside GRIM using GHOST round-surface operators and a signed four-sector electric field integral equation for the wall and fins. See [assembly](../../PO_REVIEW_7/R4), [fixed seams](../../PO_REVIEW_7/R5) and the [new quadrature](solve.py). This uses the whole conducting exterior including the physical connections. It shares kernels and assumptions across the mesh checks and has no independent full-size measurement or whole-surface calculation. The quoted ranges test numerical sensitivity. They cannot bound absolute uncertainty.

## Test

The [PEC rocket](../../PO_REVIEW_6/R7/long.py) is 96 inches long and 8 inches in diameter along +z. The first 10 inches form the aft taper, followed by a cylinder and a 24 inch tangent ogive. The four swept fins at 12°, 102°, 192° and 282° replace skin over stations 2–8 inches. Their span is 76.2 mm, tip thickness 5 mm. Both tab calls use automatic bounces on the same 14,752-triangle STL at 3, 5 and 10 GHz. Here I score 10 GHz. Azimuth 0° to 355° by 5° goes from +x toward +y. Elevations are −60°, 0° and +60° from the waterline, VV and HH. The four sectors repeat for this symmetric reference.

The [submitted tab](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e) offers **Solve the round body with GHOST**. The [captured fields](parts.npz) verify that the tab computes PO on the entire shape minus PO on its extracted bare body plus GHOST on that bare body. The [observer](tab.py) verifies the complex sum within 2 × 10⁻¹² m before conversion to dBsm. The two settings reproduce the earlier 41aabfea levels at 10 GHz to within 10⁻¹⁰ dB. The coupled solver used for comparison solves for induced currents across the roots, which the tab substitution leaves to PO.

## What moved

The triangular region spans 38.1 to 215.9 mm. Band 5 has 4,896 triangles and 7,424 unknowns, band 6 has 6,864 and 10,392, band 7 has 8,992 and 13,600. The indexing boundary on band 7 moves by 0.137° to avoid a tie, without turning the target or the antenna. End mesh 16 uses 733 meridian intervals. Mesh 12 uses 550. Every solve records caps ±32 and ±40.

The nominal level is band 6, end mesh 16, ±40. The seven levels in the screen are nominal, its ±32 result and the ±40 results of the other five runs. The range is maximum minus minimum at the same look. The high rule uses seven far points, 5×5 near, 12×12 singular and 5×5 excitation. The finer rule uses twelve far points, 6×6 near, 14×14 singular and 6×6 excitation. Both keep the same seven-point projection to the round operators.

|Change|Oblique within 0.5 / 288|Over 3|Median / maximum absolute change, dB|Broadside maximum, dB|
|---|---:|---:|---:|---:|
|Band 5 to 6|36|128|2.753 / 16.208|0.031|
|Band 6 to 7|64|60|1.583 / 11.591|0.031|
|Reverse band 6 diagonals|12|196|4.890 / 17.735|0.156|
|Increase integration order again|272|0|0.069 / 2.636|0.006|
|End mesh 12 to 16|68|96|1.401 / 12.611|0.025|
|Mode cap 32 to 40|288|0|0.020 / 0.255|<0.001|

The broadside range peaks at 0.1783 dB. Oblique ranges run from 0.854 to 20.257 dB with median 7.251. Keeping both caps on all six runs or omitting band 5 produces the same pass count. Changes in fin panel diagonals can also change the interpolated surface on warped panels. [Reversing the wall and fins separately](diagonals) produced 76 and 160 shifts above 3 dB, respectively. Holding the seams fixed leaves a 12.7 mm axial interval on either side of the roots, about 0.42 wavelengths, even when increasing the band number.

Residuals below 2 × 10⁻¹⁴ coexist with a nominal end condition estimate of 8.52 × 10⁷ and a reduced matrix estimate of 8.30 × 10⁵. Accurate solution of the discrete system gives no guarantee of mesh convergence. The nominal and band 7 solves took 274.11 and 399.23 CPU seconds with process peaks of 2,788 and 3,483 MiB. The finer integration cost 89.06 additional CPU seconds and about 0.36 MiB over nominal. All six ran for 1,695.94 CPU seconds in total on single-threaded Linux workers. Elapsed times in the table overlap under shared load.

## Scores

The sample level is 10 log₁₀(4π |F|²) in dBsm for F in meters. Signed difference subtracts nominal. Depth uses the nominal peak on the same elevation and polarization cut. There is no level floor.

|Az / el, pol|Nominal dBsm|Depth / range dB|PO dBsm (Δ dB)|Option dBsm (Δ dB)|
|---|---:|---:|---:|---:|
|65° / 0° HH|+17.003|2.505 / 0.178|+17.538 (+0.535)|+17.920 (+0.917)|
|45° / +60° HH|−38.668|15.872 / 15.247|−29.043 (+9.626)|−27.622 (+11.047)|
|25° / −60° VV|−19.641|1.708 / 2.246|−20.685 (−1.044)|−21.532 (−1.892)|

The first row passes the screen. The other two illustrate why a large or small difference to one grid can mislead. On the screened broadside cut, the option gained and lost zero 3 dB passes. It increased absolute error on 120/144. Maximum error rose from 0.557 to 0.917 dB. The three-frequency tab runs took 6.13 CPU seconds for PO and 160.22 for the option, a 154.08 second increase before rounding. Both recorded a 2,027 MiB high-water mark in one process, which includes the earlier option call. Separate process costs for a two-frequency run appear in R4.

|Nominal depth, dB|All samples|PO over 3|Option over 3|PO / option over 3 against every control|
|---|---:|---:|---:|---:|
|0 to <10|376|132|116|52 / 52|
|10 to <20|52|24|28|4 / 4|
|20 to <30|4|4|4|0 / 0|

These are differences from a numerical candidate. PO exceeded 3 dB on 72 VV and 88 HH samples. The option exceeded it on 60 VV and 88 HH. Each exceeded 3 dB against all seven levels on 56 samples, possibly different ones. Across the entire grid the option gained 24 and lost 12 relative to nominal. None of the oblique rows can establish whether PO improves physically at 10 GHz.
