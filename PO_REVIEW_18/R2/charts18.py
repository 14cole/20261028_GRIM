"""All six angular cuts and signed levels from saved numerical tables."""
from compare18 import *
from geometry18 import SIgrid
sys.path.insert(0,str(ROOT/'PO_REVIEW_16/R1'))
from draw import frame,axes,finish
from matplotlib import pyplot as plt

INK='#12304a'
COL=['#004864','#c05226','#7c487c','#1f897a']
NAMES={'down':'10 to 9.9999 GHz','up':'10 to 10.0001 GHz',
       'across':'9.9999 to 10.0001 GHz','span':'16 to 24 span cells at 10 GHz'}
F={'low':'9.9999 GHz','center':'10 GHz','high':'10.0001 GHz','S24':'10 GHz'}
LABEL={'low':'9.9999 GHz','center':'10 GHz','high':'10.0001 GHz','S24':'24 cells'}

def panels(title,y1,y2):
    fig,ax=frame(title)
    sub=[]
    for i,el in enumerate([-60,0,60]):
        for j,pol in enumerate(['VV','HH']):
            a,b=axes(ax,i,j,el,pol,y1,y2)
            sub.append((a,b,el,pol))
    return fig,ax,sub

def cut(q,el,pol):
    x=q[(q.el_deg==el)&(q.pol==pol)]
    np.testing.assert_array_equal(x.az_deg,np.arange(0,360,5))
    return x

def guide(a):
    a.axhline(0,color='#687b87',lw=.7)
    lo,hi=a.get_ylim()
    for y in [-3,3]:
        if lo<y<hi:a.axhline(y,ls=':',lw=.9,color='#324054')

def steps(d,test,field='total'):
    first,second=PAIRS[test]
    title='Drawing C  ·  '+NAMES[test]+'  ·  '+field+'  ·  dashed minus solid'
    fig,ax,work=panels(title,'Level (dBsm)','Difference (dB)')
    x=d[(d.test==test)&(d.field==field)]
    label='16 cells' if test=='span' else LABEL[first]
    for a,b,el,pol in work:
        for name,col in zip(['plain','w1'] if field=='total' else ['plain'],COL):
            q=cut(x[x.method==name],el,pol)
            method='Ordinary' if name=='plain' else 'W1'
            a.plot(q.az_deg,q.ref_dBsm,color=col,lw=1.65,label=method+' · '+label)
            a.plot(q.az_deg,q.level_dBsm,color=col,lw=1.2,ls='--',label=method+' · '+LABEL[second])
            b.plot(q.az_deg,q.signed_dB,color=col,lw=1.3)
        guide(b)
    finish(fig,ax,HERE/(test+('' if field=='total' else '_'+field)+'.png'))

def fits(d,tag):
    title='Drawing C  ·  '+F[tag]+'  ·  '+('24' if tag=='S24' else '16')+' span cells  ·  fitted minus ordinary'
    fig,ax,work=panels(title,'Level (dBsm)','Difference (dB)')
    x=d[d.test=='fit_'+tag]
    for a,b,el,pol in work:
        q=cut(x[x.method=='w1'],el,pol)
        a.plot(q.az_deg,q.ref_dBsm,color=INK,lw=1.8,label='Ordinary')
        for k,col,label,ls in zip(['w0.1','w10','half','w1'],COL,
                                ['Weight 0.1','Weight 10','96 sites','Weight 1'],['--','-.',':','-']):
            q=cut(x[x.method==k],el,pol)
            a.plot(q.az_deg,q.level_dBsm,color=col,ls=ls,lw=1.2,label=label)
            b.plot(q.az_deg,q.signed_dB,color=col,ls=ls,lw=1.2)
        guide(b)
    finish(fig,ax,HERE/('fit_'+tag+'.png'))

def design(d):
    fig,ax,work=panels('10 GHz  ·  drawings A and C  ·  signed C minus A','Level (dBsm)','Change (dB)')
    for a,b,el,pol in work:
        q=cut(d,el,pol)
        for case,col in zip('AC',[COL[0],COL[1]]):
            x=q[[k+'_'+case+'_dBsm' for k in ['F871','S24','fit16','fit24']]]
            a.fill_between(q.az_deg,x.min(axis=1),x.max(axis=1),color=col,alpha=.20)
            a.plot(q.az_deg,x.iloc[:,0],color=col,lw=1.6,label=case+' ordinary, 16')
            a.plot(q.az_deg,x.iloc[:,2],color=col,lw=1.,ls='--',label=case+' fitted, 16')
        b.fill_between(q.az_deg,q.four_low_dB,q.four_high_dB,color='#c8d6d1',alpha=.7,label='All 16 pairings')
        for k,col,style in zip(['F871','S24','fit16','fit24'],[INK,INK,COL[3],COL[3]],['-','--','-','--']):
            b.plot(q.az_deg,q[k+'_change_dB'],color=col,lw=1.25,ls=style,label=k)
        b.axhline(0,color='#687b87',lw=.7)
    paired_legend(fig,ax,'paired.png')

