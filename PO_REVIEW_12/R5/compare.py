"""Independent perturbations anchored on the same F871 whole solution."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
P=HERE.parent
sys.path.insert(0,str(P/'R2'))
import analyze as a

def traces(model):
    _,_,x,index,_,meta=model
    root=meta['root_edges']//4
    rows=index[-root:]
    n=np.flatnonzero(rows)
    assert len(n)==root
    ids=rows.ravel()[n]
    return x[-root:][np.argsort(abs(ids))],np.sign(ids[np.argsort(abs(ids))]),abs(np.sort(abs(ids)))-1

def run(folder,filename,name,model,draw):
    z=a.field(folder/filename,check=False)
    for k,v in model[-1].items():
        np.testing.assert_allclose(z[k],v,atol=1.e-11)
    _,_,ids,signs,t=a.geometry.physical(model)
    assert t['trace_edges']==264 and t['physical_panels']==z['panels']
    assert np.array_equal(ids,z['root_ids'])
    assert z['diag'][:,1].max()<1.e-7 and z['symmetry'].max()<1.e-7 and z['ranks'][:,2].max()<5.e-10
    np.testing.assert_array_equal(np.sort(z['ranks'][:,0]),np.arange(96))
    for j in range(4):
        np.testing.assert_allclose(z['sector'][j].reshape(18,3,2),
            z['arm_terms'][j]+z['wall_terms'][(-j)%4::4].sum(0),atol=1.e-11)
    original=a.stream.make(32,16,56)
    for p,q in zip(traces(model)[:2],traces(original)[:2]):np.testing.assert_array_equal(p,q)
    if name!='S24':
        for k in [2,3]:np.testing.assert_array_equal(model[k],original[k])
    if name!='A905':
        for k in [0,1,4]:np.testing.assert_array_equal(model[k],original[k])
    if name=='S24':
        _,_,arm,ie,_,meta=model
        f=meta['fin_panels_per_arm']
        fore=original[2]
        assert meta['span_cells']==24
        for surface in (0,1):
            for cells,face in [(16,fore),(24,arm)]:
                q=face[:2*cells*32].reshape(2,cells,32,4,3)[surface]
                beg,end=q[0,:,[0,3]],q[-1,:,[1,2]]
                zz=np.linspace(0,1,cells+1)[:,None,None,None]
                pred=beg[None]+zz*(end-beg)[None]
                np.testing.assert_allclose(q[:,:,[0,3]],pred[:-1].transpose(0,2,1,3),atol=1.e-13)
                np.testing.assert_allclose(q[:,:,[1,2]],pred[1:].transpose(0,2,1,3),atol=1.e-13)
                if cells==16:save=np.stack([beg,end])
                else:np.testing.assert_allclose(np.stack([beg,end]),save,atol=1.e-14)
        np.testing.assert_array_equal(arm[f-32:f],fore[1056:1088])
    base=[a.load(n,False) for n in [40,48,56]]
    b=base[-1]
    timed=[]
    for label,s in [('F871',b),(name,z)]:
        timed.append(dict(grid=label,**{k:s[k].item() for k in ['intervals','panels','unknowns','cpu_s','wall_s','peak_MiB','disk_bytes']},
            max_condition=s['diag'][:,0].max(),max_residual=s['diag'][:,1].max(),max_probe=s['ranks'][:,2].max()))
    u=a.shifts('F871',name,b,z)
    u['region']=np.where(u.el_deg==0,'broadside','oblique')
    u['depth_bin']=10*(u.amp_depth_dB//10)
    allrows=[];levels=[]
    for k,title in [('amp','Complete'),('bare','Bare'),('increment','Fin increment')]:
        v=a.table([name,'F871'],[z,b],k)
        first=np.stack([a.db(x[k]).ravel() for x in base])
        v['previous_range_dB']=np.ptp(first,axis=0)
        v['four_range_dB']=np.ptp(np.vstack([first,a.db(z[k]).ravel()]),axis=0)
        v['region']=u.region
        levels.append(v)
        for label,x in [('all',v),*v.groupby('region'),*v.groupby('depth_bin')]:
            delta=x[name+'_dB'].abs()
            allrows.append(dict(field=k,part=str(label),n=len(x),over3=(delta>3).sum(),over_half=(delta>.5).sum(),
                median_dB=delta.median(),max_dB=delta.max(),max_deg=x[name+'_phase_deg'].abs().max(),
                old_pass=(x.previous_range_dB<=.5).sum(),new_pass=(x.four_range_dB<=.5).sum(),
                new_range_max=x.four_range_dB.max()))
        if draw:a.plot(folder/(k+'.png'),[name,'F871'],[z,b],k,title)
    for fn,d in [('timing.csv',pd.DataFrame(timed)),('levels.csv.gz',pd.concat(levels,ignore_index=True)),
         ('changes.csv.gz',u),('screen.csv',pd.DataFrame(allrows)),('summary.csv',a.groups(u,['first','region'])),
         ('cuts.csv',a.groups(u,['el_deg','pol'])),('depth.csv',a.groups(u,['first','depth_bin']))]:
        a.saved(folder,fn,d,draw)
    if draw:print(pd.DataFrame(allrows).query("part=='oblique'").round(4).to_string(index=False))
    print('Verified',name,'geometry, all 264 signed root traces and 1,296 level comparisons.')
