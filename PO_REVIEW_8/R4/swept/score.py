"""Reference excludes the candidate's grid on the reserved full-size shape."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
from study import *
spec={'nominal':'6_5_12_std','lower':'5_5_12_std','flip':'5_5_12_flip','trial':'4_5_8_reduced'}
def score():
    fields={};rows=[]
    for m,stem in spec.items():
        with np.load(HERE/('fields_'+stem+'.npz')) as a:
            fields[m]=a['amp']
            rows.append(costs(a,m))
    ref=db(np.concatenate([fields[k][::-1] for k in ('nominal','lower','flip')]))
    d=frame('swept',5,ref)
    v={m:x[-1] for m,x in fields.items()}
    for m in ('po','option'):
        with np.load(HERE/(m+'_3.npz')) as a:
            v[m]=a['amp'][:,:,0]
            rows.append(costs(a,m))
    levels={k:c.record(d,ref,k,x) for k,x in v.items()}
    d['trial_cap_dB']=(db(fields['trial'][0])-levels['trial']).ravel()
    for i,x in enumerate(ref):d['control'+str(i)+'_dBsm']=x.ravel()
    report(HERE,[d],list(v))
    pd.DataFrame(rows).to_csv(HERE/'timing.csv',index=False)
    for tag,keys in [('test',['po','option','trial']),('grids',['lower','flip','trial'])]:
        c.chart(HERE,tag,'swept',5,ref,{k:levels[k] for k in keys},3,ref_name='Band 6, shell 12')
if __name__=='__main__':score()
