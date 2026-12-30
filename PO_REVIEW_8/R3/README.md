# R3 · Which current paths matter?

**Blocking the roots shifted 308 of 508 screened oblique samples by over 3 dB on the 96 inch rocket, compared with zero for removing direct coupling between fin interiors, and the unequal wings confirmed the importance of coupling through the body.**

[All levels and signed changes](levels.csv) · [Oblique gains and losses](oblique.csv) · [By azimuth cut](cuts.csv) · [By depth](bands.csv) · [All frequencies](by_run.csv) · [Cost](timing.csv) · [Unequal wings](wings/README.md)

Run `bash PO_REVIEW_8/R3/run.sh` from the review checkout. Codex built these diagnostics and full-wave controls outside GRIM. The application code is [153e3a44](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e). The [96 × 8 inch PEC geometry and numerical controls](../../PO_REVIEW_7/R5) have an axis along +z and four swept fins on a tapered wall. Azimuth 0° through 355° by 5° runs from +x toward +y. Elevations −60°, 0° and +60° are from the waterline. The four sectors repeat in the coupled calculation. Counts include weak levels. A miss means an absolute difference over 3 dB before rounding. Signed values subtract the connected reference. Depth is below its peak on the same frequency, polarization and elevation cut.

## Removing interactions in a full-wave solve

[Code](controls.py) · [3 GHz current paths](cross_full_3.png) · [5 GHz current paths](cross_full_5.png) · [3 GHz removal of cross terms](cut_full_3.png) · [5 GHz removal of cross terms](cut_full_5.png)

The nominal coupled electric field integral equation uses 4,896 wall and fin triangles, 136 root currents, 3,556 interior fin currents, 550 meridian intervals and modes through ±24. An eight-level numerical range of at most 0.5 dB leaves 428/432 samples at 3 GHz and 368/432 at 5 GHz. It includes [mesh, diagonal, end density, integration, mode and earlier solver checks](../study.py). The independent control for the [two unequal wings](wings/README.md) is a whole-conductor solve. No measurement or independent whole-conductor reference exists here for the full-size target. Absolute uncertainty remains unknown.

Separate interior fin functions K from the rest W, including all root functions in W. After eliminating the round sections, the reduced fin matrix is S = A_KK − A_KW A_WW⁻¹ A_WK. Rephase each cyclic image to the same physical arm before taking the four-sector average that isolates each fin's self block. Re-solve after each intervention, including the induced response of W where connected.

* **Root block** sets the edge flux coefficients at all physical roots to zero. Surface interactions across the junction remain.
* **No direct** removes only the off-diagonal arm blocks of the original fin matrix. Indirect interaction through the rest of the conductor remains.
* **No mutual** removes the off-diagonal arm blocks of S. This includes paths through W and the round ends.
* **Uncoupled** zeros A_KW and A_WK after eliminating the round ends. It keeps the forcing, the driven round contribution and the interactions within each diagonal block.

|GHz, pol|Screened oblique|PO|GHOST option|Root block|No direct|No mutual|Uncoupled|
|---|---:|---:|---:|---:|---:|---:|---:|
|3 VV|140|100|84|136|0|12|124|
|3 HH|144|92|88|48|0|8|44|
|5 VV|124|96|52|60|0|0|104|
|5 HH|100|76|56|64|0|16|96|

All six columns had zero misses on the 144 broadside samples at each frequency. The diagnostic changes overlap and cannot be summed to allocate PO error. They are artificial boundary conditions. Applying the 0.5 dB mesh screen also to each modified solution leaves 172/260 and 28/44 root-block misses, 12/104 and 0/96 no-mutual misses, and 96/160 and 40/40 uncoupled misses at 3 and 5 GHz. No-direct retains all 508 and misses none. The large attrition on some switches limits quantitative ranking, especially at 5 GHz.

On the second geometry, separate whole-surface electric and combined field solutions on three meshes screen 575 samples. The connected model missed zero, no-direct three, no-mutual 80, blocked roots 112 and uncoupled 203. With both mutual interaction tests and the connected result also stable, direct removal missed one of 343 versus 15 for all mutual paths. This rules out treating the direct path as a substitute for interaction through the wall. The [wing report](wings/README.md) gives the limits of this comparison.

