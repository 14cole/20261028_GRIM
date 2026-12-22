# G2D-0059 reproduction

[Study](README.md) · [Formula and eligibility](METHOD.md) · [Measurement correction](integrity.txt)

## Offline verification

From an LF export, run `python3 -I -B score.py`. This standard-library check validates the published file hashes, rebuilds the tables in memory from compact measurements, matches each timed result to its own audited field digest, verifies replaced runs and checks test and physics records. It checks evidence consistency. Repeating the measurements requires the original solver and an independent dense solve. Fields and solution batches are omitted from the publication.

## Inputs and build

Use disposable sibling directories in a quiet Linux workspace. Begin with a fresh copy of this study in a folder called next. Leave product checkouts untouched. Review the pinned code and compiler inputs before running anything. REPO names a local clone containing the following immutable objects and P names an existing compatible Python interpreter. The host used Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1, OpenBLAS and GCC 14.2. The research shared objects are loaded only by these isolated processes. No shipped library, package or manifest is replaced. Verify available RAM, solver resource limits and scratch before starting. Use a fresh directory each time and keep original failures. Plan for at least 16 GiB RAM, several GiB of scratch and CPU IDs 0 through 3, or adapt affinity to the physical host. Verify that no other ongoing work shares those CPU resources.

~~~bash
set -euo pipefail
export P REPO PYTHONDONTWRITEBYTECODE=1 GHOST_2D_MIRROR_LU=0
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
(cd next && "$P" -I -B score.py)
mkdir pilot study lab exp run dark
git -C "$REPO" archive 70192d4c196c2fefe194e7c378101eab000f526c | tar -x -C pilot
git -C "$REPO" archive 0f802f6c6c865bfead62ea69cb7e576017724836 | tar -x -C study
git -C "$REPO" archive 9ba067122cd18a3858227f4a546b7530c8423b4a | tar -x -C lab
git -C "$REPO" archive 26237556b2afaa3a93b0e29215744b52ff7bbb63 | tar -x -C exp
git -C "$REPO" archive 620f3cb246b2b06493cd8f85acaba575be9761c0 | tar -x -C run
git -C "$REPO" archive fe7e8ce8558a247f0a89e960c19ed14eec9f1263 src/scenes.py 'raw/*-points.json' | tar -x -C dark
for dir in pilot study lab exp run;do (cd "$dir" && sha256sum --check --strict --quiet SHA256SUMS);done
mkdir -p pilot/main pilot/local
export G="$PWD/pilot/main/tools/GHOST"
unset PROFILE SPLIT G59_OUT
git -C "$REPO" archive 9031e3af37857db4cd78c330b57722d0f03885a4 tools/GHOST | tar -x -C pilot/main
(cd pilot && bash build.sh)
cd next
mv results published
mkdir work logs results
bash build.sh
"$P" checks.py >results/checks.txt 2>&1
~~~

Use a clean environment without extra GHOST overrides, G59_OUT or Python search paths. The baseline is an export of main. The four arms are stock, radial (0051 touching pairs), stream (0059 regular near pairs) and joint (both). The primary study compares stock with joint. Target controls additionally test the components separately. The prior nested fit is enabled exclusively in guarded.py. The task queue never supplies executable arguments to these experiments.

## Fresh campaign

The following sequence runs the groups separately, a safer ordering for replication. Each group respects the one-thread and one-CPU-per-timing-lane budget. Wall time starts at process launch and includes imports, return and diagnostics. The initial campaign placed supplemental jobs on available cores as they became free. An affinity overlap required the [documented replacements](integrity.txt). The clean procedure does not generate those exclusions.

~~~bash
bash campaign.sh audit auto compressed
bash extras.sh transfer control
"$P" -B physical59.py series
"$P" -B physical59.py bistatic
"$P" -B regression.py stock >results/stock.txt 2>&1
"$P" -B regression.py joint >results/joint.txt 2>&1
for k in talon pebbles sails;do taskset -c 0 "$P" -B scale.py "$k";done
bash dark.sh metal magnet pair coat
"$P" -B extras.py four
bash guard.sh
bash isolate.sh
bash vary.sh
"$P" collect.py --clean
"$P" -I -B score.py --write
~~~

In the original four-lane campaign, panel.py scheduled the main comparisons. follow.py, more.py and finish.py filled available cores, and repeat.py produced complete replacement blocks. They are preserved for timing provenance only. Use the clean sequence above instead of combining those drivers. release.py removes only hash-checked intermediate solution arrays from the current experiment after recording the independent dense residuals. It leaves field vectors for collect.py. The direct matrix products are intentionally omitted during timing. Repeating the verification after a fresh campaign uses the --write mode to generate new local tables. It cannot validate a new run's timestamps or file hashes against the publication.

Phase and normalized errors can vary with BLAS, platform and conditioning. The verifier expects exact per-arm reproducibility on the same platform and reports numerical differences between arms. Preserve any discrepancy and investigate it. Do not change numerical tolerances or resource admission to make a replay pass.
