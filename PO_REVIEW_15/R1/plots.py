"""Full azimuth cuts from the archived fields."""
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator
from flux import MODES

COLOR=['#087F86','#DF761A','#923AA4','#BD355B','#2F5DA5']
STYLE=['-','--',':','-.','-']
NAMES=['Q  boundary','L  + loop','G  + slopes','D  + both','X  unrestricted']
INK='#182E42'

def key(names=NAMES):
    return [Line2D([],[],color=c,linestyle=ls,linewidth=2,label=text)
            for c,ls,text in zip(COLOR,STYLE,names)]

def style(ax,visible,unit):
    ax.spines[['top','right']].set_visible(False)
    ax.spines[['bottom','left']].set_color('#B3BECA')
    ax.grid(color='#DFE5EC',lw=.7)
    ax.set_axisbelow(True)
    ax.set_xticks([0,45,90,135,180,225,270,315,360])
    ax.set_xlim(0,360)
    ax.tick_params(labelbottom=visible,length=0,pad=4)
    ax.set_ylabel(unit)
    ax.yaxis.set_major_locator(MaxNLocator(5))
    if visible:ax.set_xlabel('Azimuth (degrees)')

def draw(ax,x,y,idx):
    ax.plot(x,y,color=COLOR[idx],ls=STYLE[idx],lw=1.55,alpha=.96)

def title(fig,text,handles):
    fig.suptitle(text,x=.065,y=.985,ha='left',fontsize=18,weight='bold')
    fig.legend(handles=handles,ncol=len(handles),loc='upper left',bbox_to_anchor=(.057,.953),
               frameon=False,columnspacing=1.35,handlelength=2.3)

def cutname(pol,elev):
    return f'{pol}   ·   {elev:+d}° elevation' if elev else f'{pol}   ·   0° elevation'

def levels(d,shape,path):
    fig=plt.figure(figsize=(15.8,14.6))
    g=fig.add_gridspec(3,2,left=.065,right=.982,top=.895,bottom=.049,hspace=.26,wspace=.17)
    text={'parents':'Diagonal bases by span resolution','T':'T surface, 9 span cells','F':'F surface, 9 span cells','S':'T surface, 12 span cells'}[shape]
    parents=shape=='parents'
    names=['T at 9','F at 9','T at 12','F at 12'] if parents else NAMES
    labels=['TT','TF','ST','SF'] if parents else [shape+k for k in MODES]
    title(fig,'Drawing A    /    10 GHz    /    '+text,
          [Line2D([],[],color=INK,lw=2,label='F871'),
           Patch(color='#C7D3DF',label='8 controls')]+key(names))
    for row,e in enumerate([-60,0,60]):
        for col,pol in enumerate(['VV','HH']):
            grid=g[row,col].subgridspec(2,1,height_ratios=[1.3,1],hspace=.09)
            top,bot=(fig.add_subplot(grid[k,0]) for k in [0,1])
            top.set_title(cutname(pol,e),loc='left',weight='bold',pad=6)
            style(top,False,'Level (dBsm)')
            style(bot,row==2,'Trial − F871 (dB)')
            t=d[(d.el_deg==e)&(d.pol==pol)]
            ref=t[t.method==labels[0]]
            c=ref[['F641_dBsm','F756_dBsm','F871_dBsm','A905_dBsm','H871_dBsm',
                   'S24_dBsm','T3_dBsm','C40_dBsm']].to_numpy()
            x=ref.az_deg.to_numpy()
            top.fill_between(x,c.min(1),c.max(1),color='#C7D3DF')
            bot.axhline(0,c=INK,lw=.9)
            for i,k in enumerate(labels):
                z=t[t.method==k]
                draw(top,x,z.level_dBsm,i)
                draw(bot,x,z.F871_dB,i)
            top.plot(x,ref.ref_dBsm,color=INK,lw=1.6)
            cut=max(abs(v) for v in bot.get_ylim())
            if cut>1.7:
                for h in [-3,3]:bot.axhline(h,c='#84737C',ls='--',lw=.95)
    fig.savefig(path,dpi=132)
    plt.close(fig)