def sites(t,tip=False):
    labels=('Inner fin RMS','Tipward fin RMS') if tip else ('Held body RMS','Held fin RMS')
    parts=('near','far') if tip else ('held','fin')
    fig,ax,work=panels('Drawing C  ·  independent interior sites  ·  component RMS for unit incident amplitude',*labels)
    for a,b,el,pol in work:
        for p,part in zip([a,b],parts):
            for m,col in zip(['plain','w1'],COL):
                for tag,ls in [('center','-'),('S24','--')]:
                    q=cut(t[(t.run==tag)&(t.part==part)&(t.method==m)],el,pol)
                    label=('Ordinary' if m=='plain' else 'W1')+' · '+('16' if tag=='center' else '24')+' cells'
                    p.plot(q.az_deg,q.rms,color=col,ls=ls,lw=1.3,label=label)
            p.set_yscale('log')
    finish(fig,ax,HERE/('tipward.png' if tip else 'held.png'))

def geometry():
    fin=SIgrid(16)*1000.
    fig,(a,b)=plt.subplots(1,2,figsize=(11,4.6),gridspec_kw={'width_ratios':[1.45,1]})
    x=fin[:,0]
    for line in [*x,*x.swapaxes(0,1)]:a.plot(line[:,2],line[:,0],lw=.55,color='#9abcc2')
    for p in [x[:,0],x[:,-1],x[0],x[-1]]:a.plot(p[:,2],p[:,0],lw=1.5,color=INK)
    center=fin.mean(axis=1)
    probes=center[[6,12]][:,[8,16,24]].reshape(-1,3)
    a.scatter(probes[:,2],probes[:,0],s=23,color=COL[1],zorder=5,label='Held sites')
    a.legend(loc='upper right',frameon=False)
    a.set_title('Span and sweep',loc='left')
    a.set_xlabel('Axial position (mm)');a.set_ylabel('Local radial coordinate (mm)')
    a.set_aspect('equal')
    for y in [fin[-1],fin[0]]:
        b.fill_between(y[0,:,2],y[0,:,1],y[1,:,1],alpha=.17,color=INK if y[0,0,0]<100 else COL[3])
    for y,col,label in [(fin[0],INK,'Root'),(fin[-1],COL[3],'Tip')]:
        for j in range(2):
            b.plot(y[j,:,2],y[j,:,1],color=col,label=label if j==0 else None)
    b.legend(frameon=False,loc='lower right')
    b.set_title('Tip offset and thickness',loc='left')
    b.set_xlabel('Axial position (mm)');b.set_ylabel('Local tangent coordinate (mm)')
    for p in [a,b]:
        p.spines[['top','right']].set_visible(False)
        p.grid(alpha=.12)
    fig.suptitle('Drawing C  ·  first fin in its local frame  ·  32 by 16 cells',fontsize=14)
    fig.tight_layout(rect=(0,0,1,.94))
    fig.savefig(HERE/'geometry.png',dpi=150);plt.close(fig)

def render(t):
    d=t['levels.csv.gz']
    for test in PAIRS:steps(d,test)
    for field in ['bare','increment']:steps(d,'across',field)
    for tag in TAGS:fits(d,tag)
    design(t['paired.csv.gz'])
    neighbors(t["neighbor_pairs.csv.gz"])
    sites(t['probes.csv.gz'])
    sites(t['probes.csv.gz'],True)
    geometry()

def neighbors(d):
    fig,ax,work=panels('Drawing C minus A  ·  matched frequencies  ·  offsets relative to 10 GHz',
                       'Change (dB)','Step (dB)')
    for a,b,el,pol in work:
        for k,col in zip(['plain','w1'],COL):
            q=cut(d[d.method==k],el,pol)
            label='Ordinary' if k=='plain' else 'W1'
            a.plot(q.az_deg,q.center_change_dB,color=col,label=label,lw=1.4)
            for tag,style in [('low','--'),('high','-')]:
                b.plot(q.az_deg,q[tag+'_step_dB'],color=col,ls=style,lw=1.2,
                       label=label+' · '+('−' if tag=='low' else '+')+'100 kHz')
        a.axhline(0,color='#687b87',lw=.7)
        guide(b)
    paired_legend(fig,ax,'neighbor_pairs.png')

def paired_legend(fig,ax,name):
    fig.legend(*ax[0,0].get_legend_handles_labels(),loc='upper center',ncol=4,
               bbox_to_anchor=(.5,.973),frameon=False)
    fig.legend(*ax[1,0].get_legend_handles_labels(),loc='upper center',ncol=5,
               bbox_to_anchor=(.5,.953),frameon=False)
    fig.tight_layout(rect=(0,0,1,.937),h_pad=.7)
    fig.savefig(HERE/name,dpi=134)
    plt.close(fig)
