"""Recover the actual interconnection, check half-slope vertices and load controls."""
from half import *
import pandas as pd
sys.path.insert(0,str(R15/'R3'))
import hull as cylinder
from fields import db,tile,rows,save
GRIDS=('F871','S24')
KEY=['az_deg','el_deg','pol']
OLD={'A':{'F871':ROOT/'PO_REVIEW_12/R2/n56.npz','S24':ROOT/'PO_REVIEW_12/R7/span24.npz'},
     'B':{k:ROOT/'PO_REVIEW_13/R5'/f'{k}.npz' for k in GRIDS}}

class Archive:
    """Route the Round 15 verifier to the new archive with its descriptive filename."""
    def __init__(self,tag):self.tag=tag
    def __truediv__(self,filename):
        assert filename==RUNS[self.tag]+'.npz'
        return HERE/(self.tag+'.npz')

def lines(m,ids):
    n=m[-1]['root_edges']//4
    p,j=m[2][-n:],m[3][-n:]
    row,col=np.nonzero(j)
    assert len(row)==n and np.all(j[row,col]<0)
    order=np.argsort(abs(j[row,col]))
    np.testing.assert_array_equal(abs(j[row,col])[order]-1,ids)
    endpoints=np.array([[0,3],[1,2],[0,1],[3,2]])[col]
    h=p[row[:,None],endpoints][order]
    return np.stack([mesh.rotate(h,j) for j in range(4)])

def geometry(tag,z):
    case,grid=tag.split('_');key=RUNS[tag]
    span=int(z['span_cells'])
    compact=grid=='compact'
    old=model.vehicle(key)
    end=cylinder.make(case,2 if compact else 32,span,2 if compact else 56,compact)
    with half_slope():
        m=model.vehicle(key)
        target=model.geometry.physical if case=='A' else model.drawing.physical
        _,_,ids,_,stats=target(m)
    np.testing.assert_array_equal(z['root_ids'],ids)
    np.testing.assert_array_equal(z['meridian'],m[0][0,:,[0,3]])
    np.testing.assert_array_equal(z['arm'],m[2])
    assert z['tag']==tag and z['case']==case and z['rim']==RIM
    assert z['intervals']==(6 if compact else 871)
    assert stats['physical_edges']==z['unknowns'] and stats['physical_panels']==z['panels']
    assert stats['trace_edges']==z['root_edges'] and stats['euler']==2
    assert stats['holes']==4*m[-1]['n']
    for i in (1,3,4):
        np.testing.assert_array_equal(m[i],old[i])
        np.testing.assert_array_equal(m[i],end[i])
    residual=max(abs(m[k]-(old[k]+end[k])/2).max() for k in (0,2))
    assert residual<2.e-15,residual
    edges={h:lines(q,ids) for h,q in zip(('taper','half','cylinder'),(old,m,end))}
    x=edges['half'];r=np.linalg.norm(x[...,:2],axis=-1)
    zroot=x[...,2]
    np.testing.assert_allclose(r,RIM+zroot/15,atol=1.e-15,rtol=0)
    np.testing.assert_allclose([zroot.min(),zroot.max()],[.0508,.2032],atol=1.e-15,rtol=0)
    tip=m[2][m[-1]['fin_panels_per_arm']-m[-1]['n']:m[-1]['fin_panels_per_arm']]
    tip=tip@model.drawing.rotation(-12 if case=='A' else -19)
    radius=(RIM+R)/2*np.cos(np.pi/96)+(.0762 if case=='A' else .022*R/.024)
    np.testing.assert_allclose(tip[:,:,0],radius,atol=1.e-15,rtol=0)
    h=2*int(z['intervals'])-1
    assert z['disk']==16*(49*h*h+96*int(abs(m[3]).max())*h)
    data=dict(tag=tag,**stats,span=span,meridian=int(z['intervals']),max_step_mm=float(z['max_step_mm']),
              midpoint_max_m=residual,root_max_mm=r.max()*1000,root_min_mm=r.min()*1000,tip_radius_mm=1000*radius)
    return data,edges

def compact(case):
    tag=case+'_compact'
    with drawing_frame(tag):
        with half_slope():
            z=fields.archive(Archive(tag),'compact')
        a,_=geometry(tag,z)
    assert z['dense_edges']==1152 and z['dense_panels']==624
    d=z['direct'];t=z['dense_interior']
    assert t.shape==(5,4,36,108)
    rel=model.whole.relative
    errors=dict(amp=rel(z['amp'][:,:18].reshape(d.shape),d),
                roots=rel(z['roots'],-t[:,:,-6:]),
                energy=rel(z['surface'].reshape(5,-1)**2*1152,z['dense_energy']))
    for k,s in [('inner',slice(0,24)),('held',slice(24,30))]:
        errors[k]=rel(z[k].reshape(5,-1),np.sqrt(np.mean(abs(t[:,:,s])**2,axis=(1,2))))
    assert max(errors.values())<2.e-7
    return dict(**a,**errors)

