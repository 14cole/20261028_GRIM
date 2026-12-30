"""Compare exact fixed-frequency invariance and separate geometric decisions."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'PO_REVIEW_4'
OUT=HERE/'evidence'
KEY='case GHz az_deg el_deg pol'.split()
def combine(group):
    a=pd.read_csv(OUT/f'submission{group}_levels.csv')
    b=pd.read_csv(OUT/f'trial{group}_levels.csv')
    assert len(a)==len(b)==(2160 if group else 5616)
    pd.testing.assert_frame_equal(a[KEY],b[KEY])
    d=a[KEY+['triangles','depth_dB']].copy()
    d['suite']='fresh' if group else np.where(a.index<3456,'contact','shadow')
    if not group:
        old=pd.concat([pd.read_csv(OLD/f'R5/evidence/{s}.csv') for s in ['previous','combined']],ignore_index=True)
        pd.testing.assert_frame_equal(a[KEY],old[KEY],check_dtype=False)
        np.testing.assert_allclose(b.standalone_dBsm,old.base_dBsm,atol=1.e-8,rtol=0)
        d['round4_dBsm']=old.base_dBsm
        d['submission_minus_round4_dB']=a.standalone_dBsm-old.base_dBsm
    for name,f in [('submission',a),('trial',b)]:
        d[name+'_dBsm']=f.standalone_dBsm
        d[name+'_batch_dBsm']=f.grouped_dBsm
        d[name+'_batch_delta_dB']=f.delta_dB
        np.testing.assert_allclose(f.delta_dB,f.grouped_dBsm-f.standalone_dBsm,rtol=0,atol=1.e-10)
    d['trial_minus_submission_dB']=b.standalone_dBsm-a.standalone_dBsm
    return d
def counts(frame,keys):
    a=frame.copy()
    stats={'samples':('az_deg','size')}
    for name,c in [('submitted','submission_batch_delta_dB'),('trial','trial_batch_delta_dB'),('standalone','trial_minus_submission_dB')]:
        a[name]=abs(a[c])
        stats[name+'_max']=(name,'max')
        stats[name+'_over3']=(name,lambda x:(x>3.).sum())
        stats[name+'_above_tolerance']=(name,lambda x:(x>1.e-6).sum())
    return a.groupby(keys).agg(**stats).reset_index()
def plot(d,items,name):
    fig,axes=plt.subplots(4,len(items),figsize=(4.6*len(items),8.8),layout='constrained',sharex=True,
                          gridspec_kw=dict(height_ratios=[1.6,1.,1.6,1.]))
    for j,(key,el) in enumerate(items):
        for i,p in enumerate(['VV','HH']):
            g=d.loc[(d.case==key)&(d.el_deg==el)&(d.pol==p)].sort_values('az_deg')
            assert len(g)>0
            up,lo=axes[2*i:2*i+2,j]
            if not i: up.set_title(f'{key}   ·   {g.GHz.iloc[0]:g} GHz   ·   {el}°')
            for v,c,label,ls in [('submission','#233c57','Submitted','-'),('trial','#ac5724','Added cutoff probes','--')]:
                up.plot(g.az_deg,g[v+'_dBsm'],c=c,ls=ls,label=label,lw=1.55)
            lo.axhspan(-3,3,color='#ccdcec',alpha=.55)
            lo.plot(g.az_deg,g.trial_minus_submission_dB,c='#a64f24',lw=1.45,label='Trial minus submitted')
            lo.plot(g.az_deg,g.submission_batch_delta_dB,c='#45856b',ls=':',lw=1.7,label='Submitted batch minus alone')
            if not j:
                up.set_ylabel(p+'   dBsm')
                lo.set_ylabel('Change   dB')
            if i:lo.set_xlabel('Azimuth   (degrees)')
            for ax in up,lo:
                ax.grid(alpha=.2)
                ax.spines[['top','right']].set_visible(False)
                ax.set(xlim=(0.,360.),xticks=np.arange(0.,361.,60.))
    lines,labels=[],[]
    for ax in axes[:2,0]:
        l,u=ax.get_legend_handles_labels();lines+=l;labels+=u
    fig.legend(lines,labels,ncol=4,loc='outside upper center',frameon=False)
    fig.savefig(OUT/name,dpi=125)
    plt.close(fig)
d=pd.concat([combine(''),combine('_fresh')],ignore_index=True)
d['depth_from_dB']=10*(d.depth_dB//10)
d.to_csv(OUT/'levels.csv',index=False)
for keys,name in [(['suite','case','el_deg','pol'],'cuts'),(['suite','depth_from_dB','pol'],'depth'),(['suite','pol'],'summary')]:
    counts(d,keys).to_csv(OUT/(name+'.csv'),index=False)
print(counts(d,['suite']).to_string(index=False))
print(counts(d,['suite','depth_from_dB']).to_string(index=False))
for key in ['contact','shadow','fresh']:
    sub=d[d.suite==key]
    print(sub.loc[sub.trial_minus_submission_dB.abs().idxmax()].to_dict())
costs=[]
for mode in ['submission','trial']:
    for group in ['','_fresh']:
        t=pd.read_csv(OUT/f'{mode}{group}_cost.csv')
        costs.append(dict(method=mode,suite=group[1:] or 'replay',calls=len(t),cpu_s=t.cpu_s.sum(),
                          wall_s=t.wall_s.sum(),peak_MiB=t.peak_MiB.max()))
    q=pd.read_csv(OUT/f'{mode}_contact.csv')
    print(mode,len(q),sum(q.hit!=q.expected_contact))
pd.DataFrame(costs).to_csv(OUT/'timing.csv',index=False)
print(pd.DataFrame(costs).to_string(index=False))
plot(d,[('B+0',47),('pilot',40),('hold2',16)],'replay.png')
plot(d,[('plain_-2',37),('thin_-100',19),('near_-2',54)],'fresh.png')
