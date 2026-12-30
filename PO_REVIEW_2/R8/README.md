# R8 · Does the shallow-crease patch help?

**On a new closed metal corner the trial improved the two-reflection calculation at every sampled angle, but the total missed 6 of 145 settled samples by over 3 dB, up from 3.** Keep this as evidence for more accurate reflection directions. The experiment gives no reason to promise better agreement with full wave.

See also the [separate joint and low-step defect](JOINT.md). That effect occurs with the bounce calculation switched off.

The [original F6 rocket and four-fin replay](F6.md) covers the full grids, automatic bounces, both diagonal changes and all four combinations of the patch and F5.

See the [zero-ohm and 501-frequency tests](BATCH.md) for a separate small dependence on how the coated-edge tables are grouped.

## Reproduction

From the repository root on Linux with the project's Python dependencies, g++ with C++17, GNU patch and Git, run

```bash
bash PO_REVIEW_2/R8/run.sh
```

The command fetches the [pinned earlier review](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup) into temporary storage. For offline use, pass its `followup` directory as the only argument. To rebuild the charts and summaries from the saved numbers run `python PO_REVIEW_2/R8/score.py && python PO_REVIEW_2/R8/move_score.py`. The [trial diff](trial.patch) comes from the PO Solver session's [issue 81 comment](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8202919313), with empty context lines stripped of trailing spaces. It applies to a temporary LF copy of the `c7edff98` module. F5 uses the earlier review's `sweep/per_frequency.py`. No application file is edited.

## What was compared

Codex built a new benchmark and both numerical references outside GRIM. This checks the two claims on a different geometry, independently of the cases used to develop the patch. It does not reproduce the other session's exact meshes.

- The closed L-shaped extrusion in [corner.py](corner.py) has interior arms 145 and 107 mm, wall thickness 14 mm, height 90 mm and an 8° bevel over the last 26 mm of each arm. The angle opens toward +x and +y. No fitted parameters. The held-out data comprise azimuths 20° to 70° by 2.5°, elevations 0° and 15°, 3 and 5 GHz, VV and HH. All versions use bare metal and at most two reflections. The four PO meshes cover the same planar boundary with 44 or 824 triangles and either choice of diagonal on every quadrilateral.
- **Double reflection only.** Subtract the one-bounce complex field from the two-bounce field before converting to dBsm. The independent calculation traces specular reflections from each of the four interior faces to the opposite arm. It integrates the second-face current by midpoint strips along each first face and analytically in height after clipping the footprint. The rear and end faces cannot send a ray back into the corner in this sector. [4,096 versus 16,384 strips per face](double.csv) changed the levels by at most 0.00237 dB. This checks the numerical implementation of two-reflection PO.
- **Total.** Use the prior Codex full-wave electric-field integral equation (EFIE) with a second formulation, the equal-weight combined-field integral equation (CFIE). The dense solves in [wave.py](wave.py) use closed, conforming meshes of 824, 1,520 and 2,444 triangles, or 1,236, 2,280 and 3,666 current unknowns. See [complex fields, levels and reciprocal condition estimates](wave.csv). Compare with the finest EFIE. Require the maximum minus minimum across both formulations and both final meshes to be at most 0.5 dB. This spread is a sensitivity test. Common errors in basis, geometry or quadrature remain possible. At 5 GHz and elevation 0° only 4/21 HH looks passed this screen.
- [Every level and difference](comparison.csv) uses test minus reference in dB. The peak is over azimuth, elevation and both polarizations at that frequency for the indicated reference. [Depth counts](depth.csv) separate the two meshes, both diagonal choices, two frequency treatments, polarizations, frequency, elevation and acceptance state. [Complex PO fields](rays.csv) include 3 GHz run separately. Thresholds are strict. No weak levels were removed. Repeated meshes are dependent checks of the same grid.

## Two different outcomes

| Comparison on 44 triangles | Stock median absolute error | Trial median | Stock misses | Trial misses |
| --- | ---: | ---: | ---: | ---: |
| Two reflections alone | 0.941 dB | 0.023 dB | 0/168 | 0/168 |
| Total, settled only | 1.051 dB | 0.988 dB | 3/145 | 6/145 |
| Total, outside the screen | — | — | 4/23 | 0/23 |

Pooling all looks would reverse the direction of the count change. On settled samples the trial brought two inside tolerance, pushed five out, and increased absolute error on 66. Requiring the error to exceed 3 dB plus the full reference spread leaves 1 stock miss and 4 trial misses. On 824 triangles the isolated median improved from 0.873 to 0.014 dB and the settled total changed from 3 to 5 misses. All four headline counts survived diagonal reversal. The largest change in total level from flipping all 44-triangle diagonals was 0.029 dB stock and 0.010 dB with the patch. Refining 44 to 824 triangles changed levels by up to 0.427 and 0.433 dB respectively.

