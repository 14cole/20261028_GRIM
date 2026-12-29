from metrics import *
from unittest.mock import patch
from ghost_backend.bor import dispatch
def screen(name,d,n):
    theta=np.linspace(0,90,91)
    collect=[]
    original=dispatch.solve_monostatic_rcs_bor
    def observe(*args,**kwargs):
        r=original(*args,**kwargs)
        collect.append(r)
        return r
    tag=f'search{name}_{d}_{n}'
    with patch.object(dispatch,'solve_monostatic_rcs_bor',observe):
        run(tag,body(name,d,n),dispatch.solve_monostatic_rcs_bor_certified,theta,workers=1)
    if len(collect)!=2: return
    save(tag+'_pair',collect)
    z=np.vstack([field(collect[1],pol) for pol in ['HH','VV']])
    base=np.vstack([field(collect[0],pol) for pol in ['HH','VV']])
    pred=np.array([b3(name,a)*d for a in theta])
    sizes=[r['metadata']['per_frequency'][0]['mesh_elements_total'] for r in collect]
    change=np.max(abs(base/z-1),axis=0)/min(1,sizes[1]/sizes[0]-1)
    true=np.max(abs(z/pred-1),axis=0)
    i=np.argmax(true*(change<.02))
    print('candidate',name,d,n,sizes,theta[i],change[i],true[i], (true/(1e-10+change)).max(),flush=True)
    if change[i]<.02 and true[i]>.02:
        run(tag+'_single',body(name,d,n),dispatch.solve_monostatic_rcs_bor_certified,[theta[i]],workers=1)
if __name__=='__main__':
    for name in ['flat','ogive','cone']:
        for n in [0,3,5,8,2]:
            screen(name,.001,n)
