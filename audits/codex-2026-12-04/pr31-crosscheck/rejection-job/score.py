import hashlib,json
from pathlib import Path
import numpy as np
clean = np.load('clean.npz'); out={}
for name in ('clean','occupied','occupied-reopened'):
    r=json.loads(Path(name+'.json').read_text()); m=r['metadata']; fields=np.load(name+'.npz')
    out[name] = dict(outcome=r['outcome'],sys_peak_gib=m['runtime_profile']['sampled_peak_process_tree_rss_bytes']/2**30,
         entry_mib=r['at_entry_mib'],external_live_mib=r['ballast_mib'],elapsed_s=r['wall_s'],certified=m['mesh_convergence_certified'],
         quality_passed=m['quality_gate']['passed'],panels=m['panel_count'],field_count_per_channel=[len(fields[c]) for c in ('VV','HH')],
         relative_to_clean={c:float(np.max(np.abs(fields[c]-clean[c]))/np.max(np.abs(clean[c]))) for c in ('VV','HH')},
         choices=[(s['polynomial_degree'],s['nodes'],s['backend']) for s in m['adaptive_mesh']['steps']],rejections=m.get('dense_mesh_rejections',[]))
    if 'reopened_report' in r:
        out[name]['reopen_exact']=r['reopened_rejections']==out[name]['rejections']
        out[name]['report_reason_counts']=[r['reopened_report'].count(v['reason']) for v in r['reopened_rejections']]
print(json.dumps(out,indent=2))
