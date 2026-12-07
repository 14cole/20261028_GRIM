#!/bin/bash
# usage: S=<scratch holding mainb5 (b541b71) and pr34 (9415747) exports> ./run_matrix.sh <id> ...   one run at a time
# id = <tree>.<store>.<grant>.<rep>   e.g. mainb5.recovery.9.9.1
A=$(cd "$(dirname "$0")" && pwd)
F=${FREQS:-7,9,11,12.5,14,15,16,17,18}
ulimit -c 0
for id in "$@"; do
  IFS=. read tree store g1 g2 rep <<< "$id"
  D=$S/p34/runs/$id; mkdir -p $D && cd $D && \
  python $A/launch.py $D/run python $A/sweep_run.py $S/$tree $A/fixture.geo $F $D/run --budget $g1.$g2 --workers ${WORKERS:-3} --store $store $EXTRA
done
