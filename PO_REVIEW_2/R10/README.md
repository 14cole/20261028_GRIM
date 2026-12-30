# R10 · Conducting round openings

**More bounces settled the ray calculation but left 145/288 mouth-sector samples over 3 dB from direct GHOST, versus 135/288 with one bounce.**

The straight bore needed 11 bounces for 95% of its sampled levels to stay within 0.5 dB of Automatic and 22 for every one. The flared case needed 20 and 44 respectively. Automatic recovered 20 single-bounce misses and lost 30 passes. On the common set where reference, one bounce and Automatic each moved by at most 0.5 dB under refinement, the net change was −9 passes out of 272. More bounces cannot account for these discrepancies. This is a limit of the tested approximation and size range.

![Convergence in the mouth sector](orders.png)

[All bounce orders](orders.csv) · [Changes relative to one bounce](transitions.csv)

| Mouth sector | One | Two | Five | Ten | Sixteen | Twenty-five | Automatic |
|---|---:|---:|---:|---:|---:|---:|---:|
| Samples still unsettled vs Automatic out of 288 | 204 | 169 | 84 | 31 | 12 | 4 | 0 |
| Misses above 3 dB vs direct GHOST | 135 | 141 | 139 | 145 | 145 | 144 | 145 |

All 288 direct mouth-sector references moved by at most 0.251 dB between grids. Automatic missed 133 of the 274 that also passed the 0.5 dB PO mesh check. Misses at 1, 3, 5 and 10 GHz were 37, 37, 31 and 40 of 72 at each frequency. Outside the mouth sector it missed 110/304, which underscores the influence of the small exterior body. These cases establish no general frequency of validity.

| Automatic, mouth sector | VV misses | HH misses |
|---|---:|---:|
| Straight | 33/72 | 44/72 |
| Flared | 30/72 | 38/72 |
| Both, 0–10 dB down | 36/104 | 61/107 |
| Both, 10–20 dB down | 16/27 | 12/22 |
| Both, 20–30 dB down | 9/11 | 9/13 |
| Both, 30–40 dB down | 2/2 | 0/2 |

| Shape, mesh | GHz | Azimuth, elevation, channel | Direct dBsm | Automatic dBsm | Error dB | Depth dB | Direct movement dB | GHOST option dBsm | Option error dB |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|
| Straight, 640 triangles | 5 | 20°, 0°, VV | −19.6782 | −33.0198 | −13.3415 | 3.6572 | 0.0023 | −19.6779 | +0.0004 |
| Straight, 640 triangles | 5 | 65°, 0°, VV | −43.9247 | −22.7124 | +21.2122 | 27.9036 | 0.1322 | −43.9721 | −0.0474 |
| Flared, 800 triangles | 3 | 35°, 0°, HH | −21.4175 | −31.5311 | −10.1136 | 4.2184 | 0.0274 | −21.4125 | +0.0050 |

![Straight bore cut at 5 GHz](straight_5.png)

## Control geometry and reference

The mouth points along +x. The circular outer wall has radius 30 mm and length 80 mm. The lip is at x = 40 mm and the flat conducting termination is at x = −20 mm, leaving a 60 mm cavity. The straight bore has radius 20 mm. In the second body the first 35 mm from the mouth narrows linearly from 20 to 13 mm radius, then stays at 13 mm. These are ideal PEC test pieces. No rotor, blades, dielectric, S bend or vehicle is represented.

Both tests sample azimuth from +x toward +y at 0° to 180° in 5° steps, elevation 0°, VV and HH, at 1, 3, 5 and 10 GHz. The **mouth sector** includes 0° through 85°. The side and back are controls. Results are whole-object fields. Exterior scattering and interference at the rim contribute to the reported differences.

Codex wrote this experiment outside GRIM. The direct reference uses **GRIM's GHOST** at [c7edff98](https://github.com/14cole/20261028_GRIM/commit/c7edff98ee165cc1e925faa015015b7656e497e1), supplied with the exact generating lines. No PO field, automatic outline or measured value enters that reference. GHOST solves the closed body using the combined-field equation. Its meridional polarization maps to radar H here. We compare two nested grids, at least 14 and 28 elements per free-space wavelength on every segment. Absolute movement in dB is the reference refinement indicator. It cannot bound shared model or quadrature error.

| Frequency (GHz) | Mouth diameter in wavelengths | Straight elements | Flared elements |
|---|---:|---:|---:|
| 1 | 0.133 | 11 → 22 | 12 → 24 |
| 3 | 0.400 | 31 → 62 | 31 → 62 |
| 5 | 0.667 | 50 → 100 | 49 → 98 |
| 10 | 1.334 | 97 → 194 | 94 → 188 |

