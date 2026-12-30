"""Check the integration change and identify the most sensitive angular orders."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R5'))
from compare import run,a

def detail(draw):
    b=a.load(56,False)
    z=a.field(HERE/'order.npz',False)
    n=np.load(HERE.parents[1]/'PO_REVIEW_9/R5/smooth_10_12.npz')['amp']
    cuts=pd.read_csv(HERE.parent/'R3/cuts.csv').query("grid=='F871'")
    rows=[]
    for d,rule in [(b,[2,4,6]),(z,[3,5,8])]:
        np.testing.assert_array_equal(d['rule'],rule)
        assert d['drive_order']==4 and d['diag'].shape==(53,2)
    for j,el in enumerate(a.EL):
        for k,pol in enumerate(['VV','HH']):
            x=cuts[(cuts.el_deg==el)&(cuts.pol==pol)].iloc[0]
            np.testing.assert_allclose(a.db(n[:,j,k]),x.smooth_dBsm,atol=1.e-7)
            for m in range(49):
                u=b['bare_modes'][m,:,j,k]
                v=z['bare_modes'][m,:,j,k]
                w=(z['paired'][m,:,j,k]-b['paired'][m,:,j,k])
                rms=lambda s:1000*np.sqrt(np.mean(abs(s)**2))
                rows.append(dict(el_deg=el,pol=pol,order=m,bare_mm=rms(v-u),wall_response_mm=rms(w),
                    wall_sum_mm=rms(v-u+w),F871_one_norm=b['diag'][m,0],H871_one_norm=z['diag'][m,0]))
    t=pd.DataFrame(rows)
    assert (t[t.el_deg!=0].loc[t[t.el_deg!=0].groupby(['el_deg','pol']).bare_mm.idxmax()].order==6).all()
    r=pd.DataFrame(dict(az_deg=a.flat(a.CUT[0]),el_deg=a.flat(a.CUT[1]),pol=a.flat(a.CUT[2]),
        smooth_dBsm=a.flat(a.db(n)),global_depth_dB=a.flat(a.db(n).max(1,keepdims=True)-a.db(n))))
    r=r.merge(cuts[['el_deg','pol','range_dB']],on=['el_deg','pol'],validate='many_to_one',sort=False)
    for tag,d in [('F871',b),('H871',z)]:
        r[tag+'_dBsm']=a.flat(a.db(d['bare']))
        r[tag+'_dB']=r[tag+'_dBsm']-r.smooth_dBsm
        r[tag+'_phase_deg']=a.flat(a.phase(d['bare'],n))
        r[tag+'_mm']=a.flat(abs(d['bare']-n)*1000)
    a.saved(HERE,'smooth.csv',r,draw)
    a.saved(HERE,'angular.csv',t,draw)

if __name__=='__main__':
    draw='generate' in sys.argv[1:]
    run(HERE,'order.npz','H871',a.stream.make(32,16,56),draw)
    detail(draw)
