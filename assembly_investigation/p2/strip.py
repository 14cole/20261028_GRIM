"""Open PEC strip, E parallel to its infinite axis. Full-wave 2D scalar EFIE."""
import numpy as np
from scipy.special import hankel1,j0
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
import csv
az=np.arange(0,91,dtype=float)
x=np.deg2rad(az)
# Gauss-Chebyshev nodes and cosine product integration of the logarithm.
def surface(width,N):
    a=width/2
    t=(np.arange(N)+.5)*np.pi/N
    u=np.cos(t)
    n=np.arange(1,N)
    c=np.cos(t[:,None]*n)
    W=-np.pi/N*(np.log(2)+2*(c/n)@c.T)
    d=abs(u[:,None]-u)
    np.fill_diagonal(d,1)
    k=2*np.pi
    r=k*a*d
    b=2j/np.pi*j0(r)
    regular=hankel1(0,r)-b*np.log(d)
    np.fill_diagonal(regular,1+2j/np.pi*(np.log(k*a/2)+np.euler_gamma))
    np.fill_diagonal(b,2j/np.pi)
    mat=k/4*(W*b+regular*np.pi/N)
    incoming=np.exp(-1j*k*a*u[:,None]*np.sin(x))
    # Current has an inverse square root edge singularity factored into the weight.
    j=np.linalg.solve(mat,incoming)[N//2]/a
    return (np.cos(x)+.5*j)/2

if __name__=='__main__':
    widths=np.r_[np.arange(.5,8.01,.25),np.arange(8.5,16.01,.5),20.,24.,32.,48.,64.]
    db=lambda a:40*np.log10(abs(a))
    flat=db(np.cos(x)); flat[-1]=-np.inf
    with open('strip.csv','w',newline='') as file:
        w=csv.writer(file)
        w.writerow('width_lambda az_deg pol ref_relative_dB down_dB change_dB strip_minus_infinite_dB'.split())
        res=[]
        for width in widths:
            A=db(surface(width,int(width*6)*2+51))
            B=db(surface(width,int(width*9)*2+73))
            err=B-flat
            for i,a in enumerate(az):
                w.writerow([width,a,'VV',B[i],B.max()-B[i],A[i]-B[i],err[i]])
            res.append(err)
            if width in [1.,2.,4.,8.,16.,32.,64.]:
                print(width,max(abs(A-B)),err[[0,30,60,80,89]],np.sum(abs(err[:61])<=1))
    fig,ax=plt.subplots(1,2,figsize=(12,4),layout='constrained')
    res=np.array(res)
    for width in [2,4,8,16,64]:
        ax[0].plot(az,res[widths==width][0],label=f'{width} λ')
    for a in [0,45,60,80]:
        ax[1].plot(widths,res[:,a],'.-',label=f'{a}°')
    ax[0].set(xlabel='Degrees from normal',ylabel='Strip minus infinite plane (dB)',xlim=(0,89),ylim=(-8,12))
    ax[1].set(xlabel='Full width in wavelengths',xscale='log',ylim=(-8,12))
    for a in ax:
        a.legend(ncol=2)
        a.axhspan(-1,1,color='green',alpha=.08)
        a.grid(alpha=.2)
    fig.savefig('strip.png',dpi=125)
