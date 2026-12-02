# Windows Dense and Compressed on a thin magnetic layer

On the public 12,002-unknown magnetic film, Windows Automatic selected tile Compressed despite admitting in-memory Dense. Forced Dense finished in 98.0 s. Compressed with the strip cache took 442.0 s. Halving the material contrast gave the same choice and a 139.9 s versus 908.6 s result. The largest field difference from matched Dense was 1.20e-13 of peak. On these two fits-in-RAM cases, a narrowly scoped preference for Dense would reduce wall time by 78% and 85% while using approximately 2 GiB more resident memory.

## Measurements

Each row compares fresh processes on the same Windows Server 2025 x64 runner. The three cases had separate runners. The fixed P1 solves used 9 GHz, 180 monostatic angles (0 to 358 degrees) and both polarizations. Every solver passed the discrete-system quality gate. Stock is cd7b51d. The timed cache is Claude’s thin-strip-reuse.patch at 969d6af, applied to an independent copy of stock. The integrated implementation uses the same ordered-column comparison and also defers allocating the row indices until a cache miss. The speed measurements refer to the tested prototype.

| Film / unknowns | Actual backend | Full process s | Peak working set GiB | Peak private GiB | Largest TE / TM field change vs same-host Dense |
|---|---|---:|---:|---:|---:|
| Public / 12,002 | Dense | 97.98 | 4.649 | 4.892 | reference |
| Public / 12,002 | Automatic, cached tile | 441.96 | 2.698 | 2.985 | 3.94e-15 / 1.20e-13 |
| Half susceptibility / 12,002 | Dense | 139.89 | 4.623 | 4.844 | reference |
| Half susceptibility / 12,002 | Automatic, cached tile | 908.58 | 2.670 | 3.018 | 3.43e-15 / 2.37e-14 |
| Half susceptibility / 3,002 | Dense | 13.01 | 0.420 | 0.665 | reference |
| Half susceptibility / 3,002 | Forced cached tile | 56.82 | 0.311 | 0.573 | 4.81e-15 / 3.15e-14 |
| Half susceptibility / 3,002 | Forced stock tile | 517.41 | 0.277 | 0.588 | 4.81e-15 / 3.15e-14 |

The selector priced Dense and Compressed at 37.36 and 37.65 cost units on both large fixtures. It chose Compressed under the 10,000-unknown size preference. The 3,002-unknown probe selected Dense. On that smaller fixture, reusing strips cut Compressed time by 89% and the per-angle fields had zero numerical difference from stock Compressed. Small- and large-mesh findings are distinct. The unmodified 12,002-unknown Compressed job already exceeded 97 minutes in Claude's study and was not rerun on Windows.

Cross-OS agreement on the public film was within 2.19e-14 TE / 1.08e-14 TM for Dense and 2.15e-14 TE / 1.08e-14 TM for cached Compressed, against Claude's public fields from Linux. Differences use the maximum complex absolute error over the 180 angles divided by the reference peak in the corresponding channel. The matched timings include Python startup, an explicit Automatic planning probe, the normal solver and recovery save. Inside the actual public fresh sweep the times were 95.85 s and 440.54 s.

## Hardware, threads and scope

Each runner reported 2 physical cores, 4 logical CPUs and 15.995 GiB RAM. The process had access to all four logical CPUs. The interactive CPU budget was three slots, and the solver recorded two assembly threads. Both NumPy and SciPy OpenBLAS pools reported a two-thread limit. Every method ran in one process. For the two large fixtures, sampled CPU time divided by whole-process wall time was 1.81–1.86 for Dense and 1.07–1.09 for Compressed. The process reached 13 live OS threads, including idle and runtime threads. The log also reports how many threads accumulated 31 ms CPU within a single 400 ms sampling interval. That count can exceed the logical CPU count through time sharing. Working set and private bytes are process measurements, not forecasts.

These are single runs on an S-shaped open film, with one independent change in electric and magnetic susceptibility. The far field comes from a fixed mesh. The Windows comparisons support a constrained routing experiment for this in-memory thin-layer path. They do not establish a general crossover for dielectric bodies, conductors, disk-backed Dense, or hierarchical Compressed. Actual 32-GiB and eight-core-plus hardware remain untested here. Repository workflows use standard hosted labels, the available integration cannot enumerate self-hosted runners, and no verified larger runner was available for these measurements.

## Evidence

Scalar results, selection records, native DLL hashes, BLAS configuration and per-channel comparisons are in scalars.json. The workflow .github/workflows/windows-thin-layer.yml runs bench.py and solve.py. Exact input paths and timing limits are in PLAN.md. Geometry copies, recovery directories and field arrays were removed on the runners. The repository contains the pre-existing public reference fields on Claude's branch.

- Windows numerical results: https://github.com/14cole/20261028_GRIM/actions/runs/46957966618
- Strip cache 24bfaad, native Windows and Ubuntu suites (72 tests per platform): https://github.com/14cole/20261028_GRIM/actions/runs/46958211668
- Separate paired-assembly change 6c21cf3, native Windows and Ubuntu suites (72 tests per platform, including real HODLR): https://github.com/14cole/20261028_GRIM/actions/runs/46959042110
- Integrated main 043e9c8, all 74 tests passed on Windows (5.799 s) and Ubuntu (6.947 s): https://github.com/14cole/20261028_GRIM/actions/runs/46961656317
