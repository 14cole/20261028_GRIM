# pairs69.sh OUT CORE STOCKNAME NEWNAME REPS case:ghz:policy:gb ...  alternating fresh pairs, one thread, one pinned core
cd "$(dirname "$0")"; out=$1 core=$2 A=$3 B=$4 reps=$5; shift 5; mkdir -p $out; export GHOST_2D_MIRROR_LU=0 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
for i in $(seq $reps); do for c in "$@"; do IFS=: read k g p gb <<<"$c"; [ $((i%2)) = 1 ] && o="$A $B" || o="$B $A"
for a in $o; do taskset -c $core timeout 1500 ../venv/bin/python plain.py $a $k $g $out $i $p $gb >> $out/log-$core.txt 2>&1 || echo "{\"engine\":\"$a\",\"key\":\"$c\",\"rep\":$i,\"fail\":\"$(tail -1 $out/log-$core.txt | tr -d '"\\' | cut -c1-200)\"}" >> $out/rows.jsonl; done; done; done
