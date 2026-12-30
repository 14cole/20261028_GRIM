"""Mesh and mode controls on the large PEC model. No use of PO in the selection."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R5'))
import vehicle as g
sys.path.insert(0,str(HERE.parent))
import charting as c
c.AZ,c.EL=g.AZ,g.EL

def run():
    frames=[];diag=[];timing=[]
    p={}
    for name in ['po','option']:
        with np.load(HERE/f'{name}_3.npz') as z:
            p[name]=z['amp']
            timing.append(dict(name=name,**{k:z[k].item() for k in z.files if k!='amp'}))
    for j,f in enumerate([3,5,10]):
        M=24 if f!=10 else 40
        ref={}
        for n,extra in [(2,''),(3,''),(4,''),(3,'_flip'),(5,''),(4,'_double')]+([(3,'_double')] if f==10 else []):
            with np.load(HERE/f'full_{n}_{f}_{M}{extra}.npz') as z:
                assert z['mode'][-1]==M
                last=c.db(z['amp'][-1])
                ref[str(n)+extra]=z['amp'][-1]
                if n==4 and not extra:
                    ref['tail']=z['amp'][-2]
                for k,h in enumerate(z['mode']):
                    q=z['amp'][k]
                    diag.append(dict(GHz=f,n=n,flip=extra=='_flip',double=extra=='_double',cap=h,
                          **{x:z[x].item() for x in ['triangles','rows','meridian','unique','kernel_bytes','projection']},
                          **{x:z[x][k] for x in ['sym','residual','cond','body_cond','cpu_s','wall_s','peak_MiB']},
                          max_tail_dB=abs(c.db(q)-last).max(),rotation=c.relative(np.roll(q,18,axis=0),q)))
        r=np.stack([c.db(ref[t]) for t in ['4','3','2','tail']])
        a,e,pol=np.meshgrid(c.AZ,c.EL,['VV','HH'],indexing='ij')
        span=np.ptp(r,axis=0)
        depth=r[0].max(axis=0)-r[0]
        df=pd.DataFrame(dict(shape='long',GHz=f,az_deg=a.ravel(),el_deg=e.ravel(),pol=pol.ravel(),depth_dB=depth.ravel(),
               ref_dBsm=r[0].ravel(),range_dB=span.ravel(),depth_from_dB=10*(depth.ravel()//10),screened=span.ravel()<=.5))
        vals={name:c.record(df,r,name,v[:,:,j]) for name,v in p.items()}
        for name in ['2','3','tail']:
            vals[name]=c.record(df,r,'grid'+name,ref[name])
        df['last_abs_dB']=abs(df.grid3_dB)
        df['early_abs_dB']=abs(df.grid3_dB-df.grid2_dB)
        more=np.concatenate([r,c.db(np.stack([ref['3_flip'],ref['5']]))])
        for name in ['3_flip','5']:vals[name]=c.record(df,r,'grid'+name,ref[name])
        df['range6_dB']=np.ptp(more,axis=0).ravel()
        df['screened6']=df.range6_dB<=.5
        c.chart(HERE,'extra','long',f,more,{'Flipped grid 3':vals['3_flip'],'Grid 5':vals['5']},.5,ref_name='Grid 4')
        df['fine_abs_dB']=abs(df.grid5_dB)
        df['po_vs5_dB']=df.po_dB-df.grid5_dB
        df['option_vs5_dB']=df.option_dB-df.grid5_dB
        df['double_dBsm']=c.db(ref['4_double']).ravel()
        df['double_dB']=df.double_dBsm-df.ref_dBsm
        checks=[*more,c.db(ref['4_double'])]
        if f==10:
            checks.append(c.db(ref['3_double']))
            df['double3_dBsm']=checks[-1].ravel()
            df['double3_vs3_dB']=df.double3_dBsm-df.grid3_dBsm
        final=np.stack(checks)
        df['range_all_dB']=np.ptp(final,axis=0).ravel()
        df['screen_all']=df.range_all_dB<=.5
        for name in ('po','option'):
            df[name+'_all_min_dB']=np.min(abs(vals[name]-final),axis=0).ravel()
            df[name+'_all_max_dB']=np.max(abs(vals[name]-final),axis=0).ravel()
        c.chart(HERE,'meridian','long',f,final,{'Finer body':checks[6],'Grid 5':vals['5']},.5,ref_name='Grid 4')
        frames.append(df)
        c.chart(HERE,'grid','long',f,r,{'Grid 2':vals['2'],'Grid 3':vals['3'],'Lower mode limit':vals['tail']},.5,ref_name='Grid 4')
        c.chart(HERE,'app','long',f,final,{'PO':vals['po'],'Option':vals['option']},3.,ref_name='Grid 4')
    d=c.report(HERE,frames,['po','option','grid2','grid3','gridtail','grid3_flip','grid5'],'po')
    pd.DataFrame(diag).to_csv(HERE/'timing.csv',index=False)
    pd.DataFrame(timing).to_csv(HERE/'tab.csv',index=False)
    d['po_miss']=abs(d.po_dB)>3
    d['option_miss']=abs(d.option_dB)>3
    d['po5']=abs(d.po_vs5_dB)>3
    d['option5']=abs(d.option_vs5_dB)>3
    d['gained']=d.po_miss&~d.option_miss
    d['lost']=~d.po_miss&d.option_miss
    d['worse']=abs(d.option_dB)>abs(d.po_dB)
    d['common']=d.groupby(['az_deg','el_deg','pol']).screen_all.transform('all')
    cross=[]
    for name,fr in [('all',d),('primary',d[d.screened]),('extra',d[d.screened6]),('strict',d[d.screen_all]),('common',d[d.common])]:
        a=fr.groupby(['GHz','el_deg','pol']).agg(n=('pol','size'),po=('po_miss','sum'),
              option=('option_miss','sum'),max_range=('range_dB','max'),max_range6=('range6_dB','max'),
              max_all=('range_all_dB','max'),po5=('po5','sum'),option5=('option5','sum'),gained=('gained','sum'),lost=('lost','sum'),
              worse=('worse','sum'),max_vs5_dB=('fine_abs_dB','max'))
        cross.append(fr.groupby(['GHz','depth_from_dB']).agg(n=('pol','size'),po=('po_miss','sum'),
                     option=('option_miss','sum'),po5=('po5','sum'),option5=('option5','sum')).reset_index().assign(scope=name))
        a.to_csv(HERE/(name+'_cuts.csv'))
        print(name,a.groupby('GHz').sum()[['n','po','option']])
    pd.concat(cross).to_csv(HERE/'sensitivity.csv',index=False)
    print(d.groupby('GHz')[['early_abs_dB','last_abs_dB','fine_abs_dB','range_dB']].agg(['median','max']))
if __name__=='__main__':run()
