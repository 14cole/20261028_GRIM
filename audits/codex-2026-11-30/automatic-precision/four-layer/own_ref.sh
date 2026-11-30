#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
r=${GHOST_ROOT:-/workspace/ghost-ram-release/candidate}
python own_reference.py
for pair in '28 3' '56 3' '84 3' '84 2'; do
 read -r n p <<< "$pair"
 taskset -c "${CPU:-4}" python trace.py "$r" own-fixtures/ref$n.geo references/own-n$n-p$p --freq 6 --fixed-p "$p" --coarse 1
done
for pair in '28-g4 3' '56-g6 3' '84-g6 3' '84-g6 2'; do
 read -r tag p <<< "$pair"
 taskset -c "${CPU:-4}" python trace.py "$r" own-fixtures/ref$tag.geo references/own-n$tag-p$p --freq 6 --fixed-p "$p" --coarse 1
done
