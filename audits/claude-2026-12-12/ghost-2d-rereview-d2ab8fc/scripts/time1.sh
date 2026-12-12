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
for rep in 1 2 3; do
  case $rep in 1) order="main c0 old new";; 2) order="new old c0 main";; 3) order="c0 new main old";; esac
  for r in $order; do one T_kite_24_${r}_compressed_r$rep $r $K 24 meters compressed; done
done
for rep in 1 2; do
  case $rep in 1) order="main c0 old new";; 2) order="new old c0 main";; esac
  for r in $order; do one T_kite_12_${r}_compressed_r$rep $r $K 12 meters compressed; done
  for r in $order; do one T_kite_12_${r}_dense_r$rep $r $K 12 meters dense; done
done
echo PART1 DONE
