"""Resolve the 1 MHz frequency changes with independent smooth controls."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
P=HERE.parent
sys.path.insert(0,str(P/'R1'))
from metrics import check_file,AZ,EL,db,write
F=(9.999,10.,10.001)
def read(f,costs):
    central=f==10
    m=P/'R1/rim12.npz' if central else HERE/f'mfie_{f}.npz'
    c=P.parent/'PO_REVIEW_9/R5/smooth_10_8.npz' if central else HERE/f'cfie_{f}.npz'
    a,terms,t=check_file(m)
    np.testing.assert_allclose(np.load(m)['panels'],np.load(P/'R1/rim12.npz')['panels'],rtol=1.e-12,atol=1.e-14)
    # Retain the same harmonics at all three frequencies.
    if central:assert abs(db(a)-db(terms[:33].sum(0))).max()<1.e-6
    z={'MFIE':np.tile(terms[:33].sum(0),(72,1,1))}
    with np.load(c) as r:
        assert int(r['intervals'])==683 and float(r['GHz'])==f
        z['CFIE']=r['amp']
        if not central:
            np.testing.assert_allclose(r['increments'].sum(0),r['amp'][0],atol=2.e-13)
        costs.append(dict(GHz=f,method='CFIE',cpu_s=float(r['cpu_s']),peak_MiB=float(r['peak_MiB'])))
    costs.append(dict(GHz=f,method='MFIE',cpu_s=t['cpu_s'],peak_MiB=t['peak_MiB']))
    for label,suffix in [('B330',''),('H330','_high')]:
        with np.load(P/'R3'/f'shell_20_{f:g}{suffix}.npz') as r:
            assert int(r['meridian'])==330 and int(r['M'])==96
            z[label]=r['bare']
            np.testing.assert_allclose(z[label],np.tile(r['modes'].sum(0),(4,1,1)),atol=1.e-13)
            costs.append(dict(GHz=f,method=label,cpu_s=float(r['cpu_s']),peak_MiB=float(r['peak_MiB'])))
    return z

def figure(d):
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(4,3,figsize=(14,9),layout='constrained',sharex=True)
    for i,pol in enumerate(['VV','HH']):
        for j,e in enumerate(EL):
            a,b=axes[2*i:2*i+2,j]
            x=d[(d.az_deg==0)&(d.pol==pol)&(d.el_deg==e)]
            a.set_title(f'{pol}   {e:g}° elevation')
            for label,style in [('B330','o-'),('H330','s-'),('CFIE','o-'),('MFIE','x--')]:
                y=x[x.method==label]
                a.plot(y.offset_MHz,y.level_dBsm,style,label=label)
                b.plot(y.offset_MHz,y.change_dB,style)
            for ax in (a,b):
                ax.set_xticks([-1,0,1]);ax.grid(alpha=.25)
            if not j:
                a.set_ylabel('Level (dBsm)');b.set_ylabel('Change from 10 GHz (dB)')
            b.set_xlabel('Offset from 10 GHz (MHz)')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=4,frameon=False)
    fig.savefig(HERE/'frequency.png',dpi=125);plt.close(fig)
    for f in F:
        fig,axes=plt.subplots(4,3,figsize=(14,8),layout='constrained',sharex=True)
        for i,pol in enumerate(['VV','HH']):
            for j,e in enumerate(EL):
                a,b=axes[2*i:2*i+2,j]
                x=d[(d.GHz==f)&(d.pol==pol)&(d.el_deg==e)]
                a.set_title(f'{f:g} GHz    {pol}    {e:g}° elevation')
                for k,label in enumerate(['B330','H330','CFIE','MFIE']):
                    y=x[x.method==label]
                    a.plot(y.az_deg,y.level_dBsm,'--' if k==3 else '-',label=label)
                    b.plot(y.az_deg,y.error_dB,'--' if k==3 else '-')
                b.axhspan(-3,3,color='#e0f1ed')
                if j==0:
                    a.set_ylabel('Level (dBsm)');b.set_ylabel('Error vs CFIE (dB)')
                for ax in (a,b):
                    ax.grid(alpha=.25);ax.set_xticks(np.arange(0,361,60));ax.set_xlim(0,360)
                b.set_xlabel('Azimuth (deg)')
        fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=4,frameon=False)
        fig.savefig(HERE/f'level_{f:g}.png',dpi=125)
        plt.close(fig)
def run(draw):
    costs=[];v={f:read(f,costs) for f in F}
    az,el,pol=np.meshgrid(AZ,EL,['VV','HH'],indexing='ij')
    frames=[]
    for f,z in v.items():
        ref=z['CFIE']
        for k,a in z.items():
            d=pd.DataFrame(dict(GHz=f,offset_MHz=round((f-10)*1000),method=k,az_deg=az.ravel(),el_deg=el.ravel(),pol=pol.ravel()))
            def fill(name,x):d[name]=x.ravel()
            fill('level_dBsm',db(a));fill('center_dBsm',db(v[10][k]));fill('ref_dBsm',db(ref))
            fill('depth_dB',db(ref).max(axis=1,keepdims=True)-db(ref))
            fill('smooth_range_dB',abs(db(z['MFIE'])-db(ref)))
            fill('smooth_range_deg',abs(np.angle(z['MFIE']/ref,deg=True)))
            fill('error_dB',db(a)-db(ref));fill('error_deg',np.angle(a/ref,deg=True))
            fill('change_dB',db(a)-db(v[10][k]));fill('change_deg',np.angle(a/v[10][k],deg=True))
            fill('ref_change_dB',db(ref)-db(v[10]['CFIE']))
            fill('change_error_dB',db(a)-db(v[10][k])-db(ref)+db(v[10]['CFIE']))
            fill('change_error_deg',np.angle(a/v[10][k]*v[10]['CFIE']/ref,deg=True))
            frames.append(d)
    x=pd.concat(frames,ignore_index=True)
    x['depth_bin']=10*(x.depth_dB//10)
    assert len(x)==5184
    def summary(by):
        peak=lambda x:abs(x).max()
        over=lambda x:(abs(x)>3).sum()
        return x.groupby(by).agg(n=('error_dB','size'),misses=('error_dB',over),jumps=('change_dB',over),
            false_change=('change_error_dB',over),level_max=('error_dB',peak),phase_max=('error_deg',peak),
            change_max=('change_dB',peak),change_error=('change_error_dB',peak),change_phase_error=('change_error_deg',peak)).reset_index()
    for fn,t in [('levels.csv.gz',x),('unique.csv',x[x.az_deg==0].reset_index(drop=True)),('depth.csv',summary(['method','depth_bin'])),
            ('summary.csv',summary(['GHz','method'])),('timing.csv',pd.DataFrame(costs))]:
        write(HERE,fn,t,draw)
    if draw:figure(x)
    print('Checked two 1 MHz steps, common angular cap, two formulations and 5,184 levels.')
if __name__=='__main__':run('generate' in sys.argv[1:])
