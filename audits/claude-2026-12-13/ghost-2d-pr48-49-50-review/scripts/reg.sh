#!/bin/bash
# regression: existing formulations, each PR tree vs main, dense and compressed. usage: reg.sh SCRATCH
S=$1; R=$S/r4; cd $R
M=ghost_backend/geometry/geometries/material_examples
run() { name=$1; geo=$2; f=$3; shift 3
  for t in main p48 p49 p50; do for m in dense compressed; do
    g=$geo; case $geo in ex:*) g=$R/t/$t/tools/GHOST/$M/${geo#ex:};; esac
    python s/rv_run.py $R/t/$t/tools/GHOST $g $f meters $m out/reg/${name}_${t}_$m.npz "$@" > /dev/null 2> out/reg/${name}_${t}_$m.err
  done; done
  python - <<PY
import json, subprocess
def c(a, b):
    o = subprocess.run(['python', 's/cmp.py', 'out/reg/${name}_%s.npz' % a, 'out/reg/${name}_%s.npz' % b], capture_output=True, text=True).stdout.split()
    try: return 'HH %s VV %s' % (o[2], o[7])
    except Exception: return 'n/a'
d = {t + m: json.load(open('out/reg/${name}_%s_%s.json' % (t, m))) for t in ('main', 'p48', 'p49', 'p50') for m in ('dense', 'compressed')}
print('%-22s dofs %-5s %-12s' % ('${name}', d['maindense'].get('dofs'), d['maincompressed'].get('backend')), 'err' if d['maindense']['error'] else '',
      *['| %s dense: %s ; compressed: %s' % (t, c(t + '_dense', 'main_dense'), c(t + '_compressed', 'main_compressed')) for t in ('p48', 'p49', 'p50')], flush=True)
PY
}
for g in type1_impedance_sheet type1_linear_taper type1_cosine_taper type1_exp_taper type1_thin_dielectric type1_csv_thin_dielectric type2_pec type2_ibc type2_csv_ibc type3_bulk_dielectric type3_magnetic_dielectric type3_csv_dielectric type4_pec_backed_coating type4_ibc_backed_coating type5_two_dielectrics; do run $g ex:$g.geo 1.0; done
run kite_pec $S/rv/geo/kite_pec.geo 3.0; run kite_ibc $S/rv/geo/kite_ibc.geo 3.0; run kite_diel $S/rv/geo/kite_diel.geo 1.2; run egg_coat $S/rv/geo/egg_coat.geo 1.5
run sheet_pec $S/rv/geo/sheet_pec.geo 3.0; run sheet_only $S/rv/geo/sheet_only.geo 9.0; run kite_pec_p2 $S/rv/geo/kite_pec.geo 2.0 degree=2; run mixed2 $S/rv/geo/mixed2.geo 2.0; run circ_coat $S/rv/geo/circ_coat.geo 0.6 step=15 bistatic=3
echo REG DONE
