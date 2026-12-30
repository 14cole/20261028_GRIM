"""Validate changes between the two fixed full-scale drawings."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from assess import data,db,c
from finer import operands
methods=['po','option','reduced','coupled']

def power(x,w):
    p=abs(x)**2
    if not w:return 10*np.log10(4*np.pi*p)
    n=w//5
    z=sum(np.roll(p,-j,axis=0)*(.5 if j in (0,n) else 1.) for j in range(n+1))
    return 10*np.log10(4*np.pi*z/n)

def fields(shape,f,refined):
    if refined:_,r,x,_=operands(f,shape)
    else:r,x,_=data(shape,f)
    return r,x

def rows(f,fine,draw):
    ra,xa=fields('full',f,fine)
    rb,xb=fields('swept',f,fine)
    assert list(ra)==list(rb)
    for width in (0,5,10,30):
        a,b=[np.stack([power(x,width) for x in ref.values()]) for ref in (ra,rb)]
        delta=b-a
        span=np.maximum(np.ptp(a,axis=0),np.ptp(b,axis=0))
        same=delta.min(0)*delta.max(0)>0
        low,high=b.min(0)-a.max(0),b.max(0)-a.min(0)
        t,p,q=np.meshgrid(c.AZ,c.EL,['VV','HH'],indexing='ij')
        out=pd.DataFrame(dict(GHz=f,fine=fine,width_deg=width,az_deg=t.ravel(),el_deg=p.ravel(),pol=q.ravel(),
            A_dBsm=a[0].ravel(),B_dBsm=b[0].ravel(),change_dB=delta[0].ravel(),min_dB=low.ravel(),max_dB=high.ravel(),
            paired_min_dB=delta.min(0).ravel(),paired_max_dB=delta.max(0).ravel(),
            A_depth_dB=(a[0].max(0)-a[0]).ravel(),B_depth_dB=(b[0].max(0)-b[0]).ravel(),
            A_range_dB=np.ptp(a,axis=0).ravel(),B_range_dB=np.ptp(b,axis=0).ravel(),
            screened=(same&(span<=.5)).ravel(),disjoint=((low*high>0)&(span<=.5)).ravel()))
        for name in methods:
            aa,bb=power(xa[name],width),power(xb[name],width)
            y=bb-aa
            for suffix,z in [('A_dBsm',aa),('B_dBsm',bb),('A_dB',aa-a[0]),('B_dB',bb-b[0]),
                             ('change_dB',y),('error_dB',y-delta[0]),('right',y*delta[0]>0)]:
                out[name+'_'+suffix]=z.ravel()
        coarse=out.reduced_change_dB
        high=out.coupled_change_dB
        out['issue']=(coarse*high>0)&(abs(high)>=.05)&(abs(high)>=2*abs(high-coarse))
        out['deeper_bin']=10*(np.maximum(out.A_depth_dB,out.B_depth_dB)//10)
        if draw and width==0:chart(out,f,fine)
        yield out

def chart(t,f,fine):
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(6,3,figsize=(15,11),layout='constrained',sharex=True,
                          gridspec_kw={'height_ratios':[1.3,1.,1.]*2})
    for i,pol in enumerate(['VV','HH']):
        for j,e in enumerate(c.EL):
            x=t[(t.pol==pol)&(t.el_deg==e)]
            az=x.az_deg
            ax,mid,lo=axes[3*i:3*i+3,j]
            ax.set_title(f'{f} GHz    {pol}    {e:g}° elevation')
            ax.plot(az,x.A_dBsm,label='A, reference',color='#122b49')
            ax.plot(az,x.B_dBsm,label='B, reference',color='#167755')
            mid.fill_between(az,x.min_dB,x.max_dB,color='#d2dbe4')
            mid.plot(az,x.change_dB,color='#13293d',lw=2,label='B − A')
            mid.scatter(az[~x.screened],x.change_dB[~x.screened],marker='x',s=15,color='black',label='Excluded')
            lo.axhspan(-3,3,color='#e0f1ed')
            for m,color,style in zip(methods,['#bc501e','#762e8a','#007993','#202e59'],['--',':','-','-.']):
                mid.plot(az,x[m+'_change_dB'],color=color,ls=style,lw=1.15,label=m)
                lo.plot(az,x[m+'_error_dB'],color=color,ls=style,lw=1.15)
            for z,label in zip((ax,mid,lo),('Level (dBsm)','Change (dB)','Signed error (dB)')):
                if not j:z.set_ylabel(label)
                z.grid(alpha=.22)
                z.set_xticks(range(0,361,60))
                z.set_xlim(0,360)
            if i:lo.set_xlabel('Azimuth (degrees)')
    fig.legend(handles=[*axes[0,0].lines,*axes[1,0].lines,axes[1,0].collections[1]],
               loc='outside upper center',ncol=8,frameon=False)
    fig.savefig(HERE/f'pair_{f}{"_fine" if fine else ""}.png',dpi=125)
    plt.close(fig)

def stats(z,extra):
    result=[]
    keys=['GHz','fine','width_deg']+extra
    for row,t in z.groupby(keys):
        for which in ['all','screened','disjoint']:
            w=t if which=='all' else t[t[which]]
            for m in methods+['rule','floor05']:
                x=w if m in methods else w[w.issue]
                if m=='floor05':x=x[abs(x.coupled_change_dB)>=.5]
                k=m if m in methods else 'coupled'
                a,b=[abs(x[k+'_'+i+'_dB']) for i in ['A','B']]
                result.append(dict(zip(keys,row),scope=which,method=m,total=len(t),eligible=len(w),
                     issued=len(x),correct=x[k+'_right'].sum(),
                     gained=((abs(x.po_error_dB)>3)&(abs(x[k+'_error_dB'])<=3)).sum(),
                     lost=((abs(x.po_error_dB)<=3)&(abs(x[k+'_error_dB'])>3)).sum(),
                     change_over3=(abs(x[k+'_error_dB'])>3).sum(),
                     A_over3=(a>3).sum(),B_over3=(b>3).sum(),worse_than_po=(abs(x[k+'_error_dB'])>abs(x.po_error_dB)+1e-6).sum()))
    return pd.DataFrame(result)

def main(draw):
    allrows=pd.concat([d for f,fine in [(3,False),(5,False),(5,True)] for d in rows(f,fine,draw)],ignore_index=True)
    assert len(allrows)==5184
    for name,df in [('pairs.csv.gz',allrows),('rates.csv',stats(allrows,[])),
                    ('sectors.csv',stats(allrows,['el_deg','pol'])),('depth.csv',stats(allrows,['deeper_bin']))]:
        path=HERE/name
        if draw:df.to_csv(path,index=False)
        pd.testing.assert_frame_equal(df,pd.read_csv(path),rtol=1e-10,atol=1e-10,check_dtype=False)
    for f,n in [(3,'R1'),(5,'R4')]:
        source=pd.read_csv(HERE.parent/n/'levels.csv')
        np.testing.assert_allclose(source[source.GHz==f].ref_dBsm,
            allrows[(allrows.GHz==f)&~allrows.fine&(allrows.width_deg==0)]['A_dBsm' if n=='R1' else 'B_dBsm'])
    print('Verified paired levels, changes, direction, exclusions and power averages on both drawings.')
if __name__=='__main__':main('generate' in sys.argv[1:])
