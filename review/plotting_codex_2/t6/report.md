PLOTTING INVESTIGATION (Codex): T6, Independent checks against analysis, published measurements and a second image former

Investigated `86a884201a89e25cbbef3b55376a9099884b41f6`. [Scripts, tables and residual maps](https://github.com/14cole/20261028_GRIM/tree/eb5f5302ed3ca3e88f445bdebca571de6f4d84d9/review/plotting_codex_2/t6) on `review/plotting-codex-2`, folder `review/plotting_codex_2/t6`, commit `eb5f5302ed3ca3e88f445bdebca571de6f4d84d9`. Linux x86-64, Python 3.12.14, NumPy 2.4.6, SciPy 1.17.1, Pillow 13.0.0, Matplotlib 3.11.2. Inputs stay outside the checkout.

**Answer**

Use coherent backprojection to check where a return is, then check its level on the original sweep at each angle and frequency. In a measured example two image formers agreed within 0.025 dB down to −30 dB of peak when given matching geometry. Using actual platform positions in one and a single elevation in the other raised the worst difference to 6.75 dB. Cross-check calibration, geometry and angle conventions before attributing a disagreement to a feature. Neither image agreement nor an exact sphere calculation validates Mask Cut isolation.

**Repeat**

After the requested setup, run this once from the repository root. The named public resources are the MIT-licensed [RITSAR toolbox](https://github.com/dm6718/RITSAR/tree/0e36d2ed50a92304c9b2c92ad1e1e46e042011e5) and its bundled AFRL GOTCHA Volumetric SAR v1.0 sample (data public release SN-07-0045, AFRL/WS-07-0528, see `examples/data/AFRL/07_Readme.pdf`), MIT [miepython 3.0.2](https://pypi.org/project/miepython/3.0.2/), and the [Sensors 20, 6023 paper](https://doi.org/10.3390/s20216023), Table 2 and Figs. 12a, 13a (CC BY 4.0, linked original figures digitized for analysis). No external code or input files in the review.

```sh
D=review/plotting_codex_2/t6
EXT=$(mktemp -d)
export PYTHONPATH="$PWD:$PWD/tools/GHOST:$EXT/modules" QT_QPA_PLATFORM=offscreen
export OPENBLAS_NUM_THREADS=1 GRIM_FFT_WORKERS=1
git clone -q https://github.com/dm6718/RITSAR.git "$EXT/RITSAR"
git -C "$EXT/RITSAR" checkout -q 0e36d2ed50a92304c9b2c92ad1e1e46e042011e5
.venv/bin/python -m pip install --no-deps --target "$EXT/modules" miepython==3.0.2
for n in 12 13; do
  curl -fLsS "https://pub.mdpi-res.com/sensors/sensors-20-06023/article_deploy/html/images/sensors-20-06023-g0$n.png" -o "$EXT/f$n.png"
done
```

**Findings**

1. **T6.1 · limit** — `GRIM_Backend/isar/backprojection.py:22–46,223–257`, RITSAR `ritsar/imgTools.py:271–336`, `images.py:40–65`. Run `.venv/bin/python "$D/images.py" "$EXT/RITSAR"`. GOTCHA pass 1 HH azimuth files 001–004, first 468 pulses × 424 tones, 9.288–9.910 GHz, mean elevation 45.748°, center 10 m × 10 m, rectangular window. Compare magnitude on the same 131 × 119 grid. With matching plane-wave geometry we expect zero difference in the continuous limit. At ≥−20 dB of RITSAR peak the worst absolute difference was 8.636 dB with 4,096 FFT bins, 1.223 dB with 16,384, then **0.016 dB** with 16,384 and explicit alignment of its endpoint-inclusive range coordinates to the DFT bins. Peak difference +0.003 dB, same location. At ≥−30 dB, worst 0.0244 dB. No empirical gain fitting. The dramatic initial difference was sensitive to the external interpolator. Check coordinates and convergence when exchanging reference images.
2. **T6.2 · limit** — same command, `GRIM_Backend/isar/backprojection.py:45–46,129–142`, `images.py:106–147`. Preserve the actual trajectory in RITSAR and compare again. Now 64 of 10,825 pixels above −20 dB differed by >1 dB, none by >3 dB. Down to −30 dB, 18 of 14,989 differed by >3 dB and two by ≥5 dB. At (2.000, −4.915) m, relative to direct spherical propagation along the measured track, GRIM was −6.754 dB and RITSAR −0.0002 dB. An independent planar sum at fixed elevation gave −6.754 dB. Using measured directions with plane waves gave −0.317 dB, while using fixed elevation and spherical waves gave −6.095 dB. Direction changes dominated there. This is a geometry approximation for an airborne collection, outside the ideal fixed-elevation far-field model. It cannot establish the frequency of such errors on a turntable. See `geometry.csv` for all 53 checks, including selected extremes.
3. **T6.3 · limit** — same command, `GRIM_Backend/isar/backprojection.py:54–67,257`. A synthetic 0 dB point at (0.75, −1.25) m peaked at (0.769, −1.271) m and −0.10543 dB. Direct evaluation at that pixel predicted −0.10542 dB. At the origin the loss was <0.00002 dB. This ordinary loss between pixels crossed 0.1 dB without a plotting arithmetic error.
4. **T6.4 · limit** — `GRIM_Backend/datasets/grid.py:861–891`, `plotting/modes/sector_stats_mode.py:51–87` and `isar/backprojection.py:244–257` under the same package. Run `.venv/bin/python "$D/canonical.py"`. Five 101 × 101 grids from 8 to 12 GHz and ±10° cover PEC spheres of 25 and 45 mm diameter, both axial polarizations of an infinite 45 mm cylinder (width in meters, dBke), and a 0.6 × 0.3 m plate (uniform-aperture physical optics). Level conversions and sector mean powers agreed to <0.0001 dB. The sphere series matched miepython to <0.000001 dB across frequency. At 10 GHz the 25 mm sphere gave −31.895 dBsm vs Table 2's −31.665, an unresolved 0.230 dB reference difference. The 45 mm sphere gave −26.524 vs −26.557. The plate gave 26.56 dBsm at 10 GHz broadside, 15.00 dBsm in sector mean power, **3.51 dBsm at the image origin**, each as predicted. Signed lobes cancel coherently. The center image sample of an extended object cannot replace the directional signature.
5. **T6.5 · limit** — `GRIM_Backend/plotting/modes/compare_mode.py:176–238`, `curves.py:19–63`. Run `.venv/bin/python "$D/curves.py" "$EXT"`. In the two published 10 GHz sphere arrangements, compare measured to simulated **near-field** values at the same angle. The chamber measurements are distinct from the single-sphere Table 2 estimates. Of 121 possible marker positions per panel, 93 and 69 survived the marker visibility test. RF scored 87.88 and 81.37. Its P95 matched the independently calculated absolute differences (11.32 and 12.56 dB). Even allowing ±2 horizontal pixels on the black curve, the full stroke thickness there and ±3 vertical pixels on the marker, 25 and 12 retained differences over 3 dB, including 10 and eight at ≥5 dB. At +4.6° in Fig. 12a the difference remained >14 dB. This sensitivity test is conditional on marker identification. Overlap can hide the closest pairs. These counts establish examples of large misses near nulls, not population rates.

**Proposed change**

Keep the plotting math here. For validation, retain the input geometry and use the second former with matching weights and bin definitions. The cost in this example includes a fourfold increase in padded FFT length over the coarse comparison. More padding alone cannot reconcile different physical models. Use the guide to distinguish a coherent pixel from sector power.

**Limits and evidence**

`reference.md` gives the derivations. `images.csv` reports thresholds and tails, `direct.csv` the propagation checks, `point.csv` the sampling control, `frequency.csv` the frequency-by-frequency canonical checks and `curves.csv` the measured comparisons. RITSAR used a Python 2 integer-division adapter for two subscripts, compensation for its |k| filter and normalization by sample count. Both formers used endpoint-linearized axes from the single-precision inputs. No autofocus, absolute GOTCHA target calibration, coordinate-survey check, finite-cylinder solver, edge diffraction, phase comparison, full-aperture or multi-polarization benchmark. Digitized curves do not establish the cause of a discrepancy. Raw chamber samples and surveyed, calibrated targets in a fixed-elevation collection would make a stronger absolute validation.

![GOTCHA residuals by reference configuration](https://raw.githubusercontent.com/14cole/20261028_GRIM/eb5f5302ed3ca3e88f445bdebca571de6f4d84d9/review/plotting_codex_2/t6/residuals.png)
