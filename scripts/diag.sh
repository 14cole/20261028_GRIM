set -euo pipefail
T=$(mktemp -d)
cp -r src fixtures "$T";cd "$T";mkdir raw ref
source src/env.sh "$X"
"$P" -B "$D/split.py"
run_case(){
 "$P" -B src/diag.py "$1" ref 4 "$2" "$3" 0 1 "$4"
 "$P" -B -c 'import json,gzip,sys; d=json.load(open("raw/"+sys.argv[1]+".json"));json.dump(d,gzip.open(sys.argv[2]+"/"+sys.argv[1]+".json.gz","wt"))' "$1" "$D"
}
run_case ref 128 lu 0
run_case seen 27 auto 0
run_case unseen 27 auto 777
run_case direct 256 off 777
run_case corr 27 auto 777
run_case tight 27 auto 777
