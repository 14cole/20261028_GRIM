#!/bin/bash
S=$1; cd $S/r3
one() { tag=$1; r=$2; geo=$3; f=$4; u=$5; m=$6; shift 6
  python t/rv_run.py $S/r3/$r/tools/GHOST $geo $f $u $m out/$tag.npz "$@" > /dev/null 2> out/$tag.err
  python - <<PY
import json
d=json.load(open('out/$tag.json')); st=d.get('stages') or {}
c=d.get('compressed') or []
ob=sum((x['c'] or {}).get('retained_bytes',0) for x in c); ib=sum((x['pre'][-1]['bytes'] if x['pre'] else 0) for x in c)
print('$tag', d.get('dofs'), 'sec', round(d['seconds'],2), 'rssMiB', round(d.get("peak_mib") or 0), 'cond', '%.4g'%(d.get('cond') or 0), 'res', '%.2g'%(d.get('residual') or 0), d.get('backend'), 'gate', (d.get('gate') or {}).get('passed'), 'opMiB', round(ob/2**20), 'invMiB', round(ib/2**20), 'maxrank', [ (x['c'] or {}).get('max_rank') for x in c], 'stages', json.dumps({k: round(v,2) for k,v in st.items() if v>0.05}), 'fc', round(d.get('forecast_peak_mib') or 0), 'coefM', [round(((x['c'] or {}).get('geometry_coefficients') or 0)/1e6,1) for x in c][:1], 'ERR', d['error'], flush=True)
PY
}
K=geo/kite_pec.geo; B=geo/blob_pec.geo; D=geo/blob_diel.geo
for r in main prev cache fin; do one T_blobd_5.4_${r}_compressed_a $r $D 5.4 meters compressed; done
for r in fin prev cache main; do one T_kite_24_${r}_compressed_a $r $K 24 meters compressed; done
for r in fin; do one T_kite_25.6_${r}_compressed_a $r $K 25.6 meters compressed; one T_kite_26.0_${r}_compressed_a $r $K 26.0 meters compressed; done
E=geo/egg_coat2.geo; A=$S/r3/fin/tools/GHOST/ghost_backend/airfoil.geo
for rep in a b; do case $rep in a) o="prev cache fin";; b) o="fin cache prev";; esac
for r in $o; do one T_kite_12_${r}_compressed_$rep $r $K 12 meters compressed; one T_egg2_3.0_${r}_compressed_$rep $r $E 3.0 meters compressed; one T_blobd_2.0_${r}_compressed_$rep $r $D 2.0 meters compressed; one T_foil_2.7_${r}_compressed_$rep $r $A 2.7 inches compressed; done; done
for r in main fin; do one T_kite_12_${r}_dense_a $r $K 12 meters dense; done
echo TC DONE
