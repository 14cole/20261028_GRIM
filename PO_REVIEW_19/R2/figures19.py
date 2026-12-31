"""All six angular cuts for every whole-conductor comparison."""
from compare19 import *
sys.path.insert(0,str(ROOT/'PO_REVIEW_16/R1'))
from draw import frame,axes,finish
from matplotlib import pyplot as plt
from geometry19 import grid

COLORS=['#13546b','#b7441b','#048275','#79477f']
LABEL={'D3':'D  ·  3 GHz','D5':'D  ·  5 GHz','D7':'D  ·  7 GHz',
       'S5':'S  ·  5 GHz','O5':'O  ·  5 GHz','K5':'K  ·  5 GHz'}

def panels(title,y1,y2):
    fig,ax=frame(title)
    h=[]
    for i,el in enumerate([-60,0,60]):
        for j,pol in enumerate(['VV','HH']):
            a,b=axes(ax,i,j,el,pol,y1,y2)
            h.append((a,b,el,pol))
    return fig,ax,h

def cut(q,e,p):
    y=q[(q.el_deg==e)&(q.pol==p)]
    np.testing.assert_array_equal(y.az_deg,np.arange(0,360,5))
    return y

def baseline(b):
    b.axhline(0.,lw=.7,color='#8f9caa')
    low,high=b.get_ylim()
    for v in [-3.,3.]:
        if low<v<high:b.axhline(v,lw=.9,ls=':',color='#162534')

def grid_check(d,run,group):
    info={
        'grid':('fine minus coarse grid',
                [('grid','plain','Ordinary'),('grid','w1','W1')]),
        'other':('fine minus coarse grid  ·  other prescriptions',
                 [('grid','w0.1','Weight 0.1'),('grid','w10','Weight 10'),('grid','half','96 sites')]),
        'parts':('fine minus coarse grid  ·  bare, increment and mixed total',
                 [('bare','plain','Bare'),('increment','plain','Increment'),
                  ('ordinary_to_fit','w1','Total')])}
    title,spec=info[group]
    fig,ax,h=panels(LABEL[run]+'  ·  '+title,'Level (dBsm)','Difference (dB)')
    w=d[d.run==run]
    for a,b,e,p in h:
        for (test,m,label),c in zip(spec,COLORS):
            q=cut(w[(w.test==test)&(w.method==m)],e,p)
            left,right=('a ordinary','b W1') if test=='ordinary_to_fit' else ('a','b')
            a.plot(q.az_deg,q.ref_dBsm,color=c,lw=1.4,ls='--',label=label+' · '+left)
            a.plot(q.az_deg,q.level_dBsm,color=c,lw=1.3,label=label+' · '+right)
            b.plot(q.az_deg,q.signed_dB,color=c,lw=1.35)
        baseline(b)
    finish(fig,ax,HERE/(group+'_'+run+'.png'))

def fit_check(d,run,g):
    title=LABEL[run]+'  ·  '+('coarse' if g=='a' else 'fine')+' grid  ·  fitted minus ordinary'
    fig,ax,h=panels(title,'Level (dBsm)','Difference (dB)')
    w=d[(d.run==run)&(d.test=='fit_'+g)]
    for a,b,e,p in h:
        q=cut(w[w.method=='w1'],e,p)
        a.plot(q.az_deg,q.ref_dBsm,color='#1e2b38',lw=1.8,label='Ordinary')
        for m,c,ls,label in zip(['w0.1','w10','half','w1'],COLORS,['-.','--',':','-'],
                               ['Weight 0.1','Weight 10','96 sites','W1']):
            q=cut(w[w.method==m],e,p)
            a.plot(q.az_deg,q.level_dBsm,color=c,lw=1.25,ls=ls,label=label)
            b.plot(q.az_deg,q.signed_dB,color=c,lw=1.25,ls=ls)
        baseline(b)
    finish(fig,ax,HERE/('fit_'+run+g+'.png'))

def changes(d,case):
    fig,ax,h=panels('5 GHz  ·  '+case+' minus D  ·  quadrilateral controls','Level (dBsm)','Change (dB)')
    w=d[d.case==case]
    for a,b,e,p in h:
        q=cut(w,e,p)
        for k,c,label in zip(['D','X'],COLORS,['D',case]):
            v=q[[t+'_'+k+'_dBsm' for t in ['b','fit_b','a','fit_a']]]
            a.fill_between(q.az_deg,v.min(axis=1),v.max(axis=1),color=c,alpha=.2)
            a.plot(q.az_deg,v.iloc[:,0],color=c,lw=1.45,label=label+' ordinary b')
            a.plot(q.az_deg,v.iloc[:,1],color=c,lw=1.2,ls='--',label=label+' W1 b')
        for t,c,ls in zip(['a','b','fit_a','fit_b'],[COLORS[0],COLORS[0],COLORS[1],COLORS[1]],['--','-','--','-']):
            b.plot(q.az_deg,q[t+'_change_dB'],color=c,ls=ls,lw=1.2,label=t)
        baseline(b)
    handles=[];names=[]
    for a in ax[:2,0]:
        h,n=a.get_legend_handles_labels()
        handles.extend(h);names.extend(n)
    fig.legend(handles,names,loc='upper center',bbox_to_anchor=(.5,.971),ncol=8,frameon=False)
    fig.tight_layout(rect=(0,0,1,.953),h_pad=.7)
    fig.savefig(HERE/('design_'+case+'.png'),dpi=134)
    plt.close(fig)

def geometry():
    fig,ax=plt.subplots(1,2,figsize=(11,4.6))
    lines=grid('D',16,24)[:,0]*1000.
    for p in [*lines,*lines.swapaxes(0,1)]:
        ax[0].plot(p[:,2],p[:,0],lw=.55,color='#94c2c6')
    for k,ls,col in zip('DSOK',['-','--','-.',':'],COLORS):
        v=grid(k,16,24)*1000.
        u=v[:,0]
        for p in [u[0],u[-1],u[:,0],u[:,-1]]:ax[0].plot(p[:,2],p[:,0],lw=1.4,color=col,ls=ls)
        ax[1].plot(v[:,:,0,0],v[:,:,0,1],color=col,lw=1.35,ls=ls)
        ax[1].plot(*v[-1,:,0,:2].T,color=col,lw=1.35,ls=ls,label=k)
    ax[0].set(xlabel='Axial position (mm)',ylabel='Local radial coordinate (mm)')
    ax[1].set(xlabel='Local radial coordinate (mm)',ylabel='Tangential coordinate (mm)')
    ax[0].set_title('Forward and aft edges',loc='left')
    ax[1].set_title('Root to tip at the aft edge',loc='left')
    for a in ax:
        a.spines[['right','top']].set_visible(False)
        a.grid(alpha=.15)
    ax[1].legend(frameon=False,ncol=4,loc='lower right')
    fig.tight_layout()
    fig.savefig(HERE/'geometry.png',dpi=145)
    plt.close(fig)

def charts(out):
    geometry()
    d=out['levels.csv.gz']
    for run in RUNS:
        for group in ["grid","other","parts"]:grid_check(d,run,group)
        for g in GRIDS:fit_check(d,run,g)
    for x in 'SOK':changes(out['paired.csv.gz'],x)
