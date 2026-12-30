"""Compare the three isolated changes to one patch applied in a fresh process."""
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent
sources=['R1/saved.npz','R2/extra_raw.npz','R3/sweep_local.npz']

def interaction(mode):
    rows=[]
    with np.load(HERE/'trial'/f'smoke{mode}.npz') as v,np.load(HERE.parent/sources[mode-1]) as control:
        az=control['az_deg'] if mode==3 else np.arange(0.,360.,5.)
        for k in v:
            if k in ['cpu_s','wall_s','peak_MiB']:continue
            if mode==1:
                t,e,fs={'F':(804,8,[3.4]),'picked':(84,9,[3.387]),
                        'slot':(84,0,[1.15,3.4,5.,7.])}[k.split('_')[0]]
            elif mode==2:
                prefix=k.rsplit('_',1)[0]
                t,e,fs=int(control[prefix+'_triangles']),float(control[prefix+'_el']),[float(control[prefix+'_GHz'])]
            else:
                t,e,fs=(786 if '1057' in k else 648),13,[5.]
            a,b=[x[k].reshape(len(az),len(fs),2) for x in (control,v)]
            angles=(180-az)%360 if k.endswith('_mirror') else az
            u,w,p=np.meshgrid(angles,fs,['VV','HH'],indexing='ij')
            x,y=[10*np.log10(4*np.pi*abs(z)**2) for z in (a,b)]
            rows.append(pd.DataFrame(dict(study=mode,case=k,triangles=t,GHz=w.ravel(),az_deg=u.ravel(),
                el_deg=e,pol=p.ravel(),isolated_dBsm=x.ravel(),together_dBsm=y.ravel(),
                difference_dB=(y-x).ravel(),depth_dB=(x.max(0)-x).ravel(),abs_delta_m=abs(a-b).ravel())))
    return pd.concat(rows,ignore_index=True)

def plot(d,mode):
    groups=d.groupby(['case','GHz'])
    fig,axes=plt.subplots(len(groups)//2,4,squeeze=False,figsize=(14,2.25*len(groups)//2+1),
            layout='constrained',gridspec_kw={'width_ratios':[2,1,2,1]})
    for j,((case,f),part) in enumerate(groups):
        ax,lo=axes[j//2,2*(j%2):2*(j%2)+2]
        for p,col in [('VV','#1d476a'),('HH','#ae4921')]:
            q=part[part.pol==p].sort_values('az_deg')
            ax.plot(q.az_deg,q.isolated_dBsm,color=col,label=p+' isolated',lw=1.3)
            ax.scatter(q.az_deg,q.together_dBsm,facecolors='none',edgecolors=col,label=p+' combined',s=9,lw=.6)
            lo.plot(q.az_deg,q.difference_dB,color=col,lw=1.6 if p=='VV' else .95,ls='-' if p=='VV' else '--')
        ax.set_title(f"{case}   /   {f:g} GHz",fontsize=10)
        ax.set_ylabel('dBsm')
        lo.set_title('Combined − isolated (dB)',fontsize=9)
        lo.set_ylim(-.01,.01)
        for x in [ax,lo]:
            x.set_xticks([0,90,180,270,360])
            x.tick_params(labelsize=8)
            x.grid(alpha=.22)
            x.spines[['top','right']].set_visible(False)
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=4,frameon=False)
    fig.supxlabel('Azimuth (degrees)')
    fig.savefig(HERE/f'interaction{mode}.png',dpi=130)
    plt.close(fig)

if __name__=='__main__':
    frames=[interaction(i) for i in [1,2,3]]
    for i,d in enumerate(frames,1):plot(d,i)
    d=pd.concat(frames,ignore_index=True)
    d.to_csv(HERE/'interaction.csv',index=False)
    d['depth_from_dB']=10*(d.depth_dB//10)
    d['miss']=d.difference_dB.abs()>3
    d.groupby(['study','pol','depth_from_dB']).agg(n=('miss','size'),over3=('miss','sum'),
        max_abs_m=('abs_delta_m','max')).to_csv(HERE/'interaction_depth.csv')
