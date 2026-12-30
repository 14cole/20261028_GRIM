# R2 · Current through a finite fin root on a round body

**With the wall under each fin removed and one row of wall triangles beyond each end of the root, the coupled calculation agreed within 0.5 dB with whole-body EFIE on 2,380/2,380 screened samples and with every primary reference on 2,346 of them.**

[All levels, spreads and differences](levels.csv) · [By case and polarization](summary.csv) · [Depth](depth.csv) · [Totals](totals.csv) · [Root currents](root.csv) · [Mode and seam tests](modes.csv) · [Timings](timing.csv)

Codex built both the external [coupled solver](band.py) and the [whole-conductor reference](../R1). Neither is part of GRIM. The experiment uses the unchanged GHOST body operators from c7edff98. The actual PO Solver option has a different calculation, evaluated in [R6](../R6). The root and seam controls below are deliberate changes to the external equations. They isolate the effect of forbidding one current path at a time.

## Test and result

Use the [R1 targets](../R1/geometry.py), a 60 mm long, 40 mm diameter PEC cylinder along z with 5.221 mm thick longitudinal fins. Nominal whole meshes have 4,064 triangles for one rectangular fin, 4,704 for two swept wings and 4,704 for four swept fins. At each frequency use 0° to 355° by 5° from +x toward +y, elevations 0°, 15° and 35° above the waterline, VV and HH. Symmetry repeats count separately. Peak means the largest nominal azimuth level at fixed shape, frequency, elevation and polarization. Differences are test minus nominal.

Use the n = 4 whole-surface electric field integral equation (EFIE) as nominal. Require a range ≤0.5 dB over EFIE and the combined field equation (CFIE) on n = 4, n = 3 and n = 3 with reversed diagonals. That range is numerical sensitivity. Shared error and absolute physical uncertainty are unknown. All coupled solves use EFIE. The table counts misses with |difference| >3 dB against nominal among the screened looks. All plots show levels and signed differences over azimuth for both polarizations. Crosses identify rejected reference samples.

| Target · GHz | Screened VV / HH | Root blocked misses VV / HH | Root connected misses | Largest connected error, dB | Plots |
|---|---:|---:|---:|---:|---|
| One · 3 | 209 / 195 | 37 / 58 | 0 | 0.086 | [Root](root_one_3.png) · [Grid](coupled_one_3.png) · [Seams](seams_one_3.png) |
| One · 5 | 170 / 206 | 55 / 10 | 0 | 0.284 | [Root](root_one_5.png) · [Grid](coupled_one_5.png) · [Seams](seams_one_5.png) |
| Pair · 3 | 216 / 198 | 0 / 18 | 0 | 0.025 | [Root](root_pair_3.png) · [Grid](coupled_pair_3.png) · [Seams](seams_pair_3.png) |
| Pair · 5 | 182 / 208 | 80 / 100 | 0 | 0.361 | [Root](root_pair_5.png) · [Grid](coupled_pair_5.png) · [Seams](seams_pair_5.png) |
| Four · 3 | 216 / 216 | 60 / 136 | 0 | 0.021 | [Root](root_four_3.png) · [Grid](coupled_four_3.png) · [Seams](seams_four_3.png) |
| Four · 5 | 180 / 184 | 84 / 48 | 0 | 0.128 | [Root](root_four_5.png) · [Grid](coupled_four_5.png) · [Seams](seams_four_5.png) |

The root comparison holds the mode limit at 16. Releasing the constraint gained **686 screened looks** within 3 dB (316 VV and 370 HH), with zero losses. On all 2,592 samples it gained 846 with zero losses. There were 24 increases in absolute error, 22 on screened samples, all ending below 0.118 dB. The main connected solution uses order 32. Its largest difference from the order 16 calculation was 0.00296 dB or less. Cutting the two artificial ring seams instead at order 32 gave 1,250 misses, 1,118 on screened looks.

