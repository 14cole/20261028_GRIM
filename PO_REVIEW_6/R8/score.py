"""Test ranking on opposite ends of a fixed-span tip translation family."""
import itertools,sys
from pathlib import Path
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R5'))
import vehicle as g
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_5'))
import compare as c
c.AZ,c.EL=g.AZ,g.EL

def average(x,width):
    p=abs(x)**2
    if width:
        m=width//5
        p=sum((.5 if i in [0,m] else 1.)*np.roll(p,-i,axis=1) for i in range(m+1))/m
    return 10*np.log10(4*np.pi*p)

def run(fine=False):
    dest=HERE/'refined' if fine else HERE
    dest.mkdir(exist_ok=True)
    cases={};levels=[];timing=[]
    az,e,pol=np.meshgrid(c.AZ,c.EL,['VV','HH'],indexing='ij')
    for j in range(4 if fine else -3,8):
        with np.load(HERE/f'variant_{j}.npz') as z:
            w=np.concatenate([z['amp3'],z['amp2'],z['amp2_flip'],z['po'][None],z['option'][None]])
            timing.append(dict(shift_mm=j,**{name:z[name].item() for name in z.files if z[name].size==1}))
        if fine:
            with np.load(HERE/f'fine_{j}.npz') as z:
                w=np.concatenate([z['amp4'],w[:2],z['amp3'],w[-2:]])
                timing[-1]=dict(shift_mm=j,**{name:z[name].item() for name in z.files if z[name].size==1})
        cases[j]=w
        r=average(w,0)
        depth=r[0].max(axis=0)-r[0]
        d=pd.DataFrame(dict(shape=f'tip {j:+d} mm',GHz=3,az_deg=az.ravel(),el_deg=e.ravel(),pol=pol.ravel(),
            ref_dBsm=r[0].ravel(),depth_dB=depth.ravel(),depth_from_dB=10*(depth.ravel()//10),
            range_dB=np.ptp(r[:6],axis=0).ravel()))
        d['screened']=d.range_dB<=.5
        for m,v in zip(['po','option'],w[-2:]):c.record(d,r[:6],m,v)
        levels.append(d)
        c.chart(dest,'cuts',str(j),3,r[:6],{'PO':r[6],'Option':r[7]},3.)
    c.report(dest,levels,['po','option'],'po')
    pd.DataFrame(timing).to_csv(dest/'timing.csv',index=False)
    pairs=[]
    for width in [0,5,10,30]:
        y={k:average(v,width) for k,v in cases.items()}
        if width==0:
            draw_pair(dest,y[7]-y[4])
        for a,b in itertools.combinations(y,2):
            u,v=y[a],y[b]
            diff=v-u
            span=np.maximum(np.ptp(v[:6],axis=0),np.ptp(u[:6],axis=0))
            sign=(diff[:6].min(0)>0)|(diff[:6].max(0)<0)
            depth=u[0].max(0)-u[0]
            use='first' if b<=3 else ('held' if a>=4 else 'cross')
            x=pd.DataFrame(dict(a_mm=a,b_mm=b,set=use,width_deg=width,az_start=az.ravel(),el_deg=e.ravel(),pol=pol.ravel(),
                   depth_dB=depth.ravel(),change_dB=diff[0].ravel(),min_change_dB=diff[:6].min(0).ravel(),
                   max_change_dB=diff[:6].max(0).ravel(),same_sign=sign.ravel(),max_range=span.ravel()))
            for name,delta in zip(['po','option'],diff[-2:]):
                x[name+'_dB']=delta.ravel()
            pairs.append(x)
    pairs=pd.concat(pairs,ignore_index=True)
    pairs.to_csv(dest/'pairs.csv.gz',index=False,compression={'method':'gzip','compresslevel':4,'mtime':0})
    res=[]
    for name in ('po','option'):
        d=pairs.copy()
        d['prediction']=d[name+'_dB']
        d['correct']=d.prediction*d.change_dB>0
        d['over3']=abs(d.prediction-d.change_dB)>3
        d['gap_mm']=d.b_mm-d.a_mm
        d['method']=name
        d['size_dB']=pd.cut(abs(d.prediction),bins=[0,.25,.5,1,2,3,np.inf],right=False).astype(str)
        d['depth_from_dB']=10*(d.depth_dB//10)
        res.append(d)
    r=pd.concat(res,ignore_index=True)
    r=pd.concat([r.assign(scope='raw'),r[r.same_sign].assign(scope='agreement'),
                 r[r.same_sign&(r.max_range<=.5)].assign(scope='screened')],ignore_index=True)
    for file,by in [('ranking',[]),('size',['size_dB']),('gap',['gap_mm']),('sector',['el_deg','pol']),('change_depth',['depth_from_dB'])]:
        a=r.groupby(['method','scope','set','width_deg']+by).agg(n=('correct','size'),correct=('correct','sum'),
                 fraction=('correct','mean'),over3=('over3','sum')).reset_index()
        a.to_csv(dest/f'{file}.csv',index=False)
        if not by:print(a[a['set']=='held'].to_string(index=False))

def draw_pair(dest,change):
    fig,axes=c.plt.subplots(2,3,figsize=(14,6.4),sharex=True,layout='constrained')
    for j,e in enumerate(c.EL):
        for k,pol in enumerate(['VV','HH']):
            ax=axes[k,j]
            ax.axhline(0,color='#486079',lw=.85)
            d=change[:,:,j,k]
            ax.fill_between(c.AZ,d[:6].min(0),d[:6].max(0),color='#d8e4f2',label='Six whole-body solutions')
            for idx,name,color,style in [(0,'Whole EFIE','#122b49','-'),(6,'PO','#c45321','--'),(7,'Option','#167755','-.')]:
                ax.plot(c.AZ,d[idx],color=color,ls=style,lw=1.75,label=name)
            ax.grid(alpha=.22)
            ax.set_title(f'{pol}   /   {e:g}° elevation')
            ax.spines[['top','right']].set_visible(False)
            ax.set_xlim(0,360)
            ax.set_xticks(range(0,361,60))
            if j==0:ax.set_ylabel('Change in level (dB)')
            if k==1:ax.set_xlabel('Azimuth (degrees)')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=4,frameon=False,
               title='3 GHz   /   Tip at +7 mm minus tip at +4 mm')
    fig.savefig(dest/'change.png',dpi=130)
    c.plt.close(fig)

if __name__=='__main__':
    run()
    run(True)
