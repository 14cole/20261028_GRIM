from draw import frame,axes,finish
from settings import GHZ,SPACES
def draw(folder,d,s):
    for case in ['A','C']:
        for k in SPACES:
            v=d[(d.case==case)&(d.method==k)]
            for tag in GHZ:
                x=v[v.tag==tag]
                fig,ax=frame(f'Drawing {case}  ·  {k}  ·  {GHZ[tag]:.4f} GHz  ·  interior weights and sites')
                for i,e in enumerate([-60,0,60]):
                    for j,p in enumerate(['VV','HH']):
                        a,b=axes(ax,i,j,e,p,'Level (dBsm)','Error vs Q246 (dB)')
                        q=x[(x.el_deg==e)&(x.pol==p)]
                        u=q[q.variant=='plain']
                        a.plot(u.az_deg,u.ref_dBsm,label='Q246',c='#122939',lw=1.8)
                        b.axhspan(-3,3,color='#e0f1ed');b.axhline(0,lw=.6,c='#536e78')
                        for r,c,l in [('weak','#2567b0','--'),('strong','#bd4c0d',':'),('half','#a13d68','-.'),('near','#8b7000','--'),('W1','#007269','-')]:
                            z=q[q.variant==r]
                            a.plot(z.az_deg,z.level_dBsm,c=c,ls=l,lw=1.2,label=r)
                            b.plot(z.az_deg,z.delta_dB,c=c,ls=l,lw=1.2)
                finish(fig,ax,folder/f'{case}_{k}_{tag}.png')
            y=s[(s.case==case)&(s.method==k)&(s['first']=='center')]
            fig,ax=frame(f'Drawing {case}  ·  {k}  ·  frequency changes from 10 GHz')
            for i,e in enumerate([-60,0,60]):
                for j,p in enumerate(['VV','HH']):
                    a,b=axes(ax,i,j,e,p,'Plain step (dB)','W1 step (dB)')
                    for h,r in [(a,'plain'),(b,'W1')]:
                        h.axhspan(-3,3,color='#e0f1ed')
                        for t,c,lab in [('low','#265da2','−100 kHz'),('high','#b33c0c','+100 kHz')]:
                            x=y[(y.el_deg==e)&(y.pol==p)&(y.variant==r)&(y.second==t)]
                            h.plot(x.az_deg,x.delta_dB,c=c,lw=1.25,label=lab)
                            h.plot(x.az_deg,x.ref_step_dB,c=c,lw=1.,ls='--',label='Q246 '+lab)
            finish(fig,ax,folder/f'{case}_{k}_steps.png')