## Replacing a complex contribution

[PO terms](terms.py) · [Scoring](score.py) · [PO at 3](substitute_full_3.png) and [5 GHz](substitute_full_5.png) · [Option at 3](hybrid_full_3.png) and [5 GHz](hybrid_full_5.png)

The 14,752-triangle automatic-bounce calculation uses the same directions with both polarizations. “Option” means **Solve the round body with GHOST**. It replaces the bare-body PO field and leaves the PO increment. The complex whole field in [terms.npz](terms.npz) reproduces the [submitted calculation](../R2/tab.py). On the PO side I grouped first-hit fin surfaces and adjacent fin edges by incident faces and midpoint. Counts were 48 skin, zero explicit root, 32 aft, 64 forward and 80 tip. A zero root edge count says nothing about the current through a physical junction. The full-wave receiving integral includes the fin half of every shared root. Subtracting that field from the connected answer gives the rest.

The following substitutions require the full reference. They measure sensitivity to replacing a contribution, with phase, and do not predict the benefit of a realizable correction. Standard assigns all later rays to the wall. The alternate convention assigns them all to the fins.

|Oblique misses|3 GHz / 284|5 GHz / 224|
|---|---:|---:|
|PO|192|172|
|Replace PO fins / wall, standard|160 / 128|88 / 92|
|Replace PO fins / wall, alternate|168 / 140|84 / 84|
|GHOST option|172|108|
|Replace option fins / wall, standard|48 / 128|56 / 92|
|Replace option fins / wall, alternate|64 / 140|52 / 84|

The standard fin replacement on the option gained 136 and lost 12 at 3 GHz. At 5 GHz it gained 56 and lost four. Absolute error increased on 64 and 88 respectively. At 5 GHz, removing forward, aft or tip edges alone took PO from 172 to 180, 184 or 180 misses. Deleting later bounces gave 184. Restoring only front-facing wall facets marked unlit gave 168, as did deleting skin edges. This limited visibility switch does not model diffraction around the body. These tests cannot separate a traveling skin wave uniquely from induced current. I would retain current continuity and the two-way wall interaction in any reduced solver.

[Alternate PO, 3](partition_full_3.png) · [5](partition_full_5.png) · [Alternate option, 3](moving_full_3.png) · [5](moving_full_5.png) · [Paths, 3](path_full_3.png) · [5](path_full_5.png) · [Edges, 3](edges_full_3.png) · [5](edges_full_5.png)

## Individual looks and cost

|GHz, az / el, pol|Connected dBsm|Depth / range dB|PO dBsm (Δ dB)|Option dBsm (Δ dB)|Root blocked dBsm (Δ dB)|
|---|---:|---:|---:|---:|---:|
|3, 0° / −60° VV|−17.788|0.816 / 0.069|−27.716 (−9.928)|−19.475 (−1.686)|−12.034 (+5.754)|
|5, 5° / −60° VV|−17.905|0.003 / 0.189|−22.980 (−5.074)|−18.573 (−0.668)|−12.552 (+5.353)|
|5, 55° / +60° VV|−18.652|0.000 / 0.154|−30.701 (−12.049)|−33.183 (−14.531)|−20.816 (−2.164)|

At the third look replacing only the option fin contribution still gave −25.858 dBsm (−7.206 dB). At 5 GHz all four screened samples 20–30 dB down missed for PO, the option, root blocking and uncoupling. None were removed by a level floor.

On one Linux worker the two nominal solves with the full set of switches took 147.45 CPU seconds, 417.40 elapsed seconds and at most 1,398 MiB. The two coarser checks added 88.44 CPU seconds and 880.93 MiB peak in separate processes. Recording the PO terms took 6.55 CPU seconds, 17.94 elapsed and 201.26 MiB peak. These are diagnostic totals under shared load. R4 separately times the reduced solver.
