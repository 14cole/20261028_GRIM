"""Paired same-machine dense and factored updates. Check both cap and final fields."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_9'))
from assess import data,db,frame,report,c,costs
from finer import operands

def refs(shape,f):
    name={'A':'full','B':'swept'}[shape]
    if f==5:
        _,a,x,_=operands(f,name)
    else:
        a,x,_=data(name,f)
    return a,x

def write(folder,file,d,make):
    path=folder/file
    if make:d.to_csv(path,index=False)
    pd.testing.assert_frame_equal(d,pd.read_csv(path),rtol=2.e-9,atol=1.e-11,check_dtype=False)

def pair(shape,f):
    result={}
    for method in ['compact','direct']:
        with np.load(HERE/f'fields_5_{f}_12_{shape}_{method}.npz') as q:
            result[method]={k:q[k] for k in q}
    b,a=result.values()
    assert int(a['GHz'])==int(b['GHz'])==f
    for k in ('root_xyz','rows','triangles','meridian','mode','ends','seams','shape','GHz'):
        np.testing.assert_array_equal(a[k],b[k])
    assert a['mode'].tolist()==[16,24] and int(a['meridian'])==550
    for r in (a,b):
        assert max(r['residual'])<1.e-9 and max(r['sym'])<1.e-9 and r['audit'][:,-1].max()<1.e-9
    ranks=b['compression']
    assert not a['compression'].size and ranks.shape==(25,7)
    np.testing.assert_array_equal(ranks[:,0],np.arange(25))
    assert ranks[:,3:5].max()<5.e-10
    return result

def run(make=False):
    frames=[];test=[];speed=[];sv=[]
    for shape in ['A','B']:
        for f in [3,5]:
            base,v=refs(shape,f)
            ref=db(np.stack(list(base.values())))
            d=frame(shape,f,ref)
            raw=pair(shape,f)
            b,a=raw.values()
            np.testing.assert_allclose(a['amp'][-1],v['coupled'],atol=2e-9,rtol=1e-8)
            for mode,(h,r,l,er,el,ts,tu) in enumerate(b['compression']):
                sv.append(dict(shape=shape,GHz=f,mode=mode,rank_plus=int(r),rank_minus=int(l),
                               err_plus=er,err_minus=el,interpolation_cpu_s=ts,update_cpu_s=tu))
            for j,h in enumerate(a['mode']):
                ya,yb=a['amp'][j],b['amp'][j]
                rel=lambda k:np.linalg.norm(a[k][j]-b[k][j])/np.linalg.norm(a[k][j])
                assert rel('amp')<1e-8 and rel('root')<1.e-7
                assert abs(db(yb)-db(ya)).max()<1.e-6
                d[f'diff_{h}_dB']=(db(yb)-db(ya)).ravel()
                d[f'diff_{h}_deg']=np.angle(yb/ya,deg=True).ravel()
                d[f'diff_{h}_m']=abs(yb-ya).ravel()
                test.append(dict(shape=shape,GHz=f,cap=h,rel_field=rel('amp'),rel_root=rel('root'),
                   max_dB=abs(db(yb)-db(ya)).max(),max_phase_deg=abs(np.angle(yb/ya,deg=True)).max(),
                   max_field_m=abs(yb-ya).max(),max_root=abs(a['root'][j]-b['root'][j]).max(),
                   flags_changed=np.count_nonzero((abs(db(yb)-ref[0])>3)!=(abs(db(ya)-ref[0])>3))))
            values={}
            for k,q in raw.items():
                x=q['amp'][-1]
                values[k]=c.record(d,ref,k,x)
                d[k+'_phase_deg']=np.angle(x/base['D' if f==5 else 'd'],deg=True).ravel()
                speed.append(costs(q,k,shape=shape,GHz=f))
            for k in ('po','option'):
                values[k]=c.record(d,ref,k,v[k])
            frames.append(d)
            if make:
                c.chart(HERE,'level',shape,f,ref,{k:values[k] for k in ['po','option','compact']},3,ref_name='Whole D')
                c.chart(HERE,'roundoff',shape,f,db(a['amp'][-1:]),{'compressed':values['compact']},1.e-10,ref_name='Direct product')
    cols=['compact','direct','po','option']
    if make:report(HERE,frames,cols,baseline='direct')
    else:
        write(HERE,'levels.csv',pd.concat(frames,ignore_index=True),False)
        x=pd.read_csv(HERE/'levels.csv')
        for row in pd.read_csv(HERE/'by_run.csv').itertuples():
            z=x[(x['shape']==row.shape)&(x.GHz==row.GHz)]
            if row.scope=='screened':z=z[z.screened]
            a,b=abs(z.direct_dB)>3,abs(z[row.method+'_dB'])>3
            assert (row.n,row.over3,row.gained,row.lost)==(len(z),b.sum(),(a&~b).sum(),(~a&b).sum())
    for name,rows in [('timing',speed),('ranks',sv),('agreement',test)]:
        write(HERE,name+'.csv',pd.DataFrame(rows),make)
    print('Verified direct vs compressed updates at both caps on both shapes and frequencies.')
if __name__=='__main__':run('generate' in sys.argv[1:])
