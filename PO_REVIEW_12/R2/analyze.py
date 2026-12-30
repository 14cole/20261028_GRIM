"""Compare closed fields, induced increments, incident drives and root currents."""
from pathlib import Path
import numpy as np
import pandas as pd
import sys
HERE=Path(__file__).resolve().parent
P=HERE.parent
BASE=P.parent
sys.path.insert(0,str(P/'R1'))
import stream
import geometry
AZ=np.arange(0,360,5); EL=np.array([-60,0,60])
CUT=np.meshgrid(AZ,EL,['VV','HH'],indexing='ij')

def db(a):return 10*np.log10(4*np.pi*abs(a)**2)
def phase(a,b):return np.angle(a/b,deg=True)
def flat(x):return np.asarray(x).ravel()
def tiles(x):return np.tile(x,(4,1,1))
def pair(y):return np.concatenate([y[:1],y[1:48]+y[-1:-48:-1],y[48:49]])
def saved(path,fn,d,draw):
    if draw:d.to_csv(path/fn,index=False)
    pd.testing.assert_frame_equal(pd.read_csv(path/fn),d,check_dtype=False,rtol=1.e-9,atol=1.e-10)

def field(path,check=True):
    with np.load(path) as z:
        if check:geometry.audit(z)
        assert float(z['GHz'])==10
        a={k:z[k] for k in z.files}
    a['increment']=a['amp']-a['bare']
    a['arms']=tiles(a['arm_terms'].sum(0))
    a['response']=tiles(a['wall_terms'].sum(0))
    np.testing.assert_allclose(a['increment'],a['arms']+a['response'],atol=1.e-11,rtol=1.e-10)
    a['paired']=pair(a['wall_terms'])
    np.testing.assert_allclose(tiles(a['paired'].sum(0)),a['response'],atol=1.e-11)
    return a

def load(n,check=True):
    return field(P/'R1/replay32.npz' if n==32 else HERE/f'n{n}.npz',check)

def table(tags,data,key):
    z=np.stack([a[key] for a in data]);level=db(z);ref=z[-1]
    d=pd.DataFrame(dict(az_deg=flat(CUT[0]),el_deg=flat(CUT[1]),pol=flat(CUT[2])))
    d['field']=key;d['GHz']=10
    d['ref_dBsm']=flat(level[-1]);d['depth_dB']=flat(level[-1].max(0)-level[-1])
    d['depth_bin']=10*(d.depth_dB//10)
    d['all_range_dB']=flat(np.ptp(level,axis=0))
    d['last_range_dB']=flat(np.ptp(level[-3:],axis=0))
    d['last_max_phase_deg']=flat(np.max(abs(phase(z[-3:],ref)),axis=0))
    d['last_max_rel']=flat(np.max(abs(z[-3:]-ref),axis=0)/abs(ref))
    for name,a,lev in zip(tags,z,level):
        d[name+'_real_m']=flat(a.real);d[name+'_imag_m']=flat(a.imag)
        d[name+'_dBsm']=flat(lev);d[name+'_dB']=flat(lev-level[-1])
        d[name+'_phase_deg']=flat(phase(a,ref))
        d[name+'_mm']=flat(abs(a-ref)*1000)
    return d

def shifts(u,v,a,b):
    d=pd.DataFrame(dict(first=u,second=v,az_deg=flat(CUT[0]),el_deg=flat(CUT[1]),pol=flat(CUT[2])))
    for k in ['bare','increment','amp','arms','response']:
        t,r=a[k],b[k]
        d[k+'_first_dBsm']=flat(db(t));d[k+'_second_dBsm']=flat(db(r))
        d[k+'_depth_dB']=flat(db(t).max(0)-db(t))
        d[k+'_dB']=flat(db(r)-db(t));d[k+'_phase_deg']=flat(phase(r,t))
        d[k+'_mm']=flat(abs(r-t)*1000)
    t=b['bare']-a['bare'];r=b['increment']-a['increment']
    d['inc_larger']=flat(abs(r)>abs(t))
    d['opposed']=flat((t*r.conj()).real<0.)
    d['change_ratio']=flat(abs(t+r)/(abs(t)+abs(r)))
    d['real_cross_mm2']=flat(2*(t*r.conj()).real*1.e6)
    d['root_rel']=flat(tiles((np.linalg.norm(b['roots']-a['roots'],axis=(0,1))/np.linalg.norm(a['roots'],axis=(0,1))).reshape(18,3,2)))
    np.testing.assert_allclose(d.amp_mm**2,d.bare_mm**2+d.increment_mm**2+d.real_cross_mm2,atol=2.e-9)
    return d

def groups(x,by):
    peak=lambda v:abs(v).max()
    rms=lambda v:np.sqrt(np.mean(v**2))
    out=[]
    for i,t in x.groupby(by):
        row=dict(zip(by,i))
        row.update(n=len(t),inc_larger=t.inc_larger.sum(),opposed=t.opposed.sum(),max_root=t.root_rel.max(),
                   median_root=t.root_rel.median(),median_ratio=t.change_ratio.median(),cross_mm2=t.real_cross_mm2.mean())
        for k in ['amp','increment','bare','arms','response']:
            delta=t[k+'_dB']
            row.update({k+'_over3':(abs(delta)>3).sum(),k+'_over_half':(abs(delta)>.5).sum(),
                        k+'_max':peak(delta),k+'_phase':peak(t[k+'_phase_deg']),k+'_rms_mm':rms(t[k+'_mm'])})
        out.append(row)
    return pd.DataFrame(out)

def plot(path,tags,data,k,title):
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(6,3,figsize=(15,11),layout='constrained',sharex=True,
                      gridspec_kw={'height_ratios':[1.25,1,1]*2})
    for col,el in enumerate(EL):
        for q,pol in enumerate(['VV','HH']):
            ax=axes[q*3:q*3+3,col]
            ref=data[-1][k][:,col,q]
            ax[0].set_title(f'10 GHz    {title}    {pol}    {el:g}° elevation')
            for j,(name,t) in enumerate(zip(tags,data)):
                z=t[k][:,col,q]
                style=['--','-.',':','-'][j%4]
                color='#172b4a' if j==len(tags)-1 else ['#b24b23','#16765a','#842e87','#2598c8'][j%4]
                ax[0].plot(AZ,db(z),ls=style,c=color,lw=1.5,label=name)
                if j!=len(tags)-1:
                    ax[1].plot(AZ,db(z)-db(ref),ls=style,c=color,lw=1.5)
                    ax[2].plot(AZ,phase(z,ref),ls=style,c=color,lw=1.5)
            ax[1].axhspan(-3,3,color='#e8f4ef')
            for a,y in zip(ax,['Level (dBsm)','Signed difference (dB)','Phase difference (deg)']):
                if not col:a.set_ylabel(y)
                a.grid(alpha=.23);a.set_xticks(np.arange(0,361,60));a.set_xlim(0,360)
            if q:ax[2].set_xlabel('Azimuth (deg)')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=len(tags),frameon=False)
    fig.savefig(path,dpi=135);plt.close(fig)
