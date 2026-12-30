"""Verify every MFIE archive, six distinct channels, depths, changes and series controls."""
import sys
from metrics import HERE,EL,AZ,controls,check_file,frame,summary,write,plots,db
import numpy as np
import pandas as pd

def run(make):
    groups={'spheres':['ball'+r+'_'+str(p) for r in ['.046','.1016'] for p in [6,8]],
            'hull':['coarse','medium','fine','rim8','rim12','audit','rim16'],
            'lower':['lower'+str(f)+'_'+str(g) for f in [3,5] for g in [4,12]]}
    tr=[];raw=[];fields={};orders=[]
    for tag,names in groups.items():
        for name in names:
            a,m,c=check_file(HERE/(name+'.npz'))
            r=controls(c['GHz'],c['shape'])
            if tag=='spheres':
                np.testing.assert_allclose(r[0],r[1],rtol=1.e-11,atol=1.e-14)
                assert np.max(abs(a/r[0]-1))<2.e-5
            fields[name]=a
            x=frame(c,a,r)
            x['depth_bin']=10*(x.overall_depth_dB//10)
            raw.append(x)
            tr.append(c)
            for cap in ([16,20,24] if tag=='lower' else [24,28,32,36,38]):
                if cap>=len(m):continue
                b=m[:cap+1].sum(0)
                orders.append(dict(case=name,cap=cap,max_delta_dB=np.max(abs(db(b)-db(a))),
                    max_phase_deg=np.max(abs(np.angle(b/a,deg=True))),max_mm=np.max(abs(b-a))*1000))
    q=pd.concat(raw,ignore_index=True)
    d=pd.DataFrame(dict(az_deg=AZ)).merge(q,how='cross')
    assert not d.duplicated(['case','el_deg','pol','az_deg']).any()
    assert len(d)==len(fields)*432
    comparisons=[]
    for u,v in [('coarse','fine'),('medium','fine'),('medium','rim8'),('medium','rim12'),('medium','rim16'),
        ('rim8','rim12'),('rim12','audit'),('rim12','rim16'),('lower3_4','lower3_12'),('lower5_4','lower5_12')]:
        a,b=[d[d.case==name].reset_index(drop=True) for name in [u,v]]
        e=abs(a.delta_dB);h=abs(b.delta_dB)
        np.testing.assert_allclose(a.ref_dBsm,b.ref_dBsm)
        comparisons.append(dict(first=u,second=v,gain=((e>3)&(h<=3)).sum(),lost=((e<=3)&(h>3)).sum(),
              worse=(h>e+1.e-6).sum(),max_dB=max(abs(a.level_dBsm-b.level_dBsm)),
              max_phase_deg=abs(np.angle(fields[v]/fields[u],deg=True)).max(),
              cpu_change_s=next(x['cpu_s'] for x in tr if x['case']==v)-next(x['cpu_s'] for x in tr if x['case']==u),
              peak_change_MiB=next(x['peak_MiB'] for x in tr if x['case']==v)-next(x['peak_MiB'] for x in tr if x['case']==u)))
    result=summary(d,['case'])
    for fn,y in [('levels.csv.gz',d),('unique.csv',q),('summary.csv',result),
        ('timing.csv',pd.DataFrame(tr)),('depth.csv',summary(d,['case','depth_bin'])),
        ('comparison.csv',pd.DataFrame(comparisons)),('caps.csv',pd.DataFrame(orders))]:
        write(HERE,fn,y,make)
    if make:
        for name,names in [('spacing',['coarse','medium','fine']),('corners',['medium','rim8','rim12','rim16']),
             ('last',['rim12','audit','rim16']),('small_ball',groups['spheres'][:2]),('large_ball',groups['spheres'][2:]),
             ('three',groups['lower'][:2]),('five',groups['lower'][2:])]:
            header={'small_ball':'46 mm radius','large_ball':'101.6 mm radius','three':'3 GHz','five':'5 GHz'}.get(name,'10 GHz')
            plots(HERE/(name+'.png'),d,names,header)
        print(result.round(6).to_string(index=False))
    print('Verified',len(fields),'MFIE fields, analytic sphere series, meridian endpoints, angular orders and',len(d),'signed levels.')
if __name__=='__main__':run('generate' in sys.argv[1:])
