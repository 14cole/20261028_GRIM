#!/bin/bash
S=$1; cd $S/rv
until grep -q "BATCH1 DONE" batch1.log; do sleep 20; done
one() { # tag root-name geo freq units method extra...
  tag=$1; r=$2; geo=$3; f=$4; u=$5; m=$6; shift 6
  /usr/bin/time -f "%M" -o out/$tag.rss python t/rv_run.py $S/rv/$r/tools/GHOST $geo $f $u $m out/$tag.npz "$@" > /dev/null 2> out/$tag.err
  python - <<PY
import json
d=json.load(open('out/$tag.json')); c=d.get('compressed') or []
st=d.get('stages') or {}
print('$tag', d.get('dofs'), 'sec', round(d['seconds'],1), 'rssMiB', round(int(open('out/$tag.rss').read().split()[-1])/1024), 'cond', d.get('cond'), 'res', d.get('residual'), d.get('backend'), 'gate', (d.get('gate') or {}).get('passed'), 'mirror', bool(d.get('mirror') and any(d['mirror'].values()) if isinstance(d.get('mirror'), dict) else d.get('mirror')), 'stages', {k: round(v,2) for k,v in st.items() if v>0.05}, 'ERR', d['error'], flush=True)
PY
}
# --- reflection split (needs >= 3072 unknowns)
for g in ell_sym ell_broken; do
  one ${g}_dev_m0 dev geo/$g.geo 0.3 meters dense mirror=0
  one ${g}_dev_m1 dev geo/$g.geo 0.3 meters dense mirror=1
done
one ell_sym_main main geo/ell_sym.geo 0.3 meters dense
one ell_sym_diel_dev_m0 dev geo/ell_sym_diel.geo 0.25 meters dense mirror=0
one ell_sym_diel_dev_m1 dev geo/ell_sym_diel.geo 0.25 meters dense mirror=1
one ell_sym_dev_m1_bi dev geo/ell_sym.geo 0.3 meters dense mirror=1 step=37 bistatic=7
one ell_sym_dev_m0_bi dev geo/ell_sym.geo 0.3 meters dense mirror=0 step=37 bistatic=7
echo BATCH2 DONE
# --- scaling: kite PEC, single thread, alternating order, two repeats
for rep in 1 2; do
for f in 3 6 12; do
  if [ $rep = 1 ]; then order="main dev"; else order="dev main"; fi
  for m in dense compressed; do for r in $order; do
    one scale_kite_${f}_${r}_${m}_r$rep $r geo/kite_pec.geo $f meters $m
  done; done
done; done
for f in 24 48; do for r in main dev; do
  one scale_kite_${f}_${r}_compressed_r1 $r geo/kite_pec.geo $f meters compressed
done; done
one scale_kite_18_dev_dense_r1 dev geo/kite_pec.geo 18 meters dense threads=4
one scale_kite_18_dev_compressed_r1 dev geo/kite_pec.geo 18 meters compressed
one scale_kite_18_main_compressed_r1 main geo/kite_pec.geo 18 meters compressed
# multi-threaded
for r in main dev dev main; do for m in dense compressed; do
  one scale_kite_12_${r}_${m}_t4_$RANDOM $r geo/kite_pec.geo 12 meters $m threads=4
done; done
# material scaling: coated egg and airfoil
for f in 1.5 3 6; do for m in dense compressed; do for r in main dev; do
  one scale_egg_${f}_${r}_${m} $r geo/egg_coat.geo $f meters $m
done; done; done
A=$S/rv/dev/tools/GHOST/ghost_backend/airfoil.geo
for f in 2 4; do for m in dense compressed; do for r in main dev; do
  one scale_foil_${f}_${r}_${m} $r $A $f inches $m
done; done; done
echo BATCH3 DONE
