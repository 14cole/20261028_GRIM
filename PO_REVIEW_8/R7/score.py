"""Power averages and signed rankings on a new nose and four withheld spans."""
from pathlib import Path
import sys,itertools,inspect
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from study import c,db
c.AZ=np.arange(90)
methods=['po','option','band2','band3']
def windows(x,w):
    if w==0:return x
    p=10**(x/10)
    return 10*np.log10(sum(np.roll(p,-i,axis=-3)*(.5 if i in (0,w) else 1) for i in range(w+1))/w)
def solve():
    cases={};cost=[];rows=[];pairs=[]
    for s in range(14,36,2):
        with np.load(HERE/f'span_{s}.npz') as a:
            base=np.concatenate([a[k] for k in ['whole3','whole2','whole2r']])
            x=[a[k] if k in ['po','option'] else a[k][-1] for k in methods]
            for m in ['whole2','whole2r','whole3']+methods:
                cost.append([s,m,int(a[(m if m not in ('po','option') else 'whole3')+'_triangles']),
                          *[float(a[m+'_'+j]) for j in ('cpu','wall','peak')]])
            cases['first',s]=db(np.concatenate([base,x]))
            if s>=28:
                with np.load(HERE/f'fine_{s}.npz') as z:
                    cases['fine',s]=db(np.concatenate([z['amp4'],a['whole3'],z['amp3'],x]))
                    for n in ['3','4']:
                        cost.append([s,'whole'+n+('r' if n=='3' else ''),int(z['triangles'+n]),
                                    *[float(z[j+n]) for j in ('cpu_s','wall_s','peak_MiB')]])
    pd.DataFrame(cost,columns=['span_mm','method','triangles','cpu_s','wall_s','peak_MiB']).to_csv(HERE/'cost.csv',index=False)
    az,el,pol=[x.ravel() for x in np.meshgrid(c.AZ,c.EL,['VV','HH'],indexing='ij')]
    for phase,start in [('first',14),('fine',28)]:
        for w in [0,2,5,10,30]:
            fields={};depth={}
            for s in range(start,36,2):
                v=windows(cases[phase,s],w)
                fields[s]=v.reshape(len(v),-1)
                ref=fields[s][:6]
                depth[s]=(v[0].max(0)-v[0]).ravel()
                d=pd.DataFrame(dict(test=phase,width_deg=w,span_mm=s,az_deg=az,el_deg=el,pol=pol,
                   ref_dBsm=ref[0],depth_dB=depth[s],range_dB=np.ptp(ref,axis=0)))
                for m,x in zip(methods,fields[s][6:]):
                    d[m+'_dBsm']=x
                    d[m+'_dB']=x-ref[0]
                rows.append(d)
            for s,t in itertools.combinations(fields,2):
                a,b=fields[s],fields[t]
                delta=b-a
                ref=delta[:6]
                ok=(np.ptp(a[:6],axis=0)<=.5)&(np.ptp(b[:6],axis=0)<=.5)
                same=(ref.min(0)>0)|(ref.max(0)<0)
                clear=(a[:6].max(0)<b[:6].min(0))|(a[:6].min(0)>b[:6].max(0))
                split='held' if s>=28 else 'train' if t<28 else 'cross'
                d=pd.DataFrame(dict(test=phase,split=split,width_deg=w,span1=s,span2=t,step_mm=t-s,
                  az_deg=az,el_deg=el,pol=pol,wrapped=az+w>=90,stable=ok,eligible=ok&same,disjoint=ok&clear,
                  weaker_depth_dB=np.maximum(depth[s],depth[t]),ref_dB=ref[0],low_dB=ref.min(0),high_dB=ref.max(0)))
                for m,x in zip(methods,delta[6:]):d[m+'_dB']=x
                y,z=delta[-2:]
                d['accept']=(y*z>0)&(abs(z)>=np.maximum(.05,2*abs(z-y)))
                pairs.append(d)
    l=pd.concat(rows,ignore_index=True)
    p=pd.concat(pairs,ignore_index=True)
    for name,d in [('levels',l),('pairs',p)]:
        d.to_csv(HERE/(name+'.csv.gz'),index=False,float_format='%.12g',compression={'method':'gzip','mtime':0,'compresslevel':4})
    summarize(l,p)
    plots(cases)

def summarize(l,p):
    l['depth_from_dB']=(l.depth_dB//10)*10
    l['screened']=l.range_dB<=.5
    l['split']=np.where(l.span_mm>=28,'held','train')
    ll=[]
    for m in methods:
        a=l[m+'_dB'].abs()
        b=l.po_dB.abs()
        ll.append(l.assign(method=m,over3=a>3,gained=(a<=3)&(b>3),lost=(a>3)&(b<=3),larger=a>b+1e-6))
    keys=['test','split','width_deg','method']
    pd.concat(ll).groupby(keys+['screened','el_deg','pol','depth_from_dB']).agg(n=('pol','size'),
        over3=('over3','sum'),gained=('gained','sum'),lost=('lost','sum'),larger=('larger','sum')).reset_index().to_csv(HERE/'depth.csv',index=False)
    both=[]
    for m in methods+['rule']:
        y=p[('band3' if m=='rule' else m)+'_dB']
        q=p.assign(method=m,margin=abs(y),kept=(p.accept if m=='rule' else True),correct=(p.ref_dB*y>0),
                   over3=abs(y-p.ref_dB)>3)
        both.append(q)
    a=pd.concat(both,ignore_index=True)
    a=a[a.eligible].copy()
    a['right']=a.kept&a.correct
    a['miss']=a.kept&a.over3
    a['depth_from_dB']=a.weaker_depth_dB//10*10
    def counts(x,extra):
        r=x.groupby(keys+extra).agg(eligible=('kept','size'),calls=('kept','sum'),right=('right','sum'),over3=('miss','sum')).reset_index()
        r['pct']=100*r.right/r.calls.replace(0,np.nan)
        return r
    for name,extra in [('rates',[]),('sectors',['el_deg','pol']),('steps',['step_mm']),('weak',['depth_from_dB'])]:
        counts(a,extra).to_csv(HERE/(name+'.csv'),index=False)
    counts(a[a.disjoint],[]).to_csv(HERE/'disjoint.csv',index=False)
    counts(a[~a.wrapped],[]).to_csv(HERE/'nowrap.csv',index=False)
    pd.concat([counts(a.assign(kept=a.kept&(a.margin>=h),right=a.right&(a.margin>=h),miss=a.miss&(a.margin>=h)),
                      ['el_deg','pol']).assign(min_dB=h) for h in [0.,.05,.25,.5,1.,2.,3.]]).to_csv(HERE/'thresholds.csv',index=False)

def plots(cases):
    src=inspect.getsource(c.chart).replace('0,360','0,90').replace('0,361,60','0,91,15')
    ns=vars(c).copy()
    exec(src,ns)
    for s in range(14,36,2):
        d=cases['fine' if s>=28 else 'first',s]
        ns['chart'](HERE,'look',str(s)+'mm',3,d[:6],{m:d[i] for m,i in [('PO',6),('Option',7),('Band 3',9)]},3)
    for w in [0,5,30]:
        d=windows(cases['fine',34],w)-windows(cases['fine',28],w)
        change=src.replace('dBsm','change (dB)').replace('Spread > 0.5 dB','Δ spread > 0.5 dB')
        exec(change,ns)
        ns['chart'](HERE,'delta',str(w)+'deg',3,d[:6],{m:d[i] for m,i in [('PO',6),('Option',7),('Band 3',9)]},3,ref_name='Whole, 34 minus 28 mm')
if __name__=='__main__':solve()
