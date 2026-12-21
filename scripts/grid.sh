set -eu
export P V X
run(){ name=$1;shift;echo "$name";bash "$V/probe.sh" "$name" "$@"; }
run match base row extra svd
