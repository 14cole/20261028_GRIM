#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"; export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# The independent off-frequency scan provisionally identified an out-of-target publication at 4.4 GHz.
# Priority confirmation. Different reference meshes on both codes, and untouched public decision.
taskset -c "${CPU:-3}" python reference.py twin .3 4.4 5 10 6 42 witness/N10a
taskset -c "${CPU:-3}" python native.py "$1" twin .3 4.4 20 18 7 P3 1e-3 witness/G18
taskset -c "${CPU:-3}" python reference.py twin .3 4.4 6 12 7 46 witness/N12a
taskset -c "${CPU:-3}" python native.py "$1" twin .3 4.4 20 26 8 P3 1e-3 witness/G26
GAP_OBSERVE=0 taskset -c "${CPU:-3}" python native.py "$1" twin .3 4.4 20 0 0 B 1e-3 witness/original

# Direct checks of the proposed safety margin for the original 1e-3 field target.
GAP_OBSERVE=0 GAP_MAX_SCALE=0.8 taskset -c "${CPU:-3}" python native.py "$1" twin .3 4.4 20 0 0 B 1e-3 witness/max08
GAP_OBSERVE=0 taskset -c "${CPU:-3}" python native.py "$1" twin .3 4.4 20 0 0 B 8e-4 witness/all08
