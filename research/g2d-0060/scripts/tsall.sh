# all 2D modules on one arm, three lanes
cd "$(dirname "$0")"; xargs -a mods.txt -P3 -n1 bash ts.sh $1 > tsall-$1.txt 2>&1
