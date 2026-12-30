# R1 · Compress the two-way interaction with the round sections

**Compressing the two-way interaction cut total CPU time 36.0% on the four paired 3 and 5 GHz cases, with maximum change of 1.68 × 10⁻⁹ dB and essentially unchanged peak memory.**

[All complex-field checks](agreement.csv) · [Ranks and residuals](ranks.csv) · [Signed levels](levels.csv) · [Costs](timing.csv) · [Depth](bands.csv) · [VV and HH cuts](cuts.csv) · [All and screened](by_run.csv)

Run `bash PO_REVIEW_10/R1/run.sh` in this review checkout. It rebuilds the external numerical kernels, executes both implementations in separate processes on the two drawings and scores the saved independent controls. Codex built the connected solver, new compression and whole-surface controls outside GRIM. The end operators are GHOST's. No measured truth enters this comparison.

## Change to the solver

The original [cyclic calculation](../../PO_REVIEW_7/R4/direct_sector.py) divides the fin region into four symmetry sectors. It keeps shared currents at the fin roots and matches normal current to the round sections at two circular seams. For each angular order m, let A denote the tested round-section matrix, C the band coupling at m and Ct its partner at −m. The old update solves with one right-hand side for every band unknown in the sector. Its contribution to the band matrix is Ctᵀ A⁻¹ C. The earlier [interpolation](../../PO_REVIEW_7/R4/compress.py) saves work in building C. It remains active on both paths.

I changed only that matrix product. The [new calculation](solver.py) approximates C by L B and Ct by T D, with B and D containing selected rows. It computes Dᵀ (Tᵀ A⁻¹ L) B. The solve now needs one column per retained row. The transpose pairs opposite modes without conjugation. At zero order the small central matrix is symmetrized. The band assembly, right-hand sides, meridian factorization, edge constraints and final current solves are unchanged. No bare field is added or subtracted.

To select rows, randomly distribute signed band columns into 80 buckets, with 144 and 256 as fallbacks. The seed is 810. Pivoted QR on the transposed sketch picks end rows down to 2 × 10⁻¹² times the leading diagonal magnitude. Test six fresh dense columns against the uncompressed coupling. Retry if the sketch has less than 13 rows to spare or the relative residual reaches 5 × 10⁻¹⁰. Stop with an error if no sketch passes. This test can miss an unrepresented direction. The end-to-end comparison below checks all actual incident fields, both angular limits and all 136 physical root edges.

## Cases

Both 96 × 8 inch PEC vehicles have four swept fins on the aft taper and point along +z. [Drawing A](../../PO_REVIEW_9/R1/README.md) uses 76.2 mm span, 4,896 band triangles and 7,424 unknowns. [Drawing B](../../PO_REVIEW_9/R4/README.md) uses 93.13 mm span, altered sweep and offset, 5,168 triangles and 7,832 unknowns. Each has 550 meridian intervals, with 1,856 or 1,958 band unknowns per sector. The solve includes both angular limits ±16 and ±24. Azimuth is 0° to 355° by 5° from +x toward +y, elevation −60°, 0° or +60° from the waterline, VV and HH. The four 90° sectors repeat.

The direct-product comparison isolates numerical error due to compression. The separate physical comparison uses the Round 9 whole-surface quadrilateral solutions. D is nominal with 40,320 panels for A and 40,920 for B. Use all six grids at 3 GHz, and the [A](../../PO_REVIEW_9/R1/refined) and [B](../../PO_REVIEW_9/R4/refined) four-grid follow-ups at 5 GHz. Accept a maximum minus minimum of 0.5 dB or less. Signed differences subtract the indicated control. Depth uses D's maximum on the same cut and polarization. Counts above 3 dB use unrounded absolute differences. A mesh range cannot bound common physical bias.

## End-to-end cost and accuracy

|Drawing and frequency|Direct CPU s|Compressed CPU s|Direct / compressed peak MiB|Largest change from direct at either cap|Largest screened difference to D|
|---|---:|---:|---:|---:|---:|
|A 3 GHz|63.80|41.25|1,184 / 1,197|1.87 × 10⁻¹⁰ dB|0.426 dB|
|A 5 GHz|70.74|47.21|1,204 / 1,188|8.45 × 10⁻¹⁰ dB|1.189 dB|
|B 3 GHz|69.35|45.20|1,444 / 1,444|5.79 × 10⁻¹⁰ dB|0.285 dB|
|B 5 GHz|76.85|46.13|1,481 / 1,482|1.68 × 10⁻⁹ dB|2.508 dB|

One Linux worker per solve, under shared load, one run per setting. The uncompressed and compressed runs used 280.74 and 179.79 CPU seconds from band setup through both angular limits, a saving of 100.95 seconds. Recorded elapsed times sum to 318.12 and 195.24 seconds. Compilation, imports, archive writing and plotting are outside these timers. The largest increase in process peak was 12.26 MiB on A at 3 GHz. The full band matrices are still dense.

The sketch retained 37–89 rows. The largest test residual was 4.16 × 10⁻¹¹. Maximum relative norms of the difference from the direct calculation were 2.44 × 10⁻¹³ for the field and 3.80 × 10⁻¹¹ for the root coefficients. Increasing the cap from ±16 to ±24 on the compressed runs moved no level by more than 0.0154 dB. This check isolates one numerical setting.

[Compression error A 3](roundoff_A_3.png) · [A 5](roundoff_A_5.png) · [B 3](roundoff_B_3.png) · [B 5](roundoff_B_5.png) · [Levels versus D A 3](level_A_3.png) · [A 5](level_A_5.png) · [B 3](level_B_3.png) · [B 5](level_B_5.png)

Neither implementation missed 3 dB against any of the independent controls on the 1,692 eligible samples out of 1,728. The change gained and lost zero passes, and 80 samples remained outside 0.5 dB against D. Counting depths under 10, 10 to under 20 and 20 to under 30 dB, the screened totals are 1,440, 228 and 24. PO missed 628, 144 and 24. The tab GHOST option missed 436, 172 and 24. The tab used 14,752 and 15,072 triangles.

At 5 GHz on B, 60° azimuth and −60° elevation VV, D gives −37.053 dBsm at 21.755 dB down with a 0.239 dB range. Both implementations give −38.871 dBsm (−1.818 dB). On A at 65°/−60° VV, D gives −39.115 dBsm at 21.456 dB down with a 0.580 dB range. Both give −41.418 dBsm (−2.302 dB). This latter sample remains outside the original screen. See [R3](../R3) for the additional independent checks. I would keep this acceleration in the external solver for these angular orders and continue comparing the uncompressed product when changing the problem size.
