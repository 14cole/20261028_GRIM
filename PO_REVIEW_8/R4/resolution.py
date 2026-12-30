"""Full-size sensitivity of the reduced solver to one choice at a time."""
from score import *

def compare():
    out=HERE/'resolution'
    out.mkdir(exist_ok=True)
    costs_run=[];frames=[]
    for j,f in enumerate([3,5]):
        r=db(reference('full',f))
        d=frame('full',f,r)
        v={}
        for m in ['po','option']:
            with np.load(HERE/f'{m}_3.npz') as a:
                v[m]=a['amp'][:,:,j]
                if not j:costs_run.append(costs(a,m,GHz='3+5'))
                d[m+'_list_change_dB']=(db(v[m])-db(read(HERE.parent/'R2'/f'{m}_3.npz')[:,:,j])).ravel()
        cases={'medium':(3,8,'reduced'),'combined':(4,10,'M16')}
        if f==5:cases.update(modes=(3,8,'M24'),band=(4,8,'M16'),shell=(3,10,'M16'))
        for m,(n,p,t) in cases.items():
            with np.load(HERE/f'fields_{n}_{f}_{p}_{t}.npz') as a:
                v[m]=a['amp'][-1]
                costs_run.append(costs(a,m,GHz=f))
        l={m:c.record(d,r,m,a) for m,a in v.items()}
        c.chart(out,'scale','full',f,r,{k:l[k] for k in ['po','option','combined']},3,ref_name='Band 5, shell 12')
        if f==5:c.chart(out,'vary','full',f,r,{k:l[k] for k in ['modes','band','shell']},3,ref_name='Band 5, shell 12')
        frames.append(d)
    report(out,frames,['po','option','medium','combined'])
    (out/'five').mkdir(exist_ok=True)
    report(out/'five',[frames[1]],list(v),'medium')
    pd.DataFrame(costs_run).to_csv(out/'timing.csv',index=False)
if __name__=='__main__':compare()
