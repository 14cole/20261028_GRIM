"""Compare candidate order to closed-form and integrated manufacturing objectives."""
from t2_run import *
from ibc.ui_options import INVERSE_SCORE_YIELD
fdata=json.load(open('cases/optyield.json'))
off=c.UncertaintyConfig(False,0,0,0)
def configure(j):
    lo,hi,step=j['R']
    R=c.LayerConfig(lo*0,False,'','',0,True,lo,inv_rs_min=lo,inv_rs_max=hi,inv_rs_accuracy=step,tolerances={'sheet_resistance':dict(bound=j['rt'])} if j['rt'] else {})
    lo,hi,step=j['T']
    T=c.LayerConfig(lo,False,'','',0,material_source='constant',constant_eps_real=1.,constant_mu_real=1.,inv_t_min_in=lo,inv_t_max_in=hi,inv_t_accuracy_in=step,tolerances={'thickness':dict(bound=j['tt'])})
    return [R,T]
def search(j,mode,n=64,seed=81107,keep=15,ds=d):
    layers=configure(j)
    req=ds.InverseSearchRequest(layers,j['fs'],[j['angle']],j['pol'],off,mode,None,ds.DesignGrid(layers),keep,'discrete',0.,0.,j['limit'],dict(samples=n,seed=seed,levels=1,repeats=2))
    (ordered,notes,_,_),done=ds.run_inverse_search(req,stop_requested=lambda:False,progress=lambda *a:None)
    assert done['next_index']==15
    return ordered
def pair(x):return (round(x.sheet_resistance_ohm[0],8),round(x.thickness_in[1],8))
if __name__=='__main__':
    for j in fdata['plans']:
        for mode in [INVERSE_SCORE_YIELD,INVERSE_SCORE_ROBUST]:
            xs=search(j,mode)
            print(j['name'],mode,[(pair(x),x.score_db) for x in xs[:3]],flush=True)
