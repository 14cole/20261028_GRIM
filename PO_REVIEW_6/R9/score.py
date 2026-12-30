"""Keep the experimental frequencies in Austin's data columns distinct."""
from study import *
import pandas as pd
import report
report.AZ=AZ
report.LABELS.update(m1='Measured',m2='Second measurement',po='Submitted PO',efie='External EFIE',archie='External CFIE')
def db(z):return 10*np.log10(4*np.pi*abs(z)**2)

def run():
    data=measurements()
    po=np.load(HERE/'po.npz')
    rows=[];timing=[]
    for i,f in enumerate(po['frequency']):
        k=1 if (1,f) in data else 2
        ref=data[k,f]
        fields={'m1':ref,'po':db(po['amp'][:,i])}
        if k==1 and (2,f) in data:fields['m2']=data[2,f]
        if f in (5.125,5.15):
            full=[]
            for n in (3,2):
                z=np.load(HERE/f'whole_{n}_{f}.npz')
                full.extend(db(z['amp']))
                timing.append(dict(GHz=f,n=n,**{k:z[k].item() for k in ('cpu_s','wall_s','peak_MiB')}))
            fields['efie'],fields['archie']=full[:2]
            model=np.ptp(full,axis=0)
        else:model=np.full(ref.shape,np.nan)
        cut={}
        for j,p in enumerate(('VV','HH')):
            cut[p]={name:a[:,j] for name,a in fields.items()}
            a=pd.DataFrame(dict(GHz=f,measured_model='m'+str(k),raw_GHz=f/k,az_deg=AZ,el_deg=0.,pol=p,
                depth_dB=ref[:,j].max()-ref[:,j],solver_range_dB=model[:,j],
                new_angle=(AZ*2)%1!=0,measured_dBsm=ref[:,j]))
            for name,x in fields.items():
                if name=='m1':continue
                col='cfie' if name=='archie' else name
                a[col+'_dBsm']=x[:,j]
                a[col+'_dB']=x[:,j]-ref[:,j]
            rows.append(a)
        report.plots(f,cut,title=f'Austin IIIA  /  m{k}  /  equivalent',out=HERE)
    d=pd.concat(rows,ignore_index=True)
    old=pd.read_csv(BASE/'PO_REVIEW_2/R5/levels.csv')
    d=d.merge(old[['GHz','az_deg','pol','m1','po_4536']],on=['GHz','az_deg','pol'],how='left',validate='one_to_one')
    matched=d[d.m1.notna()]
    assert len(matched)==2166
    np.testing.assert_allclose(matched.measured_dBsm,matched.m1,atol=1.e-8,rtol=0)
    d['po_move_dB']=d.po_dBsm-d.po_4536
    d['depth_from_dB']=10*(d.depth_dB//10)
    d.to_csv(HERE/'levels.csv',index=False)
    pd.DataFrame(timing).to_csv(HERE/'timing.csv',index=False)
    stats=[]
    for m in ['po','efie','cfie','m2']:
        w=d[d[m+'_dB'].notna()].copy()
        w['abs_err']=abs(w[m+'_dB'])
        w['method']=m
        w['over3']=w.abs_err>3
        stats.append(w)
    v=pd.concat(stats,ignore_index=True)
    for file,by in [('summary',['GHz','pol']),('depth',['GHz','pol','depth_from_dB']),('totals',['GHz'])]:
        t=v.groupby(['method']+by).agg(n=('over3','size'),miss=('over3','sum'),max_abs=('abs_err','max'),median_abs=('abs_err','median'))
        t.to_csv(HERE/(file+'.csv'))
        if file=='totals':print(t)
    left=d[d.GHz==5.125].set_index(['az_deg','pol'])
    right=d[d.GHz==5.15].set_index(['az_deg','pol'])
    table=left[['depth_dB']].copy()
    for m in ['measured','efie','cfie','po']:table[m+'_change_dB']=right[m+'_dBsm']-left[m+'_dBsm']
    table['change_error_dB']=table.efie_change_dB-table.measured_change_dB
    table['both_screened']=(left.solver_range_dB<=.5)&(right.solver_range_dB<=.5)
    table.to_csv(HERE/'paired.csv')
    print('paired',table.abs().max(),(table.abs()>3).sum())
    matched=d[d.m1.notna()]
    print('legacy PO',len(matched),matched.po_move_dB.abs().max(),sum(matched.po_4536.sub(matched.m1).abs()>3),
                   sum(matched.po_dB.abs()>3))
    print('new half-step PO',d[d.new_angle].groupby('GHz').po_dB.agg(lambda a:sum(abs(a)>3)))
    print('PO cost',*[float(po[k]) for k in ['cpu_s','wall_s','peak_MiB']])
    for f in [5.125,5.15]:
        z=d[d.GHz==f]
        b=z[z.solver_range_dB<=.5]
        print(f,len(b),sum(abs(b.efie_dB)>3),sum(abs(b.cfie_dB)>3))
        print(z.loc[z.efie_dB.abs().idxmax()].to_dict())
if __name__=='__main__':run()