| Below peak | Blocked >3 dB, all | Blocked >3 dB, screened | Connected >3 dB, all / screened |
|---|---:|---:|---:|
| 0 to <10 dB | 672 / 2,323 | 580 / 2,187 | 0 / 0 |
| 10 to <20 dB | 148 / 239 | 106 / 189 | 0 / 0 |
| 20 to <30 dB | 26 / 30 | 0 / 4 | 0 / 0 |

| Target · GHz | Az / el / pol | Trial | Trial dBsm | EFIE dBsm | Δ dB | Depth dB | Range dB |
|---|---|---|---:|---:|---:|---:|---:|
| Pair · 5 | 70° / 0° VV | Root blocked, 16 | −53.368 | −22.606 | −30.763 | 4.186 | 0.309 |
| Pair · 5 | 70° / 0° VV | Connected, 16 | −22.625 | −22.606 | −0.019 | 4.186 | 0.309 |
| Pair · 5 | 255° / 35° HH | Connected, 32 | −40.291 | −40.652 | +0.361 | 18.736 | 0.246 |
| One · 5 | 310° / 35° HH | Connected, 32 | −47.390 | −46.670 | −0.719 | 20.799 | 0.718 |

The last row failed the screen. Both nominal misses over 0.5 dB were on the single fin at 5 GHz, HH at 50° and 310° azimuth, 35° elevation. Across all samples six differ by over 3 dB from at least one primary reference. Including both equations on the additional reversed n = 4 mesh leaves 2,346 of the original 2,380 within 0.5 dB of every reference. The eight-solution spread itself passes on 2,378 samples.

![Effect of closing the root current path at 5 GHz](root_pair_5.png)

## How the current crosses the joint

The actual junction stays entirely on triangles. Remove 32 cylinder triangles per n = 4 footprint, then share the 20 edges of each hole with the fin exterior. An ordinary Rao–Wilton–Glisson basis carries signed unit flux across each such edge. The whole upper and lower end pieces of the cylinder, including their flat caps, use separate GHOST meridians. The middle band includes the exposed wall around the fins. This costs more unknowns than meshing the fins alone.

| Target | Band triangles | Band unknowns | Fin root edges | Ring z positions, mm | Total meridian elements |
|---|---:|---:|---:|---:|---:|
| One | 1,280 | 1,968 | 20 | −12.5, +12.5 | 30 |
| Pair | 1,920 | 2,928 | 40 | −12.5, +12.5 | 30 |
| Four | 1,920 | 2,928 | 80 | −22.5, +2.5 | 30 |

Each of the two artificial seams has 48 half bases with positive flux outward from the triangle band. Distribute each integrated flux uniformly over the corresponding circular arc and project onto the retained signed azimuthal orders. The coefficient of a boundary edge in its meridian endpoint is

```
P_m = s exp(−i m φmid) sinc(m Δφ / 2) / (2 π R)
sinc(x) = sin(x)/x,  sinc(0) = 1
```

The meridian points down, so s is −1 at the upper seam and +1 at the lower seam. Order zero balances each edge's integrated flux exactly. At higher orders this matches Fourier moments. Finite truncation and the difference between arcs and chords preclude an exact pointwise match.

For each order let A be the two-piece GHOST matrix including the cross operators, C the interaction from triangles to the two pieces and V their incident drive. The mixed integral uses all three current components and surface divergence. The [angular kernels](../../PO_REVIEW_4/R2/coupled.py) use graded integration near coincident rings and a Fourier transform at larger separations. With triangle coefficients i, free shell coefficients y and endpoint insertion E, substitute

```
j_m = Q_m y_m + E P_m i
B_m = Q_mᴴ A_m Q_m
D_m = Q_mᴴ (C_m + A_m E P_m)
```

Q enforces the standard pole behavior and zero free meridional flux at the cut ends. The substitution updates both rows and columns of the local matrix and the incident drive. Eliminate y by subtracting D_(−m)ᵀ B_m⁻¹ D_m from the local matrix, with the corresponding drive correction. The receive calculation pairs opposite orders by transpose. LU factors serve every excitation. The blocked-root control sets just the physical root coefficients to zero by an inverse update. It preserves scattering between surfaces and both artificial seams.

