"""Per-cut levels and signed differences over all five-degree samples."""
from draw import frame,axes,finish,colors,root,level
import numpy as np

def shifts(path,title,d,stages,design=False):
    fig,ax=frame(title)
    for i,e in enumerate([-60,0,60]):
        for j,p in enumerate(['VV','HH']):
            a,b=axes(ax,i,j,e,p,'B minus A (dB)' if design else 'Level (dBsm)','Difference (dB)')
            v=d[(d.el_deg==e)&(d.pol==p)]
            y=v[v.stage==stages[0]]
            reference='F871_change_dB' if design else 'ref_dBsm'
            fine='S24_change_dB' if design else 'S24_dBsm'
            a.plot(y.az_deg,y[reference],color='#172638',label='F871',lw=1.9)
            a.fill_between(y.az_deg,y[reference],y[fine],color='#b6bfd0',alpha=.6)
            b.axhspan(-3,3,color='#e2f0e9')
            b.axhline(0,lw=.7,color='#6a797d')
            if design:a.axhline(0,lw=.7,color='#6a797d')
            for s,c,l in zip(stages,['#1f58a9','#c2580e','#007469','#892681'],['--','-.','-',':']):
                q=v[v.stage==s]
                assert len(q)==72
                style=dict(lw=1.35,color=c,ls=l)
                a.plot(q.az_deg,q.change_dB if design else q.level_dBsm,label=s,**style)
                b.plot(q.az_deg,q.delta_dB,**style)
                if design:
                    wrong=q[q.eligible&~q.right]
                    b.scatter(wrong.az_deg,wrong.delta_dB,color=c,s=15,zorder=8)
    finish(fig,ax,path)

def draw_all(folder,d,m,p,stages):
    last=stages[-1]
    for c in 'AB':
        v=d[d.case==c]
        for method in ['T12','L12','G12']:
            t=c+'  ·  10 GHz  ·  half taper  ·  '+method+'  ·  differences from F871'
            shifts(folder/(c+'_'+method+'.png'),t,v[v.method==method],stages)
        root(folder/(c+'_roots.png'),c+'  ·  '+last+'  ·  dashed line shows the reference span step',v[v.stage==last])
        for a,b in m[['first','second']].drop_duplicates().values:
            title=c+'  ·  higher-order tests at 10 GHz  ·  '+b+' minus '+a
            x=m[(m.case==c)&(m['first']==a)&(m.second==b)]
            fig,ax=frame(title)
            for i,e in enumerate([-60,0,60]):
                for j,pol in enumerate(['VV','HH']):
                    t,h=axes(ax,i,j,e,pol,'Difference (dB)','Root change (%)')
                    t.axhspan(-.5,.5,color='#e4f1ee')
                    for k,col in zip(['T12','L12','G12'],colors):
                        q=x[(x.el_deg==e)&(x.pol==pol)&(x.method==k)]
                        t.plot(q.az_deg,q.delta_dB,color=col,label=k,lw=1.25)
                        h.plot(q.az_deg,100*q.root_rel,color=col,lw=1.25)
                    h.set_ylim(bottom=0)
            finish(fig,ax,folder/(c+'_'+b+'_minus_'+a+'.png'))
    for k in ['T12','L12','G12']:
        shifts(folder/('paired_'+k+'.png'),k+'  ·  10 GHz  ·  signed design changes and errors against F871',
               p[p.method==k],stages,True)