| Settled total, 44 triangles | Stock, 0–10 dB down | Trial, 0–10 | Stock, 10–20 | Trial, 10–20 |
| --- | ---: | ---: | ---: | ---: |
| VV | 1/72 | 3/72 | 0/12 | 0/12 |
| HH | 1/49 | 3/49 | 1/12 | 0/12 |

No settled total was deeper. No double-reflection sample missed in either bin, with VV counts of 67 and 17, and HH counts of 69 and 15.

| Quantity, 44 triangles | GHz | Az / El | Pol | Ref dBsm | Spread dB | Depth dB | Stock dBsm (error) | Trial dBsm (error) |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Double | 3 | 45° / 0° | HH | −7.298 | 0.00042 | 0.437 | −5.675 (+1.623) | −7.305 (−0.007) |
| Total | 3 | 65° / 15° | VV | −13.338 | 0.114 | 8.275 | −16.320 (−2.983) | −17.431 (−4.093) |
| Total | 5 | 65° / 15° | HH | −17.068 | 0.324 | 15.112 | −13.810 (+3.258) | −14.948 (+2.120) |

Solid curves show the first 44-triangle mesh, dotted curves the other three. Shading marks ±3 dB. Open circles mark unresolved totals.

![Isolated double reflection](double.png)
![Total compared with full wave](total.png)

**Time and memory.** The [single-worker observations](costs.csv) cover mesh setup through the two-frequency total, excluding reference solves, imports, the separate-frequency replay and writing. Medians across the four meshes were 7.54 s stock, 8.57 s trial (+1.03 s), 6.51 s stock with F5 and 5.97 s trial with F5. Times ranged from 4.14 to 10.40 s on a shared Linux guest. These sequential single runs cannot distinguish an algorithmic speed difference from host load. The trial retains an extra 72 bytes per triangle for its bounce normals (3,168 or 59,328 bytes). The process high-water mark reached 115.13 MiB cumulatively. Temporary allocations and the F5 masks are included in that process figure, with no isolated peak delta measured.

## F5 and F6 on a larger corner

On the small corner, adding F5 did not change a single reported level. No tube needed different splits at 3 and 5 GHz. To exercise F5, [moves.py](moves.py) scales the corner by 20 and replays all seven transformations from the earlier review's F6 code. This is a numerical stress test. The invariant is exactly zero change in level for a rigid transformation or retriangulation, provided the radar direction and polarization move with the object. The reference is each solver's own untransformed response. The physical error of either level on the larger corner is unknown.

The 44-triangle input is sampled at 1, 5 and 10 GHz, azimuths 20°, 32.5°, 45°, 57.5° and 70°, elevation 15°, VV and HH. The reported angles are in the original frame. Depth uses the peak across the original azimuths and both channels at each frequency for that method. All 30 baselines per transformation were within 10 dB of their peaks. The same baselines are reused. See [all observations](moves.csv) and [counts by depth](move_depth.csv).

| Transformation | Triangles | Changes over 3 dB, stock | Stock + F5 | Trial + F5 | Worst shift with trial + F5, dB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Turn 33° | 44 | 7 | 7 | 5 | 4.829 |
| Translate | 44 | 0 | 0 | 0 | 0.716 |
| Shuffle | 44 | 0 | 0 | 0 | <0.001 |
| Subdivide into four | 176 | 3 | 3 | 0 | 0.726 |
| Irregular subdivision | 132 | 4 | 3 | 4 | 5.014 |
| Turn, move, subdivide, shuffle | 176 | 8 | 9 | 5 | 11.098 |
| Flip 17 internal diagonals | 44 | 0 | 0 | 0 | 1.405 |

The trial alone and trial + F5 were identical. Stock had 9/105 VV and 13/105 HH changes over 3 dB. The combination reduced this to 6/105 and 8/105, eight more comparisons inside tolerance. Yet at 5 GHz, original azimuth 20°, elevation 15°, HH, the combined treatment went from +0.482 dBsm to −10.616 dBsm under the compound transformation, −11.098 dB at 6.278 dB down. This exceeds the worst stock shift of 8.603 dB. The diagonal result does not establish invariance on other solids.

With stock normals, the largest discrepancy between a frequency in the sweep and the same frequency run alone was 1.208 dB. The F5 masks removed this completely, with up to 248 splits differing between frequencies in a run. With the trial, the corner's bevels no longer forced any frequency-specific splits. Neither change addresses the [joint threshold](JOINT.md).

![Stock transformation check](moves_stock.png)
![Trial and F5 transformation check](moves_patch_F5.png)

**Decision.** The patch is useful for treating truly planar faces as flat in the reflected field. It slightly lowered median total error on this geometry and reduced some mesh dependence. The loss of settled looks within 3 dB and the larger worst shift argue against adopting it on the strength of these checks alone. This is one generic corner at two scales. The separate [F6 replay](F6.md) tests whether these results transfer.