As a scale check, the first propagating mode of an infinitely long, empty, uniform circular guide has cutoff frequency 1.84118 c / (2πa), about 4.39 GHz at radius 20 mm and 6.76 GHz at 13 mm. The finite open structures also have evanescent fields, end reflections and rim currents. Crossing that ideal cutoff provides no accuracy criterion for rays. These diameters lie below the round-duct range of the [published average comparisons](../../GRIM_Backend/docs/PO_SOLVER.md#accuracy).

## What was counted

The PO solver uses 40 or 80 equal sectors. The straight meshes have 320 and 640 triangles. The flared meshes have 400 and 800. The finer answer is scored. A change between the meshes includes the effect of polygonal geometry and ray sampling. A reference-stable sample moves by at most 0.5 dB on refining GHOST. A jointly stable sample also moves at most 0.5 dB between PO meshes at that bounce limit. Signed differences are PO minus direct GHOST. Depth is measured from the direct refined peak of the whole azimuth cut, across both polarizations at that shape and frequency. Every sample remains in the overall counts. An error of exactly 3 dB passes.

The automatic ray run carries all four frequencies together. Codex recorded each increment to the complex accumulator and added those increments by bounce order. The first term comes from a separate one-bounce call, including the usual edge treatment. The running sums are checked against Automatic on every look and against separate 2-, 5- and 10-bounce calls at 15°, 45° and 75°. This reads the bounce index from the Python caller and requires the pinned implementation. Neither ray evolution nor GRIM source files were changed. The retained [rays.csv](rays.csv) covers all 50 limits. The summaries use selected orders. The timing of a trace includes the extra checks.

The minimum persistent cap is the first order at which the level stays within 0.5 dB of Automatic through every later order up to 50. This tests convergence within the ray calculation. It cannot establish the physical accuracy of Automatic. A small remaining ray area does not imply a proportionally small error in a coherent sum.

## Independent checks of the calculation path

The [automatic profile detector](../../GRIM_Backend/po/calculation/round_body.py#L461) kept the bore, lip, flare and end-face coordinates to within 2 × 10⁻¹⁵ mm on all four meshes. A separate check writes the two 80-sided meshes as ASCII STL and calls the PO tab's public calculation entry point once with one reflection and once with one reflection and the GHOST option. This exercises the loader, coordinate transforms and output file. It compares the option to the directly meshed GHOST profiles. Both use the same underlying solver. Agreement tests the handoff and differing mesh tolerances.

The one-bounce amplitudes from the file matched the internal call exactly. On these fully round shapes the GHOST option agreed with direct GHOST within 0.078 dB on 592/592 samples. Relative to one bounce it recovered 245 misses overall including 135 in the mouth sector and lost none. Absolute error increased on three side or back samples. The two one-bounce runs together took 6.44 s. Enabling the option took the total to 74.17 s, an extra 67.73 s. The first pair raised the process high-water mark from 116 to 370 MiB. After the second pair the high-water mark was 431 MiB. This is a shared-solver check of the round-body path. No independent physical accuracy claim follows.

The largest automatic versus accumulated field discrepancy, including the selected direct cap checks, was below 1.8 × 10⁻¹⁷ m. These checks found no error in the accumulation. At 85° the 640-triangle straight bore still had 0.369% of projected illuminated area continuing past order 50. The run recorded `all_bounces=true`. The [explicit rule](../../GRIM_Backend/po/calculation/mesh_estimate.py#L1375) allows up to 1%. This exceeds the 0.3% observation in the guide on other cases. It does not measure the omitted field. The guide reports averages for larger bore diameters.

A curved S duct breaks rotational symmetry. GHOST's ordinary round-body solve cannot validate that case, and these controls supply no error estimate or validated remedy for it.

## Plots and data

The plots use the same +x axis as the input meshes. The dashed vertical line is at 90°. Crosses mark any sample with more than 0.5 dB of direct reference movement. The dashed purple line uses the GHOST option with the limit set to one.

| Body | Level and signed difference by azimuth |
|---|---|
| Straight | [1 GHz](straight_1.png) · [3 GHz](straight_3.png) · [5 GHz](straight_5.png) · [10 GHz](straight_10.png) |
| Flared | [1 GHz](flare_1.png) · [3 GHz](flare_3.png) · [5 GHz](flare_5.png) · [10 GHz](flare_10.png) |

## Repetition

Run from the root on Linux with the project dependencies, CPython, GHOST's shared libraries and Git.

```sh
bash PO_REVIEW_2/R10/repeat.sh
```

To replay the tables and plots alone, run `python PO_REVIEW_2/R10/analyze.py`. One worker per solve on a shared machine. Timings are single observations and memory is process high-water RSS through each row.

[Reference fields](reference.csv) · [Solver diagnostics](resources.csv) · [Ray trace diagnostics](traces.csv) · [Outline verification](profiles.csv) · [Entry point](tab.csv) · [Entry point timing](tab_times.csv) · [GHOST option levels](box_levels.csv) · [All scored levels](levels.csv) · [By cap](by_cap.csv) · [Frequency](by_frequency.csv) · [Depth](by_depth.csv) · [Totals](totals.csv) · [Gains and losses](transitions.csv)
