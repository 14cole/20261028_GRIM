"""A rank-one diagnostic on distinct azimuths, with all complex phases intact."""
import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from results import base,save

def analyze(a,b,label,key,rotation,fit,locked=None):
    X=(b[label+'_root']-a[label+'_root']).reshape(168,108)
    E=(b[label+'_amp']-a[label+'_amp'])[:18].ravel()
    # An independent azimuth column split. No repeated quarter turns.
    U,S,V=np.linalg.svd(X[:,fit],full_matrices=False)
    u=U[:,0] if locked is None else locked
    q=u.conj()@X
    g=q*q
    coefficient=np.vdot(g[fit],E[fit])/np.vdot(g[fit],g[fit])
    approx=coefficient*g
    alt=np.vdot(abs(g[fit]),E[fit])/np.vdot(abs(g[fit]),abs(g[fit]))
    def err(x,y):return np.linalg.norm(x-y)/np.linalg.norm(y)
    v=u.copy();proj=[]
    for k in range(4):
        proj.append(v)
        v=v[rotation]
    np.testing.assert_array_equal(v,u)
    frac=np.linalg.norm(np.fft.fft(np.array(proj),axis=0)/4,axis=1)**2
    np.testing.assert_allclose(frac.sum(),1.,atol=1.e-12)
    desc=dict(method=label,comparison=key,leading_fraction=S[0]**2/(S@S),
        locked=locked is not None,alignment=abs(U[:,0].conj()@u),
        invariant=frac[0],positive=frac[1],alternating=frac[2],negative=frac[3])
    for k,j in [('fit',fit),('test',~fit)]:
        desc[k+'_n']=int(j.sum())
        desc[k+'_root']=err(u[:,None]*q[j],X[:,j])
        desc[k+'_field']=err(approx[j],E[j])
        desc[k+'_power']=err(alt*abs(g[j]),E[j])
    # The reconstructed field uses a second solve's current changes.
    # This is a diagnostic of the difference, never a new solver.
    d=base().iloc[:108].copy()
    d['comparison']=key;d['method']=label;d['fit']=fit;d['locked']=locked is not None
    d['change_real_m']=E.real
    d['change_imag_m']=E.imag
    d['square_real_m']=approx.real
    d['square_imag_m']=approx.imag
    d['root_residual']=np.linalg.norm(X-u[:,None]*q,axis=0)/np.linalg.norm(X,axis=0)
    d['field_residual_m']=abs(approx-E)
    return desc,d,u

def patterns(folder,ops,make):
    a,b,c=ops.values()
    xyz=a['root_xyz'].mean(1)
    dist=cdist(xyz@np.array([[0,1,0],[-1,0,0],[0,0,1]]),xyz)
    p=np.argmin(dist,1)
    assert len(set(p))==168 and np.max(np.min(dist,axis=1))<1.e-12
    train=base().az_deg.to_numpy()[:108]%10==0
    result=[];details=[]
    for lab in a['labels']:
        for k,x,y in [('higher_base',a,b),('direct_higher',b,c),('direct_base',a,c)]:
            desc,d,u=analyze(x,y,lab,k,p,train)
            result.append(desc);details.append(d)
            if k=='higher_base':frozen=u
            else:
                desc,d,u=analyze(x,y,lab,k,p,train,frozen)
                result.append(desc);details.append(d)
    sm=pd.DataFrame(result)
    views=pd.concat(details,ignore_index=True)
    save(folder,'pattern.csv',sm,make)
    save(folder,'pattern.csv.gz',views,make)
    if make:illustrate(folder,sm,views)

def illustrate(folder,sm,d):
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    fig,axes=plt.subplots(2,2,figsize=(12,7.3),sharex=True)
    def render(axis,v):
        z=v[(v.el_deg==-60)&(v.pol=='VV')]
        f=z['fit']
        for ax,w in zip(axis,['real','imag']):
            ax.plot(z.az_deg,z['change_'+w+'_m']*1000,lw=1.7,color='#143e65',label='Actual change')
            ax.plot(z.az_deg,z['square_'+w+'_m']*1000,lw=1.,color='#c56412',ls='--',label='Complex square')
            ax.scatter(z.az_deg[~f],z.loc[~f,'square_'+w+'_m']*1000,color='#c56412',s=20,label='Held azimuth')
            ax.set_ylabel(w.capitalize()+' change (mm)')
            ax.set_xticks(np.arange(0,90,10))
            ax.grid(alpha=.2)
            ax.spines[['right','top']].set_visible(False)
        axis[1].set_xlabel('Azimuth (degrees)')
    for j,k in enumerate(['T8','T8c']):
        v=d[(d.method==k)&(d.comparison=='higher_base')]
        render(axes[:,j],v)
        axes[0,j].set_title(k+'  ·  '+['ends first','middle first'][j],loc='left')
    fig.suptitle('A  ·  10 GHz  ·  −60° VV  ·  complex far-field change, higher minus base',size=15,y=.993)
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='upper center',ncol=3,bbox_to_anchor=(.5,.955),frameon=False)
    fig.tight_layout(rect=[0,0,1,.91]);fig.savefig(folder/'pattern.png',dpi=145);plt.close(fig)
