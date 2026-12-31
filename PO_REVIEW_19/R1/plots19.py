"""All 72 azimuths without omitting nulls, broadside or rotated looks."""
from pairing19 import *
sys.path.insert(0,str(ROOT/'PO_REVIEW_16/R1'))
from draw import frame,axes,finish
import matplotlib.pyplot as plt
ink='#12344a'
blue='#15587a'
orange='#ba4c16'
green='#087455'
purple='#884882'
def panels(title,labels):
    fig,ax=frame('10 GHz  ·  '+title)
    work=[]
    for i,el in enumerate([-60,0,60]):
        for j,pol in enumerate(['VV','HH']):
            a,b=axes(ax,i,j,el,pol,*labels)
            work.append((a,b,el,pol))
    return fig,ax,work
def cut(v,el,pol):
    u=v[(v.el_deg==el)&(v.pol==pol)]
    np.testing.assert_array_equal(u.az_deg,np.arange(0,360,5))
    return u
def guide(a):
    a.axhline(0,color='#71858b',lw=.7)
    lo,hi=a.get_ylim()
    for y in [-3,3]:
        if lo<=y<=hi:a.axhline(y,ls=':',lw=.85,color=ink)
def plot_mesh(data,case,test,field):
    x,y=PAIRS[test]
    fig,ax,w=panels('Drawing '+case+'  ·  '+field+'  ·  '+y+' minus '+x,('Level (dBsm)','Difference (dB)'))
    t=data[(data.case==case)&(data.test==test)&(data.field==field)]
    for a,b,e,p in w:
        for key,c in [('plain',blue),('W1',orange)] if field=='total' else [('plain',blue)]:
            u=cut(t[t.method==key],e,p)
            lab='Ordinary' if key=='plain' else 'W1'
            a.plot(u.az_deg,u.first_dBsm,color=c,ls='--',lw=1.15,label=lab+' '+x)
            a.plot(u.az_deg,u.second_dBsm,color=c,lw=1.5,label=lab+' '+y)
            b.plot(u.az_deg,u.signed_dB,color=c,lw=1.25)
        guide(b)
    finish(fig,ax,HERE/(case+'_'+test+'_'+field+'.png'))
def plot_fit(data,case):
    fig,ax,w=panels('Drawing '+case+'  ·  Q192  ·  fitted minus ordinary',('Level (dBsm)','Difference (dB)'))
    t=data[(data.case==case)&(data.test=='Q192_fit')]
    for a,b,e,p in w:
        y=cut(t[t.method=='W1'],e,p)
        a.plot(y.az_deg,y.first_dBsm,color=ink,lw=1.7,label='Ordinary')
        for label,k,c,ls in [('Weight 0.1','weak',green,'--'),('96 sites','half',purple,':'),
                             ('Weight 10','strong',blue,'-.'),('Weight 1','W1',orange,'-')]:
            u=cut(t[t.method==k],e,p)
            a.plot(u.az_deg,u.second_dBsm,color=c,ls=ls,lw=1.2,label=label)
            b.plot(u.az_deg,u.signed_dB,color=c,ls=ls,lw=1.2)
        guide(b)
    finish(fig,ax,HERE/f'{case}_fit.png')
def plot_design(d,fit):
    fig,ax,w=panels('Drawing C minus A  ·  '+('weight one' if fit else 'ordinary')+'  ·  shaded ranges include both prescriptions',
        ('Level (dBsm)','C minus A (dB)'))
    old,new=('fit16','fit192') if fit else ('F871','Q192')
    for a,b,e,p in w:
        u=cut(d,e,p)
        for c,col in [('A',blue),('C',orange)]:
            x=u[[tag+'_'+c+'_dBsm' for tag in CONTROLS]]
            a.fill_between(u.az_deg,x.min(axis=1),x.max(axis=1),color=col,alpha=.15)
            a.plot(u.az_deg,u[old+'_'+c+'_dBsm'],color=col,ls='--',lw=1.0,label=c+' F871')
            a.plot(u.az_deg,u[new+'_'+c+'_dBsm'],color=col,lw=1.45,label=c+' Q192')
        b.fill_between(u.az_deg,u.all_min_dB,u.all_max_dB,color='#c4d9d4',alpha=.8)
        b.plot(u.az_deg,u[old+'_change_dB'],color=ink,ls='--',lw=1.)
        b.plot(u.az_deg,u[new+'_change_dB'],color=ink,lw=1.4)
        b.axhline(0,color='#71858b',lw=.7)
    finish(fig,ax,HERE/('paired_'+('W1' if fit else 'plain')+'.png'))
