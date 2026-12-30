"""Measure the effect of swapping only the paired ninth angular order."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
P=HERE.parent
sys.path.insert(0,str(P/'R1'))
from metrics import EL,AZ,check_file,controls,frame,plots,db,write
def compare(x):
    a,b=x.before_error_dB.abs(),x.after_error_dB.abs()
    return dict(n=len(a),before_over3=(a>3).sum(),after_over3=(b>3).sum(),gain=((a>3)&(b<=3)).sum(),
        lost=((a<=3)&(b>3)).sum(),worse=(b>a+1.e-6).sum(),before_max=a.max(),after_max=b.max(),
        before_deg=x.before_phase_deg.abs().max(),after_deg=x.after_phase_deg.abs().max(),
        before_mm=np.sqrt(np.mean(x.before_mm**2)),after_mm=np.sqrt(np.mean(x.after_mm**2)),
        swap_mm=np.sqrt(np.mean(x.swap_mm**2)),after_worst_dB=x.after_worst_dB.max(),
        before_half=(a>.5).sum(),after_half=(b>.5).sum())
def summarize(d,by):
    return pd.DataFrame([{**dict(zip(by,k)),**compare(t)} for k,t in d.groupby(by)])

def score(f,name,src,correction,refs):
    # The discrete angular index on the polygon is grouped modulo 96.
    with np.load(src) as z:
        a=z['bare']
        np.testing.assert_allclose(a,np.tile(z['modes'].sum(0),(4,1,1)),atol=2e-13)
        old=np.tile(z['modes'][9]+z['modes'][-9],(4,1,1))
        assert int(z['M'])==96 and float(z['GHz'])==f
    b=a-old+correction
    r=refs[0]
    ref=db(r)
    az,el,pol=np.meshgrid(AZ,EL,['VV','HH'],indexing='ij')
    d=pd.DataFrame(dict(GHz=f,grid=name,az_deg=az.ravel(),el_deg=el.ravel(),pol=pol.ravel()))
    def vec(x):return np.broadcast_to(x,a.shape).ravel()
    d['ref_dBsm']=vec(ref)
    d['depth_dB']=vec(ref.max(0)-ref)
    d['depth_bin']=(d.depth_dB//10)*10
    d['cfie_range_dB']=vec(np.ptp(db(refs[:2]),0))
    d['range_dB']=vec(np.ptp(db(refs),0))
    d['old9_real_mm']=vec(old.real)*1000;d['old9_imag_mm']=vec(old.imag)*1000
    d['new9_real_mm']=vec(correction.real)*1000;d['new9_imag_mm']=vec(correction.imag)*1000
    d['swap_mm']=vec(abs(correction-old))*1000
    for tag,z in [('before',a),('after',b)]:
        d[tag+'_dBsm']=vec(db(z));d[tag+'_error_dB']=vec(db(z)-ref)
        d[tag+'_phase_deg']=vec(np.angle(z/r,deg=True))
        d[tag+'_mm']=vec(abs(z-r))*1000
        d[tag+'_worst_dB']=vec(abs(db(z)[None]-db(refs)[:,None]).max(0))
    return d

def plot(d,f):
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(6,3,figsize=(14,11),layout='constrained',sharex=True)
    names=['B330','B527','B657']
    for i,pol in enumerate(['VV','HH']):
        for j,el in enumerate(EL):
            ax=axes[3*i:3*i+3,j]
            x=d[(d.pol==pol)&(d.el_deg==el)&(d.GHz==f)]
            ax[0].set_title(f'{f:g} GHz    {pol}    {el:g}° elevation')
            ax[0].axhline(x.ref_dBsm.iloc[0],color='k',label='Smooth CFIE')
            ax[1].axhspan(-3,3,color='#e0f1ed')
            for k,name in enumerate(names):
                t=x[x.grid==name]
                for label,style in [('before','-'),('after','--')]:
                    for a,quantity in zip(ax,['dBsm','error_dB','phase_deg']):
                        a.plot(t.az_deg,t[label+'_'+quantity],ls=style,color='C'+str(k),label=name+' '+label)
            for a,label in zip(ax,['Level (dBsm)','Error (dB)','Phase difference (deg)']):
                if j==0:a.set_ylabel(label)
                a.grid(alpha=.2);a.set_xticks(np.arange(0,361,60));a.set_xlim(0,360)
            ax[2].set_xlabel('Azimuth (deg)')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=7,frameon=False)
    fig.savefig(HERE/f'swap_{f:g}.png',dpi=130)
    plt.close(fig)

def run(draw):
    raw=[];time=[];smooth=[]
    for f in (9.95,10.,10.05):
        if f==10:
            r=controls(10,'hull')
        else:
            r=np.array([np.load(P/'R2'/f'smooth_{f:g}_{p}.npz')['amp'][0] for p in [10,8]])
        with np.load(HERE/f'one_{f:g}.npz') as z:
            assert int(z['m'])==9 and z['residual']<1.e-10 and float(z['GHz'])==f
            correction=z['amp']
            time.append(dict(case='single9',GHz=f,nodes=int(z['n']),cpu_s=float(z['cpu_s']),
                wall_s=float(z['wall_s']),peak_MiB=float(z['peak_MiB']),cond=float(z['cond']),residual=float(z['residual'])))
        for g in (8,12):
            path=P/'R1'/f'rim{g}.npz' if f==10 else HERE/f'mag_{f:g}_{g}.npz'
            a,m,c=check_file(path)
            np.testing.assert_allclose(np.load(path)['panels'],np.load(P/'R1'/f'rim{g}.npz')['panels'],atol=1.e-14,rtol=1.e-12)
            if g==12:
                np.testing.assert_allclose(m[9],correction,rtol=1.e-9,atol=1.e-13)
                time[-2]['single_max_m']=abs(m[9]-correction).max()
            c['case']='rim'+str(g)
            time.append({k:c[k] for k in time[0] if k!='single_max_m'})
            smooth.append(frame(c,a,r))
        refs=np.concatenate([r,a[None]],axis=0)
        for n,name in [(20,'B330'),(32,'B527'),(40,'B657')]:
            raw.append(score(f,name,P/'R3'/f'shell_{n}_{f:g}.npz',correction,refs))
    d=pd.concat(raw,ignore_index=True)
    s=pd.concat(smooth,ignore_index=True)
    t=pd.DataFrame(dict(az_deg=AZ)).merge(s,how='cross')
    assert len(d)==3888 and len(t)==2592
    overview=summarize(d,['grid','GHz'])
    for path,data in [('levels.csv.gz',d),('timing.csv',pd.DataFrame(time)),('smooth.csv',s),
        ('smooth_levels.csv.gz',t),('summary.csv',overview),('oblique.csv',summarize(d[d.el_deg!=0],['grid'])),('total.csv',summarize(d,['grid'])),
        ('cuts.csv',summarize(d,['grid','GHz','el_deg','pol'])),('depth.csv',summarize(d,['grid','depth_bin']))]:
        write(HERE,path,data,draw)
    if draw:
        for f in (9.95,10.,10.05):
            plot(d,f)
            plots(HERE/f'magnetic_{f:g}.png',t[t.GHz==f],['rim8','rim12'],f'{f:g} GHz')
        print(overview.round(4).to_string(index=False))
    print('Verified 3 isolated ninth orders against full MFIE, 3,888 paired swaps, depths and signed phase.')
if __name__=='__main__':run('generate' in sys.argv[1:])
