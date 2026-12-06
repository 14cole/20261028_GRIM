# Hosted Dense partner reservation results

The product candidate 941574740877c50c6314144db2352accbba6fc2c and baseline b541b71c123facdc9b9462f5c527c8d6d955cf3b were exercised through recovery-backed run_fresh in new processes on the same VM for each comparison. The completed validation workflow passed all six jobs and 126 unit tests on each OS. No native files were rebuilt. Compiled operators and the existing Linux and Windows Python environments were exercised. The runner used Python 3.11, pinned NumPy and SciPy, two solver CPUs, 180 monostatic angles per frequency and both polarizations.

| Host | Geometry and RAM | Baseline → candidate wall seconds | Time to first field (s) | Peak process-tree RSS (GiB) | Reported operator-stage calls per frequency |
|---|---|---:|---:|---:|---|
| Linux | Specified P1, 6 GiB | 22.80 → 16.41 | 15.56 → 11.14 | 0.861 → 1.087 | 2 → 1 |
| Windows | Specified P1, 6 GiB | 19.36 → 13.23 | 12.89 → 8.96 | 0.752 → 0.915 | 2 → 1 |
| Linux | Specified P1, 2.58 GiB | 18.23 → 17.88 | 12.43 → 12.05 | 0.862 → 0.861 | 2 → 2 |
| Windows | Specified P1, 2.58 GiB | 20.08 → 20.25 | 13.31 → 13.44 | 0.746 → 0.757 | 2 → 2 |
| Linux | Certified airfoil, 6 GiB | 65.84 → 63.12 | 27.95 → 26.05 | 2.088 → 2.549 | 9 → 6 |
| Windows | Certified airfoil, 6 GiB | 47.19 → 46.90 | 21.93 → 22.11 | 1.854 → 2.330 | 9 → 6 |

The conductor sweep uses 1,741, 2,466 and 3,187 panels at 2.4, 3.4 and 4.4 GHz. At the tight grant, both versions booked 2.560456 GiB including two worker interpreters and produced bit-identical fields. The certified airfoil used 640, 870 and 1,334 panels at 2, 3 and 5 GHz and published P3 on the first P2/P3 comparison at every frequency. Its fields were bit-identical on both operating systems. All six final comparisons used two concurrent workers and saved all three frequencies through workers with zero deferrals. Under the funded specified mesh, the largest complex difference in these final comparisons was 1.37e-15 of the respective reference peak. Usage of additional admitted RAM was measurable. On the Windows certified job the wall-time difference was about 0.6%.

The first hosted run had five successful comparison pairs. Linux funded stopped before the solver comparison because four GUI test modules could not import libEGL.so.1. The evidence workflow supplied that desktop runtime to the headless hosted Linux test image and repeated all six comparisons using the identical product commit. The first Windows funded result was 33.03 → 22.39 s with peak 0.754 → 0.978 GiB. Across all eleven completed pairs the largest complex-field difference was 1.60e-15. Hosted VMs differ in speed. Each time comparison is one pair on one VM, and the first run on a different VM is reported separately. These results do not establish throughput or memory effects for other geometry families or a physical 32 GB desktop.

[Final workflow](https://github.com/14cole/20261028_GRIM/actions/runs/47718395678) · [First workflow](https://github.com/14cole/20261028_GRIM/actions/runs/47718266169)

## Raw records

HOSTED_EVIDENCE.zip contains the two complete complex polarizations, six per-polarization/per-frequency scores, timing, worker grants, operator counts, gates, number of panels, memory and completion times for every finished pair. Jobs and suite summaries are included. Each GitHub artifact was downloaded and its SHA-256 checked against GitHub's artifact digest before extraction. provenance.json contains the original digest and ID for each pair. SHA256.json checks the files in this archive. To score the fields independently, extract the archive and run:

```bash
python rescore_hosted.py 941574740877c50c6314144db2352accbba6fc2c hosted/47718395678
python rescore_hosted.py 941574740877c50c6314144db2352accbba6fc2c hosted/47718266169
```
