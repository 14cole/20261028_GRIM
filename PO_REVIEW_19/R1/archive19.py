"""Check full meshes, collective root coordinates and the compact direct control."""
from surface19 import *
from fields import tile,db,rows,table,save
import pandas as pd
R18=ROOT/'PO_REVIEW_18'
sys.path.insert(0,str(R18/'R2'))
import geometry18
from scipy.linalg import norm
KEY=['az_deg','el_deg','pol']
CHOICES={0:'plain',1:'weak',2:'W1',3:'strong',4:'half'}
def old(case,fine=False):
    if case=='C':p=R18/'R2'/('S24.npz' if fine else 'center.npz')
    else:p=ROOT/'PO_REVIEW_15/R5'/('fine.npz' if fine else 'standard.npz')
    z=dict(np.load(p))
    assert z['case']==case and z['panels']==(89952 if fine else 87840)
    assert z['unknowns']==(179808 if fine else 175584) and z['root_edges']==264
    assert z['MHz']==10000 and z['nfit']==48
    np.testing.assert_array_equal(z['variants'],connected.VARIANTS)
    np.testing.assert_array_equal(z['rule'],RULE)
    return z

def compact():
    from compact19 import small
    v=small('A')
    z=dict(np.load(HERE/'compact.npz'))
    assert z['unknowns']==2240 and z['panels']==1216 and z['compact'] and z['root_edges']==32
    assert z['dense_edges']==2240 and z['dense_panels']==1216
    np.testing.assert_array_equal(z['root_ids'],physical(v)[2])
    results=[]
    for i,key in CHOICES.items():
        u=z['amp'][i,:18].ravel()
        v=z['direct'][i]
        a=z['roots'][i]
        b=-z['dense_interior'][i,:,-8:]
        np.testing.assert_allclose(u,v,rtol=1.e-8,atol=1.e-11)
        np.testing.assert_allclose(a,b,rtol=1.e-8,atol=1.e-11)
        np.testing.assert_allclose(z['surface'][i].ravel()**2*2240,z['dense_energy'][i],rtol=1.e-7,atol=1.e-12)
        results.append(dict(method=key,amp_rel=whole.relative(u,v),max_dB=np.max(abs(db(u)-db(v))),
            flux_rel=whole.relative(a,b),cpu=z['full_cost'][0],wall=z['full_cost'][1],peak_MiB=z['full_cost'][2]))
    return pd.DataFrame(results)

