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
for r in main prev cache fin; do one T_kite_34_${r}_compressed_a $r $K 34 meters compressed; done
for r in fin cache prev; do one T_kite_34_${r}_compressed_b $r $K 34 meters compressed; done
echo TA DONE
