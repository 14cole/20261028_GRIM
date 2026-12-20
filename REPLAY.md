# Reproduction guide

[Results](README.md) · [Method and scope](METHODS.md) · [Per-frequency data](tables/frequencies.csv)

## Offline evidence

From this folder, on an unmodified copy, run the following. The second command uses only the Python standard library. It verifies consistency of the published numbers. Full reproduction requires re-solving the cases.

```sh
sha256sum --quiet -c SHA256SUMS.txt
python3 -IB src/check.py
```

## Sources and platform

- [Main at 9031e3af](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST) for every input tree. The work is independent of PRs 78 and 79.
- [Previous Python + NumPy comparison patch](https://github.com/14cole/20261028_GRIM/blob/b2aa194a1091dd73606156b814e49a0d79326680/touching.patch). SHA-256 f019cf83c833e87898cd765b477c3271c9c76013ed88261e57b4fcd0e4727eee. No other prior research patch was applied.
- Linux x86-64, Xeon Platinum 8573C, four-core quota, 16 GiB cgroup memory. Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1, psutil 7.2.2, gcc 14.2.0. GHOST runtime libraries from the pinned revision. No external service required. Keep generated exports, temporary solutions and test runs outside any active working tree.

## Setup

Review this kit first. Use a fresh scratch directory on an executable filesystem. Set REPO to the repository with the pinned revision, KIT to this directory, P to the absolute Python interpreter and NUMPY_PATCH to a local copy of the patch above. Use a temporary volume with several GiB free for validation. This study used a RAM-backed temporary directory. Compiler output belongs in the scratch exports. The following Bash example creates fresh copies and leaves the evidence as published.

```bash
set -eu
export P REPO KIT NUMPY_PATCH
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1 GHOST_2D_MIRROR_LU=0
export TMPDIR=/dev/shm
S=$(mktemp -d "$PWD/replay.XXXXXXXX")
cd "$S"
cp -r "$KIT/src" "$KIT/fixtures" .
mkdir raw bench tables
export BASE="$S/base" G="$S/base" FUNDED="$S/fund" CANDIDATE="$S/together"
export PYTHONPATH="$G:$S/src"
revision=9031e3af37857db4cd78c330b57722d0f03885a4
for tree in base test fund numpy fast together recovery final;do
  mkdir "$tree"
  git -C "$REPO" archive "$revision:tools/GHOST" | tar -xf - -C "$tree"
done
echo "f019cf83c833e87898cd765b477c3271c9c76013ed88261e57b4fcd0e4727eee  $NUMPY_PATCH" | sha256sum -c -
(cd numpy && git -c core.autocrlf=false apply -p3 "$NUMPY_PATCH")
for tree in test fund together recovery final;do "$P" -B src/build.py "$S/$tree";done
for tree in fund together recovery final;do "$P" -B src/reserve.py "$S/$tree";done
"$P" -B src/recovery_build.py "$S/recovery"
"$P" -B src/floor.py "$S/final"
for tree in fast together final;do "$P" -B src/build_near.py "$S/$tree";done
```

## Timed solves

Use a quiet four-core allocation. Each invocation launches a fresh parent with a new pool. Inner assembly microbenchmarks include the entire solve. Results are written relative to the scratch directory. The combined sweep runs used the same native source and compiler arguments as fast.

```bash
for c in trap blob even foil tail;do G="$BASE" bash src/run.sh "$c" "$c-main1" auto;done
for arm in test1 test2 main2;do
  case $arm in test*) root=$S/test;; *) root=$BASE;; esac
  for c in trap tail foil even blob;do G="$root" bash src/run.sh "$c" "$c-$arm" auto;done
done
for c in foil blob trap even tail;do G="$FUNDED" bash src/run.sh "$c" "$c-fund1" auto;done
for c in tail trap foil;do G="$BASE" bash src/run.sh "$c" "$c-serial" 1;done
for c in foil trap blob;do G="$FUNDED" bash src/run.sh "$c" "$c-fund2" auto;done
"$P" -IB src/assembly_time.py "$BASE" "$S/numpy" "$S/fast"
for c in trap foil tail;do G="$CANDIDATE" bash src/run.sh "$c" "$c-together" auto;done
bash src/extra.sh
S="$S" bash src/final.sh
"$P" -IB src/scale.py "$BASE" "$S/fast"
for trial in main reserve;do
  root=$BASE
  if [ "$trial" = reserve ];then root=$S/recovery;fi
  G="$root" PYTHONPATH="$root:$S/src" "$P" -B src/recovery_trial.py foil "$trial"
done
```

The archived recovery probe ran during unrelated validation load. Exclude it from timing. To repeat the logic in isolation use the same invocation with the recovery tree and arm probe. The original main1 trap, blob and even runs used src/sweeps.py. Only their retry and requested-backend logging differs. The script above captures the more complete metadata for every repeat.

## Untimed verification

```bash
G="$CANDIDATE" "$P" -IB src/test_width.py -v > bench/scheduler.txt 2>&1
G="$S/final" "$P" -IB src/test_width.py -v > bench/final-scheduler.txt 2>&1
G="$S/final" "$P" -IB src/floor_test.py > bench/grant.txt
G="$S/fast" "$P" -IB src/test_near.py > bench/near.json
G="$CANDIDATE" PYTHONPATH="$CANDIDATE:$S/src" "$P" -B src/physical.py
G="$CANDIDATE" PYTHONPATH="$CANDIDATE:$S/src" "$P" -B src/refusal.py
(cd "$CANDIDATE" && PYTHONPATH="$CANDIDATE" "$P" -B -m unittest discover -s tests) > bench/suite.txt 2>&1
"$P" -B src/replay.py even foil trap tail blob coat normal
CANDIDATE="$S/final" LABEL=-final "$P" -B src/replay.py coat
CANDIDATE="$S/fast" "$P" -B src/scale_audit.py
export S
bash src/inputs.sh
"$P" -B src/summarize.py
"$P" -B src/pairs.py
"$P" -IB src/check.py
```

Floating-point digests and decisions under live memory pressure can differ across hosts. Investigate any failed comparison before interpreting timing. The offline checker expects the specific recorded outcomes, including exact matches within the native assembly comparisons. Repeated trials on another library or compiler can require norm comparisons instead of equal digests. Results from a refused or incomplete solve should stay in a separate failure log.
