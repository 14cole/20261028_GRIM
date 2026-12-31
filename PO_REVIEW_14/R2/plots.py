"""Per-cut absolute levels and signed differences on matched azimuth grids."""
import numpy as np
import matplotlib.pyplot as plt

from matplotlib.ticker import MaxNLocator
from audit import HERE

colors=['#152e4f','#b14414','#00786d','#8e4f9d','#856b17']
styles=['-','-','--','--',':']
def cuts(data,groups,outfile):
    # One vertical stack per elevation. V above H.
    az=np.arange(0,360,5)
    height=len(groups)
    fig,axes=plt.subplots(2*height,3,sharex=True,layout='constrained',figsize=(15,4.0*height))
    for v,pol in enumerate(['VV','HH']):
        for j,el in enumerate([-60,0,60]):
            ax=axes[v*height:(v+1)*height,j]
            ax[0].set_title(f'{el:+d}°     {pol}     10 GHz' if el else f'0°     {pol}     10 GHz',size=12)
            for index,(a,(label,keys)) in enumerate(zip(ax,groups)):
                for h,key in enumerate(keys):
                    series=key.split('−')
                    line=data[series[0]][:,j,v]
                    if len(series)==2:line=line-data[series[1]][:,j,v]
                    a.plot(az,line,color=colors[h],ls=('--' if index and h==1 else styles[h]),lw=1.5,label=key)
                if not j:a.set_ylabel(label)
                if index:
                    a.axhline(0,c='#667589',lw=.65)
                    if max(abs(vv) for vv in a.get_ylim())>3:
                        a.axhspan(-3,3,color='#e5f2eb',zorder=-5)
                a.grid(alpha=.18)
                a.set_xticks(range(0,361,60));a.set_xlim(0,360)
                a.yaxis.set_major_locator(MaxNLocator(nbins=5))
                if j==1 and v==0:a.legend(ncol=len(keys),frameon=False,loc='lower center',bbox_to_anchor=(.5,1.11 if index==0 else .96),fontsize=10)
            if v:ax[-1].set_xlabel('Azimuth (degrees)')
    fig.savefig(HERE/outfile,dpi=145)
    plt.close(fig)

def patch(g):
    h=np.load(HERE/'A_T.npz')
    q=h['sides']
    gap=h['points'][1]-h['points'][0]
    k=np.argmax(np.linalg.norm(gap,axis=1))
    center=q[k].mean(0)
    e=q[k,2]-q[k,0];e=e/np.linalg.norm(e)
    f=np.cross(gap[k],e);f=f/np.linalg.norm(f)
    axes=np.stack([e,f],1)
    xy=(q[k]-center)@axes*1.e3
    if xy[1,1]>0:axes[:,1]*=-1;xy[:,1]*=-1
    mid=(h['points'][0,k]-center)@axes*1.e3
    fig,(a,b)=plt.subplots(1,2,figsize=(11.2,4.6),layout='constrained')
    a.set_title('A · patch with the largest surface shift',loc='left')
    a.fill(*xy.T,color='#f3f7f9',edgecolor='#394e63',lw=1.5)
    for i,name in enumerate('TF'):
        a.plot(*xy[[i,i+2]].T,c=colors[i+1],lw=2,label=name+' diagonal')
    a.scatter(*mid,c=colors[0],s=27,zorder=10)
    for i,z in enumerate(xy):
        a.annotate('ABCD'[i],z,xytext=[(-13,6),(-12,-10),(4,-11),(5,6)][i],textcoords='offset points',c='#152e4f')
    a.set_aspect('equal',adjustable='datalim')
    a.margins(.15);a.set_xlabel('Along AC (mm)');a.set_ylabel('Across AC (mm)')
    a.legend(frameon=False,ncol=2,loc='upper center',fontsize=9)
    b.set_title('Closest distance between diagonals',loc='left')
    from pandas import read_csv
    for j,(data,name) in enumerate([(g,'A'),(read_csv(HERE/'B_patches.csv'),'B')]):
        y=np.sort(data.gap_um);count=np.arange(1,len(y)+1)
        b.step(y,count/len(y),where='post',c=colors[j],lw=2,label=f'{name}   {len(y):,} patches')
    b.grid(alpha=.25)
    b.set_xlim(-.05,5.65);b.set_ylim(0,1.04)
    b.set_xlabel('Closest separation (µm)');b.set_ylabel('Cumulative fraction of patches')
    b.legend(frameon=False,loc='lower right')
    fig.savefig(HERE/'patch.png',dpi=160)
    plt.close(fig)
def figures(d,levels,g):
    data={k:10*np.log10(4*np.pi*abs(z)**2) for k,z in d.items()}
    data['F871']=levels.ref_dBsm.to_numpy().reshape(72,3,2)
    cuts(data,[('Level (dBsm)',['TT','TF','FT','FF']),
               ('Basis effect (dB)',['TF−TT','FF−FT']),
               ('Surface effect (dB)',['FT−TT','FF−TF'])],'effects.png')
    cuts(data,[('Level (dBsm)',['T','F','TT','FF']),
               ('New minus old (dB)',['TT−T','FF−F'])],'integration.png')
    cuts(data,[('Level (dBsm)',['F871','TT','TF','TX']),
               ('Error vs F871 (dB)',['TT−F871','TF−F871','TX−F871'])],'whole_T.png')
    cuts(data,[('Level (dBsm)',['F871','FT','FF','FX']),
               ('Error vs F871 (dB)',['FT−F871','FF−F871','FX−F871'])],'whole_F.png')
    cuts(data,[('Level (dBsm)',['TX','FX']),
               ('Surface effect (dB)',['FX−TX'])],'expanded.png')
    patch(g)