def plot_step(d,complex_field):
    fig,ax,w=panels('C minus A  ·  Q192 versus F871  ·  '+('complex field' if complex_field else 'level change'),
        ('Field norm (mm)','Step norm (mm)') if complex_field else ('C minus A (dB)','Step (dB)'))
    t=d[d.test=='F871_to_Q192']
    for a,b,e,p in w:
        for k,c in [('plain',blue),('W1',orange)]:
            u=cut(t[t.method==k],e,p)
            for tag,grid,ls in [('first','F871','--'),('second','Q192','-')]:
                if complex_field:
                    v=1000*np.hypot(u[tag+'_real_m'],u[tag+'_imag_m'])
                    a.semilogy(u.az_deg,v,color=c,lw=1.2,ls=ls,label=k+' '+grid)
                else:a.plot(u.az_deg,u[tag+'_change_dB'],color=c,lw=1.2,ls=ls,label=k+' '+grid)
            if complex_field:b.semilogy(u.az_deg,u.difference_mm,color=c,lw=1.2)
            else:b.plot(u.az_deg,u.signed_dB,color=c,lw=1.2)
        if not complex_field:guide(b)
    finish(fig,ax,HERE/('complex.png' if complex_field else 'change_step.png'))
def render(f):
    plot_root()
    for c in 'AC':
        plot_components(f['components.csv.gz'],c)
        for test in PAIRS:plot_mesh(f['levels.csv.gz'],c,test,'total')
        for field in ['bare','increment']:plot_mesh(f['levels.csv.gz'],c,'F871_to_Q192',field)
        plot_fit(f['levels.csv.gz'],c)
    for fit in [False,True]:
        plot_design(f['paired.csv.gz'],fit)
        plot_step(f['complex_steps.csv.gz'],fit)

def plot_root():
    from matplotlib.collections import PolyCollection,LineCollection
    import geometry18
    from surface19 import draw as new_mesh
    fig,ax=plt.subplots(2,2,figsize=(10,8),sharey='row')
    basis=geometry18.row_basis()
    def polygons(a,x,c,face):
        a.add_collection(PolyCollection(x,edgecolor=c,facecolor=face,linewidth=.88))
    def traces(a,x):
        a.add_collection(LineCollection(x,color=orange,linewidth=2.8))
    for k,(name,body) in enumerate([('F871',geometry18.drawing('standard')),('Q192',new_mesh('C'))]):
        w,i,arm,ie,t,meta=body
        n=meta['n'];s=meta['span_cells'];m=meta['M']//96
        ids=np.unique(abs(ie[meta['fin_panels_per_arm']:]))[1:]-1
        op,edges=roots(body,ids)
        lines=1000*edges@basis.T
        front=lines[op[16]>0]
        wall=1000*w@basis.T
        center=wall.mean(2)
        selected=(center[:,:,0]>0)&(abs(center[:,:,1])<20)&(center[:,:,2]>30)&(center[:,:,2]<80)
        selected=selected&~((abs(center[:,:,1])<2.5)&(center[:,:,2]>50.8))
        a=ax[0,k]
        polygons(a,wall[selected][:,:,[1,2]],blue,'#edf4f7')
        traces(a,lines[:,:,[1,2]])
        a.set_xlim(-12,12);a.set_ylim(41,66)
        a.set_title(f'{name}    ·    {n} × {s} × {m} fin cells',loc='left',fontsize=12)
        a=ax[1,k]
        # The third panel group is the aft face in span × thickness order.
        side=1000*arm[2*n*s:2*n*s+m*s]@basis.T
        polygons(a,side[:,:,[1,0]],green,'#e2f0ec')
        traces(a,front[:,:,[1,0]])
        a.set_xlim(-7,7);a.set_ylim(72,95)
        a.set_xlabel('Local tangential position (mm)')
    ax[0,0].set_ylabel('Wall axial position (mm)')
    ax[1,0].set_ylabel('Aft fin face radial position (mm)')
    for a in ax.flat:a.spines[['top','right']].set_visible(False)
    fig.suptitle('Drawing C  ·  aft corner of the root  ·  shared edges in orange',fontsize=15)
    fig.tight_layout(rect=(0,0,1,.97))
    fig.savefig(HERE/'root.png',dpi=140);plt.close(fig)

def plot_components(d,c):
    fig,ax,w=panels('Drawing '+c+'  ·  ordinary  ·  changing one term at a time',('Level (dBsm)','Step (dB)'))
    t=d[d.case==c]
    for a,b,e,p in w:
        u=cut(t[t.field=='bare_only'],e,p)
        a.plot(u.az_deg,u.first_dBsm,color=ink,ls='--',lw=1.15,label='F871')
        for field,color,label in [('bare_only',blue,'Change bare only'),('increment_only',orange,'Change increment only')]:
            u=cut(t[t.field==field],e,p)
            a.plot(u.az_deg,u.second_dBsm,color=color,lw=1.05,label=label)
            b.plot(u.az_deg,u.signed_dB,color=color,lw=1.05)
        a.plot(u.az_deg,u.full_dBsm,color=green,lw=1.5,label='Q192')
        b.plot(u.az_deg,u.baseline_dB,color=green,lw=1.5)
        guide(b)
    finish(fig,ax,HERE/(c+'_components.png'))
