#!/bin/bash
# accuracy batch for the new head: dense + compressed per case, then compare with earlier outputs (old head dense) in $S/rv/out
S=$1; R=$S/r2; cd $R
A=$R/new/tools/GHOST/ghost_backend/airfoil.geo
run() { name=$1; geo=$2; f=$3; u=$4; shift 4
  for m in dense compressed; do
    python t/rv_run.py $R/new/tools/GHOST $geo $f $u $m out/${name}_new_${m}.npz "$@" > /dev/null 2> out/${name}_new_${m}.err
  done
  python - <<PY
import json,subprocess
def c(a,b):
    try: return subprocess.run(['python','t/cmp.py',a,b],capture_output=True,text=True).stdout.strip()
    except Exception as e: return str(e)
d=json.load(open('out/${name}_new_dense.json')); k=json.load(open('out/${name}_new_compressed.json'))
print('${name}', d.get('dofs'), 'cond %.3g'%(d.get('cond') or 0), 'gateD', (d.get('gate') or {}).get('passed'), 'gateC', (k.get('gate') or {}).get('passed'), k.get('backend'), 'errD', d['error'], 'errC', k['error'],
  '| newD-vs-oldD:', c('out/${name}_new_dense.npz','$S/rv/out/${name}_dev_dense.npz'), '| newD-vs-mainD:', c('out/${name}_new_dense.npz','$S/rv/out/${name}_main_dense.npz'),
  '| newC-vs-newD:', c('out/${name}_new_compressed.npz','out/${name}_new_dense.npz'), flush=True)
PY
}
case $2 in
1) run kite_pec geo/kite_pec.geo 3.0 meters; run kite_ibc geo/kite_ibc.geo 3.0 meters; run kite_diel geo/kite_diel.geo 1.2 meters; run egg_coat geo/egg_coat.geo 1.5 meters; run kite_pec_p3 geo/kite_pec.geo 3.0 meters degree=3;;
2) run wedge_pec geo/wedge_pec.geo 6.0 meters; run twobody_pec geo/twobody_pec.geo 4.0 meters; run sliver_pec geo/sliver_pec.geo 3.0 meters; run sheet_pec geo/sheet_pec.geo 3.0 meters; run sheet_only geo/sheet_only.geo 9.0 meters; run foil2 $A 1.35 inches; run foil_p2 $A 0.9 inches degree=2;;
3) for g in circ_pec circ_ibc circ_diel circ_mag circ_coat; do run $g geo/$g.geo 0.6 meters step=15 bistatic=3; done; run kite_pec_bi geo/kite_pec.geo 3.0 meters step=30 bistatic=2; run egg_coat_p2 geo/egg_coat.geo 0.8 meters degree=2;;
esac
echo ACC$2 DONE
