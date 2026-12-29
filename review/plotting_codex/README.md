# Independent Plotting checks

Source revision `35467077b2289e252d2e368a333f30aba59a59d4`. Predictions and the direct sum were committed first at `a119659fa5ff310a678601883c9c51c31d3db6d9`. All inputs are generated locally. No downloads or measured data are needed after setup.

From the repository root on Linux with Python 3.11 or later run

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
. .venv/bin/activate
export QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1
cd review/plotting_codex
python imaging.py
python sampling.py
python cuts.py
python levels.py
python window.py
python waterfall_time.py
python bench.py
```

These are measurement scripts. A successful exit means the experiment ran. Compare printed numbers with the predictions and the report on issue 81. They intentionally print discrepancies even if the next case can still run. Distances are meters, angles are degrees and frequency inputs are Hz unless the example converts them. A point of amplitude 1 has power 1. Image peak triplets give x, y and dB relative to unit intensity. Peak loss includes sampling between pixels. A separate direct sum tests calculation error at the actual pixels.

| Script | What to inspect |
|---|---|
| imaging.py | Complex sums, windows, units, body axes, off-grid loss, width, wraps, Composite, support tests by projection and PFA comparisons |
| sampling.py | Range peaks vs native matched sum, gaps, mixed steps, timing sign, rounded vs exact coordinates, inconsistent endpoints |
| cuts.py | Both radar datasets from a physical mask. RMS levels use all finite cells, inner percentiles trim about 10% on each end of each axis. The matched level divides by the desired unit field before coherent averaging. |
| levels.py | Sweep, Sector Stats and box output, circular statistics, phase, I/Q, comparison, CDF and elevation replay |
| window.py | Temporary Qt preferences, real controls, artist samples, recorded recipe arguments, gap crossing, marker labels, Waterfall, asynchronous replacement, Play and PNG export, ISAR mask source |
| waterfall_time.py | Three fresh processes per size and variant. Compares all cells and missing locations. The trial calls the original tiled linear path and does one log conversion for 3-D magnitude only. |
| bench.py | Three fresh processes per size and worker setting. Compares output digests for Az. vs D.R. |

Both benchmarks measure wall seconds for the preparation call after constructing the input. RSS is the Linux process high-water mark in MiB through that call, including setup. File-backed pages count when resident. Use an otherwise idle system. Output hashes can vary across numerical libraries. Compare runs within the same environment.
