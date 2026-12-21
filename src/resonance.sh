set -eu
source src/env.sh "$Q"
mkdir -p side/raw
test -e side/src || ln -s ../src side/src
cd side
if [ "${1:-audit}" = audit ];then
    for spec in 'z190 300,400,grain,1.90,0,1,1,auto' 'z900 260,900,grain,1.13,0,1,1,auto' 'z7 300,400,grain,1.90,7,1,1,auto' 'z188 300,400,grain,1.88,0,1,1,auto' 'z192 300,400,grain,1.92,0,1,1,auto'; do
        "$P" -B src/grid.py $spec 'dense I F A'
    done
else
    "$P" -B src/grid.py z190 300,400,grain,1.90,0,1,1,auto 'I F A' timed 1
    "$P" -B src/grid.py z190 300,400,grain,1.90,0,1,1,auto 'A F I' timed 2
fi
