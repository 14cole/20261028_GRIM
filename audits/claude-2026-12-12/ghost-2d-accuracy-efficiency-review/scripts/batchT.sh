#!/bin/bash
S=$1; cd $S/rv
one() { tag=$1; r=$2; geo=$3; f=$4; u=$5; m=$6; shift 6
  python t/rv_run.py $S/rv/$r/tools/GHOST $geo $f $u $m out/$tag.npz "$@" > /dev/null 2> out/$tag.err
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
for f in 3 6 12; do
  case $rep in 1) order="main dev";; 2) order="dev main";; 3) order="main dev";; esac
  for m in dense compressed; do for r in $order; do
    one T_kite_${f}_${r}_${m}_r$rep $r $K $f meters $m
  done; done
done; done
for f in 24 48; do for r in main dev dev main; do
  one T_kite_${f}_${r}_compressed_$RANDOM $r $K $f meters compressed
done; done
one T_kite_20_dev_dense_t4 dev $K 20 meters dense threads=4
one T_kite_20_dev_compressed_t1 dev $K 20 meters compressed
one T_kite_20_main_compressed_t1 main $K 20 meters compressed
for r in main dev dev main; do for m in dense compressed; do
  one T_kite_12_${r}_${m}_t4_$RANDOM $r $K 12 meters $m threads=4
done; done
for f in 1.0 2.0 3.0; do for m in dense compressed; do for r in main dev dev main; do
  one T_egg2_${f}_${r}_${m}_$RANDOM $r geo/egg_coat2.geo $f meters $m
done; done; done
A=$S/rv/dev/tools/GHOST/ghost_backend/airfoil.geo
for f in 1.35 2.7; do for m in dense compressed; do for r in main dev dev main; do
  one T_foil_${f}_${r}_${m}_$RANDOM $r $A $f inches $m
done; done; done
for r in main dev dev main; do one T_mixed2_${r}_dense_$RANDOM $r geo/mixed2.geo 6.0 meters dense; done
for r in main dev dev main; do one T_kitep2_${r}_dense_$RANDOM $r $K 4.0 meters dense degree=2; one T_kitep2_${r}_compressed_$RANDOM $r $K 4.0 meters compressed degree=2; done
echo BATCHT DONE
