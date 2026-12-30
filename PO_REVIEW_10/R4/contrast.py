"""Test whether the same change to both bare fields affects an apparent ranking."""
import numpy as np
import pandas as pd
from fields import db,c,frame,NINE,HERE

def test(f,A,B,draw):
    tags,R,P,_=A
    tags2,S,Q,_=B
    assert tags==tags2
    np.testing.assert_allclose(P,Q,atol=1.e-12,rtol=0.)
    with np.load(NINE/'R3'/f'ghost_{f}.npz') as g:
        G=g['amp']
        np.testing.assert_array_equal(g['p'],[8,12,16])
    a,b=db(R),db(S)
    h=db(R[None]-P[None]+G[:,None])
    k=db(S[None]-Q[None]+G[:,None])
    d=b-a
    trial=k-h
    valid=(np.ptp(a,0)<=.5)&(np.ptp(b,0)<=.5)&((d.min(0)*d.max(0))>0)
    disjoint=valid&((b.max(0)-a.min(0))*(b.min(0)-a.max(0))>0)
    change=(np.sign(d[None])!=np.sign(trial))
    result=frame('A',f,a).rename(columns={'ref_dBsm':'A_dBsm','range_dB':'A_range_dB',
         'depth_dB':'A_depth_dB','depth_from_dB':'A_from_dB'}).drop(columns=['shape','screened'])
    for name,x in [('B_dBsm',b[0]),('B_depth_dB',b[0].max(0)-b[0]),('B_range_dB',np.ptp(b,0)),
                   ('eligible',valid),('disjoint',disjoint),('paired_dB',d[0]),('paired_min_dB',d.min(0)),
                   ('paired_max_dB',d.max(0)),('all_min_dB',b.min(0)-a.max(0)),('all_max_dB',b.max(0)-a.min(0)),
                   ('trial_min_dB',trial.min((0,1))),('trial_max_dB',trial.max((0,1))),
                   ('trial_all_min_dB',k.min((0,1))-h.max((0,1))),('trial_all_max_dB',k.max((0,1))-h.min((0,1))),
                   ('flips',change.sum((0,1))),('all_flip',change.all((0,1))),
                   ('trial_A_dBsm',h[-1,0]),('trial_B_dBsm',k[-1,0]),('trial_dB',trial[-1,0]),
                   ('common_mm',1000*abs(G[-1]-P[0])),('common_dB',db(G[-1])-db(P[0])),
                   ('common_deg',np.angle(G[-1]/P[0],deg=True)),
                   ('A_phase_deg',np.angle(R[0],deg=True)),('B_phase_deg',np.angle(S[0],deg=True))]:
        result[name]=x.ravel()
    for j,tag in enumerate(tags):
        result[tag+'_dB']=d[j].ravel()
        for m,order in enumerate((8,12,16)):
            result[f'{tag}_g{order}_dB']=trial[m,j].ravel()
    if draw:
        c.chart(HERE,'common','A',f,a,{'A with common bare':h[-1,0]},.5,ref_name='A, whole D')
        c.chart(HERE,'common','B',f,b,{'B with common bare':k[-1,0]},.5,ref_name='B, whole D')
    return result

def error_chart(z,shape,f):
    from matplotlib import pyplot as plt
    x=z[(z['shape']==shape)&(z.GHz==f)]
    fig,axs=plt.subplots(4,3,figsize=(13.8,9.5),layout='constrained',sharex=True)
    for j,el in enumerate(c.EL):
        for k,pol in enumerate(['VV','HH']):
            for i,g in enumerate(('reduced','coupled')):
                ax=axs[2*k+i,j]
                q=x[(x.el_deg==el)&(x.pol==pol)&(x.grid==g)]
                name='Reduced' if i==0 else 'Denser'
                ax.set_title(f'{shape}    {f} GHz    {el:g}°    {pol}    {name}',fontsize=10)
                for key,label,color,style in [('e','Total discrepancy','#132d49','-'),
                      ('b','Bare discrepancy','#bd6617','--'),('i','Increment discrepancy','#087861','-.')]:
                    ax.plot(q.az_deg,q[key+'_mm'],label=label,lw=1.6,color=color,ls=style)
                bad=q[~q.screened]
                ax.scatter(bad.az_deg,bad.e_mm,marker='x',color='k',s=12,lw=.9,label='Spread > 0.5 dB')
                ax.set_ylim(bottom=0)
                ax.set_xlim(0,360);ax.set_xticks(range(0,361,60))
                ax.grid(alpha=.2)
                if not j:ax.set_ylabel('Amplitude (mm)')
                if i and k:ax.set_xlabel('Azimuth (degrees)')
    fig.legend(*axs[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=4,frameon=False)
    fig.savefig(HERE/f'complex_{shape}_{f}.png',dpi=125)
    plt.close(fig)
