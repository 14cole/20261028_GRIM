set -eu
export AUD=0
for i in 1 2;do
 if [ "$i" = 1 ];then set -- base row;else set -- row base;fi
 THREADS=4 bash "$V/probe.sh" "ts$i" "$@"
 THREADS=1 SHAPE=circle CORE=400 NODES=768 DEG=1 bash "$V/probe.sh" "tc$i" "$@"
done
