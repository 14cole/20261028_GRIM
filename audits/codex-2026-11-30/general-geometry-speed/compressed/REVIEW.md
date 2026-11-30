# Compressed solver on mixed, connected geometries

On the unmodified 2 GHz airfoil, the hierarchical operator build took **9.71 of 12.39 profiled solver seconds (78%)** for 180 monostatic views, both polarizations and strict discrete quality gates. The fixed quadratic mesh gave a largest system of 1,966 unknowns. The largest opportunity on this job is reducing interaction construction. Optimizing only the angular solves would leave most of its elapsed time intact. These fractions depend on the mesh, electrical size and formulation.

The published airfoil measurements at 15 GHz supply context for a larger automatically certified job. Compressed assembly took 172.7 of 261.6 elapsed seconds at 180 angles and the factorization took 23.0 seconds. A separate 4,416-unknown asymmetric coated pair spent 26.6 out of 35.9 s in assembly. Earlier real-geometry experiments found no consistent end-to-end gain from changing worker admission order or reusing row/column intersections already sampled for compression. These historical figures came from the November 28 efficiency study and the asymmetric-geometry study. Their times are separate from the new measurements below.

## Padding used by high-order quadrature

For singular and nearby interactions, the shipping code groups 64 tasks into a matrix multiplication. Padding even one task to that fixed width preserves its summation shape when job scheduling changes. An experimental one-line override used a fixed width of eight. Every other numerical setting, quadrature node, field check and tolerance stayed at the shipping value. A smaller width works on arbitrary shapes. Its possible speed benefit is limited to the fraction of the job spent in this particular contraction.

We ran two fresh processes per version and geometry, in baseline, trial, trial, baseline order. Each one-thread job ran on CPU 2 at main 394f782, computed both complex fields at the 180 angles 0, 2, …, 358 degrees, and passed the native strict gate. The two additional instrumented processes on each geometry recorded actual matrix shape counts and time inside the contraction. Worker elapsed and CPU clocks started before NumPy import, after interpreter start and a few standard-library imports. They include geometry loading, fixed-mesh GHOST solving and writing raw fields. The tests omit Automatic mesh search. The profiling pilot used −90° through 89° in one-degree steps on the same airfoil.

| Input | Actual solver, largest unknowns | Wall seconds for width 64 | Wall seconds for width 8 | Padding factor, 64 → 8 | Contraction CPU seconds, 64 → 8 |
|---|---|---|---|---:|---:|
| Original mixed-material airfoil, 2 GHz P2 | H-matrix, 1,966 | 11.86, 14.82 | 11.55, 14.63 | 3.66 → 1.23 | 1.272 → 0.939 |
| Asymmetric two-material coating, four junctions and PEC core, 4.347602 GHz P3 | Smaller Compressed path, 802 | 2.66, 2.32 | 2.33, 2.30 | 2.31 → 1.12 | 0.130 → 0.087 |

Padding factor counts processed scalar row-samples divided by physically requested scalar row-samples. Across both repeated pairs, all saved complex field amplitudes were bit-identical. The median airfoil RSS was 223.6 and 224.0 MiB, respectively. The junction's was 139.6 and 135.1 MiB. Independent deterministic probes covered two channels, three quadrature orders, regular and singular node sets, batch sizes 1 through 65 and affine-transformed subintervals. All 36 agreed bit for bit across widths on this Linux BLAS, across reordered batches and for the independently evaluated last row.

The measured airfoil microstage gained 0.33 CPU seconds in a roughly 13 second job. Its two fresh-process wall medians differed by 0.25 s with overlapping ranges. The corresponding junction microstage gained 0.043 s. Its 0.18 s difference in whole-job medians is larger than the directly measured stage benefit and the wall ranges overlap. This supports a bounded micro-optimization, with insufficient evidence for a general product speedup. The release library, solver options and source tree were kept intact. Runs shared a Linux host with other work pinned to different cores. Multithreaded BLAS, Windows, P1-only jobs that do not use this polynomial contraction, a physical 32 GB desktop and a separate high-frequency complete certification comparison are outside this test.

## Reproduction

Use Python 3.12 with the release requirements and the standard Linux shared libraries at main 394f782. Set PYTHON to that interpreter and BENCH_CPU to an allowed CPU. From this directory run:

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
PYTHON=python BENCH_CPU=2 sh run.sh /path/to/main
taskset -c 2 python verify_moments.py /path/to/main
python score.py
taskset -c 2 python -m cProfile -o results/explore.prof airfoil_driver.py /path/to/main airfoil.geo 2 8 2 compressed results/explore --rhs auto
```

The pilot profile is also retained as plain text in results/explore-pstats.txt. summary.json is computed directly from the complex arrays and worker records. Each trace records the shape histogram. The study predeclared the comparison in PLAN.md after the original profile.
