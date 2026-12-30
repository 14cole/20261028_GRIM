"""Rebuild the geometry checks, spectral attribution and all scores from complex amplitudes."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'PO_REVIEW_9'
sys.path.insert(0,str(OLD/'R1'))
from mesh import make
FREQ=(9.95,10.,10.05)
AZ=np.arange(0,360,5)
EL=np.array([-60,0,60])
POL=['VV','HH']
MER={20:330,32:527,40:657}
GRIDS={'B330':(20,False),'H330':(20,True),'B527':(32,False),'B657':(40,False)}
COLUMNS={'B330':'#b44c13','H330':'#923d9c','B527':'#2962a8','B657':'#00755c'}
def db(x):
    return 10*np.log10(4*np.pi*abs(x)**2)
def angle(x,y):
    return np.angle(x/y,deg=True)

def smooth(f,p):
    path=(OLD/'R5' if f==10 else HERE.parent/'R2')/f'smooth_{f:g}_{p}.npz'
    with np.load(path) as z:
        assert z['GHz']==f and z['p']==p and z['alpha']==.5 and z['converged']
        np.testing.assert_array_equal(z['el'],EL)
        np.testing.assert_array_equal(z['az'],AZ)
        return z['amp'],int(z['intervals'])

def read(n,hi,f,sweep,logs):
    name='sweep' if sweep else 'shell'
    with np.load(HERE/f'{name}_{n}_{f:g}{"_high" if hi else ""}.npz') as z:
        assert z['n']==n and z['GHz']==f and z['M']==96
        assert z['meridian']==MER[n] and z['panels']==96*MER[n] and z['unknowns']==192*MER[n]-96
        np.testing.assert_array_equal(z['rule'],[3,5,8] if hi else [2,4,6])
        p=make(n)[0]
        np.testing.assert_allclose(z['coordinates'],p[0],rtol=1.e-12,atol=1.e-14)
        assert z['diag'].shape==(96,2) and z['diag'][:,1].max()<1.e-9 and z['symmetry'].max()<1.e-9
        np.testing.assert_array_equal(z['az'],[0] if sweep else AZ)
        np.testing.assert_array_equal(z['el'],np.r_[np.arange(-66,-53.9,.5),np.arange(54,66.1,.5)] if sweep else EL)
        m=z['modes']
        q=m[:49].copy()
        q[1:48]+=m[95:48:-1]
        a=z['bare']
        np.testing.assert_allclose(np.tile(q.sum(0),(1 if sweep else 4,1,1)),a,rtol=1.e-10,atol=1.e-13)
        cond=z['diag'][:,0]
        pair=cond[:49].copy()
        pair[1:48]=np.maximum(pair[1:48],cond[95:48:-1])
        old_delta=np.nan
        if f==10 and not sweep:
            prev={(20,False):'full_10_c',(20,True):'full_10_q',(32,False):'full_10_dense',
                  (40,False):'axial/bare_40'}[n,hi]
            with np.load(OLD/'R5'/(prev+'.npz')) as r:
                np.testing.assert_allclose(a,r['bare'],atol=1.e-10,rtol=1.e-9)
                old_delta=abs(a-r['bare']).max()
        tag=('H' if hi else 'B')+str(MER[n])
        logs.append(dict(scan=name,GHz=f,grid=tag,meridian=MER[n],panels=int(z['panels']),
                     unknowns=int(z['unknowns']),cpu_s=float(z['cpu_s']),elapsed_s=float(z['wall_s']),
                     peak_MiB=float(z['peak_MiB']),max_residual=z['diag'][:,1].max(),max_cond=pair.max(),
                     highest_cond_mode=pair.argmax(),cond9=pair[9],max_symmetry=z['symmetry'].max(),
                     prior_max_difference_m=old_delta,max_azimuth_change_m=abs(a-a[0]).max()))
        return dict(a=a,q=q[:,0],cond=pair,el=z['el'],coordinates=z['coordinates'])

def detail(f,raw):
    r,p=smooth(f,8)
    s,t=smooth(f,12 if f==10 else 10)
    az,el,pol=np.meshgrid(AZ,EL,POL,indexing='ij')
    shared=dict(GHz=f,az_deg=az.ravel(),el_deg=el.ravel(),pol=pol.ravel(),
                control_intervals=p,second_intervals=t,control_dBsm=db(r).ravel(),second_dBsm=db(s).ravel(),
                control_range_dB=abs(db(s)-db(r)).ravel(),control_phase_range_deg=abs(angle(s,r)).ravel(),
                cut_depth_dB=(db(r).max(0)-db(r)).ravel(),
                depth_dB=(db(r).max((0,1))-db(r)).ravel())
    frames=[]
    for k,w in raw.items():
        a=w['a']
        d=pd.DataFrame(dict(**shared,grid=k,level_dBsm=db(a).ravel(),signed_dB=(db(a)-db(r)).ravel(),
                   phase_deg=angle(a,r).ravel(),signed_second_dB=(db(a)-db(s)).ravel(),
                   phase_second_deg=angle(a,s).ravel(),complex_error_mm=(1000*abs(a-r)).ravel()))
        d['depth_from_dB']=10*(d.depth_dB//10)
        d['over3']=abs(d.signed_dB)>3
        old=abs(db(raw['B330']['a'])-db(r)).ravel()
        d['gained']=(old>3)&~d.over3
        d['lost']=(old<=3)&d.over3
        d['worse']=abs(d.signed_dB)>old+1.e-10
        frames.append(d)
    return pd.concat(frames,ignore_index=True)

def scores(d,by):
    return d.groupby(by).agg(n=('over3','size'),over3=('over3','sum'),gained=('gained','sum'),
              lost=('lost','sum'),worse=('worse','sum'),over_half=('signed_dB',lambda x:sum(abs(x)>.5)),
              over3_second=('signed_second_dB',lambda x:sum(abs(x)>3)),
              max_abs_dB=('signed_dB',lambda x:abs(x).max()),max_phase_deg=('phase_deg',lambda x:abs(x).max()),
              max_complex_mm=('complex_error_mm','max')).reset_index()

def contrast(first,second,x,y,f,g,kind):
    diff=y['q']-x['q']
    np.testing.assert_allclose(diff.sum(0),y['a'][0]-x['a'][0],rtol=1.e-9,atol=1.e-12)
    rows=[]
    for j,e in enumerate(x['el']):
        for i,pol in enumerate(POL):
            a,b=x['a'][0,j,i],y['a'][0,j,i]
            z=diff[:,j,i]
            weights=abs(z)
            dominant=weights.argmax()
            rows.append(dict(test=kind,first=first,second=second,first_GHz=f,second_GHz=g,az_deg=0,el_deg=e,pol=pol,
                first_dBsm=db(a),second_dBsm=db(b),signed_dB=db(b)-db(a),phase_deg=angle(b,a),
                first_depth_dB=db(x['a'][:,:,i]).max()-db(a),change_mm=1000*abs(b-a),
                largest_m=dominant,dominant_mm=1000*weights[dominant],
                dominant_share=weights[dominant]/weights.sum(),sum_mm=1000*weights.sum(),
                m9_mm=1000*weights[9],m9_share=weights[9]/weights.sum(),
                rest_mm=1000*abs(z.sum()-z[9]),first_max_cond_m=x['cond'].argmax(),
                second_max_cond_m=y['cond'].argmax(),first_cond9=x['cond'][9],second_cond9=y['cond'][9]))
    return rows

def modes(f,tag,w):
    s=[]
    for m,v in enumerate(w['q']):
        for j,e in enumerate(w['el']):
            for i,pol in enumerate(POL):
                z=v[j,i]
                s.append(dict(GHz=f,grid=tag,az_deg=0,el_deg=e,pol=pol,m=m,
                              real_mm=z.real*1000,imag_mm=z.imag*1000,cond=w['cond'][m]))
    return s


def plot_cuts(d,f,folder=HERE):
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(6,3,figsize=(14,11),sharex=True,layout='constrained')
    for i,pol in enumerate(POL):
        for j,e in enumerate(EL):
            t=d[(d.pol==pol)&(d.el_deg==e)&(d.GHz==f)]
            a,b,c=axes[3*i:3*i+3,j]
            a.set_title(f'{f:g} GHz    {pol}    {e:+g}° elevation')
            a.plot(AZ,t[t.grid=='B330'].control_dBsm,color='#101c32',label='GHOST p8',lw=2.6)
            b.axhspan(-3,3,color='#e2f2e9')
            for k,(start,color) in enumerate(COLUMNS.items()):
                u=t[t.grid==start]
                style=['--',':','-.','-'][k]
                for ax,label in zip([a,b,c],['level_dBsm','signed_dB','phase_deg']):
                    ax.plot(AZ,u[label],label=start,ls=style,color=color,lw=1.7)
            for ax,label in zip([a,b,c],['Level (dBsm)','Signed error (dB)','Phase error (deg)']):
                if not j:ax.set_ylabel(label)
                ax.set_xticks(np.arange(0,361,60))
                ax.set_xlim(0,355)
                ax.ticklabel_format(useOffset=False,style='plain',axis='y')
                ax.grid(alpha=.16)
            if i:c.set_xlabel('Azimuth (degrees)')
    fig.legend(handles=axes[0,0].lines,loc='outside upper center',ncol=5,frameon=False)
    fig.savefig(folder/f'levels_{f:g}.png',dpi=125)
    plt.close(fig)

def plot_modes(raw,sweep):
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(12,7),layout='constrained')
    for i,pol in enumerate(POL):
        for j,el in enumerate([-60,60]):
            a=axes[i,j]
            a.set_title(f'{pol}    {el:+g}° elevation')
            for f,color in zip(FREQ,['#956213','#204c9a','#00735f']):
                z=raw[f]['B657']['q']-raw[f]['B330']['q']
                a.plot(np.arange(17),1000*abs(z[:17,j*2,i]),color=color,marker='o',ms=3.5,label=f'{f:g} GHz')
            a.set_xticks(np.arange(0,17,2))
            if i:a.set_xlabel('Absolute angular order')
            if not j:a.set_ylabel('B330 to B657 field change (mm)')
            a.grid(alpha=.18)
    fig.legend(handles=axes[0,0].lines,loc='outside upper center',ncol=3,frameon=False)
    fig.savefig(HERE/'modes.png',dpi=140)
    plt.close(fig)
    fig,axes=plt.subplots(4,2,figsize=(13,10),layout='constrained')
    for i,pol in enumerate(POL):
        for j,sign in enumerate([-1,1]):
            t=sweep[(sweep.pol==pol)&(sweep.el_deg*sign>0)]
            a,b=axes[2*i:2*i+2,j]
            a.set_title(f'10 GHz    {pol}    0° azimuth')
            a.plot(t.el_deg,t.first_dBsm,color='#b44c13',label='B330')
            a.plot(t.el_deg,t.second_dBsm,color='#2962a8',label='B527')
            b.plot(t.el_deg,t.change_mm,color='#151930',label='Total change')
            b.plot(t.el_deg,t.m9_mm,color='#00755c',label='Order 9 change')
            if not j:
                a.set_ylabel('Level (dBsm)')
                b.set_ylabel('Field change (mm)')
            if i:b.set_xlabel('Elevation (degrees)')
            for ax in [a,b]:
                ax.grid(alpha=.18)
                ax.axvline(60*sign,color='#383643',ls=':',lw=1)
    fig.legend(handles=[*axes[0,0].lines[:2],*axes[1,0].lines[:2]],loc='outside upper center',ncol=4,frameon=False)
    fig.savefig(HERE/'sweep.png',dpi=130)
    plt.close(fig)

def collect(draw):
    logs=[];levels=[];raw={};rows=[];spectra=[]
    for f in FREQ:
        w=raw[f]={k:read(n,h,f,False,logs) for k,(n,h) in GRIDS.items()}
        levels.append(detail(f,w))
        for k,v in w.items():
            if f!=FREQ[0]:
                np.testing.assert_array_equal(v['coordinates'],raw[FREQ[0]][k]['coordinates'])
            spectra.extend(modes(f,k,v))
        for first,second in [('B330','B527'),('B527','B657'),('B330','B657'),('B330','H330'),('H330','B657')]:
            rows.extend(contrast(first,second,w[first],w[second],f,f,'grid'))
    local=[]
    for f in (9.999,10.001):
        w=raw[f]={k:read(20,h,f,False,logs) for k,h in [('B330',False),('H330',True)]}
        for k,v in w.items():
            np.testing.assert_array_equal(v['coordinates'],raw[10][k]['coordinates'])
            spectra.extend(modes(f,k,v))
            local.extend(contrast(k,k,raw[10][k],v,10.,f,'frequency'))
    sweep=[]
    x,y=[read(n,False,10,True,logs) for n in [20,32]]
    for v,k in [(x,'B330'),(y,'B527')]:
        np.testing.assert_array_equal(v['coordinates'],raw[10][k]['coordinates'])
        np.testing.assert_allclose(v['q'][:,[12,37]],raw[10][k]['q'][:,[0,2]],rtol=1.e-9,atol=1.e-13)
    sweep.extend(contrast('B330','B527',x,y,10.,10.,'sweep'))
    d=pd.concat(levels,ignore_index=True)
    assert len(d)==5184 and len(sweep)==100 and len(local)==24 and len(rows)==90
    assert not d.duplicated(['GHz','az_deg','el_deg','pol','grid']).any()
    assert len(spectra)==16*49*6
    summary=scores(d,['GHz','grid'])
    tables={'levels.csv.gz':d,'summary.csv':summary,'cuts.csv':scores(d,['GHz','grid','el_deg','pol']),
            'depth.csv':scores(d,['GHz','grid','depth_from_dB']),'timing.csv':pd.DataFrame(logs),
            'harmonics.csv.gz':pd.DataFrame(spectra),'attribution.csv':pd.DataFrame(rows),
            'local.csv':pd.DataFrame(local),'sweep.csv':pd.DataFrame(sweep)}
    steps=pd.concat([tables['attribution.csv'],tables['local.csv'],tables['sweep.csv']],ignore_index=True)
    steps['depth_from_dB']=10*(steps.first_depth_dB//10)
    steps['over3']=abs(steps.signed_dB)>3
    tables['shift_depth.csv']=steps.groupby(['test','first','second','first_GHz','second_GHz','depth_from_dB']).agg(
        n=('over3','size'),over3=('over3','sum'),max_abs_dB=('signed_dB',lambda x:abs(x).max()),
        max_phase_deg=('phase_deg',lambda x:abs(x).max()),max_complex_mm=('change_mm','max')).reset_index()
    for filename,frame in tables.items():
        if draw:frame.to_csv(HERE/filename,index=False)
        pd.testing.assert_frame_equal(pd.read_csv(HERE/filename),frame,check_dtype=False,rtol=1.e-9,atol=1.e-10)
    if draw:
        for f in FREQ:plot_cuts(d,f)
        plot_modes(raw,tables['sweep.csv'])
    print('Verified 18 bare-shell runs, 5,184 smooth comparisons and all 96 angular amplitudes.')
if __name__=='__main__':
    collect('generate' in sys.argv[1:])
