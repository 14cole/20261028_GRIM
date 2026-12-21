# Reproduce G2D-0038

## Offline verification

Use the evidence directory as the working directory. Verification reads the gzip JSON Lines evidence, recomputes the tables and checks convergence and field identities. It does not rerun the solver. Use Python 3.13 with NumPy 2.4.6. For seven prior field digests add the optional comparison with E.

```bash
sha256sum -c SHA256SUMS
python3 -B scripts/tables38.py
python3 -B scripts/check38.py
python3 -B scripts/tables38.py --previous "$E"
```

## Recompute in scratch

Use absolute paths to clean copies of these trees.

| Variable | Input |
|---|---|
| G | [GHOST at 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST), including its Linux libraries |
| K | [G2D-0023](https://github.com/14cole/20261028_GRIM/tree/28d992dca921b9c410da1d1e752b0ca97413f6f5), original driver, series and environment |
| Z | [G2D-0036](https://github.com/14cole/20261028_GRIM/tree/a896bcf9fb87321e90622004015672d26a7abf22), fixture definitions |
| E | [G2D-0037](https://github.com/14cole/20261028_GRIM/tree/99a48c74f681e7fc9ba99d8261728a10fd036d8f), comparison digests, full-row audit driver and Wq correction |
| D | This evidence export |
| P | Python executable |
| R | A new output directory |

Recorded on Linux x86-64, Xeon Platinum 8573C, four CPU quota, 16 GiB RAM limit, Python 3.13.5, NumPy 2.4.6 and SciPy 1.17.1. One assembly and BLAS thread per solve. Double-complex arithmetic. Use a clean shell and a private TMPDIR with several GiB of scratch space. The original used memory-backed scratch. Source order matters because more than one tree has a cases module. All experimental changes are scoped to research processes. No patched product checkout is needed.

```bash
set -eu
mkdir "$R"
mkdir "$R/raw"
cp -R "$D/scripts" "$R/"
cd "$K"
source src/env.sh "$G"
export PYTHONPATH="$R/scripts:$E/scripts:$Z/scripts:$PYTHONPATH"
export TMPDIR
cd "$R"
"$P" scripts/check38.py
"$P" scripts/reference38.py raw/reference.gz smooth
"$P" scripts/reference38.py raw/circles.gz circles
"$P" scripts/physical38.py raw/physics.gz
"$P" scripts/runner38.py raw/primary.gz
"$P" scripts/line38.py raw/line.gz
"$P" scripts/survey38.py grid raw/survey.gz
"$P" scripts/survey38.py more raw/extra.gz
"$P" scripts/stress38.py raw/stress.gz
"$P" scripts/group38.py audit raw/group.gz
"$P" scripts/controls38.py raw/controls.gz
"$P" scripts/timing38.py raw/time.gz
"$P" scripts/group38.py timing raw/gtime.gz
"$P" scripts/equal38.py raw/equal.gz
"$P" scripts/tables38.py --write
"$P" scripts/tables38.py
```

The final three measurement commands run one job at a time. Earlier accuracy runs use up to four parallel jobs. Each solve uses a fresh child. Files are opened exclusively. After interruption, keep partial files for diagnosis and use a fresh destination for the affected group. Time only complete series. Job completion order, timings and addresses can vary. Digest agreement across numerical libraries is not assumed. Run the optional prior-digest comparison separately when reproducing the original environment.

Wall time is solver time, excluding interpreter startup and external validation. Peak RSS is the process high-water mark in MiB. Stage timers come from GHOST. Dense timing arms rotate through four settings at the small size and three at the larger size. Compression timings use two pairs in each order per case. The ε=800 equal-size comparison uses P1, P2, P2, P1. The latter was selected after the survey and is exploratory. No other benchmark ran in this work area during those measurements. No Windows timing inference.

The raw archives contain one independently compressed JSON line per completed record. Only selected records include a base64 array, ordered as 361 by 2 little-endian complex128. Summary-only records retain checks and digests where available. The verification script uses assertions and should run without Python optimization. In CSV files a false gate records a failure. Runs with strict stopping disabled expose the diagnostic values only. For smooth comparisons, dB and phase use the reference amplitude above −80 dB relative to each channel peak. Lower samples have their absolute peak-normalized error recorded separately. The same-mesh comparisons inherit the G2D-0037 audit definitions.
