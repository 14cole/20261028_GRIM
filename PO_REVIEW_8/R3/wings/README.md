# Unequal wings on a taper

**Disconnecting the wings from the wall caused 203 misses in 575 screened looks, while removing direct wing-to-wing interaction alone caused three.**

[Azimuth plots at 3 GHz](root_offset_3.png) · [5 GHz](root_offset_5.png) · [Totals](totals.csv) · [Per-frequency results](by_run.csv)

| Method | All misses / 864 | Screened 3 GHz / 341 | Screened 5 GHz / 234 | Screened VV / 271 | Screened HH / 304 | Paired misses / eligible |
|---|---:|---:|---:|---:|---:|---:|
| Connected | 0 | 0 | 0 | 0 | 0 | 0 / 569 |
| Omit direct | 33 | 3 | 0 | 1 | 2 | 3 / 566 |
| Omit all mutual | 161 | 68 | 12 | 6 | 74 | 15 / 345 |
| Zero root flux | 240 | 75 | 37 | 15 | 97 | 36 / 415 |
| Disconnect wall | 367 | 137 | 66 | 67 | 136 | 60 / 316 |

Each miss exceeds 3 dB against the nominal whole-conductor reference. The connected solution stayed within 0.3423 dB on all 575 screened samples. Every intervention miss is therefore a loss against this baseline. Of 287 screened oblique samples the same rows missed 0, 3, 51, 64 and 162. At broadside the numbers were 0, 0, 29, 48 and 41 of 288. Keep the wall connection and the root current in a coupled calculation. Neglecting only direct mutual coupling has a small effect on the screened count, but the 33 misses overall make it unsafe to drop unconditionally.

**The altered equations can be much more mesh sensitive than the connected ones.** The paired column requires both the connected and intervened fields to move ≤0.5 dB between grids in addition to the six-control reference screen. For example, 86 screened 3 GHz levels moved by more than 3 dB when both direct and indirect interaction were removed. Applying the 0.5 dB limit to every intervention simultaneously leaves 242 samples and excludes all 3 GHz HH. On this selected subset disconnecting the wall still loses 35 samples and removing all mutual coupling loses three. The other two interventions lose none. These sets have different polarization and elevation mixes.

The two mutual tests can be compared directly on 343 reference-screened samples stable for connected and both mutual tests. Omitting direct interaction alone lost one sample. Omitting both direct and mediated interaction lost 15 different samples. In 14 of those 15 cases the first intervention passes against every reference while the second fails against every reference.

| GHz · az / el / pol | Whole dBsm | Depth / range dB | Connected dBsm (Δ dB) | Diagnostic | Result dBsm (Δ dB) | Grid 4 − 3 dB |
|---|---:|---:|---:|---|---:|---:|
| 3 · 340° / +60° VV | −24.345 | 7.343 / 0.392 | −24.271 (+0.074) | Omit direct | −25.035 (−0.691) | −0.023 |
| 3 · 340° / +60° VV | −24.345 | 7.343 / 0.392 | −24.271 (+0.074) | Omit all mutual | −27.994 (−3.649) | −0.431 |
| 5 · 175° / +60° HH | −48.023 | 13.067 / 0.395 | −47.681 (+0.342) | Zero root flux | −37.400 (+10.624) | +0.105 |
| 5 · 265° / −60° HH | −22.396 | 0.000 / 0.315 | −22.371 (+0.025) | Disconnect wall | −30.541 (−8.145) | −0.417 |

The last example misses at the peak itself. Each row uses the 4,408-triangle reference and the 1,848-triangle band. The last column gives the intervention's mesh movement.

[Individual levels](levels.csv) · [Intervention and mesh changes](sensitivity.csv) · [By cut](cuts.csv) · [By depth and polarization](depth.csv) · [By depth and frequency](bands.csv) · [Costs and checks](timing.csv)

## Independent shape and reference

This test applies the full-size four-fin diagnostics to the smaller asymmetric [Round 6 offset drawing](../../../PO_REVIEW_6/R5/geometry.md) without changing their definitions. Two swept wings of different spans (32 and 19 mm) have tip offsets of +6 and −4 mm. They join the tapered region at 19° and 158° around a 240 × 48 mm conductor. The wings, 3 mm thick at their ends, close actual openings in the wall. No cyclic symmetry is assumed.

Codex built the full-wave controls outside GRIM. Each frequency uses 72 azimuths from 0° through 355° in 5° increments, increasing from +x toward +y. Elevations run −60°, 0°, +60° from the waterline. The two polarizations are VV and HH. Each frequency supplies 432 levels. Signed errors subtract the whole-conductor electric field integral equation (EFIE) on the finer grid. Depth uses that reference's highest sampled level at each frequency, elevation and polarization. Signed intervention changes subtract the connected mixed solution. Signed mesh movements subtract the coarser mixed result for the same intervention.

