"""Prospective test on two pairs sharing the new C drawing, with the R9 rule frozen."""
from pathlib import Path
import sys
import importlib.util
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
P=HERE.parent
def module(name,path):
    sys.path.insert(0,str(path.parent))
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
r1=module('speed',P/'R1/check.py')
r5=module('held',P/'R5/check.py')
r9=module('policy',P.parent/'PO_REVIEW_9/R6/check.py')
power=r9.power
c=r9.c
methods=['po','option','reduced','denser']

def drawing(k,f):
    if k=='C':
        ref,x,*_=r5.data(f)
    else:
        ref,x=r1.refs(k,f)
        x['denser']=r1.pair(k,f)['compact']['amp'][-1]
    return ref,x

def changes(k,f,width,a,b):
    ar,av=a
    br,bv=b
    x,y=[np.stack([power(w,width) for w in ref.values()]) for ref in [ar,br]]
    t,p,q=np.meshgrid(c.AZ,c.EL,['VV','HH'],indexing='ij')
    z=y[0]-x[0]
    minchange=y.min(0)-x.max(0)
    maxchange=y.max(0)-x.min(0)
    steady=(np.maximum(np.ptp(x,axis=0),np.ptp(y,axis=0))<=.5)
    clear=steady&(minchange*maxchange>0)
    d=pd.DataFrame(dict(pair=k+'C',GHz=f,width=width,az_deg=t.ravel(),el_deg=p.ravel(),pol=q.ravel(),
                       steady=steady.ravel(),eligible=clear.ravel(),change_dB=z.ravel(),min_dB=minchange.ravel(),
                       max_dB=maxchange.ravel()))
    for label,w in ((k,x),('C',y)):
        name='initial' if label==k else 'C'
        d[name+'_dBsm']=w[0].ravel()
        d[name+'_range_dB']=np.ptp(w,0).ravel()
        d[name+'_depth_dB']=(w[0].max(0)-w[0]).ravel()
    d['depth_bin']=10*(np.maximum(d.initial_depth_dB,d.C_depth_dB)//10)
    for method in methods:
        u,v=power(av[method],width),power(bv[method],width)
        for name,raw in [('initial_dBsm',u),('C_dBsm',v),('initial_dB',u-x[0]),('C_dB',v-y[0]),
                         ('change_dB',v-u),('error_dB',v-u-z),('right',(v-u)*z>0)]:
            d[method+'_'+name]=raw.ravel()
    lo,hi=d.reduced_change_dB,d.denser_change_dB
    d['paired']=(lo*hi>0)&(abs(hi)>=.05)&(abs(hi)>=2*abs(hi-lo))
    d['floor05']=d.paired&(abs(hi)>=.5)
    return d

def chart(x,k,f):
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(6,3,figsize=(15,11),layout='constrained',sharex=True,
                         gridspec_kw={'height_ratios':[1.3,1.,1.]*2})
    for i,pol in enumerate(['VV','HH']):
        for j,e in enumerate(c.EL):
            t=x[(x.pol==pol)&(x.el_deg==e)]
            az=t.az_deg
            ax,mid,lo=axes[3*i:3*i+3,j]
            ax.set_title(f'{f} GHz    {pol}    {e:g}° elevation')
            ax.plot(az,t.initial_dBsm,label=k+' whole',color='#122b49')
            ax.plot(az,t.C_dBsm,label='C whole',color='#167755')
            mid.fill_between(az,t.min_dB,t.max_dB,color='#c6d4e1')
            mid.plot(az,t.change_dB,color='#13293d',lw=2,label='C − '+k)
            mid.scatter(az[~t.eligible],t.change_dB[~t.eligible],marker='x',s=15,color='black',label='Excluded')
            lo.axhspan(-3,3,color='#e0f1ed')
            for m,color,style in zip(methods,['#bc501e','#762e8a','#007993','#202e59'],['--',':','-','-.']):
                mid.plot(az,t[m+'_change_dB'],color=color,ls=style,lw=1.15,label=m)
                lo.plot(az,t[m+'_error_dB'],color=color,ls=style,lw=1.15)
            for z,label in zip((ax,mid,lo),('Level (dBsm)','Change (dB)','Signed error (dB)')):
                if not j:z.set_ylabel(label)
                z.grid(alpha=.22)
                z.set_xticks(range(0,361,60))
                z.set_xlim(0,360)
            if i:lo.set_xlabel('Azimuth (degrees)')
    fig.legend(handles=[*axes[0,0].lines,*axes[1,0].lines,axes[1,0].collections[1]],
               loc='outside upper center',ncol=8,frameon=False)
    fig.savefig(HERE/f'pair_{k}C_{f}.png',dpi=125)
    plt.close(fig)

def aggregate(raw,by):
    result=[]
    for row,x in raw.groupby(by):
        for label in methods+['paired','floor05']:
            pred='denser' if label not in methods else label
            chose=x[label] if label not in methods else np.ones(len(x),bool)
            w=x[x.eligible&chose]
            v=abs(w[pred+'_error_dB'])
            po=abs(w.po_error_dB)
            result.append(dict(zip(by,row),method=label,total=len(x),steady=x.steady.sum(),eligible=x.eligible.sum(),
                called=chose.sum(),judged=len(w),right=w[pred+'_right'].sum(),wrong=(~w[pred+'_right']).sum(),
                over3=(v>3).sum(),initial_over3=(abs(w[pred+'_initial_dB'])>3).sum(),
                C_over3=(abs(w[pred+'_C_dB'])>3).sum(),gained=((po>3)&(v<=3)).sum(),
                lost=((po<=3)&(v>3)).sum(),worse=(v>po+1.e-6).sum(),max_abs_dB=v.max()))
    return pd.DataFrame(result)
def run(draw=False):
    parts=[]
    for f in (3,5):
        b=drawing('C',f)
        for k in ('A','B'):
            a=drawing(k,f)
            for width in (0,5,10,30):
                t=changes(k,f,width,a,b)
                if draw and not width:chart(t,k,f)
                parts.append(t)
    d=pd.concat(parts,ignore_index=True)
    assert len(d)==6912
    assert np.all((d.eligible==False)|((d.max_dB<0)|(d.min_dB>0)))
    assert np.all(~d.floor05|d.paired)
    for method in methods:
        np.testing.assert_allclose(d[method+'_error_dB'],d[method+'_C_dB']-d[method+'_initial_dB'],atol=1.e-10)
    for label,by in [('pairs.csv.gz',None),('rates.csv',['GHz','width']),('drawing.csv',['pair','GHz','width']),
                     ('sector.csv',['pair','GHz','width','el_deg','pol']),('depth.csv',['GHz','width','depth_bin'])]:
        r=d if not by else aggregate(d,by)
        r1.write(HERE,label,r,draw)
    print('Verified both new design pairs, direction, thresholds, power averages and exclusions.')
if __name__=='__main__':run('generate' in sys.argv[1:])
