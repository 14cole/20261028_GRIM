# Does the oblique-body margin warrant a regression fixture?

The oblique body is a useful physical-accuracy regression for research on an enhanced mesh certificate or automatic mesher. The research setting changes six numerical *mesh-pair change* limits. The released controller publishes the finer member when the pair passes all of its checks. A true field error near or above 1e-3 would not by itself establish a bug in the shipping Standard policy.

The supplied geometry has a magnetic, lossy coating surrounding a conductor, an outer reentrant tip 0.25 mm from its top and an adjacent 18 mm face inclined at four degrees. The baseline input requests 20 points per local wavelength. I preserved the original literal directions, material and geometry in metres, and used 180 monostatic angles at 2° steps over 0–358°, both polarizations. Fields are scored per polarization by maximum absolute complex discrepancy divided by the reference peak. No parameters were fitted.

## Two independent methods and a physical control

I fixed the nine-frequency sweep, a rigid translation and the primary references before looking at Claude's raw fields. Every fresh Automatic job used main 394f782, one numerical thread, the six 1e-3 study limits and the public shipping controller. One reference uses GHOST fixed P3 on the 8 PPW/12-layer placement mesh. Another uses quartic finite elements in the volume, an outgoing cylindrical-wave exterior, and two separately generated triangular meshes (8 PPW/8 layers and 12 PPW/10 layers). It uses neither GHOST's boundary quadrature nor multi.py's layers. Fresh processes retain every field, policy decision, unknown count, internal costs and launch-to-exit elapsed time. The volume reference code is available on research commit 372d59b and requires its FEM environment. On f* and f*×1.001 the independent higher-order flux solution in the sibling mode experiment provides a third comparison.

| Offset from f* | GHz | Accepted native panels | Automatic vs refined P3, TE / TM | Quartic FEM vs P3, TE / TM |
|---:|---:|---:|---:|---:|
| −3% | 4.441118 | 380 | 0.000902 / 0.000659 | 2.7e-06 / 2.98e-06 |
| −1% | 4.532687 | 382 | 0.000986 / 0.000658 | 2.12e-06 / 2.09e-06 |
| 0 | 4.578472 | 388 | 0.000975 / 0.00063 | 1.76e-06 / 1.66e-06 |
| +0.1% | 4.583050 | 392 | 0.000978 / 0.000625 | 2.24e-06 / 2.56e-06 |
| +1% | 4.624257 | 392 | 0.000988 / 0.00062 | 2.56e-06 / 2.41e-06 |
| +2% | 4.670041 | 393 | 0.00096 / 0.000611 | 1.37e-06 / 1.42e-06 |
| +3% | 4.715826 | 396 | 0.000899 / 0.000584 | 1.76e-06 / 1.58e-06 |
| +5% | 4.807395 | 404 | 0.000754 / 0.000533 | 1.75e-06 / 1.69e-06 |
| +10% | 5.036319 | 422 | 0.000655 / 0.00041 | 1.2e-06 / 1.15e-06 |

All nine original 20 PPW cases published. The maximum TE discrepancy was 9.8772e−4 at +1%, leaving approximately 1.23e−5 between the returned field and the requested 1e−3 level. Across the nine cases the largest discrepancy between fine P3 and quartic volume references was below 3.0e−6 in either polarization. On the exact mode the Automatic TE discrepancy was 9.74575e−4 against native P3, 9.74643e−4 against FEM and 9.74518e−4 against flux. A (+0.73 mm, −1.13 mm) rigid translation preserved the native field after the analytically prescribed phase correction within 1.41e−13 TE / 6.76e−14 TM; no registration or fitting was used. At the exact mode and 20 PPW the native pair changed by 8.5518e−4 TE and displayed a Richardson-type estimate of 1.9331e−3. This reported estimate does not participate in the pair acceptance criterion. The result is frequency- and mesh-dependent; the guard in multi.py has no role in these GHOST solves.


## Perturbing only the mesh while keeping the physics fixed

This supplementary sensitivity study was defined after the initial coarse FEM results became available. It is a separate exploratory grid. At f* and 1.01 f* I tested PPW 16, 18, 19, 21, 22 and 24, and 20 PPW with one collinear midpoint on the inclined outer face, on the closest conductor face, or on both. These 18 submissions describe exactly the same physical geometry and materials as their respective original fields. Each new mesh decision was compared against both independent references. Every accepted and refused attempt appears in sensitivity.json.

At each of the two test frequencies, 16 and 18 PPW refused the scaled policy. At 19 PPW the published TE field exceeded 1e−3. At 21, 22 and 24 PPW each published field was inside 1e−3. The six collinear-edge controls all published within 1e−3. Across all 18 supplementary cases this gives 12 correct publications, two out-of-target publications, and four refusals against both refined references.

| Frequency | PPW | Base/fine P1 panels | Measured TE pair change | TE discrepancy vs native P3 | TE discrepancy vs quartic FEM | TM discrepancy vs native P3 |
|---|---:|---:|---:|---:|---:|---:|
| 4.5784719006 GHz | 19 | 257/370 | 9.80780e−4 | **1.056154e−3** | **1.056212e−3** | 6.81169e−4 |
| 4.6242566196 GHz | 19 | 259.0/373.0 | 9.51113e−4 | **1.051789e−3** | **1.051783e−3** | 6.65676e−4 |

At f* the published algebraic maximum residual was 3.22e−13 and the condition estimate was 7.20e3. The reported diagnostic mesh-error estimate was 2.231e−3 TE. The two independent reference schemes disagree by only 1.76e−6 TE. The outlier exceeds the target by over thirty times that difference and also reproduces off the exact resonance. Ordinary shipping Standard on the identical 19 PPW GEO emitted the same 370-panel complex fields bit for bit under its own looser change limits. The observed outliers concern interpreting a *research* 1e−3 change policy as a field guarantee. Standard correctly reports a measured mesh-change result.

**Decision.** Retain the 19 PPW exact-mode submission and its 20 PPW control in the offline solver accuracy corpus. Merely pinning the 20 PPW outcome would hide a real on/off decision boundary. For a proposed strict field-accuracy publication policy, require a reference-accurate publication or an explicit refusal at 19 PPW, and retain the nearby 20 PPW case to measure serviceability. For performance-only changes, measure all-angle discrepancies against the archived P3 and independent FEM before claiming equivalent accuracy. This is a regression fixture for future changes; no production modification or additional per-job test is needed. The bundled witness scores in well under one second on this host from the stored arrays. Recomputing the shipping 19 PPW solve freshly used 3.19 s / 127 MiB on this shared Linux host, excluding offline reference construction.

## Reproduction

Run the commands below in a clean copy of this directory. Set GRIM_ROOT to an export of main 394f782; REBUTTAL to Claude's survey-rebuttal directory at 8a05f68 with its adjacent vendor dependencies in place. Set VOLUME to the volume directory from audits/codex-2026-11-30/frontier-review-followup at 372d59b and use its separate FEM environment. FEMPY is the FEM interpreter and FEMPATH is its package override (an empty string suffices if packages are installed in that environment). Run the driver under the release Python environment. The native and volume drivers skip existing receipts, so move the results directory aside and create a new one for fresh timings.

```sh
python witness.py
python verify.py
taskset -c 3 sh run.sh
```

The documentation and scoring distinguish the six-limit research setting from shipping Standard. Selected peak timings are single samples with host contention and are not speed comparisons. No Windows or physical 32 GB tests were run.
