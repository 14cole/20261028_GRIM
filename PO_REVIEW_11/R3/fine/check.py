"""Check the slab solve and compare B789 and B922 with both smooth and polygonal grids."""
import importlib.util
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('outer',HERE.parent/'check.py')
c=importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
c.COLUMNS['B789']='#71357f'
c.COLUMNS.pop('H330')
c.COLUMNS.pop('B330')

def load(n,f,logs):
    L={20:330,48:789,56:922}[n]
    with np.load(HERE/f'slab_{n}_{f:g}.npz') as z:
        assert z['n']==n and z['GHz']==f and z['M']==96
        assert z['meridian']==L and z['panels']==96*L and z['unknowns']==192*L-96
        assert z['disk_bytes']==96*(2*L-1)**2*16
        np.testing.assert_array_equal(z['rule'],[2,4,6])
        np.testing.assert_array_equal(z['az'],c.AZ)
        np.testing.assert_array_equal(z['el'],c.EL)
        np.testing.assert_allclose(z['coordinates'],c.make(n)[0][0],rtol=1.e-12,atol=1.e-14)
        assert z['diag'].shape==(96,2) and z['diag'][:,1].max()<1.e-9 and z['symmetry'].max()<1.e-9
        m=z['modes']
        q=m[:49].copy()
        q[1:48]+=m[95:48:-1]
        a=z['bare']
        np.testing.assert_allclose(np.tile(q.sum(0),(4,1,1)),a,rtol=1.e-10,atol=1.e-13)
        cond=z['diag'][:,0]
        pair=cond[:49].copy()
        pair[1:48]=np.maximum(pair[1:48],cond[95:48:-1])
        dm=da=np.nan
        if n==20:
            with np.load(HERE.parent/f'shell_20_{f:g}.npz') as ref:
                dm=abs(m-ref['modes']).max()
                da=abs(a-ref['bare']).max()
                assert dm<1.e-10 and da<1.e-10
        logs.append(dict(GHz=f,grid=f'B{L}',panels=int(z['panels']),unknowns=int(z['unknowns']),
                     cpu_s=float(z['cpu_s']),elapsed_s=float(z['wall_s']),peak_MiB=float(z['peak_MiB']),
                     disk_bytes=int(z['disk_bytes']),max_residual=z['diag'][:,1].max(),max_cond=pair.max(),
                     highest_cond_mode=pair.argmax(),cond9=pair[9],max_symmetry=z['symmetry'].max(),
                     max_mode_difference_m=dm,max_field_difference_m=da))
        return dict(a=a,q=q[:,0],cond=pair,el=z['el'],coordinates=z['coordinates'])

def central():
    # The original non-slab run retained fields but no per-order decomposition.
    with np.load(c.OLD/'R5/axial/bare_48.npz') as z:
        assert z['n']==48 and z['GHz']==10 and z['M']==96
        assert z['meridian']==789 and z['panels']==75744 and z['unknowns']==151392
        assert z['diag'][:,1].max()<1.e-9 and z['symmetry'].max()<1.e-9
        np.testing.assert_array_equal(z['rule'],[2,4,6])
        np.testing.assert_array_equal(z['az'],c.AZ)
        np.testing.assert_array_equal(z['el'],c.EL)
        return dict(a=z['bare'])

def tail(d,r):
    keys=list(r)[-2:]
    previous,latest=keys
    x=d[d.grid==previous].reset_index(drop=True)
    y=d[d.grid==latest].reset_index(drop=True)
    cols=['GHz','az_deg','el_deg','pol','depth_dB','depth_from_dB','control_dBsm','second_dBsm',
          'control_range_dB','control_phase_range_deg']
    t=y[cols].copy()
    pd.testing.assert_frame_equal(t,x[cols])
    t['first']=previous
    t['second']=latest
    t['first_dBsm']=x.level_dBsm
    t['second_grid_dBsm']=y.level_dBsm
    t['mesh_change_dB']=y.level_dBsm-x.level_dBsm
    t['mesh_phase_change_deg']=c.angle(r[latest]['a'],r[previous]['a']).ravel()
    t['mesh_over3']=abs(t.mesh_change_dB)>3
    t['mesh_over_half']=abs(t.mesh_change_dB)>.5
    t['last_error_dB']=y.signed_dB
    t['last_phase_deg']=y.phase_deg
    t['last_over3']=y.over3
    t['last_worse']=abs(y.signed_dB)>abs(x.signed_dB)+1.e-10
    return t

def collect(draw):
    logs=[];levels=[];rows=[];spectra=[];old=None;steps=[]
    load(20,10.05,logs)
    for f in c.FREQ:
        c.COLUMNS.pop('B922',None)
        r={k:c.read(n,h,f,False,[]) for k,(n,h) in c.GRIDS.items() if not h}
        a=r['B789']=central() if f==10 else load(48,f,logs)
        if f!=10:
            if old is not None:np.testing.assert_array_equal(old,a['coordinates'])
            old=a['coordinates']
        if f==10.05:
            b=r['B922']=load(56,f,logs)
            c.COLUMNS['B922']='#1e96a8'
        d=c.detail(f,r)
        base=d[d.grid=='B657'].signed_dB.to_numpy()
        vals=d.signed_dB.abs().to_numpy()
        gap=np.tile(abs(base),len(r))
        d['gained']=(gap>3)&(vals<=3)
        d['lost']=(gap<=3)&(vals>3)
        d['worse']=vals>gap+1.e-10
        levels.append(d)
        steps.append(tail(d,r))
        if f!=10:
            rows.extend(c.contrast('B657','B789',r['B657'],a,f,f,'grid'))
            spectra.extend(c.modes(f,'B789',a))
        if f==10.05:
            rows.extend(c.contrast('B789','B922',a,b,f,f,'grid'))
            spectra.extend(c.modes(f,'B922',b))
        if draw:
            c.plot_cuts(d,f,HERE)
    d=pd.concat(levels,ignore_index=True)
    assert len(d)==5616 and len(rows)==18
    changes=pd.concat(steps,ignore_index=True)
    shifts=changes.groupby(['GHz','depth_from_dB']).agg(n=('last_over3','size'),
             last_over3=('last_over3','sum'),last_worse=('last_worse','sum'),
             mesh_over3=('mesh_over3','sum'),mesh_over_half=('mesh_over_half','sum'),
             max_change_dB=('mesh_change_dB',lambda x:abs(x).max()),
             max_change_deg=('mesh_phase_change_deg',lambda x:abs(x).max())).reset_index()
    tables={'last_pair.csv.gz':changes,'last_depth.csv':shifts,'levels.csv.gz':d,'summary.csv':c.scores(d,['GHz','grid']),
            'depth.csv':c.scores(d,['GHz','grid','depth_from_dB']),
            'timing.csv':pd.DataFrame(logs),'harmonics.csv.gz':pd.DataFrame(spectra),
            'attribution.csv':pd.DataFrame(rows)}
    for name,x in tables.items():
        if draw:x.to_csv(HERE/name,index=False)
        pd.testing.assert_frame_equal(pd.read_csv(HERE/name),x,check_dtype=False,rtol=1.e-9,atol=1.e-10)
    print('Verified slab assembly, both 789-interval grids, the final refinement, angular changes and 5,616 paired levels.')
if __name__=='__main__':
    collect('generate' in sys.argv[1:])