| Grid | Whole triangles | Band triangles | Band unknowns | Wing interiors | Physical root edges |
|---|---:|---:|---:|---:|---:|
| 3 | 2,440 | 1,048 | 1,596 | 497 + 317 | 40 |
| 4 | 4,408 | 1,848 | 2,804 | 982 + 562 | 56 |

The [whole-conductor calculations](../../../PO_REVIEW_6/R5/direct.py) discretize all surfaces with triangles. The six controls use EFIE and combined field integral equation (CFIE) on grid 4 and both diagonals of grid 3. The reference screen keeps ranges ≤0.5 dB. These controls share geometry and some kernels. Their range measures numerical sensitivity and leaves absolute physical uncertainty unknown. All counts include weak levels. A miss has absolute error above 3 dB.

## What the interventions change

The [external coupled solver](../../../PO_REVIEW_6/R5/mix.py) uses GHOST modes −32 through +32 above and below a triangular band. The band extends one wall row beyond each end of both physical roots. We first eliminate both modal end pieces. A wing interior contains every Rao–Wilton–Glisson basis supported on two triangles of that same wing. The wall group contains every other band unknown, including each physical root and both artificial seams. We keep the same excitation, receive functional and modal background throughout.

* **Zero root flux** constrains current across the physical junction to zero while retaining electromagnetic interactions and currents across the artificial seams.
* **Omit direct** subtracts the two off-diagonal wing-to-wing blocks of the original triangle matrix captured before eliminating the end pieces. This retains indirect interaction through the end pieces, band wall and roots.
* **Omit all mutual** eliminates the wall by a Schur complement, solves just the two diagonal wing blocks and reconstructs wall current. Each wing still loads its own surroundings. This equals adding the two separate wing-plus-wall solutions and subtracting the idle wall once.
* **Disconnect wall** zeros the cross blocks between the wall group and the combined wing interiors in the reduced band equations. Interaction between the wings remains. The reduced drive and background still contain the effect of the eliminated end pieces. This diagnostic differs from superposing a separate bare body and two isolated wings.

These interventions change the equations and excite different currents. Their errors cannot be added as source powers. The mixed solves use the same [partition and solves](wing_blocks.py) on both grids. [A small independent matrix test](algebra.py) checks all three block substitutions by direct solves, including the single-wing identity above.

## Reading the results

[Root and wall at 3 GHz](root_offset_3.png) · [Mutual at 3 GHz](mutual_offset_3.png) · [Root and wall at 5 GHz](root_offset_5.png) · [Mutual at 5 GHz](mutual_offset_5.png)

The [sensitivity table](sensitivity.csv) uses four sets. **All** keeps every sample. **Screened** applies the six-field reference screen. **Paired** also limits both connected and tested mixed mesh changes to 0.5 dB. **Common** requires every mixed calculation to meet that limit on the same sample. The mesh change includes the associated shift of the artificial seams from 8 and 52 mm to 9 and 51 mm. Gains and losses compare grid 4 with the connected grid 4 baseline.

The [mutual-interaction overlap](overlap.csv) compares failures from dropping direct coupling alone with failures from dropping both direct and indirect coupling. “Robust” requires one intervention to miss against all six controls while the other passes against all six. The mutual-pair subset requires the connected and both mutual tests to move ≤0.5 dB in addition to the reference screen.

## Numerical checks and reproduction

The two wing interiors and wall partition all band unknowns. For the full equations the code checks current recovery against the original linear system, checks the field against an unpartitioned solve and compares both the connected and zero-root-flux fields with the earlier Round 6 results. This isolates errors in the block manipulation from changes to the mesh or reference.

The largest recovered-current residual was 6.04 × 10⁻¹⁵ or less. Complex fields agreed with the earlier results within 1.77 × 10⁻¹⁶ m for connected and 4.47 × 10⁻¹⁶ m for zero flux. The four single-thread runs on Linux used 130.33 CPU s and 214.77 elapsed s in total with 1,660.3 MiB peak resident memory. Grid 4 took 47.66 and 47.53 CPU s at 3 and 5 GHz, respectively. These costs cover the shared assembly and all solves together. The interventions test coupling and offer no demonstrated runtime saving. The six stored reference fields and plotting are excluded.

From the review checkout run `bash PO_REVIEW_8/R3/run.sh`. Its [wing step](run.sh) takes the path to the prepared external kernels. For stored fields alone run `python -B PO_REVIEW_8/R3/wings/check.py` with NumPy and pandas. [Scoring](score.py) regenerates the figures and tables.
