"""Follow the +1 MHz MFIE phase excursion under independent order and mesh changes."""
import sys
from check import check_file,HERE,EL,AZ,db,write
import numpy as np
import pandas as pd

def run(draw):
    files=['mfie_10.001','order','finer','order16','tip20']
    with np.load(HERE/'cfie_10.001.npz') as q:
        c=q['amp'][0]
        inc=q['increments']
        np.testing.assert_allclose(c,inc.sum(0),rtol=1.e-11,atol=1.e-13)
    rows=[];cost=[];harmonics=[]
    for tag in files:
        path=HERE/(tag+'.npz')
        a,m,t=check_file(path)
        assert float(t['GHz'])==10.001 and len(m)==33
        with np.load(path) as z:
            stats=z['diag']
        delta=np.pad(m,((0,len(inc)-len(m)),(0,0),(0,0)))-inc
        np.testing.assert_allclose(delta.sum(0),a-c,atol=1.e-13)
        t.update(peak_order=stats[:,0].argmax(),condition4=stats[4,0],
            max_dB=max(abs(db(a)-db(c)).ravel()),max_deg=max(abs(np.angle(a/c,deg=True)).ravel()))
        cost.append(t)
        for j,el in enumerate(EL):
            for l,pol in enumerate(['VV','HH']):
                amp=a[j,l];ref=c[j,l];v=delta[:,j,l]
                rows.append(dict(case=tag,GHz=10.001,el_deg=el,pol=pol,ref_dBsm=db(ref),
                    depth_dB=max(db(c[:,l]))-db(ref),level_dBsm=db(amp),error_dB=db(amp)-db(ref),
                    error_deg=np.angle(amp/ref,deg=True),mm=1000*abs(amp-ref),order4_mm=1000*abs(v[4]),
                    rest_mm=1000*abs(amp-ref-v[4]),largest_order=np.argmax(abs(v))))
                for k,w in enumerate(v):
                    harmonics.append(dict(case=tag,el_deg=el,pol=pol,mode=k,delta_real_mm=w.real*1000,delta_imag_mm=w.imag*1000))
    x=pd.DataFrame(rows)
    assert abs(x.error_dB).max()<3
    t=pd.DataFrame(cost)
    z=pd.DataFrame(dict(az_deg=AZ)).merge(x,how='cross')
    for name,d in [('refine.csv',x),('refine_levels.csv.gz',z),('refine_cost.csv',t),('orders.csv',pd.DataFrame(harmonics))]:
        write(HERE,name,d,draw)
    if draw:
        import matplotlib.pyplot as plt
        fig,axes=plt.subplots(3,2,figsize=(12,9),sharex=True,layout='constrained')
        for j,pol in enumerate(['VV','HH']):
            for i,el in enumerate([60,-60]):
                d=z[(z.el_deg==el)&(z.pol==pol)]
                for k,tag in enumerate(['CFIE']+files):
                    f=d[d.case==(tag if k else files[0])]
                    for row,col in enumerate(['level_dBsm','error_dB','error_deg']):
                        ax=axes[row,j]
                        y=f[col] if k else (f.ref_dBsm if not row else np.zeros(len(AZ)))
                        ax.plot(f.az_deg/2+i*180,y,label=tag if not i else None,ls=['-','--','-.',':','--','-'][k])
            axes[0,j].set_title(f'10.001 GHz    {pol}      +60° elevation    |    −60° elevation')
            axes[-1,j].set_xlabel('Azimuth (deg) on each cut')
            for ax,y in zip(axes[:,j],['Level (dBsm)','Difference (dB)','Phase difference (deg)']):
                ax.grid(alpha=.25);ax.set_xticks(np.arange(0,360,45),[0,90,180,270]*2)
                if not j:ax.set_ylabel(y)
        fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=6,frameon=False)
        fig.savefig(HERE/'phase.png',dpi=125);plt.close(fig)
    print('Verified the five +1 MHz magnetic solves, all azimuthal orders and 2,160 levels.')
if __name__=='__main__':run('generate' in sys.argv[1:])
