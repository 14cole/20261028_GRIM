# R2 follow-up · Which diagonals matter at 10 GHz?

**Reversing fin diagonals alone moved 160 of 288 oblique samples by more than 3 dB, and the planar wall alone moved 76 even with the same exterior.**

[Level and signed difference](change_full_10.png) · [All samples](levels.csv) · [Depth](bands.csv) · [Cuts](cuts.csv) · [Cost](timing.csv) · [Main reference study](../README.md)

Run `bash PO_REVIEW_8/R2/diagonals/run.sh` to repeat the two additional solves. Codex built the full-wave solver and these controls outside GRIM. Compare with the unchanged and fully reversed runs stored in R2. The same 96 × 8 inch rocket, 6,864 band triangles, 10,392 unknowns, 733 end intervals, modes through ±40 and high integration rule are used throughout. Azimuth 0° to 355° by 5° runs from +x toward +y. Elevation −60°, 0° and +60° from the waterline, VV and HH. Counts include repeated fourfold sectors. Signed changes subtract the original band 6 level. Depth uses the peak over azimuth on that cut.

[Mesh checks](run.py) verify the vertex sets and the planarity of every wall panel. The wall reversal changes the discrete current space on the same shape. The fin reversal can also change the piecewise-planar interpolation of warped panels. Neither establishes an implementation defect. The changes interact and are not additive.

|Reversed region|VV / HH shifts over 3 dB|Oblique median / maximum, dB|Broadside maximum, dB|CPU seconds / peak MiB|
|---|---:|---:|---:|---:|
|Wall|24 / 52|1.410 / 12.736|0.009|262.25 / 2,790|
|Fins|56 / 104|3.460 / 11.956|0.180|259.21 / 2,779|
|Both|84 / 112|4.890 / 17.735|0.156|274.15 / 2,779|

At 45°/+60° HH the nominal level was −38.668 dBsm, 15.872 dB below peak. Wall reversal gave −30.293 (+8.375 dB), fins −26.713 (+11.956), both −27.058 (+11.610). The nine-level range was 15.247 dB. At 65°/0° HH the nominal was +17.003 dBsm, 2.505 down, and the fins gave +16.823 (−0.180). The range was 0.202 dB. Adding these two controls to R2's seven leaves all 144 broadside samples within 0.5 dB and zero oblique samples. Absolute uncertainty is unknown.

At 0–10, 10–20 and 20–30 dB down the respective counts over 3 dB were 44/376, 28/52 and 4/4 for wall reversal, 132/376, 24/52 and 4/4 for fins. This sensitivity reaches strong levels. These are diagnostic solves with no replacement field or claimed gain. The next mesh test should vary both the fin discretization and the spacing from the roots to the circular interfaces.
