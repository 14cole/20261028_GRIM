# From the pinned K root, export P X D B. Timing uses fresh processes without dense instrumentation.
set -eu
source src/env.sh "$X"
i=0
for arm in stock plain reject two two reject plain stock reject two stock plain;do
 i=$((i+1))
 "$P" -B "$D/scripts/compare_mode.py" 500,12,grain,1,777,1,1,auto "$arm" time . > "$D/raw/time-$i.json"
 echo "$i $arm"
done
