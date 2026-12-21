set -eu
source src/env.sh "$B"
export PYTHONPATH="$PYTHONPATH:$Q/scripts"
probe(){
 key=$1
 spec=$2
 shift 2
 ref=$(mktemp -d)
 for mode in "$@";do
  echo "$key $mode"
  "$P" -B "$D/scripts/fixtures.py" "$spec" "$mode" "$ref" > "$D/raw/$key-$mode.json"
 done
}
probe offset 280,12,grain,1,777,1,1,auto dense plain partner reverse cap storage cancel crc probe two
probe magnetic 288,8,dual,1,1024,1,1,auto dense plain partner
probe lossy 160,14,lossy,1,512,2,1,auto dense plain partner
probe oval 304,18,oval,0.8,1777,1,1,auto dense plain partner
probe petal 272,24,petal,1.2,1277,1,1,auto dense plain partner
