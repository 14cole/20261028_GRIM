#!/bin/bash
# end-to-end time and peak RAM, PR 49 vs PR 51, asymmetric two-blob scene with two cards; usage: prof5.sh R
R=$1; cd $R
j() { python -c "
import json,sys; d=json.loads(sys.stdin.read()); st=d.get('stages') or {}
print('$1', d['error'] or '', 'dofs', d.get('dofs'), d.get('backend'), '%.1fs peak %.0f MiB forecast %.0f MiB' % (d['seconds'], d['peak_mib'], d.get('forecast_peak_mib') or 0), 'cond %.2g res %.1g' % (d.get('cond') or 0, d.get('residual') or 0), 'stages', {k: round(v,1) for k,v in st.items() if v>0.5}, flush=True)"; }
run() { python s/rv_run.py $R/t/$1/tools/GHOST geo/scene_$2.geo $(( $2*4/350 )) meters $3 out/pf_$1_$2_$3${5:+_$5}.npz step=30 $4 2>/dev/null | j "$1 scene_$2 $3 $4"; }
for m in 1400 2800; do for t in p49 p51; do run $t $m dense storage=memory; run $t $m dense storage=disk disk; run $t $m compressed; done
  for be in dense dense_disk compressed; do echo "   scene_$m $be p51 vs p49: $(python s/cmp.py out/pf_p51_${m}_$be.npz out/pf_p49_${m}_$be.npz)"; done
  echo "   scene_$m p51 compressed vs dense: $(python s/cmp.py out/pf_p51_${m}_compressed.npz out/pf_p51_${m}_dense.npz)"; done
for t in p49 p51; do run $t 1400 dense threads=4 t4; run $t 1400 compressed threads=4 t4; done
for t in p51 p49; do run $t 5600 compressed; done
echo "   scene_5600 compressed p51 vs p49: $(python s/cmp.py out/pf_p51_5600_compressed.npz out/pf_p49_5600_compressed.npz)"
echo PROF5 DONE
