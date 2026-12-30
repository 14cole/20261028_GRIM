"""Check the fixed third drawing from raw complex data and saved quadrature runs."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_9'))
from assess import frame,c,db,report,costs
import audit

def data(f):
    ref={};values={};times=[];ranks=[]
    for grid in ('D','C','order','angle'):
        with np.load(HERE/f'ref_{f}_{grid}.npz') as q:
            assert int(q['GHz'])==f and q['case']=='C'
            assert q['diag'][:,1].max()<1.e-8 and q['symmetry'].max()<1.e-7
            assert int(q['M'])==(192 if grid=='angle' else 96)
            assert int(q['n'])==(24 if grid=='D' else 20)
            assert np.array_equal(q['rule'],[3,5,8] if grid=='order' else [2,4,6])
            assert 2*q['panels']-q['M']==q['unknowns']
            ref[grid]=q['amp']
            np.testing.assert_allclose(q['amp'][:18]-q['bare'][:18],q['sector'].sum(0).reshape(18,3,2),atol=1e-11)
            times.append(dict(group=grid,GHz=f,panels=int(q['panels']),rows=int(q['unknowns']),
                meridian=int(q['intervals']),root_edges=int(q['root_edges']),cpu_s=float(q['cpu_s']),
                wall_s=float(q['wall_s']),peak_MiB=float(q['peak_MiB']),residual=q['diag'][:,1].max(),
                cond=q['diag'][:,0].max()))
    for method in ['po','option']:
        with np.load(HERE/f'{method}_3.npz') as q:
            assert int(q['triangles'])==14752
            values[method]=q['amp'][:,:,int(f==5)]
            if f==3:times.append(costs(q,method,GHz='3+5'))
    for method,n,p,M in [('reduced',4,8,16),('denser',5,12,24)]:
        with np.load(HERE/f'fields_{n}_{f}_{p}_C_compact.npz') as q:
            assert q['compression'][:,3:5].max()<5.e-10 and q['mode'][-1]==M
            assert q['sym'].max()<1.e-9 and q['residual'].max()<1.e-9
            assert q['shape']=='C' and int(q['GHz'])==f and len(q['root_xyz'])==(112 if n==4 else 136)
            np.testing.assert_allclose(q['seams'],[.2159,.0381],atol=1.e-11)
            values[method]=q['amp'][-1]
            values[method+'_low']=q['amp'][0]
            times.append(costs(q,method,GHz=f,root_edges=len(q['root_xyz'])))
            for mode,plus,minus,p_err,m_err,t1,t2 in q['compression']:
                ranks.append(dict(method=method,GHz=f,m=mode,plus=plus,minus=minus,plus_err=p_err,minus_err=m_err,
                                   interpolation_s=t1,product_s=t2))
    return ref,values,times,ranks

def run(draw):
    count,corners=audit.check()
    assert count==14752
    pd.testing.assert_frame_equal(corners,pd.read_csv(HERE/'drawing.csv'),rtol=1.e-9,atol=1.e-11)
    d=[];times=[];ranks=[]
    with np.load(HERE/'fields_5_5_12_C_compact.npz') as b,np.load(HERE/'fields_5_5_12_C_direct.npz') as a:
        np.testing.assert_array_equal(b['root_xyz'],a['root_xyz'])
        assert not a['compression'].size and a['mode'].tolist()==[16,24]
        assert a['residual'].max()<1e-9 and a['sym'].max()<1e-9
        times.append(costs(a,'direct',GHz=5,root_edges=len(a['root_xyz'])))
        comparison=[]
        for j,h in enumerate(a['mode']):
            rel=lambda k:np.linalg.norm(a[k][j]-b[k][j])/np.linalg.norm(a[k][j])
            delta=db(b['amp'][j])-db(a['amp'][j])
            assert rel('amp')<1e-8 and rel('root')<1e-7 and abs(delta).max()<1e-6
            comparison.append(dict(GHz=5,mode=h,rel_field=rel('amp'),rel_root=rel('root'),max_dB=abs(delta).max()))
        direct_result=a['amp'][-1]
    for f in [3,5]:
        r,a,t,h=data(f)
        z=db(np.stack(list(r.values())))
        x=frame('C',f,z)
        for key,v in r.items():x[key+'_dBsm']=db(v).ravel()
        for key,v in a.items():
            c.record(x,z,key,v)
            x[key+'_phase_deg']=np.angle(v/r['D'],deg=True).ravel()
        for k in ('reduced','denser'):
            x[k+'_cap_dB']=x[k+'_dBsm']-x[k+'_low_dBsm']
        if f==5:
            x['direct_dBsm']=db(direct_result).ravel()
            x['compression_dB']=x.denser_dBsm-x.direct_dBsm
        d.append(x);times.extend(t);ranks.extend(h)
        if draw:
            for tag,keys in [('tab',['po','option','denser']),('coupled',['reduced','denser']),
                             ('cap',['denser','denser_low','reduced_low'])]:
                c.chart(HERE,tag,'C',f,z,{k:db(a[k]) for k in keys},3 if tag=='tab' else .5,ref_name='Whole D')
            c.chart(HERE,'controls','C',f,z,{k:db(r[k]) for k in ('C','order','angle')},.5,ref_name='Whole D')
    if draw:report(HERE,d,list(a))
    for fn,y in [('compression',pd.DataFrame(comparison)),('timing',pd.DataFrame(times)),('ranks',pd.DataFrame(ranks)),('levels',pd.concat(d,ignore_index=True))]:
        target=HERE/(fn+'.csv')
        if fn=='timing':y['GHz']=y['GHz'].astype(str)
        if draw and fn!='levels':y.to_csv(target,index=False)
        pd.testing.assert_frame_equal(pd.read_csv(target),y,check_dtype=False,atol=1.e-10,rtol=1.e-9)
    for row in pd.read_csv(HERE/'by_run.csv').itertuples():
        x=d[int(row.GHz==5)]
        if row.scope=='screened':x=x[x.screened]
        y=abs(x[row.method+'_dB'])>3
        old=abs(x.po_dB)>3
        assert (row.n,row.over3,row.gained,row.lost)==(len(x),y.sum(),(old&~y).sum(),(~old&y).sum())
    print('Checked C geometry, relative phases, four reference levels and six candidates at both frequencies.')

if __name__=='__main__':run('generate' in sys.argv[1:])
