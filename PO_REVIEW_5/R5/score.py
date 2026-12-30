"""Rescore the saved cuts without importing the application."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE=Path(__file__).resolve().parent
O=HERE/'evidence'
def read(name):return pd.read_csv(O/(name+'.csv'))
keys=['case','triangles','GHz','az_deg','el_deg','pol']
frames=[]
timings=[]
for group,prefix in [('base',''),('selected','selected_')]:
    a=read(prefix+'submission')
    r=a[keys+['depth_dB','standalone_dBsm']].copy()
    r['suite']=group
    for which in ['submission','independent','both']:
        d=read(prefix+which)
        pd.testing.assert_frame_equal(a[keys],d[keys])
        np.testing.assert_allclose(d.standalone_dBsm,a.standalone_dBsm,rtol=0,atol=1e-8)
        np.testing.assert_allclose(d.batch_dBsm-d.standalone_dBsm,d.delta_dB,rtol=0,atol=1e-8)
        r[which+'_dBsm']=d.batch_dBsm
        r[which+'_dB']=d.delta_dB
        c=read(prefix+which+'_cost')
        timings.append(dict(suite=group,method=which,calls=len(c),cpu_s=c.cpu_s.sum(),
                            elapsed_s=c.wall_s.sum(),peak_MiB=c.peak_MiB.max()))
    frames.append(r)
levels=pd.concat(frames,ignore_index=True)
levels['depth_from_dB']=10*(levels.depth_dB//10)
levels.to_csv(O/'levels.csv',index=False)
assert len(levels)==1728 and levels.independent_dB.abs().max()<=1.e-6 and levels.both_dB.abs().max()<=1.e-6
sweep=read('search')
assert np.isclose(sweep.loc[sweep.delta_dB.abs().idxmax(),'GHz'],3.387)
single=read('standalone')
single['depth_from_dB']=10*(single.depth_dB//10)
def counts(d,by,methods):
    x=d.copy()
    stats={'samples':('az_deg','size')}
    for key in methods:
        x[key]=x[key].abs()
        stats[key+'_max']=(key,'max')
        stats[key+'_above_tolerance']=(key,lambda y:sum(y>1.e-6))
        stats[key+'_over3']=(key,lambda y:sum(y>3.))
    return x.groupby(by).agg(**stats).reset_index()
methods=['submission_dB','independent_dB','both_dB']
for name,cols in [('summary',['suite','case','pol']),('depth',['suite','depth_from_dB','pol'])]:
    counts(levels,cols,methods).to_csv(O/(name+'.csv'),index=False)
counts(single,['case','depth_from_dB','pol'],['delta_dB']).to_csv(O/'standalone_depth.csv',index=False)
print(counts(levels,['suite','depth_from_dB'],methods).to_string(index=False))
print('single',single.loc[single.delta_dB.abs().idxmax()].to_dict(),sum(single.delta_dB.abs()>1.e-6))
print('cases',levels.groupby(['suite','case']).submission_dB.agg([lambda x:sum(abs(x)>1e-6),lambda x:sum(abs(x)>3)]))
print('time',pd.DataFrame(timings))
pd.DataFrame(timings).to_csv(O/'timing.csv',index=False)

def plot(df,names,filename,flat=False):
    fig,axes=plt.subplots(4,len(names),figsize=(4.3*len(names),8),layout='constrained',sharex=True,
                          gridspec_kw=dict(height_ratios=[1.6,1,1.6,1]))
    for j,key in enumerate(names):
        for i,pol in enumerate(['VV','HH']):
            d=df.query('case==@key and pol==@pol').sort_values('az_deg')
            hi,lo=axes[2*i:2*i+2,j]
            if not i:hi.set_title(f'{key}   ·   {d.GHz.iloc[0]:g} GHz   ·   {d.el_deg.iloc[0]:g}°')
            if flat:
                hi.plot(d.az_deg,d.submitted_dBsm,c='#1c3a50',label='Submitted')
                hi.plot(d.az_deg,d.trial_dBsm,c='#af5627',ls='--',label='Independent lifts')
                lo.plot(d.az_deg,d.delta_dB,c='#af5627',label='Trial minus submitted')
            else:
                hi.plot(d.az_deg,d.standalone_dBsm,c='#1c3a50',lw=2.3,label='Alone')
                for name,label,c,ls in [('submission','Submitted batch','#b55029','-'),
                                         ('independent','Independent lifts','#148076','--')]:
                    hi.plot(d.az_deg,d[name+'_dBsm'],c=c,ls=ls,lw=1.3,label=label)
                    lo.plot(d.az_deg,d[name+'_dB'],c=c,ls=ls,lw=1.35)
            if not j:
                hi.set_ylabel(pol+'   dBsm')
                lo.set_ylabel('Change   dB')
            if i:lo.set_xlabel('Azimuth   (degrees)')
            if not flat and d.submission_dB.abs().max()>3:
                lo.axhspan(-3,3,color='#cad9e4',alpha=.5)
            for ax in (hi,lo):
                ax.set(xlim=(0,360),xticks=range(0,361,60))
                ax.spines[['top','right']].set_visible(False)
                ax.grid(alpha=.18)
    fig.legend(*axes[0,0].get_legend_handles_labels(),ncol=3,loc='outside upper center',frameon=False)
    fig.savefig(O/filename,dpi=130)
    plt.close(fig)
plot(levels,['pilot','changed_A','changed_B','changed_C'],'base.png')
plot(levels,['picked','mirror','diagonal','split'],'selected.png')
plot(single,['pilot','changed_A','changed_B','changed_C'],'standalone.png',True)
fig,axes=plt.subplots(2,2,figsize=(10,6),sharex=True,layout='constrained')
for p,pol in enumerate(['VV','HH']):
    d=sweep[sweep.pol==pol]
    axes[0,p].plot(d.GHz,d.base_dBsm,color='#1c3a50',label='3.350 to 3.450 GHz')
    axes[0,p].plot(d.GHz,d.with7_dBsm,color='#b55029',ls='--',label='Added 7 GHz')
    axes[0,p].set_ylabel(pol+'   dBsm')
    axes[1,p].plot(d.GHz,d.delta_dB,color='#b55029')
    axes[1,p].set(ylabel='Change   dB',xlabel='Frequency   (GHz)')
    for ax in axes[:,p]:
        ax.grid(alpha=.2)
        ax.spines[['right','top']].set_visible(False)
fig.legend(*axes[0,0].get_legend_handles_labels(),ncol=2,loc='outside upper center',frameon=False)
fig.savefig(O/'search.png',dpi=125)
plt.close(fig)
