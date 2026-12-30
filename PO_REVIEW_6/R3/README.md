# R3 · Submitted bevels, frequency splits and compiled phase sums

**The new bevel rule improved the isolated second reflection and the split rule removed all 412 observed rocket shifts above 0.000001 dB, but the repeated corner still lost three net screened looks against whole-body full wave.**

[Corner levels](corners.csv) · [Counts](corners_summary.csv) · [Depth](corners_depth.csv) · [Rocket levels](rocket.csv) · [Counts](rocket_summary.csv) · [Depth](rocket_depth.csv) · [Cost](timing.csv) · [Compiled comparison](phase_rocket.csv) · [Kernel checks](phase.csv)

Codex built the comparisons outside GRIM. [The driver](replay.py) reads separate Git archives on the PO branch. The labels old, bevel, split and native mean [c44a60f4](https://github.com/14cole/20261028_GRIM/tree/c44a60f4289a477926721adc829b2c372f83be0b), [b06e2aa8](https://github.com/14cole/20261028_GRIM/tree/b06e2aa8676a27a336e9499051c8298bbcd0735f), [1c7f5215](https://github.com/14cole/20261028_GRIM/tree/1c7f521534e6c12855319d259b890310b74055d9) and [596312f7](https://github.com/14cole/20261028_GRIM/tree/596312f7cd24237c1eed5d1fa55338bdf1d68f03). Fallback is the same last revision with its native phase switch off for this process. Every difference is test minus reference. Depth is below the reference peak over azimuth for the same frequency, elevation, case and polarization. An error must exceed 3 dB in absolute value to count as a miss. All cuts include VV and HH. Azimuth runs from +x toward +y, elevation upward from the waterline.

## 1. Flat faces with a shallow bevel

Use the [closed PEC corner](../../PO_REVIEW_2/R8/corner.py) of Round 2, with interior arms 145 and 107 mm, wall thickness 14 mm and height 90 mm. Each arm has one flat face followed by one outward bevel. The repeat uses the original 8° bevel over 26 mm on both arms. The new wide bevel is 4.5° over 64 and 52 mm. The low control uses the wide dimensions at 0.8°, below the submitted 1° cutoff. Also test changing the diagonal in every quadrilateral. Use 20° to 70° azimuth by 2.5°, elevations 0° and 15°, 3 and 5 GHz, two bounces.

Subtract the complex one-bounce result from the two-bounce field. The independent second-reflection calculation clips rays to the opposite arm, integrates in height analytically and uses 16,384 midpoint strips on each of the four faces. Reducing that to 4,096 strips gave maximum changes of 0.00237, 0.00132 and 0.00110 dB or less for repeat, wide and low respectively. This tests implementation of the second reflection only.

| Case, 44 triangles | Largest absolute error before / after, dB | Median before / after, dB | Misses before / after | Plot |
|---|---:|---:|---:|---|
| Repeat | 1.623 / 0.272 | 0.941 / 0.023 | 0 / 0 of 168 | [8°](repeat_double.png) |
| Wide | 2.679 / 0.090 | 0.376 / 0.014 | 0 / 0 of 168 | [4.5°](wide_double.png) |
| Low | 0.412 / 0.412 | 0.176 / 0.176 | 0 / 0 of 168 | [0.8°](low_double.png) |

On the new wide bevel the largest corner-normal deviation fell from 2.5105° to under 0.000002°. On the low control it stayed at 0.4469°. All three cases also gave zero misses on reversing diagonals.

![Wide bevel, second reflection](wide_double.png)

For the repeat only, compare the **total** to [Codex's external closed-surface reference](../../PO_REVIEW_2/R8/wave.csv), fine electric field integral equation (EFIE), 2,444 triangles. Require a range ≤0.5 dB across EFIE and combined field integral equation (CFIE) on 1,520 and 2,444 triangles. This numerical spread does not bound physical error. Crosses on the [total plot](repeat_amp.png) mark failed samples.

The total on 44 triangles had 3 → 6 misses on the 145 screened looks, with two gains and five losses. These misses were all 0–10 dB down, VV 1 → 3 of 84 and HH 2 → 3 of 60. The remaining screened HH sample was 10–20 dB down and passed both. The 23 unscreened looks had 4 → 0 misses. Counting every sample would reverse the apparent direction of improvement. On 824 triangles screened misses rose from three to five. Reversing the diagonals on each mesh kept these counts. This confirms the field limitation even though the isolated reflection is closer.

| Case · GHz · az / el / pol | Reference dBsm | Before dBsm | Δ dB | Submitted dBsm | Δ dB | Depth dB | Range dB |
|---|---:|---:|---:|---:|---:|---:|---:|
| Wide, second · 5 · 32.5° / 15° HH | −14.745 | −12.066 | +2.679 | −14.742 | +0.003 | 2.080 | 0.00042 |
| Low, second · 3 · 22.5° / 0° HH | −9.176 | −8.764 | +0.412 | −8.764 | +0.412 | 3.793 | 0.00002 |
| Repeat, total · 3 · 65° / 15° VV | −13.338 | −16.320 | −2.983 | −17.431 | −4.093 | 5.943 | 0.114 |
| Repeat, total · 5 · 65° / 15° HH | −17.068 | −13.810 | +3.258 | −14.948 | +2.120 | 7.284 | 0.324 |

## 2. A frequency alone and in a list

The 3,664-triangle example rocket is 60 inches long and 6 inches across. Use the original Exodus geometry, initially bare and then with the supplied dielectric 100 mil coating over the whole exterior. All bounces are automatic. Test 24 azimuths from 2° through 347° by 15°, elevations 0° and 17°. Run 6.58, 1.19, 10 and 3.77 GHz in that order, reverse the list and solve each frequency by itself. The comparator is the standalone result of the same revision and coating. Its expected numerical difference is zero. Absolute physical accuracy is unknown.

| Case | Shifts above 0.000001 dB before / after | Largest shift before, dB | Misses over 3 dB | Plots |
|---|---:|---:|---:|---|
| Bare | 206 / 0 of 384 | 1.988 | 0 / 0 | [Lower pair](bare_1.19.png) · [Upper pair](bare_6.58.png) |
| Dielectric | 206 / 0 of 384 | 1.536 | 0 / 0 | [Lower pair](dielectric_1.19.png) · [Upper pair](dielectric_6.58.png) |

At 347°/0° VV, 3.77 GHz, the bare level was −27.144 dBsm alone and −29.132 in the old group (−1.988 dB, 31.496 dB down). Coated was −27.500 alone and −29.036 in the old group (−1.536 dB, 30.295 dB down). Both the split and final revisions recovered the standalone values within 0.000001 dB. The reversed order is a correlated control. Neither order lost any looks within 3 dB. The columns amp and reverse in the rocket tables identify the two group orders. The first group is the baseline for the gain and loss columns there.

This test exercises splitting of tubes on a curved target. A separate low-step visibility error on slotted bodies can still produce a frequency-list effect.

## 3. Compiled triangle integral

[Levels and errors](phase_rocket.csv) · [Counts](phase_rocket_summary.csv) · [By depth](phase_rocket_depth.csv) · [Lower bare](phase_bare_1.19.png) · [Upper bare](phase_bare_6.58.png) · [Lower coated](phase_dielectric_1.19.png) · [Upper coated](phase_dielectric_6.58.png)

On the 768 co-polar rocket comparisons, the compiled path differed from 1c7f5215 by at most 2.29 × 10⁻¹⁵ m and 1.07 × 10⁻¹³ dB. At the largest dB difference, 6.58 GHz, 107°/17° VV on the coated rocket, −53.4707391460984 became −53.4707391460983 dBsm (+1.07 × 10⁻¹³ dB, 48.030 down). The fallback path also stayed within 5.76 × 10⁻¹³ dB of 1c7f5215. All depth bands had zero misses over 3 dB for both paths. Here the target is numerical equivalence at zero difference.

The [independent phase check](phase.py) tests 1,536 triangle means. For distinct corner phases p the analytic mean is twice the sum over corners of exp(i p) divided by the two corresponding differences in i p. At repeated phases use the analytic limits. Repeating at 70 and 100 decimal digits gave identical double-precision values.

The compiled and NumPy calculations differed by at most 4.45 × 10⁻¹³ in the dimensionless complex mean. Against the independent value, the largest error for each was 6.67 × 10⁻¹¹ immediately below the 0.001-radian threshold for the shared truncated series. Checks included repeated vertices in phase, nearly cancelling integrals, large offsets and the fallback to standard trigonometric functions at very large phase. [Twenty-eight block and mask tests](blocks.csv) from zero to 2,049 triangles with randomly ordered frequencies changed the sums by at most 1.54 × 10⁻¹⁴ in absolute value versus the Python calculation. Cancellation was honored at the second chunk of a 4,001 × 501 test.

Both the Linux and Windows native phase files and their source matched the respective release manifest hashes. I verified the shipped Windows DLL exports ghost_phase_sums. All numerical runs here used Linux. I have no native Windows runtime result.

## Resources and reproduction

The [single-worker timings](timing.csv) include mesh setup through the first joint frequency call, with default NumPy and BLAS limited to one thread. They exclude imports, secondary controls and storage. RSS is cumulative within a process per revision. The eight corner jobs together took 27.27 CPU s before the bevel change, 24.77 s after and 22.90 s with the final submission. Summed wall seconds were 39.97, 49.56 and 54.46 on the loaded host, with 140.1, 136.7 and 140.2 MiB cumulative peaks. For both rocket calls together CPU time was 8.09 → 8.84 → 7.91 seconds from bevel to split to native, with 207.4 → 208.3 → 206.8 MiB peaks. Single observations under variable load cannot establish a general speed advantage.

Use Linux x86-64, Git, the project Python environment, NumPy, pandas, Matplotlib 3.7+ and mpmath. Run `bash PO_REVIEW_6/R3/run.sh` from the review root. It fetches the four pinned objects if needed, loads their code separately, reads the archived Round 2 reference and reproduces the new calls, plots and checks. For stored data alone run `python -B PO_REVIEW_6/R3/check.py`. The NPZ arrays use azimuth, elevation, frequency and polarization (VV, HH). The control files prepend a strip-count axis. This work modifies no application file.
