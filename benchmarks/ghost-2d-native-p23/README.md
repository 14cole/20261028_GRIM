# G2D-0074 · Native construction against RC1

**Keep the polynomial change for independent validation.** All 16 timed P2/P3 geometry cases improved. This is the main source of the speedup. The regular-wave implementation reduces hierarchical basis work and large intermediates. The effect on a complete P1 solve is small and varies by geometry. Neither change warrants a RAM or universal speed claim.

- [Frozen RC1](https://github.com/14cole/20261028_GRIM/commit/bd2e6563600aaa0f3db27dfc3a260e74fa3f165f) and [isolated candidate](https://github.com/14cole/20261028_GRIM/commit/474bf99d6d0fefec72d5488ce3093065fc3bed34)
- [Changed files](https://github.com/14cole/20261028_GRIM/compare/bd2e6563600aaa0f3db27dfc3a260e74fa3f165f...474bf99d6d0fefec72d5488ce3093065fc3bed34) · [Reproduction](REPRODUCE.md) · [Offline verifier](verify.py)

## What changed

1. Generate the scaled regular cylindrical waves in C between existing rescaling boundaries. Fuse generation of the two angular signs with the panel contraction. The Bessel anchors, final normalization, rank selection and residual checks stay in place. This targets nested H-matrix construction.
2. On touching full panels under the ordinary rule, the Duffy transformation separates the distance into a radial coordinate times an angular function. Accumulate powers and log powers at the original discrete radial nodes once per batch, then reuse them for the single-layer and derivative moments. The bounded expansion ends at index 12. Angular grading, split intervals, separated panels, self terms and large arguments retain the reference calculation. See the [derivation and boundaries](https://github.com/14cole/20261028_GRIM/blob/474bf99d6d0fefec72d5488ce3093065fc3bed34/tools/GHOST/NUMERICAL_METHODS.md#native-construction-in-the-rc1-follow-up).

The same native library ships both kernels. Missing exports fall back independently. There is no new tuning knob or reduction in precision. To back out this work, use the untouched RC1 checkout including its matching binaries and manifests.

## Paired performance

Linux x86-64, Xeon Platinum 8573C, four CPU quota, 16 GiB cgroup cap. Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1. Full 361-angle monostatic VV and HH, forced compressed, one fresh process per solve, one assembly and BLAS thread, four parallel lanes, each bound to a logical CPU. Per-case order reversed for the second repetition. P1 used three pairs. Wall includes startup and exit. The aggregate sums median per-case seconds. This measures a collection of independent problems under load. It cannot predict desktop time for one continuous frequency sweep.

| P2/P3 variant | Wall s | Change |
|---|---:|---:|
| RC1 | 126.95 | reference |
| Wave kernels alone | 125.48 | −1.16% |
| Shared-endpoint kernel alone | 113.65 | −10.48% |
| Combined | 111.94 | −11.83% |

The measured solve itself fell from 109.72 to 94.73 s. Hierarchical assembly went from 63.69 to 49.38 s, down 22.5%. Nested basis construction is part of that interval. It went from 6.12 to 4.57 s. The wave-only arm reduced that stage by 22.6% but won only ten of sixteen whole-process comparisons. The endpoint-only arm won all sixteen. P2 wall fell 12.75% and P3 fell 10.75%. Two repetitions do not establish a precise magnitude, especially for the wave-only comparison.

The largest median process peak across the sixteen was 326.6 MiB on RC1 and 325.2 MiB combined. Maximum operator ranks were unchanged. Most geometry evaluation counts matched. They rose by 672 of 5,238,070 on p2_foil and fell by 97 of 3,380,591 on p3_loose. The largest change in summed retained storage was 0.016 MiB. Do not change forecasts on this evidence.

[All timing records](q/results/time.csv) · [Per-case inputs and material flags](challenge/shapes.py) · [Mesh scaling and transfer cases](challenge/portfolio.py)

| Case | Unknowns | RC1 wall s | Candidate wall s | Time change | Peak RSS change |
|---|---:|---:|---:|---:|---:|
| p3_backed | 1722 | 10.10 | 8.75 | -13.3% | -0.1% |
| p2_bridge | 2269 | 13.00 | 11.36 | -12.6% | +0.2% |
| p3_fin | 1983 | 8.58 | 7.93 | -7.6% | -0.3% |
| p2_foil | 2726 | 9.32 | 8.25 | -11.5% | -0.4% |
| p2_gap | 1952 | 7.07 | 6.17 | -12.8% | -0.2% |
| p3_insert | 1842 | 6.03 | 5.50 | -8.7% | -2.0% |
| p3_islands | 1992 | 9.51 | 8.33 | -12.3% | +0.6% |
| p3_lip | 1467 | 4.95 | 4.44 | -10.5% | +0.1% |
| p3_loose | 2131 | 6.80 | 5.88 | -13.6% | +0.3% |
| p3_magnet | 1812 | 5.08 | 4.74 | -6.7% | +0.4% |
| p2_notch | 1778 | 5.56 | 4.76 | -14.3% | +0.2% |
| p2_offset | 1912 | 11.15 | 9.88 | -11.4% | +0.4% |
| p2_prism | 2004 | 8.99 | 7.87 | -12.5% | +0.3% |
| p2_ramp | 1435 | 4.68 | 4.06 | -13.1% | -0.1% |
| p2_shield | 1696 | 8.47 | 7.19 | -15.1% | -0.6% |
| p3_strips | 1379 | 7.65 | 6.82 | -10.8% | +0.2% |


### P1 controls

On eight P1 controls, wall went from 59.35 to 58.10 s in aggregate, a 2.1% reduction. Basis construction was 27% faster. The fields, retained storage, coefficient counts and maximum ranks were identical. Seven pairs of medians favored the change. The single-frequency airfoil case was 2.3% slower. Individual differences at this scale can be host noise.

| Case | Unknowns | RC1 wall s | Candidate wall s | Time change | Peak RSS change |
|---|---:|---:|---:|---:|---:|
| bridge | 2127 | 7.85 | 7.34 | -6.6% | +0.0% |
| foil | 1368 | 6.20 | 6.34 | +2.3% | +0.1% |
| gap | 1936 | 11.54 | 11.51 | -0.3% | -0.2% |
| notch | 1744 | 4.85 | 4.80 | -1.1% | -0.0% |
| offset | 1884 | 9.85 | 9.57 | -2.9% | -0.2% |
| prism | 1972 | 5.32 | 5.22 | -1.8% | -0.0% |
| ramp | 1422 | 6.29 | 6.05 | -3.8% | -0.3% |
| shield | 1667 | 7.45 | 7.28 | -2.3% | +0.2% |


### Larger controls

Two order-reversed pairs per geometry, with concurrent work on other cores. These are [scaling observations](q/results/scale.csv). They compare compressed fields with RC1 compressed, with a maximum difference of 8.31e-13 of the channel peak. No independent dense reference at these four sizes. Do not extrapolate these times to a 30k system.

| Case | Unknowns | RC1 wall s | Candidate wall s | Time change | Peak RSS change |
|---|---:|---:|---:|---:|---:|
| big1_insert | 5564 | 19.37 | 18.81 | -2.9% | -0.3% |
| big2_magnet | 5472 | 16.84 | 13.99 | -17.0% | +0.1% |
| big3_fin | 6078 | 17.10 | 15.30 | -10.6% | -0.0% |
| big3_loose | 6391 | 20.60 | 18.41 | -10.6% | +0.2% |

### Separate dense control

The first [dense-only pass](q/results/dense.csv) shared a busy host with unrelated tests. Its aggregate was 56.76 to 60.93 s wall (+7.3%) and 53.52 to 53.66 s CPU (+0.3%). A P3 lip run took 12.86 s of wall but consumed only 5.38 s of CPU. For a second [controlled pass](q/results/controlled.csv), each of four lanes used one fixed core with other studies finished. Four paired repetitions on each of eight cases gave 48.86 to 44.21 s (-9.5%) wall, 48.11 to 43.85 s (-8.9%) CPU and 16.66 to 12.18 s (-26.9%) in the operator stage. The largest dense field change in this second comparison was 1.16e-13 of peak.

### Full-column checks

| Metric | Candidate worst | Limit |
|---|---:|---:|
| Physical backward error | 6.853e-13 | 1e-12 |
| Equilibrated backward error | 3.779e-13 | 1e-12 |
| Complex field vs RC1 dense | 1.417e-11 | 1e-10 |
| Magnitude vs RC1 dense | 8.576e-10 dB | diagnostic |
| Phase vs RC1 dense | 5.043e-09° | diagnostic |

67 comparisons per revision, 48,374 columns per revision. This includes 40 primary cases, eight stress cases, six cylinder meshes, four projection-check runs, three forced tiled runs and six four-thread runs. Repeat configurations are counted. No physical, equilibrated or field-limit exceedances on either revision. Magnitude and phase use a −80 dB floor relative to each reference channel peak. Worst field change against RC1 compressed was 2.944e-13. The largest all-row dense reference had 4,084 unknowns.

## Accuracy and failure paths

The [audits](q/results/audit.csv) compare the delivered solutions with the unmodified RC1 dense matrix on a matching mesh and RHS. Each comparison includes all 722 returned columns. The primary set uses both P2 and P3 on every geometry, even though the timed set uses one order per member. It covers asymmetric PEC, surface impedance, multiple and tapered cards, transmission, magnetic loss, coated bodies, nested materials, narrow gaps, detached objects and sheet junctions. Additional cases include a high-contrast core, loss and multiple regions. Results are empirical bounds on this panel.

- [Cylindrical series](q/results/cylinders.csv). At 1 GHz, a two-interface cylinder with a lossy shell and relative core permittivity 100 tests physical convergence independently. The maximum relative discrepancy over the channels is about 0.00785, 0.00196 and 0.00049 at 80, 160 and 320 chords. Both bases and both revisions approach the series at about second order. Polygonal geometry error remains far larger than the change from native arithmetic.
- [Six four-thread cases](q/results/threads.csv) remained within 5.64e-15 of the corresponding single-thread fields. Across the 67 comparisons, 62 used hierarchical compression and five used the tiled backend, including the two smallest cylinder meshes.
- [Bistatic comparison](q/results/bistatic.csv). Eight cases, 24 incidences and 360 observation angles for both polarizations. Worst peak-normalized field difference from RC1 dense LU was 1.31e-12. Discrete scatter-to-extinction extrema moved by less than 4e-13. Reciprocity remains limited by the discretized problem on some meshes. For example, p3_insert has a defect near 2.17e-5 in both calculations.
- [Deep nulls](q/results/null.csv). The four P1 controls reproduce RC1 compressed fields bit for bit. There were 603 field entries below −80 dB, with maximum complex discrepancy 6.44e-14 of peak versus RC1 dense. This tests the wave path. The P2/P3 assembly kernel is inactive on these null controls.
- [Local accuracy](q/results/property.txt). In 1,152 oriented endpoint pairs, including reversed coordinates and attenuating wavenumbers, maximum block-relative discrepancies were 2.76e-15 before nodal projection and 6.16e-13 afterward. The 135 wave batches matched the reference exactly here. The rescaling test includes orders beyond 64 and 128.
- [192 tests](q/results/suite.txt) passed. [AddressSanitizer and UBSan](q/results/safety.txt) found no errors in the focused C probes. The [pressure tests](q/results/resources.txt) confirmed preflight refusal, tiled recovery after a forced storage-cap rejection with field discrepancy 4.95e-14 of peak on four angles, and propagation of cancellation. The first harness run pointed to an absent P1 reference. The reported retry uses the matched p3_insert input and its own dense reference. [Old-library fallback](q/results/fallback.txt) reproduced the original P2 and P3 fields exactly.
- The ELF and Windows PE files were checked against [both manifests](q/results/manifests.json) for bytes, source and binary digests and declared exports. The Windows binary was cross-compiled. Native Windows execution, other BLAS builds, non-FMA hardware, long desktop sweeps and independent review of this revision are still outstanding.

## Recommendation

Prioritize the shared-endpoint kernel for independent numerical review. Retain the wave change in the candidate and repeat the isolated comparison on the Windows performance host before deciding whether the small whole-solve improvement warrants the added C maintenance. Include the slower P1 case and the two geometries with changed coefficient counts. Keep the solver gates, RAM estimates and current release branch unchanged.