def roots(v,ids):
    # Flux signs use the physical fin side. Sum contiguous elements on
    # each long side into eight shared arcs plus both short end traces.
    a,j=v[2:4]
    width=v[-1]['M']//96
    n=v[-1]['n']
    F=v[-1]['fin_panels_per_arm']
    u,k=np.where(np.isin(abs(j[:F]),ids+1))
    idx=np.argsort(abs(j[u,k]))
    u,k=u[idx],k[idx]
    np.testing.assert_array_equal(j[u,k],ids+1)
    xy=a[u[:,None],np.asarray([[0,3],[1,2],[0,1],[3,2]])[k]]
    mid=xy.mean(1)
    z=mid[:,2]
    a=np.rad2deg(np.arctan2(mid[:,1],mid[:,0]))-12.
    short=np.isclose(xy[:,0,2],xy[:,1,2])
    assert n%8==0 and short.sum()==2*width
    np.testing.assert_allclose(abs(a[~short]),1.875,atol=1.e-10)
    np.testing.assert_allclose(abs(z[short]-.127),.0762,atol=1.e-10)
    bins=np.where(short,16+(z>.127),8*(a>0)+np.floor((z-.0508)/.1524*8)).astype(int)
    np.testing.assert_array_equal(np.bincount(bins),np.r_[np.full(16,n//8),width,width])
    return np.eye(18)[bins].T,xy

def trace(z,u):
    return np.einsum('ij,bajk->baik',u,z['roots']).reshape(5,72,108)

def dimensions(case,v):
    w,i,a,j,t,meta=v
    assert w.shape==(192,887,4,3)
    assert meta['unknowns']==351168 and meta['panels']==175680
    assert len(t)==202 and len(np.unique(t%1773))==81
    x,y,z=w[0,:,3].T
    r=np.hypot(x,y)
    expected=geometry18.radius(z)
    np.testing.assert_allclose(r[z>0],expected[z>0],atol=2.e-15,rtol=1.e-13)
    np.testing.assert_allclose(z[-1],2.4384)
    # Check all forward meridian positions against the old profile.
    old=(model.vehicle('standard') if case=='A' else geometry18.drawing('standard'))[0]
    prev=old[0,:,3,2]
    np.testing.assert_allclose(z[z>.254],prev[prev>.254],atol=2.e-15,rtol=0)
    tip=geometry18.row_basis()
    local=a[2*(N+2)*S:meta['fin_panels_per_arm']]@tip.T
    limits,offset,thickness,span=(
        ((.0508/3,.2794/3),0.,.005,.0762) if case=='A' else ((.0254,.127),-.0127/3,.0045,.254/3))
    np.testing.assert_allclose(local[:,:,0],.1016*5/6*np.cos(np.pi/96)+span,atol=1.e-13,rtol=0)
    np.testing.assert_allclose(np.unique(local[:,:,2]),np.linspace(*limits,N+1),atol=1.e-13,rtol=0)
    np.testing.assert_allclose(np.unique(local[:,:,1].round(10)),offset+np.linspace(-.5,.5,3)*thickness,atol=1.e-10,rtol=0)
    # Work in the local frame in SI units, including both strips on
    # the thin faces from the tip to the exact hull meridians.
    z0=np.linspace(.0508,.2032,N+1)
    radius=geometry18.radius(z0)
    angles=np.deg2rad([-1.875,0.,1.875])[:,None]
    base=np.stack([np.cos(angles)*radius,np.sin(angles)*radius,np.tile(z0,(3,1))],axis=-1)
    end=np.empty_like(base)
    end[:,:,0]=.1016*5/6*np.cos(np.pi/96)+span
    end[:,:,1]=offset+np.array([-.5,0.,.5])[:,None]*thickness
    end[:,:,2]=np.linspace(*limits,N+1)
    lam=np.linspace(0.,1.,S+1)[:,None,None,None]
    cells=(1.-lam)*base+lam*end
    groups=[cells[:,0],cells[:,2],cells[:,:,0],cells[:,:,-1],cells[-1]]
    direct=[]
    for grid in groups:
        for i in range(len(grid)-1):
            for j in range(len(grid[0])-1):
                direct.append([grid[i,j],grid[i+1,j],grid[i+1,j+1],grid[i,j+1]])
    error=abs(a[:len(direct)]@tip.T-np.array(direct)).max()
    assert len(direct)==meta['fin_panels_per_arm'] and error<2.e-15
    return error

def archive(case):
    z=dict(np.load(HERE/f'{case}.npz'))
    v=draw(case)
    geom_error=dimensions(case,v)
    np.testing.assert_array_equal(z['grid'],[192,887,40,16,2])
    assert z['case']==case and z['MHz']==10000 and z['nfit']==48
    np.testing.assert_array_equal(z['rule'],RULE)
    np.testing.assert_array_equal(z['variants'],connected.VARIANTS)
    np.testing.assert_array_equal(z['az'],np.arange(0,360,5))
    np.testing.assert_array_equal(z['el'],[-60,0,60])
    for key in ['unknowns','panels','span_cells','root_edges']:assert z[key]==v[-1][key]
    assert z['amp'].shape==(5,72,3,2) and z['roots'].shape==(5,4,84,108)
    np.testing.assert_array_equal(z['amp'],np.tile(z['amp'][:,:18],(1,4,1,1)))
    for key in ['amp','bare','roots','current','surface','held','inner','fin','left_E','diag','fitdiag']:
        assert np.isfinite(z[key]).all(),key
    q,_,ids,_,stats=physical(v)
    np.testing.assert_array_equal(ids,z['root_ids'])
    loc=np.vstack([interior.locations('standard')[0],interior.midpoints(v)])
    np.testing.assert_allclose(z['loc'],loc,rtol=0,atol=1.e-14)
    sites=geometry18.clearances(q,loc)
    sites['case']=case
    stats.update(case=case,fin_coord_error_m=geom_error,min_gap_mm=sites.clearance_lower_mm.min(),**{
        k:int(v[-1][k]) for k in ['unknowns','M','intervals','n','span_cells']})
    assert z['left_E'].shape==(2,4,255,108)
    for i,j in enumerate((0,2)):
        for name,(p,r) in dict(inner=(0,144),held=(144,237),fin=(237,255),near=(237,246),far=(246,255)).items():
            rms=np.sqrt(np.mean(abs(z['left_E'][i,:,p:r])**2,axis=(0,1)))
            np.testing.assert_allclose(z[name][j].ravel(),rms,rtol=5.e-12,atol=1.e-14)
    assert np.all(z['surface'][0]==0.)
    assert np.all(np.diff(z['surface'][:4],axis=0)>=-1.e-10)
    assert np.all(np.diff(z['inner'][:4],axis=0)<=1.e-9)
    obj=z['surface']**2*z['unknowns']
    for i,w in [(1,.1),(2,1.),(3,10.)]:
        assert np.all(obj[i]<=12*z['nfit']*w*w*(z['inner'][0]**2-z['inner'][i]**2)+1.e-6)
    for k in ['diag','fitdiag']:assert z[k][:,1].max()<1.e-7
    assert z['herm']<2.e-10 and z['reciprocal']<2.e-10 and z['trace']<1.e-6
    assert z['asym']<1.e-7 and z['root_replay']<1.e-8
    assert z['dyadic']<1.e-6 and z['fin_dyadic']<1.e-8
    np.testing.assert_array_equal(np.sort(z['ranks'][:,0]),np.arange(192))
    assert z['ranks'][:,2].max()<2.e-8
    assert z['disk']<11.8e9 and z['return_disk']<11.8e9
    return z,stats,sites,v

def costs(case,grid,z):
    b=z['build'];s=z['solve_cost'] if 'solve_cost' in z else z['steps'][-1]
    w=z['wall_build']
    stage=z['steps'][6]-z['steps'][5]
    assert (stage>=0).all()
    return dict(case=case,grid=grid,panels=int(z['panels']),fluxes=int(z['unknowns']),
        build_cpu_s=b[0],solve_cpu_s=s[0],cpu_s=b[0]+s[0],wall_s=b[1]+s[1],
        closure_cpu_s=stage[0],closure_elapsed_s=stage[1],closure_peak_gain_MiB=stage[2],
        wallbuild_cpu_s=w[0],wallbuild_elapsed_s=w[1],peak_MiB=max(b[2],s[2]),
        assembly_disk_GB=float(z['disk'])/1.e9,
        peak_disk_GB=max(float(z['disk']),float(z.get('return_disk',0)))/1.e9,
        max_condition=z['diag'][:,0].max(),max_residual=z['diag'][:,1].max(),
        fit_condition=z['fitdiag'][:,0].max(),fit_residual=z['fitdiag'][:,1].max(),
        max_cross_width=z['ranks'][:,1].max(),cross_rel=z['ranks'][:,2].max(),
        reciprocal_m=float(z['reciprocal']),zero_trace=float(z['trace']),root_rel=float(z['root_replay']),
        dipole_rel=float(z['dyadic']),fin_rel=float(z['fin_dyadic']))

def load():
    data={};proj={};cost=[];checks=[];sites=[];rank=[];lines={}
    for c in ('A','C'):
        z,stats,s,v=archive(c)
        checks.append(stats);sites.append(s)
        rank.append(pd.DataFrame(z['ranks'],columns=['mode','width','relative']).assign(case=c))
        data[c]={};proj[c]={}
        for name,x in [('F871',old(c)),('S24',old(c,True)),('Q192',z)]:
            prior_grid='standard' if name=='F871' else 'fine'
            historic=model.vehicle if c=='A' else geometry18.drawing
            m=v if name=='Q192' else historic(prior_grid)
            np.testing.assert_allclose(x['loc'],z['loc'],atol=1.e-14,rtol=0)
            assert m[-1]['unknowns']==x['unknowns']
            data[c][name]=x
            op,points=roots(m,x['root_ids'])
            if c=='A':lines[name]=points
            else:np.testing.assert_allclose(points,lines[name],atol=1.e-14,rtol=0)
            proj[c][name]=trace(x,op)
            cost.append(costs(c,name,x))
    for name in data['A']:
        np.testing.assert_allclose(data['A'][name]['bare'],data['C'][name]['bare'],rtol=1.e-10,atol=1.e-12)
    return data,proj,{'timing.csv':pd.DataFrame(cost),'geometry.csv':pd.DataFrame(checks),
        'sites.csv':pd.concat(sites,ignore_index=True),'rank.csv':pd.concat(rank,ignore_index=True),
        'compact.csv':compact(),'sample.csv':samples()}

def samples():
    import sample19
    z=dict(np.load(HERE/'sample.npz'))
    np.testing.assert_array_equal(z['selected'],sample19.selected()[1])
    np.testing.assert_array_equal(z['modes'],[0,1,-1,17,-17,52,-52,95,-95,96])
    assert z['error'].shape==z['size'].shape==(10,12)
    assert np.all(z['size']>0.)
    ratio=np.linalg.norm(z['error'])/np.linalg.norm(z['size'])
    np.testing.assert_allclose(z['ratio'],ratio,atol=1.e-17)
    assert ratio<1.e-8
    return pd.DataFrame(dict(mode=np.repeat(z['modes'],12),flux_id=np.tile(z['selected'],10),
        root=np.tile(np.arange(12)<8,10),error=z['error'].ravel(),scale=z['size'].ravel(),
        relative=(z['error']/z['size']).ravel(),aggregate=ratio,cpu_s=z['cost'][0],
        elapsed_s=z['cost'][1],peak_MiB=z['cost'][2]))
