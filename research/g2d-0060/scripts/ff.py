# one run against its dense reference: field error, gates, ranks, storage, peak
import sys,os,json,run,numpy as np
name,s,fs,th=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4])
F,m,w=run.call(name,s,'compressed',th,fs);seen={}
def dig(d):
    if isinstance(d,dict):
        if 'geometry_coefficients' in d and 'far_bytes' in d:seen[d['retained_bytes'],d['far_bytes']]=d
        for v in d.values():dig(v)
    elif isinstance(d,list):[dig(v) for v in d]
dig(m);p=f'{run.S}/D-{name}-{s}-{fs}.npy';e=None
if os.path.exists(p):G=np.load(p);e=['%.1e'%x for x in abs(F-G).max(0)/abs(G).max(0)]
print(os.path.basename(os.environ['GHOST_ROOT']),{k:v for k,v in os.environ.items() if k[:2]=='X_'},name,m['dense_largest_system'],'field',e,'gate',['%.1e'%d['scaled_sampled_row_error'] for d in seen.values()],'rank',['%.1f'%d['mean_rank'] for d in seen.values()],'far',[d['far_bytes']>>20 for d in seen.values()],'near',[d['near_bytes']>>20 for d in seen.values()],'peak',m['runtime_profile']['sampled_peak_process_rss_bytes']>>20,'wall %.0f'%w,{k:round(v,1) for k,v in m['runtime_profile']['stage_seconds'].items() if k in('nested_near','nested_bases','nested_couplings','hmatrix_assembly','factorization','condition_estimation')},(getattr(sys.modules['ghost_backend.compressed.hmatrix'],'LAST',None) or {}).get('near_bytes_saved',0)>>20,[d.get('far_construction',{}).get('method') for d in seen.values()],flush=True)
