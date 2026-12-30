#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=${THREADS:-3}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
bash ../prepare.sh "$work"
for pair in pack:pack combined:both; do
    g++ -I"$work" -O3 -march=native -fopenmp -std=c++17 -shared -fPIC "${pair%:*}.cpp" -o "$work/${pair#*:}.so"
done
case "${1:-validation}" in
validation)
    for model in four wing; do
        for f in 1 3; do
            python -B packed.py "$work" "$model" "$f"
        done
    done
    python -B packed.py "$work" four 1 cf
    python -B packed.py "$work" old 3
    python -B validate.py
    ;;
3|5|10)
    for pitch in 21 15; do python -B packed.py "$work" "$pitch" "$1"; done
    if [[ $1 == 5 ]]; then PACK_ON_DISK=1 python -B packed.py "$work" 11 5; fi
    if [[ $1 == 3 ]]; then
        python -B packed.py "$work" 11 3
    fi
    if [[ $1 == 3 || $1 == 5 ]]; then
        for pitch in 15 11; do python -B packed.py "$work" "$pitch" "$1" cf; done
    fi
    python -B compare.py "$1"
    ;;
*) exit 2 ;;
esac
