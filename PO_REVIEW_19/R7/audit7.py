"""Check physical grids, the three independent solutions and the frozen D7 trials."""
from fine19 import *
import audit19 as coarse
from audit19 import fields,db,tile,pd,CHOICES
sys.path.insert(0,str(BASE))
import shared19 as trial

def verify_c(design):
    m,info,coords,ids,R=design
    tag='D7c'
    with patch.dict(fields.sets,{tag:('D',7000,ref.RULE,C[1])}),patch.object(fields,'vehicle',lambda _:m),patch.object(fields,'locations',ref.sites):
        z=fields.archive(HERE,tag)
    assert z['grid']=='c' and z['chord']==C[0] and z['forward']==C[2]
    assert z['disk']==BYTES and not z['matrix_RAM']
    assert z['root_edges']==264 and z['nfit']==48
    assert z['dyadic']<1.e-6 and z['fin_dyadic']<1.e-8
    np.testing.assert_array_equal(z['root_ids'],ids)
    np.testing.assert_allclose(z['loc'],coords[['x_m','y_m','z_m']],rtol=0.,atol=1.e-14)
    assert z['left_E'].shape==(2,4,255,108)
    for i,v in enumerate([0,2]):
        for field,a,b in [('inner',0,144),('held',144,237),('fin',237,255),('near',237,246),('far',246,255)]:
            rms=np.sqrt(np.mean(abs(z['left_E'][i,:,a:b])**2,axis=(0,1)))
            np.testing.assert_allclose(z[field][v].ravel(),rms,atol=1.e-13,rtol=1.e-12)
    z['binned']=(R@z['roots']).reshape(5,40,108)
    np.testing.assert_allclose(z['binned'].reshape(5,4,10,108).sum(2),z['roots'].sum(2),rtol=1.e-10,atol=1.e-15)
    return z

def timing(z):
    b=z['build']
    t=z['steps'][-1]
    return dict(run=str(z['name']),build_cpu_s=b[0],solve_cpu_s=t[0],cpu_s=b[0]+t[0],elapsed_s=b[1]+t[1],
        peak_MiB=max(b[2],t[2]),matrices_GB=float(z['disk'])/1.e9,in_memory=bool(z['matrix_RAM']),
        condition=z['diag'][:,0].max(),interior_condition=z['fitdiag'][:,0].max(),solve_rel=z['diag'][:,1].max(),
        interior_rel=z['fitdiag'][:,1].max(),max_rank=z['ranks'][:,1].max(),cross_rel=z['ranks'][:,2].max(),
        root_rel=float(z['root_replay']),reciprocal_m=float(z['reciprocal']),trace=float(z['trace']),
        dyad_rel=float(z['dyadic']),fin_rel=float(z['fin_dyadic']),asymmetry=float(z['asym']),
        fit_cpu_s=z['steps'][-2,0]-z['steps'][-3,0],fit_elapsed_s=z['steps'][-2,1]-z['steps'][-3,1],
        fit_peak_gain_MiB=z['steps'][-2,2]-z['steps'][-3,2])

def load():
    data={}
    geom=[];loc=[]
    with patch.dict(ref.GRIDS,c=C):
        dimensions()
        for g in 'abc':
            design=geometry19.verify_grid('D',g)
            geom.append(design[1]);loc.append(design[2])
            data[g]=verify_c(design) if g=='c' else coarse.verify('D7'+g,design)[0]
            np.testing.assert_allclose(data[g]['loc'],data['a']['loc'],rtol=0.,atol=1.e-14)
    out={'geometry.csv':pd.DataFrame(geom),'sites.csv':pd.concat(loc,ignore_index=True),
         'timing.csv':pd.DataFrame([timing(v) for v in data.values()])}
    return data,out

def archived_trial(tag='D7'):
    z=dict(np.load(BASE/'R4'/(tag+'.npz')))
    assert z['tag']==tag and z['case']=='D' and z['GHz']==int(tag[1])
    assert list(z['labels'])==trial.FEATURES and list(z['variants'])==trial.FIT
    assert z['N']==19752 and z['ed'].shape==(13104,3)
    np.testing.assert_array_equal(np.sort(z['modes']),np.arange(-40,41))
    np.testing.assert_array_equal(z['orders'],[8,26,7,256])
    assert z['window_check']<1.e-12 and z['projected_error']<1.e-9
    assert z['adjoint'].max()<1.e-8 and abs(z['audit'][:,-1]).max()<1.e-9
    for k in trial.FEATURES:
        get=lambda key:z[k+'_'+key]
        assert get('amp').shape==(3,108)
        np.testing.assert_allclose(get('fields').sum(1)+np.broadcast_to(z['fixed'],(18,3,2)).reshape(1,108),
            get('amp'),rtol=1.e-12,atol=1.e-12)
    return z
