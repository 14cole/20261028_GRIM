"""Use only the independent whole-conductor solutions to select the screen."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import geometry as g
HERE=Path(__file__).resolve().parent


def level(field):
    assert np.isfinite(field).all() and np.all(abs(field)>0)
    return 10*np.log10(4*np.pi*abs(field)**2)


def rel(x,y):
    return np.linalg.norm(x-y)/np.linalg.norm(y)


def read(key,n,f,suffix=''):
    with np.load(HERE/f'ref_{key}_{n}_{f}{suffix}.npz') as m:
        np.testing.assert_array_equal(m['az'],g.AZ)
        np.testing.assert_array_equal(m['el'],g.EL)
        assert m['amp'].shape==(2,len(g.AZ),len(g.EL),2)
        return {k:m[k] for k in m.files}


def expected_volume(key,n):
    # Polygonal cylinder plus exposed radial extrusion, integrated along the
    # chord. The two root half-strips have opposite width gradients. The
    # diagonal contribution to swept face volume cancels over the full width.
    nf,theta,h,l,u,a,b=g.CASES[key]
    _,phi,nw=g.layout(key,n)
    body_area=(np.sin(np.diff(np.r_[phi,phi[0]+2*np.pi]))*g.R**2/2).sum()
    local=np.linspace(-g.ANGLE,g.ANGLE,nw+1)
    extra=g.R*(np.cos(g.ANGLE)-np.cos(local))+h*.001
    area=((extra[1:]+extra[:-1])*np.diff(g.R*np.sin(local))/2).sum()
    return body_area*.06 + nf*area*(u-l+b-a)*.0005


def frame(key,f,ref):
    a,e,p=np.meshgrid(g.AZ,g.EL,['VV','HH'],indexing='ij')
    return pd.DataFrame(dict(shape=key,GHz=f,az_deg=a.ravel(),el_deg=e.ravel(),pol=p.ravel(),
                ref_dBsm=ref.ravel(),depth_dB=(ref.max(axis=0)-ref).ravel()))


def plot(key,f,values,graded):
    # The five tests form the shaded interval, with the nominal EFIE included.
    fig,axs=plt.subplots(4,3,figsize=(13.6,8.2),sharex=True,layout='constrained',
            gridspec_kw={'height_ratios':[1.4,1,1.4,1]})
    az=g.AZ
    for col,e in enumerate(g.EL):
        for j,pol in enumerate(('VV','HH')):
            hi,lo=axs[2*j:2*j+2,col]
            if not j:hi.set_title(f'{key}   /   {f} GHz   /   {e:g}° elevation')
            x=values[:,:,col,j]
            low,high=x.min(axis=0),x.max(axis=0)
            nominal=x[0]
            hi.fill_between(az,low,high,color='#b7c8dc',alpha=.65,label='Six-solve range')
            hi.plot(az,nominal,color='#19314d',lw=1.9,label='EFIE n=4')
            lo.axhspan(-.5,.5,color='#e4ece7',label='±0.5 dB')
            lo.fill_between(az,low-nominal,high-nominal,color='#b7c8dc',alpha=.7)
            lo.axhline(0,color='#19314d',lw=.9)
            for curve,color,style,label in [(x[1],'#bc5426','--','CFIE n=4'),
                                             (x[2],'#287d74',':','EFIE n=3')]:
                hi.plot(az,curve,lw=1.4,color=color,ls=style,label=label)
                lo.plot(az,curve-nominal,lw=1.4,color=color,ls=style)
            bad=~graded[:,col,j]
            hi.scatter(az[bad],nominal[bad],marker='x',color='#151925',lw=1.2,s=15,
                       zorder=9,label='Range > 0.5 dB')
            if not col:
                hi.set_ylabel(pol+'   dBsm')
                lo.set_ylabel('Δ   dB')
            if j:lo.set_xlabel('Azimuth (degrees)')
            for ax in hi,lo:
                ax.set(xlim=(0,360),xticks=range(0,361,60))
                ax.spines[['top','right']].set_visible(False)
                ax.grid(alpha=.2)
    fig.legend(*axs[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=5,frameon=False)
    fig.savefig(HERE/f'{key}_{f}.png',dpi=130)
    plt.close(fig)


def controls():
    frames=[]
    for key in g.CASES:
        base=read(key,2,3)
        sfx='_fine' if key=='one' else '_dense'
        alt=read(key,2,3,sfx)
        np.testing.assert_array_equal(base['root_xyz'],alt['root_xyz'])
        for j,method in enumerate(['EFIE','CFIE']):
            # Ordinary n=2 is the baseline of the quadrature control.
            r,x=level(base['amp'][j]),level(alt['amp'][j])
            df=frame(key,3,r)
            df['method']=method
            df['variant']=sfx[1:]
            df['test_dBsm']=x.ravel()
            df['delta_dB']=df.test_dBsm-df.ref_dBsm
            df['field_relative_l2']=rel(alt['amp'][j],base['amp'][j])
            df['root_relative_l2']=rel(alt['root'][j],base['root'][j])
            if sfx=='_dense':
                assert max(df.delta_dB.abs())<1e-7 and max(df.root_relative_l2)<1e-9
            frames.append(df)
    df=pd.concat(frames,ignore_index=True)
    df.to_csv(HERE/'controls.csv',index=False)
    print('Controls',df.groupby(['shape','method'])[['delta_dB','field_relative_l2','root_relative_l2']].agg(lambda v:abs(v).max()))


def main():
    frames=[]
    costs=[]
    current=[]
    for key in g.CASES:
        nf=g.CASES[key][0]
        for f in (3,5):
            a=read(key,4,f)
            b=read(key,3,f)
            c=read(key,3,f,'_flip')
            extra=read(key,4,f,'_flip')
            vals=level(np.concatenate([m['amp'] for m in (a,b,c)],axis=0))
            nominal=vals[0]
            span=np.ptp(vals,axis=0)
            valid=span<=.5
            df=frame(key,f,nominal)
            df['range_dB']=span.ravel()
            df['screened']=valid.ravel()
            df['efie_range_dB']=np.ptp(vals[0::2],axis=0).ravel()
            df['max_abs_delta_dB']=abs(vals-nominal).max(axis=0).ravel()
            for suffix,v in zip(['c4','e3','c3','e3_flip','c3_flip'],vals[1:]):
                df[suffix+'_dBsm']=v.ravel()
                df[suffix+'_dB']=v.ravel()-nominal.ravel()
            # The extra reversed fine grid tests how much the six-solution
            # screen can miss. Its results never determine inclusion.
            np.testing.assert_array_equal(extra['root_xyz'],a['root_xyz'])
            test=level(extra['amp'])
            for suffix,v in zip(['e4_flip','c4_flip'],test):
                df[suffix+'_dBsm']=v.ravel()
                df[suffix+'_dB']=v.ravel()-nominal.ravel()
            df['range8_dB']=np.ptp(np.concatenate([vals,test]),axis=0).ravel()
            df['extra_over3']=(abs(test-nominal).max(axis=0)>3).ravel()
            # Validate rotational symmetry without pooling the repeated samples.
            if nf>1:
                for record in a,b,c,extra:
                    x=record['amp']
                    assert rel(np.roll(x,len(g.AZ)//nf,axis=1),x)<1e-9
            for n,data,alt in [(3,b,c),(4,a,extra)]:
                np.testing.assert_array_equal(data['root_xyz'],alt['root_xyz'])
                for j,pol in enumerate(('VV','HH')):
                    x,y=data['amp'][...,j]
                    p,q=data['root'][...,j]
                    current.append(dict(shape=key,GHz=f,n=n,pol=pol,root_edges=len(p),
                        cfie_vs_efie_relative_field=rel(y,x),cfie_vs_efie_relative_root=rel(q,p),
                        flip_efie_relative_field=rel(alt['amp'][0,...,j],x),
                        flip_efie_relative_root=rel(alt['root'][0,...,j],p),
                        cfie_vs_efie_relative_total_flux=rel(q.sum(axis=0),p.sum(axis=0))))
            frames.append(df)
            plot(key,f,vals,valid)
    df=pd.concat(frames,ignore_index=True)
    df['depth_from_dB']=10*(df.depth_dB//10)
    df['over3']=df.max_abs_delta_dB>3
    df['span_over3']=df.range_dB>3
    df['efie_only']=df.efie_range_dB<=.5
    df['screened8']=df.range8_dB<=.5
    df.to_csv(HERE/'levels.csv',index=False)
    pd.DataFrame(current).to_csv(HERE/'root_current.csv',index=False)
    for file,keys in [('summary',['shape','GHz','pol']),('depth',['shape','GHz','pol','depth_from_dB'])]:
        table=df.groupby(keys).agg(samples=('range_dB','size'),screened=('screened','sum'),
                     efie_only=('efie_only','sum'),screened8=('screened8','sum'),extra_over3=('extra_over3','sum'),over3=('over3','sum'),span_over3=('span_over3','sum'),
                     median_range_dB=('range_dB','median'),max_range_dB=('range_dB','max'),
                     max_abs_delta_dB=('max_abs_delta_dB','max')).reset_index()
        table.to_csv(HERE/(file+'.csv'),index=False)
        print(table.groupby(['shape','GHz'] if file=='summary' else 'depth_from_dB')[
                    ['samples','screened','efie_only','over3','span_over3']].sum())
    for path in sorted(HERE.glob('ref_*.npz')):
        with np.load(path) as m:
            diag=m['diag']
            key=path.stem.split('_')[1]
            expected=expected_volume(key,int(m['n']))
            volume_rel=abs(float(m['volume_m3'])/expected-1.)
            assert volume_rel<1e-10
            costs.append(dict(run=path.stem,volume_rel=volume_rel,**{k:m[k].item() for k in m.files if not m[k].ndim},
                        root_edges=len(m['root_xyz']),formation_cpu_s=diag[0,2],
                        cond_efie=1/diag[0,4],cond_cfie=1/diag[1,4],
                        max_cross_asym_efie_m=diag[0,6],max_cross_asym_cfie_m=diag[1,6]))
    pd.DataFrame(costs).to_csv(HERE/'costs.csv',index=False)
    controls()


if __name__=='__main__':main()
