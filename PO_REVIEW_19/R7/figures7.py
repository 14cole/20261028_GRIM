"""Levels and signed steps, preserving all elevations, polarizations and azimuths."""
from compare7 import *
from figures19 import panels,cut,baseline,finish,COLORS

LABEL={'plain':'Ordinary','w1':'W1','w10':'Weight 10','w0.1':'Weight 0.1','half':'96 sites',
       'bare':'Bare','increment':'Connected minus bare','strong':'Weight 10','W1':'W1'}

def grids(d,m):
    fig,ax,h=panels('D  ·  7 GHz  ·  '+LABEL[m]+'  ·  three grids','Level (dBsm)','Step (dB)')
    w=d[d.method==m]
    for a,b,e,p in h:
        u,v=[cut(w[w.pair==k],e,p) for k in ['ab','bc']]
        x=u.az_deg
        for y,c,ls,name in zip([u.ref_dBsm,u.level_dBsm,v.level_dBsm],COLORS,[':','--','-'],['a','b','c']):
            a.plot(x,y,color=c,lw=1.5,ls=ls,label=name)
        for z,c,ls in zip([u,v],COLORS[1:],['--','-']):
            b.plot(x,z.signed_dB,color=c,lw=1.5,ls=ls)
        baseline(b)
        a.lines[1].set_label('b  ·  b − a below')
        a.lines[2].set_label('c  ·  c − b below')
    finish(fig,ax,HERE/('grid_'+m+'.png'))

def trial_figure(d,k,m,fit):
    name=k+' '+LABEL[m]
    ref='fit' if fit else 'ref'
    fig,ax,h=panels('D  ·  7 GHz  ·  '+name+' minus '+('W1' if fit else 'ordinary')+' control','Level (dBsm)','Difference (dB)')
    w=d[(d.method==k)&(d.variant==m)]
    for a,b,e,p in h:
        a1=cut(w[w.grid=='c'],e,p)
        a.plot(a1.az_deg,a1.level_dBsm,color='#1c2d38',lw=1.45,label=name)
        for g,c,ls in zip('bc',COLORS[1:],['--','-']):
            q=cut(w[w.grid==g],e,p)
            a.plot(q.az_deg,q[ref+'_dBsm'],lw=1.35,ls=ls,color=c,label='Grid '+g)
            b.plot(q.az_deg,q[ref+'_delta_dB'],lw=1.35,ls=ls,color=c)
        baseline(b)
    finish(fig,ax,HERE/(k+'_'+m+'_'+ref+'.png'))

def charts(out):
    for m in CHOICES+['bare','increment']:grids(out['levels.csv.gz'],m)
    for k in trial.FEATURES:
        for m in trial.FIT:
            for fit in [False,True]:trial_figure(out['trials.csv.gz'],k,m,fit)
