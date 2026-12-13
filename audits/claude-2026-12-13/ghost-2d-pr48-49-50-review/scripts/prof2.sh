#!/bin/bash
# scaling of the mixed sheet/dielectric formulation (asymmetric two-blob scene); usage: prof2.sh SCRATCH
S=$1; R=$S/r4; cd $R
j() { python -c "
import json,sys; d=json.loads(sys.stdin.read()); c=(d.get('compressed') or [{}]); st=d.get('stages') or {}
cs=[x.get('c') or {} for x in c]
print('$1', d['error'] or '', 'dofs', d.get('dofs'), d.get('backend'), '%.1fs peak %.0f MiB forecast %.0f MiB' % (d['seconds'], d['peak_mib'], d.get('forecast_peak_mib') or 0), 'cond %.2g res %.1g' % (d.get('cond') or 0, d.get('residual') or 0), 'stages', {k: round(v,1) for k,v in st.items() if v>0.5},
 'hm', [{k: x.get(k) for k in ('max_rank','coefficients','far_blocks','kernel_entries','oracle_entries','validation_error','storage_bytes') if k in x} for x in cs], 'sbe', [x.get('sbe') for x in c], flush=True)"; }
for m in 1400 2800; do f=$((m*4/350)); for g in scene diel; do for be in dense compressed; do python s/rv_run.py $R/t/p49/tools/GHOST geo/${g}_$m.geo $f meters $be out/pf_${g}_${m}_$be.npz step=30 2>/dev/null | j "${g}_$m $be"; done; done; done
for be in dense compressed; do python s/rv_run.py $R/t/p49/tools/GHOST geo/scene_1400.geo 16 meters $be out/pf_scene_1400_${be}_t4.npz step=30 threads=4 2>/dev/null | j "scene_1400 $be 4 threads"; echo "   4 threads vs 1 thread: $(python s/cmp.py out/pf_scene_1400_${be}_t4.npz out/pf_scene_1400_$be.npz)"; done
for m in 350 700 1400 2800; do echo "scene_$m compressed vs dense: $(python s/cmp.py out/pf_scene_${m}_compressed.npz out/pf_scene_${m}_dense.npz)"; done
python s/rv_run.py $R/t/p49/tools/GHOST geo/scene_5600.geo 64 meters compressed out/pf_scene_5600_compressed.npz step=30 2>/dev/null | j "scene_5600 compressed"
python s/rv_run.py $R/t/p49/tools/GHOST geo/diel_5600.geo 64 meters compressed out/pf_diel_5600_compressed.npz step=30 2>/dev/null | j "diel_5600 compressed"
echo PROF2 DONE
