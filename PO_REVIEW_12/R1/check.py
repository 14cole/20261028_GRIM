"""Offline validation against direct dense physical solves and two archived cyclic grids."""
import sys
import numpy as np
import pandas as pd
from geometry import HERE,audit,inspect_grid

OLD=HERE.parents[1]/'PO_REVIEW_9'/'R5'
CASES={'compact':HERE/'oracle.npz','replay20':OLD/'full_10_c.npz','replay32':OLD/'full_10_dense.npz'}
def db(a):
    return 10*np.log10(4*np.pi*abs(a)**2)
def rel(a,b):
    return np.linalg.norm(a-b)/np.linalg.norm(b)

def components(z):
    return dict(total=z['amp'],bare=z['bare'],increment=z['amp']-z['bare'])

def level(test,term,x,y,spread):
    a,e,p=np.meshgrid(np.arange(0,360,5),[-60,0,60],['VV','HH'],indexing='ij')
    d=pd.DataFrame(dict(test=test,term=term,GHz=10,az_deg=a.ravel(),el_deg=e.ravel(),pol=p.ravel()))
    assert a.shape==x.shape==y.shape==(72,3,2)
    ref=db(x)
    assert np.all(np.isfinite(y)) and np.all(abs(y)>0)
    d['ref_dBsm']=ref.ravel()
    d['stream_dBsm']=db(y).ravel()
    d['delta_dB']=d.stream_dBsm-d.ref_dBsm
    d['delta_deg']=np.angle(y/x,deg=True).ravel()
    d['absolute_m']=abs(y-x).ravel()
    d['depth_dB']=(ref.max(axis=0)-ref).ravel()
    d['depth_bin']=10*(d.depth_dB//10)
    d['prior_range_dB']=spread.ravel() if test!='compact' else np.nan
    assert abs(d.delta_dB).max()<1.e-5 and rel(y,x)<1.e-7
    return d

def roots(a,b):
    np.testing.assert_array_equal(a['root_ids'],b['root_ids'])
    physical=a['root_physical']
    assert physical.shape==(4,6,432)
    np.testing.assert_allclose(a['roots'],np.fft.fft(physical,axis=0),atol=1.e-10,rtol=1.e-10)
    x=np.fft.ifft(b['roots'],axis=0)
    observed=np.concatenate([np.roll(x,j,axis=0) for j in range(4)],axis=2)
    assert rel(b['roots'],a['roots'][:,:,:108])<1.e-8
    assert rel(observed,physical)<1.e-8
    aidx,el,pol=np.meshgrid(np.arange(0,360,5),[-60,0,60],['VV','HH'],indexing='ij')
    d=pd.DataFrame(dict(az_deg=aidx.ravel(),el_deg=el.ravel(),pol=pol.ravel()))
    d['relative_l2']=np.linalg.norm((physical-observed).reshape(24,-1),axis=0)/np.linalg.norm(physical.reshape(24,-1),axis=0)
    d['relative_l2_all']=rel(observed,physical)
    d['max_abs_coefficient']=abs(physical-observed).max(axis=(0,1))
    r=np.concatenate([np.roll(physical[:,:,:108],j,axis=0) for j in range(4)],axis=2)
    assert rel(r,physical)<1.e-8
    d['oracle_rotation_relative_l2']=rel(r,physical)
    return d

def chart(t,case):
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(6,3,figsize=(15,12),sharex=True,layout='constrained')
    terms=['total','bare','increment']
    for i,pol in enumerate(['VV','HH']):
        for j,el in enumerate([-60,0,60]):
            a,b,c=axes[3*i:3*i+3,j]
            a.set_title(f'{case}     10 GHz     {pol}     {el:+d}° elevation')
            for col,term in enumerate(terms):
                s=t[(t.pol==pol)&(t.el_deg==el)&(t.term==term)]
                x=s.az_deg
                a.plot(x,s.ref_dBsm,c='C'+str(col),lw=1.7,label=term)
                a.plot(x,s.stream_dBsm,c='C'+str(col),ls='none',marker='o',mfc='none',ms=4,markevery=3)
                b.plot(x,s.delta_dB,c='C'+str(col),lw=1.2)
                c.plot(x,s.delta_deg,c='C'+str(col),lw=1.2)
            for k,title in zip((a,b,c),('Level (dBsm)','Signed difference (dB)','Phase difference (deg)')):
                if j==0:k.set_ylabel(title)
                k.set_xticks(np.arange(0,360,60));k.set_xlim(0,355);k.grid(alpha=.2)
                if k!=a:k.ticklabel_format(axis='y',style='sci',scilimits=(0,0))
            if i==1:c.set_xlabel('Azimuth (deg)')
    from matplotlib.lines import Line2D
    handles=axes[0,0].get_legend_handles_labels()[0]
    handles.extend([Line2D([],[],color='k',label='Reference'),
                    Line2D([],[],color='k',marker='o',mfc='none',ls='none',label='Streamed')])
    fig.legend(handles=handles,loc='outside upper center',ncol=5,frameon=False)
    fig.savefig(HERE/(case+'.png'),dpi=125)
    plt.close(fig)

def save(name,d,draw):
    if draw:d.to_csv(HERE/name,index=False)
    pd.testing.assert_frame_equal(d,pd.read_csv(HERE/name),check_dtype=False,atol=1.e-14,rtol=2.e-10)

def summary(t,cols):
    return t.groupby(cols).agg(samples=('delta_dB','size'),over3=('delta_dB',lambda x:(abs(x)>3).sum()),
        max_dB=('delta_dB',lambda x:abs(x).max()),max_phase_deg=('delta_deg',lambda x:abs(x).max()),
        max_m=('absolute_m','max'),prior_over_half=('prior_range_dB',lambda x:(x>.5).sum())).reset_index()

def run(draw):
    previous=[]
    for name in ('c','d','q','az','dense'):
        with np.load(OLD/f'full_10_{name}.npz') as ref:previous.append(components(ref))
    spreads={k:np.ptp(np.stack([db(z[k]) for z in previous]),axis=0) for k in previous[0]}
    data=[];shapes=[];cost=[];ranks=[]
    for test,src in CASES.items():
        with np.load(src) as a,np.load(HERE/(test+'.npz')) as b:
            g=audit(b)
            assert not b['exact'] and b['target_n']==b['root_count']
            for k in ['az','el','rule','drive_order','GHz','panels','unknowns']:
                np.testing.assert_array_equal(a[k],b[k])
            np.testing.assert_array_equal(b['rule'],[2,4,6])
            assert b['GHz']==10 and b['drive_order']==4
            shapes.append(dict(case=test,**g))
            assert a['diag'][:,1].max()<1.e-7 and np.max(a['symmetry'])<1.e-7
            if test=='compact':
                save('roots.csv',roots(a,b),draw)
                assert np.all(b['ranks'][:,1]==31) and np.all(b['ranks'][:,2]==0)
            else:
                for k in ['intervals','n','span_cells','root_edges','M']:
                    np.testing.assert_array_equal(a[k],b[k])
                np.testing.assert_allclose(a['sector'],b['sector'],rtol=1.e-7,atol=1.e-9)
            for m,r,err in b['ranks']:
                ranks.append(dict(test=test,m=int(m),retained=int(r),probe_error=err))
            x,y=components(a),components(b)
            t=pd.concat([level(test,k,x[k],y[k],spreads[k]) for k in x],ignore_index=True)
            data.append(t)
            cost.append(dict(test=test,ref_cpu_s=float(a['cpu_s']),cpu_s=float(b['cpu_s']),
                ref_wall_s=float(a['wall_s']),wall_s=float(b['wall_s']),
                ref_peak_MiB=float(a['peak_MiB']),peak_MiB=float(b['peak_MiB']),
                scratch_bytes=int(b['disk_bytes']),ref_rel_residual=np.max(a['diag'][:,1]),
                rel_residual=np.max(b['diag'][:,1]),symmetry=max(b['symmetry']),max_condition=max(b['diag'][:,0]),
                min_rank=min(b['ranks'][:,1]),max_rank=max(b['ranks'][:,1]),max_probe_error=max(b['ranks'][:,2]),
                relative_total=rel(y['total'],x['total']),relative_bare=rel(y['bare'],x['bare']),
                relative_increment=rel(y['increment'],x['increment'])))
            if draw:chart(t,test)
    for target in (40,48,56):
        shapes.append(dict(case=f'geometry{target}',**inspect_grid(32,16,target)[1]))
    t=pd.concat(data,ignore_index=True)
    assert len(t)==3*3*432
    for name,d in [('levels.csv.gz',t),('depth.csv',summary(t,['test','term','depth_bin'])),
        ('summary.csv',summary(t,['test','term'])),('cuts.csv',summary(t,['test','term','el_deg','pol'])),
        ('cost.csv',pd.DataFrame(cost)),('geometry.csv',pd.DataFrame(shapes)),('ranks.csv',pd.DataFrame(ranks))]:
        save(name,d,draw)
    print('Verified six geometries, all compact physical root fluxes, 288 coupling blocks and 3,888 signed levels.')
if __name__=='__main__':run('generate' in sys.argv[1:])
