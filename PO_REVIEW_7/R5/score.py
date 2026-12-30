"""Full-size fixed-seam sensitivity tests. Only the coupled solves determine eligibility."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
PREV=HERE.parents[1]/'PO_REVIEW_6'
sys.path.insert(0,str(PREV))
import charting as c
c.AZ,c.EL=np.arange(0.,360.,5.),np.array([-60.,0.,60.])
METHODS=['PO','option']

def comparisons(f):
    M=40 if f==10 else 24
    old=PREV/'R7'/f'full_4_{f}_{M}_double.npz'
    names=[(4,8,'std'),(4,12,'std'),(5,12,'std'),(6,12,'std'),(5,12,'flip')]
    names.append((5,12,'quad'))
    names.extend([(4,16,'std'),(5,16,'std')] if f==10 else [(5,8,'std')])
    costs=[]
    levels={}
    for n,p,tag in names:
        archived=(n,p)==(4,8)
        path=old if archived else HERE/f'fields_{n}_{f}_{p}_{tag}.npz'
        with np.load(path) as d:
            assert d['mode'][-1]==M and d['mode'][-2]==M-8
            np.testing.assert_allclose(d['seams'],[.2159,.0381],atol=1e-10,rtol=0)
            name=f'g{n}p{p}'+(tag if tag!='std' else '')
            levels[name]=c.db(d['amp'][-1])
            if name=='g5p12':
                levels['lower']=c.db(d['amp'][-2])
            row=dict(GHz=f,grid=name,source='Round 6' if archived else 'Round 7',n=n,p=p,
                cap=M,**{k:d[k].item() for k in ['triangles','rows','ends','meridian','kernel_bytes','projection']},
                **{k:d[k][-1] for k in ['cond','body_cond','residual','sym','cpu_s','wall_s','peak_MiB']})
            if not archived:row.update(band_mm=float(d['band_mm']),audit_max=d['audit'][:,-1].max())
            costs.append(row)
    keep=['g5p12','g4p12','g6p12','g5p12flip','g5p12quad','lower']+(['g4p16','g5p16'] if f==10 else ['g4p8','g5p8'])
    r=np.stack([levels[k] for k in keep])
    span=np.ptp(r,axis=0)
    extended=np.ptp(np.stack(list(levels.values())),axis=0)
    depth=r[0].max(0)-r[0]
    a,e,pol=np.meshgrid(c.AZ,c.EL,['VV','HH'],indexing='ij')
    df=pd.DataFrame(dict(shape='full',GHz=f,az_deg=a.ravel(),el_deg=e.ravel(),pol=pol.ravel(),
                         ref_dBsm=r[0].ravel(),depth_dB=depth.ravel(),depth_from_dB=10*(depth.ravel()//10),
                         range_dB=span.ravel(),screened=span.ravel()<=.5,
                         extended_dB=extended.ravel(),extended=extended.ravel()<=.5))
    for name,x in levels.items():
        df[name+'_dBsm']=x.ravel()
        df[name+'_dB']=(x-r[0]).ravel()
    pairs=[('g4p8','g4p12'),('g4p12','g5p12'),('g5p12','g6p12'),('g5p12','g5p12flip'),('lower','g5p12'),('g5p12','g5p12quad')]
    pairs+=([('g4p12','g4p16'),('g5p12','g5p16'),('g4p16','g5p16')] if f==10
            else [('g5p8','g5p12'),('g4p8','g5p8')])
    sensitivity=[]
    for x,y in pairs:
        delta=abs(levels[y]-levels[x])
        for sector,mask in [('all',e<100),('oblique',e!=0),('broadside',e==0)]:
            z=delta[mask]
            sensitivity.append(dict(GHz=f,sector=sector,first=x,second=y,n=z.size,
                within_half=(z<=.5).sum(),over3=(z>3).sum(),median_abs_dB=np.median(z),max_abs_dB=z.max()))
    return r,df,levels,costs,sensitivity

def run(plots=True):
    frames=[];costs=[];effects=[];apps=[]
    for name in METHODS:
        with np.load(HERE/(name.lower()+'_3.npz')) as d:
            apps.append(dict(method=name,**{k:d[k].item() for k in d if k!='amp'}))
    for j,f in enumerate([3,5,10]):
        r,df,x,counts,sens=comparisons(f)
        costs.extend(counts)
        effects.extend(sens)
        lines={}
        for name in METHODS:
            file=name.lower()+'_3.npz'
            with np.load(HERE/file) as d, np.load(PREV/'R7'/file) as old:
                a=d['amp'][:,:,j]
                z=lines[name]=c.record(df,r,name,a)
                prev=c.db(old['amp'][:,:,j])
                df[name+'_previous_dBsm']=prev.ravel()
                df[name+'_revision_dB']=(z-prev).ravel()
        frames.append(df)
        if plots:
            def plot(prefix,curves,threshold=.5):
                c.chart(HERE,prefix,'full',f,r,curves,threshold,ref_name='Band 5, shell 12')
            plot('tab',lines,3.)
            plot('band',{'Band 4':x['g4p12'],'Band 6':x['g6p12'],'Flip 5':x['g5p12flip']})
            alt=['g4p16','g5p16'] if f==10 else ['g4p8','g5p8']
            plot('shell',{k:x[k] for k in alt+['lower']})
            plot('integration',{'Finer quadrature':x['g5p12quad'],'Lower mode limit':x['lower']})
            if f==10:plot('older',{'Band 4, shell 8':x['g4p8'],'Band 4, shell 12':x['g4p12']})
    data=c.report(HERE,frames,METHODS,'PO')
    same=data.groupby(['az_deg','el_deg','pol']).screened.transform('all')
    both=data[data.GHz<10].groupby(['az_deg','el_deg','pol']).screened.transform('all').reindex(data.index,fill_value=False)
    out=[]
    for scope,mask in [('all',data.GHz>0),('screened',data.screened),('extended',data.extended),('common',same),('common35',both)]:
        sel=data[mask]
        for group in [['GHz'],['GHz','el_deg','pol'],['GHz','depth_from_dB','pol'],['GHz','broadside']]:
            for key,v in sel.assign(broadside=sel.el_deg==0).groupby(group):
                for name in METHODS:
                    e=v[name+'_dB'].abs()
                    b=v.PO_dB.abs()
                    out.append(dict(scope=scope,**dict(zip(group,key)),method=name,n=len(v),
                      over3=(e>3).sum(),over3_every=(v[name+'_best_dB']>3).sum(),over3_any=(v[name+'_worst_dB']>3).sum(),
                      gained=((e<=3)&(b>3)).sum(),lost=((e>3)&(b<=3)).sum(),worse=(e>b+1e-6).sum(),
                      median_abs_dB=e.median(),max_abs_dB=e.max()))
    for title,rows in [('sensitivity',effects),('timing',costs),('tab',apps),('cuts',out)]:
        pd.DataFrame(rows).to_csv(HERE/(title+'.csv'),index=False)

if __name__=='__main__':
    run('--tables' not in sys.argv)
