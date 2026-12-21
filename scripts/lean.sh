set -eu
export THREADS=1
SHAPE=circle CORE=400 NODES=768 DEG=1 bash "$V/probe.sh" lcircle extra row4
SHAPE=mag PANELS=88 DEG=3 FREQ=.94 bash "$V/probe.sh" lmag extra row4
