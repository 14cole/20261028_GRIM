#!/bin/bash
S=$1; cd $S/rv
one() { tag=$1; r=$2; geo=$3; f=$4; u=$5; m=$6; shift 6
  python t/rv_run.py $S/rv/$r/tools/GHOST $geo $f $u $m out/$tag.npz "$@" > /dev/null 2> out/$tag.err
  python - <<PY
import json
d=json.load(open('out/$tag.json')); st=d.get('stages') or {}
print('$tag', d.get('dofs'), 'sec', round(d['seconds'],1), 'MiB', round(d['peak_mib']), 'cond', d.get('cond'), 'res', d.get('residual'), d.get('backend'), 'gate', (d.get('gate') or {}).get('passed'), 'mirror', json.dumps(d.get('mirror'))[:300], 'fact', round(st.get('factorization',0),2), 'ERR', d['error'], flush=True)
PY
}
( for g in ell_sym ell_broken; do
  one ${g}_dev_m0 dev geo/$g.geo 0.3 meters dense mirror=0
  one ${g}_dev_m1 dev geo/$g.geo 0.3 meters dense mirror=1
done
one ell_sym_main main geo/ell_sym.geo 0.3 meters dense ) &
( one ell_sym_diel_dev_m0 dev geo/ell_sym_diel.geo 0.25 meters dense mirror=0
one ell_sym_diel_dev_m1 dev geo/ell_sym_diel.geo 0.25 meters dense mirror=1
one ell_sym_dev_m1_bi dev geo/ell_sym.geo 0.3 meters dense mirror=1 step=37 bistatic=7
one ell_sym_dev_m0_bi dev geo/ell_sym.geo 0.3 meters dense mirror=0 step=37 bistatic=7 ) &
( cd $S/rv/dev/tools/GHOST; for c in foil2 trap step; do python scripts/benchmark_twod_asymmetric.py $c audit > $S/rv/out/audit_$c.json 2> $S/rv/out/audit_$c.err; echo "audit $c exit $?"; done ) &
wait; echo BATCHA DONE
