# G2D-0070 · First native Windows checkpoint

**Main [9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST) took 441.99 s inside the continuous driver and 443.16 s from Windows process creation to exit.** Root CPU was 790.89 s, the complete Windows job used 790.97 CPU s, and the enclosing launch and observed exit took 443.26 s. One solver process ran frequencies serially. Four assembly and four BLAS threads were specified. The preliminary library load check runs in a separate short-lived Python helper before the solve. There was no concurrent benchmark.

The solver process reached 3295.7 MiB peak private commitment and 2885.9 MiB peak working set. The complete job peaked at 3,296.9 MiB committed. The 100 ms supervisor recorded minima of 14114 MiB available RAM and 11037 MiB available system commit. This machine runs Windows 11 x64 on a Ryzen 7 9800X3D, 8 physical cores, 16 logical, 31,849 MiB RAM. The existing environment uses CPython 3.13.18, NumPy 2.4.6, SciPy 1.17.1 and psutil 7.2.2.

I ran the [archived wrapper](https://github.com/14cole/20261028_GRIM/blob/914625972ced7084a6b8a8b25bb34a8780bdacf0/benchmarks/ghost-2d-windows-pr63/scripts/sweep.py) with its original common module and numerical environment against a clean detached main. The input was the stock airfoil in inches, global P1, 20 panels per wavelength, grading off, CPU compressed, 0–360° inclusive by 1°, VV and HH. The exploratory driver exported each completed frequency. Its own settings omit condition estimation, automatic mesh certification and strict rejection. The quality diagnostics remain in the exports. This measurement answers the historic profile question. A separate desktop Automatic measurement follows.

| GHz | Panels | Unknowns | Backend | Interval s | Assembly s | Factor s | Gate | HH retry columns |
|---:|---:|---:|---|---:|---:|---:|---|---:|
| 1 | 1926 | 2940 | cpu_hmatrix | 5.63 | 3.82 | 0.41 | Pass | 0 |
| 2 | 3766 | 5730 | cpu_hmatrix | 10.40 | 7.20 | 1.14 | Pass | 0 |
| 3 | 5666 | 8608 | cpu_hmatrix | 17.37 | 12.40 | 1.90 | Pass | 0 |
| 4 | 7502 | 11392 | cpu_hmatrix | 23.67 | 16.76 | 2.58 | Pass | 0 |
| 5 | 9408 | 14282 | cpu_hmatrix | 35.54 | 26.16 | 3.56 | Pass | 0 |
| 6 | 11242 | 17060 | cpu_hmatrix | 45.62 | 34.11 | 4.27 | Pass | 0 |
| 7 | 13146 | 19946 | cpu_hmatrix | 53.08 | 38.88 | 5.08 | Pass | 0 |
| 8 | 14982 | 22730 | cpu_hmatrix | 65.84 | 42.58 | 5.79 | Pass | 256 |
| 9 | 16884 | 25612 | cpu_hmatrix | 86.96 | 58.55 | 7.49 | Pass | 256 |
| 10 | 18724 | 28402 | cpu_hmatrix | 97.59 | 65.49 | 8.08 | Pass | 256 |

Per-frequency intervals include meshing and save. Nested stage clocks must not be added to driver time. Compressed assembly totaled 305.94 s and factorization 40.30 s. The 10 GHz mesh matches the earlier Windows profile. The Linux graded reference has 28,466 unknowns and uses a different policy, one thread and ten processes.

I verified all ten GRIM exports, angle order, channels and 7,220 finite complex values. The largest per-channel peak-normalized discrepancy against archived PR 63 B1 is zero. The combined SHA-256 matches bit for bit. The largest sampled backward error in the factors was 3.619e-13. 3 HH reconstructions triggered full-batch recovery, including 8, 9, 10 GHz. These are sampled checks and a previous-solver comparison. They do not establish same-mesh dense accuracy or mesh convergence.

The first instrumentation attempt stopped at library validation before the first solve. The monitor misclassified the required load checker as another solver. I preserved that stop, allowed only the expected far DLL check before output creation, and reran in a fresh folder. The job, reserve, private cap and runtime protections stayed active. This is one observation. Do not infer a speedup or change any defaults.

| SHA-256 | Digest |
|---|---|
| Airfoil | b167517986a9d549b024b16f37c692e0ece3382bdcaaf35fe1a036a3c5a82d70 |
| Ten fields in frequency, angle, VV/HH order, little-endian complex128 | 002938056f96baa3d82c7572aeedfc28e4f341dbab34b347002fbaf6ced0cb6d |
| Private receipt inventory | 5e4fcd522441a5a0b79bf1c762fce6721e5eb64348e7626bbc72bf3cfba6cc12 |
| Pre-comparison plan | ebaf056e9fefab3f424a98fbaf16d4efed84143a6bc8c4f9bfc48a274e4be43f |
