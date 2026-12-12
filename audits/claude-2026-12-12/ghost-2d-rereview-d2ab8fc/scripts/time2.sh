#!/bin/bash
S=$1; cd $S/r2
one() { tag=$1; r=$2; geo=$3; f=$4; u=$5; m=$6; shift 6
  python t/rv_run.py $S/r2/$r/tools/GHOST $geo $f $u $m out/$tag.npz "$@" > /dev/null 2> out/$tag.err
  python - <<PY
import json
d=json.load(open('out/$tag.json')); st=d.get('stages') or {}
c=d.get('compressed') or []
ob=sum((x['c'] or {}).get('retained_bytes',0) for x in c); ib=sum((x['pre'][-1]['bytes'] if x['pre'] else 0) for x in c)
print('$tag', d.get('dofs'), 'sec', round(d['seconds'],2), 'rssMiB', round(d.get("peak_mib") or 0), 'cond', '%.4g'%(d.get('cond') or 0), 'res', '%.2g'%(d.get('residual') or 0), d.get('backend'), 'gate', (d.get('gate') or {}).get('passed'), 'opMiB', round(ob/2**20), 'invMiB', round(ib/2**20), 'maxrank', [ (x['c'] or {}).get('max_rank') for x in c], 'stages', json.dumps({k: round(v,2) for k,v in st.items() if v>0.05}), 'ERR', d['error'], flush=True)
PY
}
K=geo/kite_pec.geo
A=$S/r2/new/tools/GHOST/ghost_backend/airfoil.geo
for r in new c0 main new; do one T_kite_34_${r}_compressed_$RANDOM $r $K 34 meters compressed; done
for r in main new new main; do one T_egg2_3.0_${r}_compressed_$RANDOM $r geo/egg_coat2.geo 3.0 meters compressed; one T_foil_2.7_${r}_compressed_$RANDOM $r $A 2.7 inches compressed; done
for r in main new new main; do one T_kite_12_${r}_compressed_t4_$RANDOM $r $K 12 meters compressed threads=4; done
echo PART2 DONE