def effects(d,case,path):
    fig,axes=plt.subplots(3,2,figsize=(15.8,10.6))
    fig.subplots_adjust(left=.065,right=.982,top=.871,bottom=.065,hspace=.34,wspace=.17)
    text='F − T at 9 span cells' if case=='surface' else '12 − 9 span cells on T'
    title(fig,'Drawing A    /    10 GHz    /    '+text,key())
    for row,e in enumerate([-60,0,60]):
        for col,pol in enumerate(['VV','HH']):
            ax=axes[row,col]
            style(ax,row==2,'Change (dB)')
            ax.set_title(cutname(pol,e),loc='left',weight='bold',pad=6)
            ax.axhline(0,c=INK,lw=.9)
            for i,k in enumerate(MODES):
                z=d[(d.el_deg==e)&(d.pol==pol)&(d.kind==case)&(d['first']=='T'+k)]
                assert len(z)==72
                draw(ax,z.az_deg,z.change_dB,i)
            if max(abs(v) for v in ax.get_ylim())>1.7:
                for h in [-3,3]:ax.axhline(h,c='#84737C',ls='--',lw=.95)
    fig.savefig(path,dpi=132)
    plt.close(fig)

def render(results,here):
    plt.rcParams.update({'font.size':11,'font.family':'DejaVu Sans','text.color':INK,
                         'axes.labelcolor':INK,'xtick.color':INK,'ytick.color':INK})
    with np.load(here/'A_T.npz') as data:
        patterns(data,here/'patterns.png')
    for shape in ['T','F','S','parents']:
        levels(results['levels.csv.gz'],shape,here/(shape+'.png'))
    for case in ['surface','span']:
        effects(results['changes.csv.gz'],case,here/(case+'.png'))


def patterns(data,path):
    """One projected patch, with edge-flux directions and divergence integrals."""
    from flux import coefficients
    from matplotlib.patches import Polygon
    H,W,q,frac,_=coefficients(data['sides'][:1])
    x=q[0]*1.e3
    y=np.roll(x,-1,axis=0)
    centers=(x+y)/3
    a=frac[0]
    d=a[:,None]*(centers-a@centers)
    slopes=np.cumsum(d,axis=0)
    slopes-=slopes.mean(0)
    last=np.linalg.qr(W[0],mode='complete')[0][:,-1]
    edge=np.array([1.,0,0,0])
    variants=[('Q    Boundary',H[0]@edge),('L    Circulation',W[0,:,0]),
              ('G    First slope',slopes[:,0]),('G    Second slope',slopes[:,1]),
              ('X    Final pattern',last)]
    fig,ax=plt.subplots(1,5,figsize=(16,4.8))
    fig.subplots_adjust(left=.015,right=.985,bottom=.045,top=.77,wspace=.035)
    fig.suptitle('Drawing A    /    Fin patch 1    /    Integrated divergence',x=.024,y=.975,
                 ha='left',weight='bold',fontsize=18)
    fig.text(.024,.853,'Arrows show the direction of normal flux across an edge. Numbers show the net outward flux of each triangle.',fontsize=12,color=INK)
    for index,(panel,(title,r)) in enumerate(zip(ax,variants)):
        ext=edge if index==0 else np.zeros(4)
        net=ext+r-np.roll(r,1)
        if index>1:
            net/=max(abs(net))
        panel.set_title(title,weight='bold',loc='center',fontsize=14,pad=3)
        panel.set_aspect('equal')
        panel.set_xlim(-7.4,7.4)
        panel.set_ylim(-9.,9.)
        panel.axis('off')
        def arrow(a,b,flux,outside=False):
            if abs(flux)<1.e-10:return
            center=.5*(a+b)
            v=np.array([b[1]-a[1],a[0]-b[0]])*np.sign(flux)
            v*=1.05/np.linalg.norm(v)
            if outside:center+=v*.95
            panel.annotate('',center+v,center-v,
                           arrowprops=dict(arrowstyle='-|>',color=INK,lw=1.65,shrinkA=0,shrinkB=0,mutation_scale=13))
        for a,b,c,v in zip(x,y,centers,net):
            color='#008882' if v>0 else '#E56428'
            if abs(v)<1.e-9:color='#506176'
            pts=[a,b,[0,0]]
            panel.add_patch(Polygon(pts,fc=color,ec='none',alpha=.07+.35*abs(v)))
            panel.add_patch(Polygon(pts,fc='none',ec=INK,lw=1.25))
            panel.text(*c*1.08,'0' if abs(v)<1.e-9 else f'{v:+.2f}',ha='center',va='center',
                       color=INK,fontsize=10,weight='bold')
        for a,b,f,g in zip(x,y,ext,r):
            arrow(a,b,f,True)
            arrow(b,np.zeros(2),g)
    fig.savefig(path,dpi=142)
    plt.close(fig)
