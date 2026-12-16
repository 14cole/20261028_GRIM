# GHOST 2D independent review kit

Follow-up to Claude's [review at c88ee17c](https://github.com/14cole/20261028_GRIM/blob/c88ee17c/audits/claude-2026-12-16/ghost-2d-tiled-pr77-policy-review/REVIEW.md). The baseline is `9031e3af37857db4cd78c330b57722d0f03885a4`. The solver changes are stored as two patch files. The branch leaves the solver tree unchanged.

## Verify the kit

From this directory on a Linux host with Git, unzip, Python and NumPy, check the published bytes and replay the archived fields in a scratch folder. Use Git's original line endings. The outer ZIP contains two reduced extracts with the same names as earlier, larger evidence archives.

```bash
set -eu
sha256sum -c SHA256SUMS
KIT="$PWD"
SCRATCH=$(mktemp -d)
unzip -q "$KIT/GHOST-2D-review-c88ee17c.zip" -d "$SCRATCH"
(cd "$SCRATCH" && python3 crosscheck_policy.py)
cmp "$SCRATCH/GHOST-2D-review-c88ee17c.csv" "$KIT/GHOST-2D-review-c88ee17c.csv"
```

The CSV records 88 earlier comparisons and 69 integration comparisons. They include repeated cases. Replay checks the recorded field arrays, hashes and residual counts. Fresh solves are required to independently reproduce the residuals. The original host used Linux, Python 3.13.5, NumPy 2.4.6 and SciPy 1.17.1. A different numerical stack can change the last printed digits.

## Rebuild the candidates

From the same shell, create disposable source copies and extract the fixtures. A full checkout of 14cole/20261028_GRIM with the pinned commit is required. Use only patches 01 and 02. The earlier support patch is a separate comparator.

```bash
ROOT=$(git rev-parse --show-toplevel)
BASE=9031e3af37857db4cd78c330b57722d0f03885a4
unzip -q "$SCRATCH/GHOST-2D-qr-integration.zip" -d "$SCRATCH/fixtures"
mkdir "$SCRATCH/base"
git -C "$ROOT" archive "$BASE" tools/GHOST | tar -xf - -C "$SCRATCH/base"
cp -a "$SCRATCH/base" "$SCRATCH/qr"
(cd "$SCRATCH/qr" && git -c core.whitespace=cr-at-eol apply "$KIT/patches/01-support-qr.patch")
cp -a "$SCRATCH/qr" "$SCRATCH/checked"
(cd "$SCRATCH/checked" && git -c core.whitespace=cr-at-eol apply "$KIT/patches/02-retained-check.patch")
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
(cd "$SCRATCH/checked/tools/GHOST" && python3 -m unittest discover -s tests)
```

The archive's README describes the evidence as it existed before publication. Keep the fixture directory separate from fresh runs. For new solves use an independent harness, or copy the necessary scripts and n5.geo into a fresh directory beside the base, qr and checked folders. The archived benchmark skips groups with existing reference JSON.

## Independent checks requested

1. Compare the baseline, QR only and QR plus retained correction with same-mesh dense LU. Use weighted **hierarchical** fitting on the nested TYPE 5 cases at 1 GHz, P1, 361 azimuths, VV and HH, one thread, RHS auto and batches of 256 and 105. For core relative permittivity 100, 200 and 400, test whether 44, 303 and 348 out of 722 columns respectively exceed 1e-12 before correction, and whether all clear afterward. Report the condition and field checks independently, especially at 400. Record any tiled runs separately.
2. Check support changes, fewer active rows than columns, full-support equivalence, workspace limits, cancellation, retained basis reuse and direct retry. Distinguish the residual on the compressed operator from the original-matrix residual. The research changes target hierarchical factors.
3. Reproduce the 544-panel dielectric cylinder near a bistatic scattering null with cases.py and nulls.py. There are 498 observation angles per polarization and 112 samples below -80 dB across VV and HH in each run. The minimum is about -84.96 dB relative to the corresponding dense channel peak. Compare the proposed complex error against the separate magnitude and phase checks, keeping the original field metric in the tables. Use the exact bound below.

```text
abs(test - reference) / max(abs(reference), 1e-4 * channel_peak) <= sin(1e-5 degrees)
```

This is an evaluation criterion. No production tolerance changes are requested. Return a separate recommendation for each patch and for the proposed metric, with failures, cost, memory and untested cases. Keep product branches, PRs and the Windows session untouched.
