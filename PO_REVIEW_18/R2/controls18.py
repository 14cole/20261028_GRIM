"""Verify the new geometry, physical traces, archived currents and observations."""
from solve18 import *
from geometry18 import inspect as review_grid,drawing
import fields
from fields import rows,db,tile,save
import pandas as pd

TAGS=['low','center','high','S24']
SECTIONS={'inner':slice(0,144),'held':slice(144,237),'fin':slice(237,255),
          'near':slice(237,246),'far':slice(246,255)}
CHOICES={0:'plain',1:'w0.1',2:'w1',3:'w10',4:'half'}
KEY=['az_deg','el_deg','pol']
def relative(x,y):return np.linalg.norm(x-y)/np.linalg.norm(y)

def control(tag):
    name={'low':'low','center':'mid','high':'high'}
    src=R15/'R5/fine.npz' if tag=='S24' else ROOT/'PO_REVIEW_17/R3'/(name[tag]+'.npz')
    z=dict(np.load(src))
    if tag=='center':
        old=dict(np.load(R15/'R5/standard.npz'))
        for key in ['amp','bare','roots','loc']:np.testing.assert_allclose(z[key],old[key],rtol=1.e-9,atol=1.e-11)
        z=old
    np.testing.assert_array_equal(z['rule'],[2,4,6])
    assert z['MHz']==FREQ[tag] and z['case']=='A'
    return z

def dense():
    # The dense test uses independent vertex matching on the closed mesh.
    z=dict(np.load(HERE/'compact.npz'))
    assert z['case']=='C' and z['dense_edges']==z['unknowns']==1152
    assert z['dense_panels']==z['panels']==624 and z['root_edges']==24
    m=drawing('compact')
    np.testing.assert_array_equal(model.geometry.physical(m)[2],z['root_ids'])
    np.testing.assert_array_equal(z['variants'],connected.VARIANTS)
    rows=[]
    for k,c in CHOICES.items():
        a=z['amp'][k,:18].ravel();b=z['direct'][k]
        np.testing.assert_allclose(a,b,rtol=1.e-9,atol=1.e-12)
        r=z['roots'][k];w=-z['dense_interior'][k,:,-6:]
        np.testing.assert_allclose(r,w,rtol=1.e-9,atol=1.e-12)
        for h,s in [('inner',slice(0,24)),('held',slice(24,30))]:
            rms=np.sqrt(np.mean(abs(z['dense_interior'][k,:,s])**2,axis=(0,1)))
            np.testing.assert_allclose(z[h][k].ravel(),rms,rtol=1.e-9,atol=1.e-12)
        cost=z['surface'][k].ravel()**2*z['unknowns']
        np.testing.assert_allclose(cost,z['dense_energy'][k],rtol=1.e-9,atol=1.e-12)
        rows.append(dict(method=c,amplitude_rel=relative(a,b),root_rel=relative(r,w),
                         max_abs_dB=abs(db(a)-db(b)).max(),
                         cpu_s=z['all_cost'][0],elapsed_s=z['all_cost'][1],
                         peak_MiB=z['all_cost'][2]))
    return pd.DataFrame(rows)

def lines(mesh,ids):
    # Recover signed outward fin edge segments to verify common coordinates
    # across the two span meshes, in exactly the archived trace order.
    f=mesh[-1]['fin_panels_per_arm']
    a=mesh[2][:f];ie=mesh[3][:f]
    ends=np.array([[0,3],[1,2],[0,1],[3,2]])
    t,k=np.where(np.isin(abs(ie),ids+1))
    order=np.argsort(abs(ie[t,k]))
    t,k=t[order],k[order]
    np.testing.assert_array_equal(ie[t,k],ids+1)
    points=a[t[:,None],ends[k]]
    assert len(points)==66
    return points

def one(tag,m,ids,sites,tests,costs):
    # The original checker verifies each archived amplitude, objective
    # and trace against the regenerated dimensions and sampling coordinates.
    width=24 if tag=='S24' else 16
    with patch.dict(model.sets,{tag:('C',FREQ[tag],(2,4,6),width)}),patch.object(fields,'vehicle',lambda _:m):
        z=fields.audit(HERE,tag,tests,costs)
    np.testing.assert_array_equal(z['root_ids'],ids)
    np.testing.assert_allclose(z['loc'],sites[['x_m','y_m','z_m']],atol=1.e-14,rtol=0.)
    assert z['left_E'].shape==(2,4,255,108) and np.isfinite(z['left_E']).all()
    for i,j in enumerate((0,2)):
        for part,cols in SECTIONS.items():
            y=np.sqrt(np.mean(abs(z['left_E'][i,:,cols])**2,axis=(0,1)))
            np.testing.assert_allclose(y,z[part][j].ravel(),rtol=5.e-12,atol=1.e-14)
    # Use the bare control as an independent check of the unchanged profile,
    # electrical frequency and angle convention on the other drawing.
    prior=control(tag)
    np.testing.assert_array_equal(prior['root_ids'],z['root_ids'])
    np.testing.assert_allclose(z['loc'][:79],prior['loc'][:79],atol=1.e-14,rtol=0.)
    assert np.min(np.linalg.norm(z['loc'][79:]-prior['loc'][79:],axis=1))>.001
    err=np.max(abs(prior['bare']-z['bare']))
    assert err<2.e-10,err
    costs[-1]['bare_replay_m']=err
    # Increment from the completed reciprocal tables through the small fits
    # and closure checks. Reciprocal table preparation is in the full cost.
    for key,val in zip(['fit_stage_cpu_s','fit_stage_wall_s','fit_stage_peak_gain_MiB'],z['steps'][-2]-z['steps'][-3]):
        costs[-1][key]=val
    n,k=2*m[-1]['intervals']-1,int(abs(m[3]).max())
    assert int(z['disk'])==16*(49*n*n+96*n*k)
    return z,prior

def load():
    out={'compact.csv':dense()}
    model16,info16,sites16,ids16=review_grid('standard')
    model24,info24,sites24,ids24=review_grid('fine')
    np.testing.assert_allclose(lines(model16,ids16),lines(model24,ids24),rtol=0.,atol=1.e-15)
    out['geometry.csv']=pd.DataFrame([info16,info24])
    out['sites.csv']=pd.concat([sites16,sites24],ignore_index=True)
    c={};a={};t=[];timing=[]
    for tag in TAGS:
        args=(model24,ids24,sites24) if tag=='S24' else (model16,ids16,sites16)
        c[tag],a[tag]=one(tag,*args,t,timing)
        np.testing.assert_allclose(c[tag]['loc'],c['low']['loc'],atol=1.e-14,rtol=0.)
    out['timing.csv']=pd.DataFrame(timing)
    out['tests.csv.gz']=pd.concat(t,ignore_index=True)
    return c,a,out