## What the controls establish

* The [independent block assembly](audit.py) at n = 2, 3 GHz, one fin, order 8 solved all 1,022 reduced unknowns together. Against elimination the relative L2 differences were 1.51 × 10⁻¹⁴ for the fields and 3.93 × 10⁻¹⁴ for root coefficients. Maximum level change was 1.54 × 10⁻¹² dB. The [arrays](audit.npz) use the same physical kernels. This checks elimination only. Directly deleting constrained rows and columns at n = 2, order 24 checked the blocked-root update to 1.34 × 10⁻¹⁴ relative.
* Replacing a strip of a [bare cylinder](bare.csv) with the triangle band at n = 2, 3 GHz, order 24 gave a maximum 0.213 dB change against the Round 4 full GHOST bare control. There were no misses over 3 dB.
* For the six n = 4 order 32 runs the relative L2 difference from whole EFIE was 0.23–0.44% for the complex field and 0.28–7.84% for the root coefficients, pooled over polarization and direction per solve. The two whole-body equations themselves differed by 8.70–9.74% at the root. Close field agreement cannot certify individual root currents.
* Placement matters. At n = 3, order 32, moving the seams from the two ends of each root to one wall cell beyond them changed the root discrepancy from 31.04% to 0.31% and 20.47% to 3.67% on the single fin at 3 and 5 GHz respectively. On the pair the changes were 73.03% to 0.49% and 35.88% to 1.63%. On four fins they were 30.97% to 0.69% and 6.30% to 2.24%. Use a real row of wall on both sides before joining to the modal surface.
* Refinement need not improve field and current together. At n = 4, one fin, 5 GHz, no padding, one row and one row with double meridian resolution give root discrepancies of 40.99%, 6.16% and 1.63%. Maximum field differences are 0.714, 0.719 and 0.783 dB. Increasing the integration order at n = 3, one fin, 3 GHz moved the maximum from 0.631 to 0.634 dB. Keep the independent whole-body checks.

## Resources and replication

| Six jobs, 432 samples each | CPU s | Sum of wall s | Peak process MiB |
|---|---:|---:|---:|
| Order 16, including the root constraint control | 122.45 | 252.39 | 702.6 |
| Order 32 | 193.05 | 373.73 | 817.2 |
| Whole exterior, both equations | 252.85 | 443.08 | 2,671.8 |

These are single-threaded runs on a shared Linux host. Mixed timings include the lower-order solves and the cut-seam control. The 16 and 32 jobs have different checks. The whole-body jobs include both equations and exploit rotation for two and four fins. The four-fin whole-body solves used only 19.4–19.8 CPU seconds per frequency against 37.5–38.5 for the mixed ones. Compared with [R6](../R6) on the same cuts, the order 32 experiments used 139.14 more CPU seconds and 625.2 MiB more peak memory than the tab's GHOST option and had 767 fewer screened misses. This compares external reference work to a tab run including file I/O. It does not isolate the cost of adding root continuity to GRIM.

For order 32 on n = 4 the largest estimated 1-norm condition numbers were 5.85 × 10⁴ for the reduced band and 6.60 × 10⁵ for a shell block, rounded up. Relative residuals were below 1.4 × 10⁻¹⁴. The dense band still grows with circumference and fin area. These dimensions do not support a full-size desktop capacity estimate.

Run `bash PO_REVIEW_5/R2/run.sh` from the review checkout on Linux with the [R1 prerequisites](../R1), the GHOST Python dependencies and Git. Add `--all` to regenerate R1 as well. For stored evidence alone use `python -B PO_REVIEW_5/R2/score_band.py`. NPZ names encode case, mesh n, GHz, padding rows, maximum order and meridian multiplier. The first axis of amp and root is the saved order limit. In the NPZ arrays root_zero blocks the fin root and blocked cuts the artificial seams. The CSV labels are blocked and cut_seam respectively. All calculations and data here are external to GRIM.
