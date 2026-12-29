"""Cylinder, infinitesimal tangential magnetic response. Relative RCS only."""
from probe import gate
import numpy as np
from scipy.special import hankel1, h1vp, jv, jvp
import csv
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt

az=np.unique(np.r_[np.arange(181.),90.1,90.24,90.25,90.26])
radii=2.**np.arange(-2,7.01,.5)
def fields(r,extra=0):
    x=2*np.pi*r
    n=np.arange(int(x+10*x**(1/3)+20)+extra)
    H,D=hankel1(n,x),h1vp(n,x)
    if extra:
        # Direct incident + scattered with Bessel derivatives
        J,P=jv(n,x),jvp(n,x)
        u=J-P*H/D
        v=1j*(P-J*D/H)
    else:
        # Wronskian forms for total axial H and tangential H for axial E.
        u=2j/(np.pi*x*D)
        v=2/(np.pi*x*H)
    inc=(-1j)**n*np.where(n==0,1.,2.)
    a=(np.array([u,v])*inc)@np.cos(n[:,None]*np.radians(az))
    # Remove incoming phase at the feature, normalize by 2.
    return a*np.exp(1j*x*np.cos(np.radians(az)))/2

def level(t):
    with np.errstate(divide='ignore'):
        return 40*np.log10(abs(t))

if __name__=='__main__':
    g=gate(az)
    np.testing.assert_allclose(g,(az<=90.25),atol=1e-6)
    g=(g>.5).astype(float)
    flat=np.stack([g,np.maximum(0.,np.cos(np.radians(az)))*g])
    flat[1,az>=90]=0.
    A=np.array([fields(r) for r in radii])
    B=np.array([fields(r,18) for r in radii])
    alt=level(B)-level(A)
    true=level(A)
    down=true.max(axis=-1,keepdims=True)-true
    err=level(flat)-true
    # Complex field interpolation in log2(radius), validation at held-out midpoints.
    approx=(A[::2][1:]+A[::2][:-1])/2
    test=level(approx)-true[1::2]
    fine=np.array([(fields(r*2**(-1/32))+fields(r*2**(1/32)))/2 for r in radii[1::2]])
    tab=level(fine)-true[1::2]
    with open('round.csv','w',newline='') as out,open('round_summary.csv','w',newline='') as sums:
        wr=csv.writer(out)
        wr.writerow('radius_lambda pol az_deg gate ref_relative_dB down_dB series_change_dB flat_error_dB table_error_dB dense_error_dB valid'.split())
        sw=csv.writer(sums)
        sw.writerow('radius_lambda pol region judged flat_within3 flat_within1 table_within3 table_within1'.split())
        for i,r in enumerate(radii):
            for j,p in enumerate(['HH','VV']):
                ok=(abs(alt[i,j])<.5)&(true[i,j]>-200)
                for k,a in enumerate(az):
                    wr.writerow([r,p,a,g[k],round(true[i,j,k],6),round(down[i,j,k],6),round(alt[i,j,k],7),
                                 round(err[i,j,k],6),round(test[i//2,j,k],6) if i%2 else '',round(tab[i//2,j,k],6) if i%2 else '',int(ok[k])])
                for band,subset in [('all',ok),('lit',ok&(az<=90)),('top40',ok&(down[i,j]<=40)),('to60',ok&(az<=60))]:
                    mask=subset&(az==np.floor(az))
                    count=lambda v:[(abs(v[mask])<=x).sum() for x in (3.,1.)]
                    sw.writerow([r,p,band,mask.sum(),*count(err[i,j]),*(count(test[i//2,j]) if i%2 else ['',''])])
    for j,p in enumerate(['HH','VV']):
        mask=(down[1::2,j]<=40)&(az==np.floor(az))
        print(p,mask.sum(),np.mean(abs(err[1::2,j][mask])<=3),np.mean(abs(test[:,j][mask])<=3),
              np.mean(abs(test[:,j][mask])<=1),abs(test[:,j][mask]).max())
        print('to60 max',abs(err[:,j,az<=60]).max(axis=-1))
        for i in [0,4,8,12,16]:
            k=np.isin(az,[60,80,90,95,100,120])
            print(radii[i],np.round(true[i,j,k],2),np.round(err[i,j,k],2))
    fig,axes=plt.subplots(2,2,figsize=(12,7),layout='constrained')
    for j,p in enumerate(['HH','VV']):
        for i in [0,4,8,12,16]:
            axes[0,j].plot(az,true[i,j],label=f'{radii[i]:g} λ')
            axes[1,j].plot(az,err[i,j])
        axes[0,j].plot(az,level(flat[j]),'k--',label='Flat + gate')
        axes[0,j].set(xlim=(0,180),ylim=(-65,12),title=p+'   •   magnetic response')
        axes[1,j].set(xlim=(0,91),ylim=(-28,12),xlabel='Azimuth from the local normal (degrees)')
        axes[1,j].axhspan(-3,3,color='green',alpha=.07)
        for ax in axes[:,j]:
            ax.axvline(90,color='grey',ls=':')
            ax.grid(alpha=.18)
    axes[0,0].legend(ncol=2,fontsize=9)
    axes[0,0].set_ylabel('Relative cross section (dB)')
    axes[1,0].set_ylabel('Flat minus exact (dB)')
    fig.savefig('round.png',dpi=140)
