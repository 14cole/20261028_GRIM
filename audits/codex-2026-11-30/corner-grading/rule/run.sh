#!/usr/bin/env bash
set -eu
root=$1
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
one(){
    case_name="w$1_4.2_p$2_$3"
    if [[ -e results/"$case_name".json ]]; then return; fi
    set +e
    timeout 55s taskset -c "${CPU:-4}" python study.py "$root" "$@"
    status=$?
    set -e
    if [[ $status != 0 ]]; then
        echo "$case_name exit=$status"; mkdir -p results; echo "{\"status\":\"timeout_or_failure\",\"exit\":$status,\"limit_s\":55}" > results/"$case_name".json
    fi
}
for a in 35 85 135; do
    one "$a" 3 ref48 --ref 48
    one "$a" 3 ref96 --ref 96
    one "$a" 2 ref96 --ref 96
done
for a in 35 85 135; do
    for p in 1 2 3; do
        one "$a" "$p" plain --selection uniform
        one "$a" "$p" grad45 --ratio .45 --layers 2
        one "$a" "$p" equal2 --selection equal --layers 2
        one "$a" "$p" grad25 --ratio .25 --layers 2
        one "$a" "$p" grad65 --ratio .65 --layers 2
        one "$a" "$p" grad45l3 --ratio .45 --layers 3
        one "$a" "$p" tip45 --ratio .45 --layers 2 --selection tip
    done
done
