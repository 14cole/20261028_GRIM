# Dense assembly on unrelated geometries

**Keep the shipping native kernel.** Changing how the Green-function interpolation polynomial is evaluated preserved every complex field on five inputs. The change did not produce a repeatable whole-job speedup across those geometries. The unchanged phase measurements identify the portions of these jobs worth addressing next.

## What was measured

At main 394f782, we used production Dense GHOST, its shipped Linux far, near and interpolation libraries, the same inputs, all 180 monostatic angles from 0 through 358 degrees, 8 GHz and both complex polarizations. All runs kept the condition and numerical quality gates enabled. Each timed process imported libraries, parsed geometry, solved, checked and wrote lossless complex arrays. Linux x86-64, one compute thread pinned to CPU 1, release NumPy 2.4.6 and SciPy 1.17.1. Other tasks shared the cgroup. CPU and wall time are retained separately in every receipt.

Earlier research already tested BLAS residual expressions, dense batching, mixed-precision LU, RHS rank compression, within-job polynomial pairing and memory-sensitive system storage. This experiment instead modifies only the native code that evaluates the two complex Green-function channels for each distant quadrature pair. Each channel has a real and imaginary component evaluated independently with the same normalized distance. The candidate evaluates those four real polynomial components together and specializes the usual degree 12. It uses GCC’s x86-64-v3 instruction set on this supporting CPU. Floating-point contraction is off in every version. The slower-path asymptotic evaluation, close-panel quadrature, polynomial fit, far-distance mask, scatter destinations, LU and quality checks remain as in shipping. The assumption that general x86-64 desktop machines can run v3 instructions would require capability-based dispatch for any release.

Nine implementations were tested on five measured quadrature layouts using actual validated GHOST tables, an irregular panel mask, and seeded asymmetric curved panel arrangements. They included the shipping binary, a same-host source rebuild, generic and v3 compiler settings, independent versus joint-channel Horner evaluation, degree specialization, and an alternative which accumulates one panel pair’s local basis block before writing it. All 405 comparisons gave bit-identical full returned operator tiles, including mirrored derivatives. The v3 specialized candidate was selected for complete jobs based on the preliminary tile results. On the final eight- and nine-point cubic layouts it took about 10–11% less median kernel CPU time. Other layouts and variants changed the ranking. The local-accumulator variant regressed heavily on the high-order tiles. The original scatter and table qualification are exercised on every physical job.

## Fresh fixed-P3 full jobs

Three fresh runs per implementation per geometry in A/B, B/A, A/B order. Each input had an asymmetric geometry. Held is a connected coated conductor with two loss-bearing media, a narrow partial slot and junctions. Near is a separated PEC and lossy magnetic dielectric. Uniq3 is a set of three different polygons. Smooth PEC and Smooth dielectric were independently generated for this experiment. Neither smooth boundary has reflection symmetry. The dielectric has relative permittivity 3.15−0.10i and permeability 1.10−0.02i.

| Geometry | Panels / largest system | Median whole wall, shipping → candidate | Median far-kernel CPU, shipping → candidate | Shipping assembly / LU / batched RHS wall |
|---|---:|---:|---:|---:|
| Held | 580 / 2,809 | 6.79 → 6.58 s | 0.711 → 0.609 s | 2.77 / 1.77 / 0.36 s |
| Near | 66 / 306 | 0.90 → 0.91 s | 0.018 → 0.017 s | 0.27 / <0.01 / 0.01 s |
| Uniq3 | 144 / 432 | 1.09 → 1.00 s | 0.083 → 0.075 s | 0.46 / 0.01 / 0.01 s |
| Smooth PEC | 280 / 840 | 2.96 → 2.95 s | 0.404 → 0.422 s | 1.38 / 0.09 / 0.06 s |
| Smooth magnetic dielectric | 210 / 1,260 | 3.26 → 3.69 s | 0.349 → 0.320 s | 1.64 / 0.28 / 0.13 s |

Every fixed-P3 complex amplitude, condition estimate and maximum residual was bit-identical across all six runs per input. The two versions’ empirical time ranges overlapped on all five inputs. The 0.102 s improvement in the isolated held-body native far loop covers about 1.5% of baseline whole-job time. On the smooth PEC it got slower. Absolute Linux times varied substantially, including with other workers sharing CPU quota. These are three-run descriptive comparisons and cannot support a precise percentage effect. The much larger assembly row includes additional operators, close quadrature, creating the matrices and routing their contributions. The inclusive timing counters have overlapping scopes and must not be summed.

Fixed P3 is a specified, identical discretization designed to expose numerical effects. Equality here validates consistency with the shipping discrete answer. It establishes no analytical accuracy bound and does not measure Automatic's complete mesh selection.

## Shipping Standard Automatic

A supplemental fresh pair per geometry ran the production certified entry point, its shipping Standard policy, normal efficient defaults and the same explicit single-thread Dense backend. All ten jobs certified. Every field, maximum residual, condition estimate, accepted basis order and panel count matched exactly. These are single pairs on a shared host. They measure the actual workflow and cannot establish a precise timing advantage for either executable.

| Geometry | Accepted basis, panels / largest system | Whole wall, shipping → candidate | Shipping operator construction / LU / RHS wall |
|---|---:|---:|---:|
| Held | P3, 124 / 598 | 2.72 → 2.40 s | 1.49 / 0.05 / 0.05 s |
| Near | P1, 131 / 195 | 0.97 → 0.97 s | 0.33 / <0.01 / 0.01 s |
| Uniq3 | P1, 275 / 275 | 1.22 → 1.24 s | 0.53 / 0.01 / 0.01 s |
| Smooth PEC | P1, 420 / 420 | 1.65 → 1.62 s | 0.84 / 0.01 / 0.06 s |
| Smooth magnetic dielectric | P1, 315 / 630 | 1.89 → 1.82 s | 1.10 / 0.04 / 0.04 s |

On these modest Automatic jobs the 180 right-hand sides took less time than operator construction in every case. Shipping’s adaptive policy also changed the number of unknowns and polynomial order relevant to any optimization. Converting one innermost operation to wider CPU instructions cannot eliminate the larger expense of building the discretized operator. [Full per-run medians and Standard checks](summary.json)

## Reproduce

Use a Linux export of main at 394f782 with `tools/GHOST` and `GRIM_Backend`, release requirements, and an x86-64-v3-capable computer for the architecture-specific variants. Source files and shared libraries under build/ are generated from the tracked release C file. Shipping calls load the originally distributed library. A separate unmodified source rebuild also checks compiler context.

```sh
export GRIM_ROOT=/path/to/main
export PYTHON=/path/to/release-venv/bin/python
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 BENCH_CPU=1
"$PYTHON" generate.py
"$PYTHON" build_trial.py "$GRIM_ROOT"
taskset -c "$BENCH_CPU" "$PYTHON" compare.py
sh run_jobs.sh
"$PYTHON" summarize.py
```

Pick an available CPU in the local affinity mask. The original compiler was GCC 14.2.0. These tests did not run on Windows or a physical 32 GB desktop. Measurements used the native shim to load each research .so inside its own worker. All raw fields and timings are in results/, with a reproducible comparison in summary.json.
