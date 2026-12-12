#!/bin/bash
S=$1; cd $S/rv
A=$S/rv/dev/tools/GHOST/ghost_backend/airfoil.geo
run() { # name geo freq units extra...
  name=$1; geo=$2; f=$3; u=$4; shift 4
  for m in dense compressed; do for r in main dev; do
    python t/rv_run.py $S/rv/$r/tools/GHOST $geo $f $u $m out/${name}_${r}_${m}.npz "$@" > /dev/null 2> out/${name}_${r}_${m}.err
    python - <<PY
import json
d=json.load(open('out/${name}_${r}_${m}.json'))
c=d.get('compressed') or []
print('${name}', '${r}', '${m}', d.get('dofs'), 'sec', round(d['seconds'],1), 'MiB', round(d['peak_mib']), 'cond', d.get('cond'), 'res', d.get('residual'), 'backend', d.get('backend'), 'gate', (d.get('gate') or {}).get('passed'), 'sbe', [x['sbe'] for x in c], 'ERR', d['error'], flush=True)
PY
  done; done
}
run kite_pec geo/kite_pec.geo 3.0 meters
run kite_ibc geo/kite_ibc.geo 3.0 meters
run kite_diel geo/kite_diel.geo 1.2 meters
run egg_coat geo/egg_coat.geo 1.5 meters
run wedge_pec geo/wedge_pec.geo 6.0 meters
run twobody_pec geo/twobody_pec.geo 4.0 meters
run sliver_pec geo/sliver_pec.geo 3.0 meters
run sheet_pec geo/sheet_pec.geo 3.0 meters
run sheet_only geo/sheet_only.geo 9.0 meters
run foil2 $A 1.35 inches
run foil_p2 $A 0.9 inches degree=2
run kite_pec_p3 geo/kite_pec.geo 3.0 meters degree=3
run kite_pec_bi geo/kite_pec.geo 3.0 meters step=30 bistatic=2
run egg_coat_p2 geo/egg_coat.geo 0.8 meters degree=2
echo BATCH1 DONE
