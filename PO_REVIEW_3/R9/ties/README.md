# R9 follow-up · A tie between mirror frames

**Averaging the two tied frames removed the original 3.608 dB face-order jump and kept every tested change below 3 dB at 1.90 times the CPU cost on tied inputs.**

Run `bash PO_REVIEW_3/R9/ties/run.sh` from the review root on Linux with the GRIM dependencies. The [replay](replay.py) checks the [original face-order counterexample](../order.csv) against a new solve to 0.00000001 dB. Codex built the trial and controls outside GRIM at `c7edff98`. The results test repeatability. Absolute physical uncertainty of each PO response remains unknown.

[All levels, shifts and depths](levels.csv) · [Gains and losses by test and polarization](summary.csv) · [Counts by stock depth](depth.csv) · [Relative phase and cancellation](phase.csv)

## One change to R9

The [earlier trial](../README.md) sometimes found identical sorted vertex sets for the two horizontal mirror frames. When that happens, remove the tie break based on triangle order. Evaluate both frames with the existing R9 constrained planar preprocessing, reflecting x and replacing azimuth by 180° minus azimuth in the second. Use (A + B) / 2 on the two **complex** radar-frame amplitudes, separately for VV and HH, before conversion to dBsm. No sign or phase is fitted. If the vertex sets differ, keep the previous single-frame path.

- Both frames rotate or reflect about the same origin. For each sampled direction and vertex, the difference of the two geometric phases 2k d·x was at most 4.66 × 10⁻¹⁴ rad. The electric V vector reflects with the geometry, H has an extra minus sign. The basis check agreed to 3.34 × 10⁻¹⁶ per component. H changes sign on transmission and reception, leaving HH unchanged. This formula applies here to co-polar components only.
- Use bare metal, automatic bounces, one worker and 10 GHz throughout. The original example has 3,664 triangles. Repeat [the R9 cut](../inputs.py) at 60° elevation and 14 azimuths, swap faces 0 and 26, reflect, turn by 33° or independently flip 1,082 diagonals.
- The held-out control is a closed U-shaped extrusion with 28 triangles, 480 × 180 × 96 mm overall, 30 mm side walls and a 42 mm end wall. Use 27° elevation and azimuths 0°, 11°, 27°, 43°, 58°, 75°, 85°, 90°, 97°, 110°, 134°, 161°, 207°, 262°, 270°, 313°. The seeded face shuffle deliberately reverses the old tie choice. Also mirror, turn and flip 14 diagonals. In a separate test divide every triangle into four at its midpoints.
- Unchanged-input controls use asymmetric R11 mesh 101 (620 triangles, 29° elevation) and the 112-triangle subdivision. The new midpoint vertices break the mirror tie despite unchanged physical geometry. Both single-frame outputs matched the earlier method. Depth uses the base peak of each method on the sampled azimuths at fixed polarization. Every transformation targets exactly zero change, including at weak levels.

## What changed

The table counts absolute movement over 3 dB relative to the same method on the original mesh. The two tied cuts supply 60 samples per transformation, plus 32 quartered channel samples. Each test includes both polarizations.

| Change | Comparisons | Stock VV / HH | Previous R9 VV / HH | Two frames VV / HH |
|---|---:|---:|---:|---:|
| Face order | 60 | 0 / 0 | 0 / 1 | 0 / 0 |
| Mirror | 60 | 1 / 2 | 0 / 0 | 0 / 0 |
| Turn | 60 | 0 / 2 | 0 / 0 | 0 / 0 |
| Diagonals | 60 | 3 / 1 | 0 / 0 | 0 / 0 |
| Midpoint quarters | 32 | 0 / 0 | 0 / 0 | 0 / 0 |

The paired path recovered one pass against R9 and nine against stock, losing none. Stock missed 6/43 at 40–50 dB down and 3/8 at 50–60. R9 missed 1/43 at 40–50. All 221 shallower comparisons passed each method. The exact ties gave identical paired outputs under face order, reflection, turn and diagonal exchange. The channel subdivision reverted to the single-frame branch and still changed the answer by up to 1.963 dB.

| Case | Method | Original dBsm | Changed dBsm | Signed dB | Depth dB |
|---|---|---:|---:|---:|---:|
| Example, swap, 89°/60° HH | Stock | −34.352 | −34.352 | 0.000 | 47.540 |
| Same | R9 | −28.331 | −31.940 | −3.608 | 41.470 |
| Same | Two frames | −29.956 | −29.956 | 0.000 | 43.097 |
| Channel, quarters, 313°/27° HH | Stock | −51.415 | −49.446 | +1.970 | 48.606 |
| Same | R9 | −50.984 | −52.948 | −1.963 | 48.139 |
| Same | Two frames | −50.984 | −52.948 | −1.963 | 48.139 |

![Level after transformation and signed change over azimuth](levels.png)

## Cancellation and cost

Compare the magnitude of the complex mean with the mean of the magnitudes. The positive cancellation loss is 20 log₁₀((|A| + |B|) / |A + B|). It reached 0.399 dB on the example at 81°/60° VV. The frame levels were −33.161 and −33.781 dBsm, 34.51° apart in phase. Their coherent mean gave −33.865 dBsm. The channel phase gap stayed below 0.000002°. The check of common coordinates does not force agreement between two different numerical integrations. Stronger cancellation is possible elsewhere.

![Inter-frame phase difference and cancellation over azimuth](phase.png)

On the 60 original levels, the maximum shift from R9 was 1.625 dB. Five of those levels still moved by over 3 dB from stock. The largest change was +7.017 dB at 222°/60° HH on the example, −42.484 to −35.467 dBsm, 55.672 dB below the stock peak. Improved repeatability leaves that discrepancy unresolved.

| Method | Tied cases CPU s | All CPU s | All elapsed s | Peak process MiB |
|---|---:|---:|---:|---:|
| [Stock](cost_stock.csv) | 6.37 | 7.13 | 17.91 | 132.1 |
| [Previous R9](cost_signed.csv) | 7.49 | 8.37 | 22.00 | 126.0 |
| [Two frames](cost_pair.csv) | 14.25 | 15.31 | 39.72 | 126.3 |

Ten tied inputs required 20 solves instead of ten. The two single-frame controls used one solve each. The extra cost on tied inputs was 6.76 CPU seconds over R9. Peak memory rose about 0.4 MiB against R9 in this run. Timings include preparation, coordinate checks and fields in a fresh process per method on a shared Linux host. Each was measured once. This is a narrowly tested remedy for exact vertex ties. It does not address nearly symmetric meshes, arbitrary subdivision, or cross-polar signs.

[Stock complex fields](fields_stock.npz) · [R9 fields](fields_signed.npz) · [Paired and individual frame fields](fields_pair.npz)
