# GHOST 2D · Monostatic assembly and high-contrast compression

**20 December 2026 · Linux research · [solver 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4)**

**Advance the adjacent-panel optimization to independent testing. Hold selective compression.** The assembly patch preserved every tested field and solution batch. The cheaper compression variant failed under a different sampling seed. The stricter one passed here but cost about as much as tightening every list.

[Patch](touching.patch) · [Methods](METHODS.md) · [Replay](REPLAY.md) · [Review questions](REVIEW.md) · [Timing](timings.csv) · [Monostatic](monostatic.csv) · [Compression](fits.csv)

## Monostatic performance

This CPU optimization reduces intermediate arrays and repeated basis evaluations during adjacent-panel integration. It keeps the singular quadrature rules and linear system unchanged. Each row represents four matched pairs of fresh solves, 361 angles and both polarizations. Changes compare medians. The two compressed single-thread geometries gave the clearest benefits.

| Case | Assembly change | Full solve in seconds | Wall change | Faster pairs |
|---|---:|---:|---:|---:|
| Asymmetric PEC, compressed, 1 thread | −8.9% | 4.54 → 4.20 | −7.5% | 4/4 |
| Two disjoint dielectrics, compressed, 1 thread | −11.5% | 7.81 → 7.30 | −6.6% | 3/4 |
| Asymmetric PEC, dense, 1 thread | −4.3% | 3.48 → 3.43 | −1.5% | 3/4 |
| Magnetic body, compressed, 4 threads | −6.9% | 3.81 → 3.76 | −1.4% | 3/4 |

![Four matched pairs per workload for assembly and total time](paired.png)

Assembly improved in 15/16 pairs. Total time improved in 13/16. Treat the two smallest total changes as inconclusive. Median process peak RSS moved less than 0.4% in every case. For 256 touching pairs, traced temporary peak fell 14.3% and isolated time fell 11.7%. [All four batch sizes](corner.csv) improved. No general process RAM saving is established.

### Accuracy and controls

- The patched solver passed [188 tests](bench/unittest.txt). [240 component comparisons](bench/corner-verify.json) matched byte for byte across 7,392 panel pairs.
- Nine geometries, ten configurations, dense and compressed, 1,536–2,944 unknowns. All 14,440 returned complex fields and all 80 RHS and solution batch digest pairs matched before and after. Largest compressed field difference from same-mesh dense was 1.45 × 10⁻¹¹ or less. Two additional monostatic null sweeps matched the earlier pinned outputs exactly, including 106 samples below −80 dB.
- **Known limitation.** Standard fitting on the coated body exceeded the 10⁻¹² all-row equilibrated audit on 361 of 722 columns on both versions. Peak 3.04 × 10⁻¹². Repeating with weighted fitting reduced the peak to 6.48 × 10⁻¹³ with zero misses. This is a separate fit sensitivity. The other eight geometries had no residual misses.
- The circular dielectric comparison to an analytical series differed by 8.02 × 10⁻⁵ at the chosen polygon resolution. Matching a dense system only isolates the algebraic error on that mesh.

## Compression near deep scattering nulls

The control is weighted fitting with the earlier [correction overlay](REPLAY.md), distinct from production defaults. All trials retained existing accuracy checks. The study tested an additional proposed 0.00001 dB and 0.00001° criterion above −80 dB. We measure absolute complex error below that level, relative to each cut's peak, with a proposed limit of 1.74533 × 10⁻¹¹. The proposal remains research only.

The table counts misses on six matched settings of a displaced high-contrast core. Three mesh sizes use the normal fit seed and three additional seeds stress the middle mesh. Each arm samples 1,032 points below −80 dB. Adjacent points near one zero are correlated.

| Fit | Below −80 dB | Phase | Field above 10⁻¹⁰ | Residual |
|---|---:|---:|---:|---:|
| Weighted control | 512 | 24 | 1,035 | 0 |
| Tighten sampling on affected rows only | 86 | 6 | 189 | 0 |
| Tighten sampling and final truncation on affected rows | 0 | 0 | 0 | 0 |
| Tighten both stages everywhere | 0 | 0 | 0 | 0 |

![Worst normalized error in the weak samples across three panel counts and four seeds](contrast.png)

The selective rule marks high-contrast internal interfaces by material and polarization. It refines 21 of 48 interaction lists on the main fixture. Sampling-only refinement passed all three default-seed meshes. Seed 7 reached 6.32 × 10⁻¹¹ below −80 dB and 0.00002096° above the cutoff. Coarse lists alone failed on 688 and 800 panels. Limiting work to pure core rows also failed. Passing both residual checks alone did not predict these field errors.

**Both stages on affected rows** passed ten configurations, including the electric–magnetic dual, sheared lossy shapes and a low-contrast control. All 1,721 points below −80 dB passed. Worst weak error 1.37 × 10⁻¹¹, phase 0.00000772°, magnitude 0.000000937 dB, complex field 2.59 × 10⁻¹¹ and equilibrated residual 4.16 × 10⁻¹³ or less. Integrated scattered-to-extinguished power remained below 0.915 and the maximum reciprocity defect was 1.88 × 10⁻⁶. A separate [361-angle high-contrast sweep](angles/lu.json) passed all 722 columns for both fits. The field error went from 1.36 × 10⁻¹¹ to 5.22 × 10⁻¹².

### What the accuracy cost

At 736 panels per interface, 2,944 unknowns, default seed, four incident cuts, 556 observations, one thread. Storage sums both retained operators. The final selective fit had a separate paired comparison to blanket tightening.

| Variant | Coefficients | Max rank | Dense lists | Retained MiB |
|---|---:|---:|---:|---:|
| Weighted control | 11.40 M | 63 | 0 | 138.8 |
| Selected sampling | 12.19 M | 107 | 1 | 144.1 |
| Both stages, selected | 13.20 M | 159 | 6 | 165.0 |
| Both stages, all | 13.23 M | 159 | 6 | 165.4 |

The first three-arm timing block measured 15.24 s for weighted, 15.24 s for selected sampling and 15.31 s for blanket tightening. Their median RSS was 238, 242 and 263 MiB respectively. The sampling-only shortcut saved memory relative to blanket tightening at the cost of the failing seed.

In a separate three-pair block, tightening both stages on selected rows measured **16.08 s and 263.5 MiB** versus **15.53 s and 263.7 MiB** for tightening all lists. The selective rule won one of three pairs. Its 0.23% reduction in requests and retained bytes left the largest ranks and dense lists unchanged. The observed time ranges overlap. There is no demonstrated efficiency win for adding this selector.

### Physical interpretation

With dense LU and identical directions, changing the mesh from 736 panels per interface to either 688 or 800 moved 92 of the original 172 dark samples above −80 dB. The peak-normalized change reached 2.20 × 10⁻⁴. [Mesh data](mesh.csv) quantify displacement of a computed null. A tighter algebraic fit cannot guarantee the physical location of that null.

## Scope and next decision

Take the assembly patch to larger asymmetric Windows and Linux cases. For compression, investigate how a high pilot rank changes subsequent lists and when low-rank storage gives way to dense blocks. Establish a material-independent benefit before adding solver complexity. No production setting, merge, new user option or reviewer assignment accompanies this package. The active G2D-0015 and G2D-0016 pins are separate.
