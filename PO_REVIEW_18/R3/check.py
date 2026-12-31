"""Verify the sector weights against unpartitioned QR on a compact conductor."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from stress import example,rel,norm

P=Path(__file__).resolve().parent
OLD=P.parents[1]/'PO_REVIEW_15/R2/compact.npz'
LABELS=['plain','w0.1','w1','w10','half_sites']
TAGS=['all','caps']
AZ=np.arange(0,360,5)
EL=np.array([-60,0,60])
POL=['VV','HH']
W=[0.,.1,1.,10.,1.]

def db(x):
    return 10*np.log10(4*np.pi*abs(x)**2)

def compare(tag,label,ref,res):
    d=pd.DataFrame(dict(GHz=10.,az_deg=np.repeat(AZ,6),
        el_deg=np.tile(np.repeat(EL,2),len(AZ)),pol=np.tile(POL,3*len(AZ))))
    x=np.tile(ref,4)
    y=np.tile(res,4)
    d['system']=tag
    d['test']=label
    d['ref_real_m']=x.real
    d['ref_imag_m']=x.imag
    d['trial_real_m']=y.real
    d['trial_imag_m']=y.imag
    d['ref_dBsm']=db(x)
    d['level_dBsm']=db(y)
    d['delta_dB']=d.level_dBsm-d.ref_dBsm
    d['abs_dB']=d.delta_dB.abs()
    d['phase_deg']=np.rad2deg(np.angle(y/x))
    d['relative']=abs((x-y)/x)
    d['depth_dB']=d.groupby(['el_deg','pol']).ref_dBsm.transform('max')-d.ref_dBsm
    d['bin_dB']=10*np.floor(d.depth_dB/10).astype(int)
    d['over3']=d.abs_dB>3
    return d

def rms(x):
    return np.sqrt(np.mean(abs(x)**2))

def numerical():
    with np.load(P/'compact.npz') as archive,np.load(OLD) as old:
        z=dict(archive)
        assert int(z['caps'].sum())==384 and z['length'].min()>0
        assert z['length'].shape==(1152,)
        np.testing.assert_allclose(z['all_direct'],old['direct'],atol=1.e-11,rtol=2.e-10)
        np.testing.assert_allclose(z['all_direct_root'],-old['dense_interior'][:,:,30:],atol=1.e-9,rtol=2.e-10)
        np.testing.assert_allclose(z['all_direct_E'],old['dense_interior'][:,:,:30],atol=1.e-9,rtol=2.e-10)
        assert rel(z['all_energy'],old['dense_energy'])<1.e-10
        np.testing.assert_allclose(z['all_direct'],old['amp'][:,:18].reshape(5,108),rtol=2.e-10,atol=1.e-10)
        assert np.isfinite(z['assembly']).all()
    direct=[];tests=[];stats=[];diagnostics=[]
    times=[['assembly',*z['assembly']]]
    for tag in TAGS:
        def get(k):return z[tag+'_'+k]
        assert get('direct').shape==(5,108) and get('reduced').shape==(8,108)
        assert get('direct_root').shape==(5,4,6,108)
        assert get('direct_E').shape==(5,4,30,108)
        assert max(get('current'))<1.e-10 and max(get('stationarity'))<1.e-10
        assert max(get('sv')[0],get('reciprocity'),get('fold'))<1.e-10
        assert rel(get('reduced'),get('check'))<1.e-10
        if tag=='caps':assert max(get('hard'))<1.e-10
        elif tag=='all':assert rel(get('reduced')[7],get('reduced')[2])<1.e-11
        for stage in ['direct','sector']:
            times.append([tag+'_'+stage,*get(stage+'_time')])
        for i,label in enumerate(LABELS):
            x=get('direct')[i]
            y=get('reduced')[i]
            E=get('direct_E')[i];F=get('reduced_E')[i]
            t=compare(tag,label,x,y)
            assert t.abs_dB.max()<1.e-7
            direct.append(t)
            u=get('energy')[i]
            v=get('energy2')[i]
            n=12 if i==4 else 24
            r=rel(get('reduced_root')[i],get('direct_root')[i])
            assert max(rel(x,y),r,rel(F,E))<1.e-9
            if i>0:assert rel(v,u)<1.e-9
            else:assert max(v.max(),u.max())<1.e-15
            stats.append(dict(system=tag,method=label,weight=W[i],fit_sites=0 if i==0 else n//3*4,
                current=get('current')[i],field=rel(y,x),root=r,body=rel(F[:,:24],E[:,:24]),
                held=rel(F[:,24:],E[:,24:]),surface_energy_absolute=norm(v-u),
                surface_energy_relative=rel(v,u) if i else 0.,
                rms_fit=rms(F[:,:24]),rms_held=rms(F[:,24:]),rms_surface=np.sqrt(v.mean()/1152),
                end_equations=get('hard')[i],peak_abs_dB=t.abs_dB.max()))
        diagnostics.append(dict(system=tag,qr_svd=get('sv')[0],cond_tall=get('sv')[1],
            field_assembly=float(get('reciprocity')),probe_assembly=float(get('fold')),
            equation_replay=get('stationarity')[0],stationarity=get('stationarity')[1]))
        ref=get('direct')[2]
        trials=[('no_factor_two',get('reduced')[5]),('reverse_forcing',get('reduced')[6]),
                ('same_sector',get('same')),('hermitian',get('bad'))]
        if tag=='caps':
            trials.extend([('omit_fixed',get('reduced')[7]),('relax_caps',z['all_reduced'][2])])
        for name,t in trials:
            row=compare(tag,name,ref,t)
            assert row.abs_dB.max()>3
            tests.append(row)
    d=pd.concat(direct+tests,ignore_index=True)
    out={'levels.csv.gz':d,'diagnostics.csv':pd.DataFrame(diagnostics),
         'audit.csv':pd.DataFrame(stats),
         'cost.csv':pd.DataFrame(times,columns=['stage','cpu_s','elapsed_s','cumulative_MiB'])}
    for file,cols in [('summary',[]),('cuts',['el_deg','pol']),('depth',['bin_dB'])]:
        out[file+'.csv']=d.groupby(['system','test']+cols,sort=False).agg(
            n=('over3','size'),over3=('over3','sum'),max_dB=('abs_dB','max'),
            median_dB=('abs_dB','median'),max_relative=('relative','max')).reset_index()
    return out

def stress(make):
    # Finite-precision breakdown varies with LAPACK and CPU. Verify the trend
    # on this host independently, without requiring the same unstable bits.
    path=P/'stress.csv'
    fresh=example()
    if make:fresh.to_csv(path,index=False)
    saved=pd.read_csv(path)
    np.testing.assert_array_equal(fresh.target,saved.target)
    for a in [fresh,saved]:
        assert len(a)==8 and np.all(a.tall<11.)
        assert a.qr_svd.max()<1.e-11
        b=a[a.target<=5.11e6]
        assert b[['field','fit','held','current','gradient']].to_numpy().max()<1.e-6
        assert a.iloc[-1].current>1.e-5 and a.iloc[-1].residual<1.e-10
        row=a.loc[a.target==5.11e6].iloc[0]
        assert row.gram>100*row.current
    return saved

def main(make):
    tables=numerical()
    for name,tab in tables.items():
        f=P/name
        if make:
            tab.to_csv(f,index=False,compression={'method':'gzip','mtime':1} if name.endswith('.gz') else None)
        pd.testing.assert_frame_equal(pd.read_csv(f),tab,rtol=1.e-10,atol=1.e-12,check_dtype=False)
    s=stress(make)
    if make:
        from plots import draw
        draw(P,tables['levels.csv.gz'],s)
    print('Verified 10 physical QR comparisons and 10 perturbations over',len(tables['levels.csv.gz']),
          'levels, the archived compact control and eight conditioning trials.')

if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in ([],['generate'])
    main(len(sys.argv)==2)
