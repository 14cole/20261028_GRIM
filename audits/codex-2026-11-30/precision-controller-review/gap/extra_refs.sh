#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"; export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
root=$1
for lev in '5 10 6 42' '6 13 7 50'; do
 read -r h l p q <<< "$lev"; taskset -c "${CPU:-3}" python reference.py old .24 3 "$h" "$l" "$p" "$q" "references/old_0.24_3_N${l}"
done
for h in 26 38;do taskset -c "${CPU:-3}" python native.py "$root" old .24 3 20 "$h" 8 P3 1e-4 "references/old_0.24_3_G${h}d8";done
