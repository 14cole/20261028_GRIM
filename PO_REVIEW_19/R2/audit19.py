"""Verify stored controls, topology and fitted fields before each comparison."""
from geometry19 import verify_grid,LOCAL,grid,plates,angles,cone
from reference19 import *
import compact19
import fields
import pandas as pd

KEY=['az_deg','el_deg','pol']
CHOICES=fields.tags
from fields import rows,tile,save,db

def relative(a,b):return np.linalg.norm(a-b)/np.linalg.norm(b)

def audit_compact():
    z=dict(np.load(HERE/'compact.npz'))
    assert z['case']=='D' and z['MHz']==5000 and z['root_edges']==24
    assert z['dense_panels']==z['panels']==624 and z['dense_edges']==z['unknowns']==1152
    m=compact19.make()
    np.testing.assert_array_equal(z['root_ids'],model.geometry.physical(m)[2])
    arm=m[2][:m[-1]['fin_panels_per_arm']]@LOCAL.T
    np.testing.assert_allclose(arm,plates(grid('D',2,2)),atol=1.e-14,rtol=0.)
    x=np.array([0.,50.8,127.,203.2,254.,254.])
    r=cone(x)
    r[-1]=0.
    c,s=angles(10.125+3.75*np.arange(96))
    wall=m[0][:,:,3]*1000.
    np.testing.assert_allclose(wall[:,:,0],c[:,None]*r,atol=1.e-10,rtol=0.)
    np.testing.assert_allclose(wall[:,:,1],s[:,None]*r,atol=1.e-10,rtol=0.)
    np.testing.assert_allclose(wall[:,:,2],np.broadcast_to(x,(96,6)),atol=1.e-10,rtol=0.)
    np.testing.assert_array_equal(z['rule'],RULE)
    np.testing.assert_array_equal(z['variants'],connected.VARIANTS)
    result=[]
    for i,m in enumerate(CHOICES):
        a=z['amp'][i,:18].ravel()
        b=z['direct'][i]
        r=z['roots'][i]
        s=-z['dense_interior'][i,:,-6:]
        np.testing.assert_allclose(a,b,rtol=1.e-8,atol=1.e-12)
        np.testing.assert_allclose(r,s,rtol=1.e-8,atol=1.e-12)
        for h,part in [('inner',slice(0,24)),('held',slice(24,30))]:
            rms=np.sqrt(np.mean(abs(z['dense_interior'][i,:,part])**2,axis=(0,1)))
            np.testing.assert_allclose(z[h][i].ravel(),rms,rtol=1.e-8,atol=1.e-12)
        np.testing.assert_allclose(z['surface'][i].ravel()**2*1152,z['dense_energy'][i],
                                   rtol=1.e-8,atol=1.e-12)
        result.append(dict(method=m,relative_amplitude=relative(a,b),relative_root=relative(r,s),
                           max_abs_dB=np.max(abs(db(a)-db(b))),
                           cpu_s=z['all_cost'][0],elapsed_s=z['all_cost'][1],
                           peak_MiB=z['all_cost'][2]))
    return pd.DataFrame(result)

def verify(tag,design):
    m,info,coords,ids,R=design
    case,f,g=tag
    n,s,forward=GRIDS[g]
    with patch.dict(fields.sets,{tag:(case,1000*int(f),RULE,s)}),patch.object(fields,'vehicle',lambda _:m),patch.object(fields,'locations',sites):
        z=fields.archive(HERE,tag)
    assert z['grid']==g and z['chord']==n and z['forward']==forward
    assert z['dyadic']<1.e-6 and z['fin_dyadic']<1.e-8
    assert z['root_edges']==8*(n+1) and z['nfit']==48
    np.testing.assert_array_equal(z['root_ids'],ids)
    np.testing.assert_allclose(z['loc'],coords[['x_m','y_m','z_m']],rtol=0.,atol=1.e-14)
    assert z['left_E'].shape==(2,4,255,108)
    for i,v in enumerate([0,2]):
        for field,a,b in [('inner',0,144),('held',144,237),('fin',237,255),('near',237,246),('far',246,255)]:
            rms=np.sqrt(np.mean(abs(z['left_E'][i,:,a:b])**2,axis=(0,1)))
            np.testing.assert_allclose(z[field][v].ravel(),rms,atol=1.e-13,rtol=1.e-12)
    z['binned']=(R@z['roots']).reshape(5,40,108)
    np.testing.assert_allclose(z['binned'].reshape(5,4,10,108).sum(2),z['roots'].sum(2),rtol=1.e-10,atol=1.e-15)
    h=2*info['intervals']-1
    k=int(abs(m[3]).max())
    assert z['disk']==16*(49*h*h+96*h*k) and z['matrix_RAM']
    b=z['build'];t=z['steps'][-1]
    timing=dict(run=tag,build_cpu_s=b[0],solve_cpu_s=t[0],cpu_s=b[0]+t[0],elapsed_s=b[1]+t[1],
        peak_MiB=max(b[2],t[2]),matrices_GB=float(z['disk'])/1.e9,condition=z['diag'][:,0].max(),
        interior_condition=z['fitdiag'][:,0].max(),solve_rel=z['diag'][:,1].max(),
        interior_rel=z['fitdiag'][:,1].max(),max_rank=z['ranks'][:,1].max(),cross_rel=z['ranks'][:,2].max(),
        root_rel=float(z['root_replay']),reciprocal_m=float(z['reciprocal']),trace=float(z['trace']),
        dyad_rel=float(z['dyadic']),fin_rel=float(z['fin_dyadic']),asymmetry=float(z['asym']),
        fit_cpu_s=z['steps'][-2,0]-z['steps'][-3,0],fit_elapsed_s=z['steps'][-2,1]-z['steps'][-3,1],
        fit_peak_gain_MiB=z['steps'][-2,2]-z['steps'][-3,2])
    return z,timing

def load():
    geom=[];coords=[];timing=[]
    controls={}
    for case in DRAWINGS:
        for g in GRIDS:
            data=verify_grid(case,g)
            geom.append(data[1])
            coords.append(data[2])
            runs=[tag+g for tag in RUNS if tag[0]==case]
            for tag in runs:
                z,t=verify(tag,data)
                controls[tag]=z
                t['bare_replay_m']=np.max(abs(z['bare']-controls['D'+tag[1:]]['bare']))
                assert t['bare_replay_m']<2.e-11
                timing.append(t)
                np.testing.assert_array_equal(z['loc'][:79],controls['D5a']['loc'][:79])
                np.testing.assert_allclose(z['loc'],controls[runs[0][:2]+'a']['loc'],atol=1.e-14,rtol=0.)
                if case!='D':assert np.linalg.norm(z['loc'][79:]-controls['D5a']['loc'][79:])>.0003
    out={'geometry.csv':pd.DataFrame(geom),'sites.csv':pd.concat(coords,ignore_index=True),
         'timing.csv':pd.DataFrame(timing),'compact.csv':audit_compact()}
    return controls,out
