"""Rebuild amplitude, phase and cost tables from the saved modal vectors."""
from pathlib import Path
import numpy as np
import pandas as pd
from magnetic import profile,C0,EL
HERE=Path(__file__).resolve().parent
HISTORY=HERE.parents[1]/'PO_REVIEW_9'
AZ=np.arange(0,360,5)
def db(z):
    return 10*np.log10(4*np.pi*np.abs(z)**2)

def exact(f,R,N=80):
    from scipy.special import spherical_jn as j,spherical_yn as y
    k=2*np.pi*f/.299792458
    x=k*R
    n=np.arange(1,N+1)
    a=x*j(n,x,True)+j(n,x)
    b=x*y(n,x,True)+y(n,x)
    s=1j*np.dot((-1.)**n*(2*n+1),a/(a-1j*b)-j(n,x)/(j(n,x)-1j*y(n,x)))/(2*k)
    return s*np.exp(2j*k*.083*np.sin(np.radians([-60,0,60])))[:,None]

def controls(f,shape):
    if shape!='hull':
        return np.array([np.repeat(exact(f,float(shape),m),2,axis=1) for m in [80,55]])
    dir=HISTORY/('R5' if f==10 else 'R3')
    return np.array([np.load(dir/f'smooth_{int(f)}_{p}.npz')['amp'][0] for p in ([12,8] if f==10 else [16,12,8])])

def check_file(path):
    with np.load(path) as z:
        assert np.max(z['diag'][:,1])<1.e-10
        f,p,shape=float(z['GHz']),int(z['order']),str(z['shape'])
        np.testing.assert_array_equal(EL,z['el'])
        x=profile(shape,z['wavelengths']*C0/f,int(z['grading']))
        np.testing.assert_allclose(x,z['panels'],rtol=1.e-12,atol=1.e-14)
        assert p*len(x)==int(z['n'])
        t=x[:,4]*x[:,3]*.5
        dx=x[:,4]*np.sinc(t/np.pi)
        ends=x[:,:2]+np.stack((dx*np.sin(x[:,2]+t),dx*np.cos(x[:,2]+t)),axis=-1)
        np.testing.assert_allclose(x[1:,:2],ends[:-1],atol=2.e-14,rtol=0.)
        np.testing.assert_allclose(ends[-1],[0,2.4384 if shape=='hull' else .083+float(shape)],atol=1.e-14)
        modes=z['modes']
        amp=modes.sum(0)
        np.testing.assert_allclose(amp,z['amp'],atol=1.e-14)
        assert np.isfinite(amp).all() and len(z['diag'])==len(modes)
        return amp,modes,dict(case=path.stem,shape=shape,GHz=f,order=p,grade=int(z['grading']),panels=len(x),
            min_um=x[:,4].min()*1.e6,max_mm=x[:,4].max()*1.e3,nodes=int(z['n']),unknowns=2*int(z['n']),
            cap=len(modes)-1,cond=float(z['diag'][:,0].max()),residual=float(z['diag'][:,1].max()),
            cpu_s=float(z['cpu_s']),wall_s=float(z['wall_s']),assembly_s=float(z['assembly_s']),peak_MiB=float(z['peak_MiB']))

def frame(cost,a,r):
    ref=r[0]
    t=[]
    for j,el in enumerate(EL):
        for l,pol in enumerate(['VV','HH']):
            z=a[j,l];v=ref[j,l];y=r[:,j,l]
            t.append(dict(case=cost['case'],shape=cost['shape'],GHz=cost['GHz'],el_deg=el,pol=pol,
                ref_dBsm=db(v),range_dB=np.ptp(db(y)),range_phase_deg=np.ptp(np.angle(y/v,deg=True)),
                depth_dB=0.,overall_depth_dB=max(db(ref[:,l]))-db(v),
                level_dBsm=db(z),delta_dB=db(z)-db(v),phase_deg=np.angle(z/v,deg=True),
                shift_mm=1000*abs(z-v),worst_dB=max(abs(db(z)-db(y)))))
    return pd.DataFrame(t)

def write(dir,fn,d,make):
    if make:d.to_csv(dir/fn,index=False)
    pd.testing.assert_frame_equal(pd.read_csv(dir/fn),d,check_dtype=False,rtol=1.e-9,atol=1.e-10)

def summary(d,by):
    return d.groupby(by).agg(samples=('delta_dB','size'),over3=('delta_dB',lambda x:sum(abs(x)>3)),
        over_half=('delta_dB',lambda x:sum(abs(x)>.5)),max_dB=('delta_dB',lambda x:max(abs(x))),
        max_phase=('phase_deg',lambda x:max(abs(x))),max_mm=('shift_mm','max'),worst_control=('worst_dB','max')).reset_index()

def plots(path,d,cases,title):
    import matplotlib.pyplot as plt
    d=d[d.case.isin(cases)]
    assert len(d)==432*len(cases)
    assert (d.groupby(['el_deg','pol']).ref_dBsm.nunique()==1).all()
    fig,ax=plt.subplots(3,2,figsize=(12,8),sharex=True,layout='constrained')
    for col,pol in enumerate(['VV','HH']):
        ax[0,col].set_title(title+'   '+pol)
        for k,el in enumerate(EL):
            x=d[(d.pol==pol)&(d.el_deg==el)&(d.az_deg==0)]
            base=120*k
            # Each horizontal trace covers the full sampled azimuth circle.
            for j,name in enumerate(['control']+cases):
                t=x[x.case==name] if j else x.iloc[:1]
                for r,v in enumerate(['level_dBsm','delta_dB','phase_deg']):
                    y=t[v].iloc[0] if j else (t.ref_dBsm.iloc[0] if r==0 else 0.)
                    ax[r,col].plot(AZ/3+base,np.full(len(AZ),y),lw=2.2 if not j else 1.3,
                        ls=['-','--','-.',':','-','--','-.',':'][j%8],color='k' if not j else 'C'+str(j-1),label=name if not k else None)
            ax[0,col].text(base+60,.96,f'{el:g}° el',ha='center',va='top',transform=ax[0,col].get_xaxis_transform())
        for r,y in enumerate(['Level (dBsm)','Difference (dB)','Phase difference (deg)']):
            a=ax[r,col]
            a.grid(alpha=.23)
            a.axvline(119,color='.7',lw=.8)
            a.axvline(239,color='.7',lw=.8)
            a.set_xticks(np.arange(0,360,30),list(map(str,[0,90,180,270]*3)))
            a.margins(y=.2)
            if col==0:a.set_ylabel(y)
        ax[-1,col].set_xlabel('Azimuth (deg) on each elevation cut')
    fig.legend(*ax[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=len(cases)+1,frameon=False)
    fig.savefig(path,dpi=130)
    plt.close(fig)
