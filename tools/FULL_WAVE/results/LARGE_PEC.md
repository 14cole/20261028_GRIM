# 10 GHz PEC sweep

The 100 inch GRIM assembly rocket, monostatic, 360 azimuths on the zero elevation cut. Linux x64, AMD EPYC 9V74 80-Core Processor, 4 threads. The project shares this four-core host with short tests and build tasks during both sweeps. The second also overlapped one-thread numerical experiments. Times include meshing, diagnostics and the solve. MiB is process peak resident memory. GB is decimal. Block storage includes the assembled compressed matrix. Cache storage is additional temporary disk. The operating system can also use free RAM as a file cache.

**The physical error is unknown.** There are no measured fields for this model. The comparison checks two algebraic treatments of the same combined-field discretization. Both report an interior field warning near the nose. The complex [field samples](large_pec.csv) have the mesh origin phase, exp(+jwt) and RCS = 4π|F|².

| Run | Unknowns | s | MiB | Blocks GB | Cache GB | Projected residual | Reciprocity / peak | Interior maximum | Interior RMS |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| direct | 237204 | 3578.50 | 7605.1 | 18.04 | 0.00 | 8.505e-06 | 8.216e-16 | 0.54905 | 0.04279 |
| axial | 237204 | 3307.97 | 7483.3 | 25.04 | 2.75 | 1.154e-05 | 8.216e-16 | 0.54905 | 0.04279 |

## Detailed comparison

Direct integrates all orbit rows. Both runs compress and factor with the hierarchical method. Axial also uses validated interpolation and caches all source waves. Compare VV and HH separately per angle against direct. Split at 40 dB below the reference peak. The two cross channels vanish by symmetry. Report the larger absolute leakage in meters.

| Run | Samples through floor | Within 1 dB | Worst dB | Weak worst dB | Complex error / peak | Cross m |
|:---|---:|---:|---:|---:|---:|---:|
| direct | 354 | 100.00% | 0 | 0 | 0 | 2.9e-15 |
| axial | 354 | 100.00% | 0.00029 | 0.0016279 | 7.0197e-07 | 2.9e-15 |

## Selected profile totals in seconds

| Run | Mesh | Integrate | Interpolate | Reduce | Compress | Factor | Excite | Solve |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|
| direct | 17.54 | 1560.18 | 0.00 | 231.49 | 552.45 | 931.66 | 75.78 | 178.54 |
| axial | 17.32 | 804.05 | 96.09 | 325.63 | 448.85 | 1329.45 | 12.78 | 228.05 |

Axial accepted 73 of 147 attempted interpolants. Including validation and retries, the integrated entry count was 68.29% of the direct count. Assembly got faster. The larger intermediate factors and extra reduction work took back much of that saving. These measurements predate early merging and compression after sector projection.

## Repeat

Use the solver at 49b7cd2 for the first timing and 6d6016d for the second. Run in tools/FULL_WAVE with scratch created, preserving the first field file for the second test. Set OPENBLAS_NUM_THREADS and OMP_NUM_THREADS to 4. With current code, storage, timing and roundoff can change.

    python -m checks.measure rocket 10 --options '{"quality":"survey","algorithm":"hierarchical","scratch_dir":"scratch"}' --save scratch/spill-rocket-10.npy > results/rocket_10_spill.jsonl
    python -m checks.rocket_suite run ax10 --options '{"quality":"survey","algorithm":"axial","scratch_dir":"scratch","cache_waves":true}' --ghz 10 --reference spill > results/ax10.jsonl

Run the following with the current comparison script. Omit --collect to score the included fields without a simulation.

    python -m checks.large_pec --collect
