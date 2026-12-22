import sys,os,json
import run,time
from ghost_backend.compressed import hmatrix as H0
if os.environ.get('SPLIT'):
    from ghost_backend.compressed import hmatrix as H
    ACC={}
    o=H._Fetcher.__call__
    def call(self,rows,cols):
        f=sys._getframe(1)
        while f.f_code.co_name in('<lambda>','<listcomp>','fetch_columns','cross_approximation','normalized'):f=f.f_back
        t=time.perf_counter();e=self.entries
        r=o(self,rows,cols);a=ACC.setdefault(f.f_code.co_name,[0,0,0]);a[0]+=time.perf_counter()-t;a[1]+=self.entries-e;a[2]+=1
        return r
    H._Fetcher.__call__=call
def line(name,s,fs=1.,th=1,mode='compressed'):
    F,m,w=run.call(name,s,mode,th,fs)
    import numpy as np
    r=m['runtime_profile']['stage_seconds'];out=dict(case=name,arm=os.path.basename(os.environ.get('GHOST_ROOT','base')),N=m['dense_largest_system'],wall=round(w,2),peak=m['runtime_profile']['sampled_peak_process_rss_bytes']>>20,be=m['linear_backend'])
    out['st']={k:round(v,1) for k,v in r.items() if k in('hmatrix_assembly','nested_bases','nested_couplings','factorization','condition_estimation','rhs_compression')}
    found=[]
    def dig(d):
        if isinstance(d,dict):
            if 'geometry_coefficients' in d:found.append(d)
            else:
                for v in d.values():dig(v)
        elif isinstance(d,list):
            for v in d:dig(v)
    dig(m);seen=[]
    out['solve']=[{k:c.get(k) for k in('refinement_steps','max_refinements')} for c in (m.get('compressed_factors') or [])]
    for c in found:
        key=(c['retained_bytes'],c['scaled_sampled_row_error'])
        if key in seen:continue
        seen.append(key)
        out['op%d'%len(seen)]=dict(req='%.2fM'%(c['geometry_coefficients']/1e6),near='%.2fM'%(c['near_coefficients']/1e6),MiB=c['retained_bytes']>>20,farMiB=round(c['far_bytes']/2**20,1),rank=(c['max_rank'],round(c['mean_rank'],1)),err=float('%.1e'%c['sampled_row_error']),serr=float('%.1e'%c['scaled_sampled_row_error']))
    n=m.get('nested_info') or getattr(H0,'LAST',None)
    if n:out['nest']=n
    A=globals().get('ACC')
    if A:out['fetch']={k:(round(v[0],2),round(v[1]/1e6,2),v[2]) for k,v in A.items()}
    np.save(f"{run.S}/F-{out['arm']}-{name}-{s}-{fs}-{mode}.npy",F)
    json.dump(m,open(f"{run.S}/M-{out['arm']}-{name}-{s}-{fs}-{mode}.json",'w'),default=str)
    print(json.dumps(out),flush=True)
if __name__=='__main__':
    for a in sys.argv[2:]:
        p=a.split(':');line(p[0],float(p[1]),float(p[2]) if len(p)>2 else 1.,int(p[3]) if len(p)>3 else 1,sys.argv[1])
