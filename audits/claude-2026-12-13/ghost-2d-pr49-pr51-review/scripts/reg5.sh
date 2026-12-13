#!/bin/bash
# regression on existing formulations: local merges (main + PR 49, main + PR 51) vs current main. usage: reg5.sh R OLDGEO
R=$1; G=$2; cd $R; mkdir -p out/reg
M=ghost_backend/geometry/geometries/material_examples
run() { name=$1; geo=$2; f=$3; shift 3
  for t in main m49 m51; do for m in dense compressed; do
    g=$geo; case $geo in ex:*) g=$R/t/$t/tools/GHOST/$M/${geo#ex:};; esac
    python s/rv_run.py $R/t/$t/tools/GHOST $g $f meters $m out/reg/${name}_${t}_$m.npz "$@" > /dev/null 2> out/reg/${name}_${t}_$m.err
  done; done
  python - <<PY
import json, subprocess
def c(a, b):
    o = subprocess.run(['python', 's/cmp.py', 'out/reg/${name}_%s.npz' % a, 'out/reg/${name}_%s.npz' % b], capture_output=True, text=True).stdout.split()
    try: return 'HH %s VV %s' % (o[2], o[7])
    except Exception: return 'n/a'
d = {t + m: json.load(open('out/reg/${name}_%s_%s.json' % (t, m))) for t in ('main', 'm49', 'm51') for m in ('dense', 'compressed')}
print('%-26s dofs %-5s %-12s' % ('${name}', d['maindense'].get('dofs'), d['maincompressed'].get('backend')), 'err' if d['maindense']['error'] else '',
      *['| %s dense: %s ; compressed: %s' % (t, c(t + '_dense', 'main_dense'), c(t + '_compressed', 'main_compressed')) for t in ('m49', 'm51')], flush=True)
PY
}
for g in $(ls $R/t/main/tools/GHOST/$M/*.geo | xargs -n1 basename); do run ${g%.geo} ex:$g 1.0 step=30; done
run kite_pec $G/kite_pec.geo 3.0; run kite_ibc $G/kite_ibc.geo 3.0; run kite_diel $G/kite_diel.geo 1.2; run egg_coat $G/egg_coat.geo 1.5
run sheet_pec $G/sheet_pec.geo 3.0; run sheet_only $G/sheet_only.geo 9.0; run kite_pec_p2 $G/kite_pec.geo 2.0 degree=2; run mixed2 $G/mixed2.geo 2.0; run circ_coat $G/circ_coat.geo 0.6 step=15 bistatic=3
echo REG DONE
