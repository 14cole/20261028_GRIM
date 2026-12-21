set -eu
T=$(mktemp -d);cp -r src fixtures "$T";cd "$T";mkdir raw ref
source src/env.sh "$X"
"$P" -B "$D/split.py"
"$P" -B - <<'PY'
from pathlib import Path
p=Path('src/diag.py')
s=p.read_text().replace('peak=resource.getrusage','peakrss=resource.getrusage').replace('rss=peak,sha','rss=peakrss,sha')
s=s.replace('if tag.startswith("tight"):',"""if tag.startswith('half'):
        origfit=hm.fit_tolerance
        hm.fit_tolerance=lambda oracle:5.e-13 if oracle.pol=='TM' else origfit(oracle)
    if tag.startswith("tight"):""")
s=s.replace('out=dict(stats=stats','''out=dict(ops=[{k:o['compressed'].get(k) for k in ('max_rank','retained_bytes','geometry_coefficients','tolerance')} for o in m.get('compressed_factors',[])],stats=stats''')
p.write_text(s)
PY
run_case(){
 "$P" -B src/diag.py "$1" ref 4 27 "$2" 0 "$3" 777
 "$P" -B -c 'import json,gzip,sys; d=json.load(open("raw/"+sys.argv[1]+".json"));json.dump(d,gzip.open(sys.argv[2]+"/"+sys.argv[1]+".json.gz","wt"))' "$1" "$D"
}
run_case dense2 lu 1
run_case half auto 1
for name in plain1 half1 half2 plain2;do run_case "$name" auto 0;done
