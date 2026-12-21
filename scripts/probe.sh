set -eu
T=$(mktemp -d); cp -r src fixtures "$T"
cd "$T";mkdir raw ref
source src/env.sh "$X"
cp "$V/policy.py" src/
"$P" -B "$V/design.py"
caseid=$1; shift
run(){
  RULE="$1" "$P" -B src/probe.py "$caseid-$1" ref "${THREADS:-4}" 27 "$2" 0 "$3" "${SEED:-777}"
  cp "raw/$caseid-$1.json" "$V/"
}
if [ "${AUD:-1}" != 0 ];then run baseLU lu 1; fi
for rule in "$@";do run "$rule" auto "${AUD:-1}";done