def read(tag,geo,checks,cost):
    case,grid=tag.split('_')
    key=RUNS[tag]
    t=[]
    old=np.load(HERE/'B_plain.npz') if tag=='B_F871' else None
    with half_slope():
        z=fields.audit(Archive(tag),key,t,cost,old)
    stats,edges=geometry(tag,z)
    geo.append(stats)
    original=db(z['amp'][0])
    for i,d in enumerate(t):
        d['run']=tag
        d['plain_dBsm']=original.ravel()
        d['depth_dB']=(original.max(0)-original).ravel()
        d['level_dBsm']=db(z['amp'][i]).ravel()
        d['delta_dB']=d.level_dBsm-d.plain_dBsm
        d['above3']=d.delta_dB.abs()>3
        d['field_rel']=abs(z['amp'][i]/z['amp'][0]-1).ravel()
        d['phase_deg']=np.angle(z['amp'][i]/z['amp'][0],deg=True).ravel()
        checks.append(d)
    row=cost[-1]
    row['run']=tag
    if old is not None:
        assert old['drive_order']==4 and old['GHz']==10.
        delta=abs(tile(z['bare'])-old['bare']).max()
        assert delta<2.e-10,delta
        row['bare_replay_m']=delta
        for k,i in [('cpu_s',0),('wall_s',1)]:row['plain_'+k]+=z['build'][i]
        row['plain_MiB']=max(row['plain_MiB'],z['build'][2])
    assert z['extra_diag'][:,1].max()<1.e-7
    np.testing.assert_allclose(z['fin']**2,(z['near']**2+z['far']**2)/2,rtol=2.e-12)
    assert grid==('F871' if z['span_cells']==16 else 'S24')
    assert z['rule'].tolist()==[2,4,6] and z['MHz']==10000.
    for k in ('extra_amp','extra_inner','extra_held','extra_near','extra_far','extra_roots'):
        assert np.isfinite(z[k]).all()
    def entry(amp,roots,bare,surface):
        assert amp.shape==(72,3,2) and roots.shape==(4,66,108)
        return dict(amp=amp,roots=roots,edges=edges[surface],
                    **({} if bare is None else dict(bare=bare,increment=amp-bare)))
    w=dict(half=entry(z['amp'][0],z['roots'][0],tile(z['bare']),'half'),
           fit=entry(z['amp'][2],z['roots'][2],None,'half'))
    for h,p in [('taper',OLD[case][grid]),('cylinder',R15/'R3'/f'{tag}.npz')]:
        other=np.load(p)
        np.testing.assert_array_equal(z['root_ids'],other['root_ids'])
        np.testing.assert_array_equal(z['rule'],other['rule'])
        assert other['GHz']==10 and other['drive_order']==4
        w[h]=entry(other['amp'],np.fft.ifft(other['roots'],axis=0),other['bare'],h)
    return w,z

def audit():
    compact_rows=[compact(c) for c in 'AB']
    models={};raw={};geo=[];checks=[];cost=[]
    for c in 'AB':
        for g in GRIDS:
            models[c,g],raw[c,g]=read(c+'_'+g,geo,checks,cost)
        a,b=[raw[c,g] for g in GRIDS]
        np.testing.assert_allclose(a['loc'],b['loc'],atol=2.e-15,rtol=0.)
        for h in models[c,'F871']:
            np.testing.assert_array_equal(models[c,'F871'][h]['edges'],models[c,'S24'][h]['edges'])
    for g in GRIDS:
        for h in ('half','taper','cylinder'):
            np.testing.assert_allclose(models['A',g][h]['bare'],models['B',g][h]['bare'],rtol=0,atol=2.e-10)
    q=pd.concat(checks,ignore_index=True)
    residuals=q.groupby(['run','method'],sort=False).agg(fit=('inner','mean'),
        wall_check=('held','mean'),wall_max=('held','max'),fin_check=('fin','mean'),fin_max=('fin','max'),
        surface=('surface','mean'),root_mean=('root_change_rel','mean'),root_max=('root_change_rel','max'),
        held_worse=('held_worse','sum'),fin_worse=('fin_worse','sum'),above3=('above3','sum'),
        max_dB=('delta_dB',lambda y:abs(y).max())).reset_index()
    tables={'compact.csv':pd.DataFrame(compact_rows),'geometry.csv':pd.DataFrame(geo),
            'timing.csv':pd.DataFrame(cost),'tests.csv.gz':q,'residuals.csv':residuals}
    return models,raw,tables
