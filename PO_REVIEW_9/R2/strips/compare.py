"""Control in which only the two end strips change diagonals."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from records import PREV,load,db,old,new,weight,descriptor,permutation
sys.path.insert(0,str(PREV.parent))
import study
from study import c

def score():
    a={k:load(k) for k in list(old)+list(new)}
    with np.load(HERE/'fields_6_10_16_s3_strip.npz') as z:trial=dict(z)
    z={'strip':trial['amp'][-1],'lower':trial['amp'][0],'original':a['s3_std']['amp'][-1],
        'reverse':a['s3_reverse']['amp'][-1],'two':a['s2_std']['amp'][-1]}
    for k in ['po','option']:z[k]=study.read(PREV/(k+'_3.npz'))[:,:,2]
    earlier=[db(a[k]['amp'][-1]) for k in old]+[db(a['s1_std']['amp'][0])]
    recent=[db(a[k]['amp'][i]) for k in new for i in [-1,0]]
    controls=np.stack([db(z['original']),*recent[0:2],*recent[3:],db(z['strip']),db(z['lower']),*earlier])
    assert controls.shape[0]==19
    d=study.frame('full',10,controls)
    d['fresh_range_dB']=np.ptp(controls[:10],axis=0).ravel()
    d['strip_gap_dB']=abs(controls[0]-db(z['strip'])).ravel()
    d['rest_gap_dB']=abs(db(z['reverse'])-db(z['strip'])).ravel()
    v={k:c.record(d,controls,k,x) for k,x in z.items()}
    study.report(HERE,[d],list(z))
    c.chart(HERE,'strip','full',10,controls,{k:v[k] for k in ['strip','reverse']},3,ref_name='Original diagonals')
    c.chart(HERE,'tab','full',10,controls,{k:v[k] for k in ['po','option','strip']},3,ref_name='Original diagonals')
    ab=(z['strip']-z['original']).ravel()
    ac=(z['reverse']-z['original']).ravel()
    rows=[]
    for sel,name in [(d.el_deg==0,'broadside'),(d.el_deg!=0,'oblique')]:
        for pol,m in [('both',sel),('VV',sel&(d.pol=='VV')),('HH',sel&(d.pol=='HH'))]:
            x=d[m]
            p=ab[m];q=ac[m]
            first=x.strip_dB.abs()
            final=x.reverse_dB.abs()
            rest=x.rest_gap_dB
            rows.append(dict(cut=name,pol=pol,n=len(x),
                       strip_half=(first<=.5).sum(),strip_over3=(first>3).sum(),strip_med=first.median(),strip_max=first.max(),
                       all_over3=(final>3).sum(),all_med=final.median(),all_max=final.max(),
                       rest_over3=(rest>3).sum(),rest_med=rest.median(),rest_max=rest.max(),
                       only_full=((first<=3)&(final>3)).sum(),only_strip=((first>3)&(final<=3)).sum(),
                       strip_rms_m=np.linalg.norm(p)/np.sqrt(len(x)),all_rms_m=np.linalg.norm(q)/np.sqrt(len(x)),
                       relative=np.linalg.norm(p)/np.linalg.norm(q),projection=np.vdot(q,p).real/np.vdot(q,q).real))
    pd.DataFrame(rows).to_csv(HERE/'paths.csv',index=False)
    timing=[]
    for k,x in [('original',a['s3_std']),('strip',trial),('reverse',a['s3_reverse'])]:
        timing.append(study.costs(x,k))
    pd.DataFrame(timing).to_csv(HERE/'cost.csv',index=False)
    x=trial['root_xyz']
    flux=weight(x)[:,None]*(trial['root'][-1]-a['s3_std']['root'][-1]).reshape(len(x),-1)
    q=descriptor(flux,permutation(x))
    coords=pd.read_csv(HERE.parent/'pattern.csv')
    u=coords.real.to_numpy()+1j*coords.imag.to_numpy()
    held=np.repeat(np.arange(18)%2==1,6)
    q['old_pattern_share']=np.linalg.norm(u.conj()@flux[:,held])**2/np.linalg.norm(flux[:,held])**2
    pd.DataFrame([q]).to_csv(HERE/'root.csv',index=False)
if __name__=='__main__':score()
