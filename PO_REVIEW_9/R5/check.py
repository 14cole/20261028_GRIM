"""Reconstruct all five whole-target results and the bare-control trial."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import finer
from assess import c,db,frame

def analyze(draw=False):
    labels=dict(D='d',C='c',order='q',angle='az',dense='dense')
    full={};bare={};smooth=[]
    costs=[]
    for p in (12,8):
        with np.load(HERE/f'smooth_10_{p}.npz') as q:
            assert q['converged'] and q['residual']<1e-10 and int(q['GHz'])==10
            smooth.append(q['amp'])
            costs.append({k:q[k].item() for k in ('p','intervals','modes','peak_MiB','cpu_s','wall_s','residual','cond')})
    for name,tag in labels.items():
        with np.load(HERE/f'full_10_{tag}.npz') as q:
            full[name]=q['amp']
            bare[name]=q['bare']
            np.testing.assert_allclose(full[name]-bare[name],np.tile(q['sector'].sum(0).reshape(18,3,2),(4,1,1)),atol=1.e-12)
    adjusted={k:full[k]-bare[k]+smooth[0] for k in labels}
    summaries=[]
    frames={}
    for tag,fields,ref,title in [('bare',bare,smooth,'Direct GHOST'),('raw',full,list(full.values()),'Whole D'),
                                  ('trial',adjusted,list(adjusted.values()),'Adjusted D')]:
        r=db(np.stack(ref))
        z=frame(tag,10,r)
        z['across_cuts_depth_dB']=(r[0].max(axis=(0,1))-r[0]).ravel()
        z['mesh_range_dB']=np.ptp(db(np.stack(list(fields.values()))),axis=0).ravel()
        for key,x in fields.items():
            c.record(z,r,key,x)
            z[key+'_phase_deg']=np.angle(x/ref[0],deg=True).ravel()
        if tag=='bare':
            c.record(z,r,'smooth8',ref[1])
            z['smooth8_phase_deg']=np.angle(ref[1]/ref[0],deg=True).ravel()
        frames[tag]=z
        for sector,t in [('all',z),('broadside',z[z.el_deg==0]),('oblique',z[z.el_deg!=0])]:
            for name in labels:
                err=abs(t[name+'_dB'])
                summaries.append(dict(case=tag,sector=sector,method=name,n=len(t),over3=(err>3).sum(),
                    median_dB=err.median(),maximum_dB=err.max(),max_phase_deg=abs(t[name+'_phase_deg']).max(),
                    spread_half=(t.mesh_range_dB<=.5).sum(),spread_over3=(t.mesh_range_dB>3).sum(),
                    median_range=t.mesh_range_dB.median(),max_range=t.mesh_range_dB.max()))
        if draw and tag!='raw':
            for suffix,group in [('grid',('C','D','dense') if tag=='bare' else ('C','dense')),
                                 ('rule',('D','order','angle') if tag=='bare' else ('order','angle'))]:
                c.chart(HERE,suffix,tag,10,r,{k:db(fields[k]) for k in group},3.,ref_name=title)
    levels=pd.concat(frames.values(),ignore_index=True)
    stats=pd.DataFrame(summaries)
    depth=[]
    for (tag,b),v in levels.groupby(['shape','depth_from_dB']):
        for key in labels:
            depth.append(dict(case=tag,depth_from_dB=b,method=key,n=len(v),
                over3=(v[key+'_dB'].abs()>3).sum(),above3_range=(v.mesh_range_dB>3).sum()))
    result={'diagnostic':levels,'sensitivity':stats,'control_timing':pd.DataFrame(costs),'control_depth':pd.DataFrame(depth)}
    for k,v in result.items():
        path=HERE/(k+'.csv')
        if draw:v.to_csv(path,index=False)
        pd.testing.assert_frame_equal(v,pd.read_csv(path),check_dtype=False,rtol=1.e-10,atol=1.e-10)
    np.testing.assert_allclose(frames['raw'].range_dB,pd.read_csv(HERE/'levels.csv').range_dB,atol=1.e-10)
    print('Verified bare, whole and coherently adjusted complex fields at every sample.')

if __name__=='__main__':
    finer.verify(10)
    analyze('generate' in sys.argv[1:])
