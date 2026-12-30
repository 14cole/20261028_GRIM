"""Complex contrasts and a check for ambiguity of the waterline inverse problem."""
from fields import *
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def db(z):
    return 10*np.log10(4*np.pi*abs(z)**2+1e-100)

def table(name,header,rows):
    with (HERE/(name+'.csv')).open('w') as g:
        w=csv.writer(g,lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)

def get(shape,method):
    return np.load(HERE/f'{shape}_{method}.npy')

def project(field):
    # Adjoint of a unit scalar point scatterer in the z=0 plane. No spectral extrapolation.
    az=np.deg2rad(AZ)
    x=np.linspace(-.25,.25,151)
    y=np.linspace(-.4,.4,241)
    result=np.zeros((len(y),len(x),field.shape[-1]),complex)
    for freq,z in zip(FREQ,field):
        k=-4j*np.pi*freq/.299792458
        a=np.exp(k*np.outer(y,np.sin(az)))
        b=np.exp(k*np.outer(np.cos(az),x))
        for i in range(field.shape[-1]):
            result[:,:,i]+=(a*z[:,i])@b
    return result/(len(AZ)*len(FREQ))

def plots(shape,ref,coarse,fields,repl):
    fig,ax=plt.subplots(2,4,figsize=(13,7),layout="constrained",sharex=True,sharey=True)
    z=project(np.stack([ref-coarse,ref-fields[0],ref-fields[1],ref-repl],-1).reshape(len(FREQ),len(AZ),8))
    np.save(HERE/(shape+'_images.npy'),z.reshape(*z.shape[:2],2,4))
    for p,pol in enumerate(['VV','HH']):
        for j,title in enumerate(['EFIE mesh change','EFIE − PO','EFIE − hybrid','Increment error, PO']):
            axes=ax[p,j]
            im=axes.imshow(db(z[:,:,4*p+j]),origin='lower',extent=(-.25,.25,-.4,.4),
                           cmap='magma',vmin=-65,vmax=-25)
            if not p: axes.set_title(title)
            if not j: axes.set_ylabel(pol+'   y (m)')
            if p: axes.set_xlabel('x (m)')
    fig.suptitle(shape+'   |   Waterline, 1–3 GHz   |   Coherent projection')
    fig.colorbar(im,ax=ax,label='dB relative to 1 m² point response',shrink=.84)
    fig.savefig(HERE/(shape+'_projection.png'),dpi=150)
    plt.close(fig)
    fig,ax=plt.subplots(4,3,figsize=(15,9),layout='constrained',sharex=True,sharey='row')
    for p,pol in enumerate(['VV','HH']):
        for j,i in enumerate([0,8,16]):
            x=ax[2*p,j]
            y=ax[2*p+1,j]
            x.set_title(f'{pol}   ·   {FREQ[i]:g} GHz')
            x.plot(AZ,db(ref[i,:,p]),color='#182937',lw=1.6,label='EFIE n=2')
            for t,label,c in zip(fields,['PO','Hybrid'],['#d95319','#008998']):
                x.plot(AZ,db(t[i,:,p]),color=c,lw=1,label=label)
                y.plot(AZ,db(t[i,:,p])-db(ref[i,:,p]),color=c,lw=1)
            y.axhspan(-3,3,color='#8192a2',alpha=.2)
            y.scatter(AZ,db(coarse[i,:,p])-db(ref[i,:,p]),s=5,color='#182937',label='n=1 minus n=2')
            if j==0:
                x.set_ylabel('Level (dBsm)')
                y.set_ylabel('Difference (dB)')
            if j==2 and not p:
                x.legend(fontsize=8,ncol=3)
                y.legend(fontsize=8)
            if p: y.set_xlabel('Azimuth (degrees)')
            for axes in (x,y):
                axes.set_xticks(np.arange(0,361,60))
                axes.grid(alpha=.2)
    fig.savefig(HERE/(shape+'_cuts.png'),dpi=150)
    plt.close(fig)

def main():
    levels=[]; counts=[]; contrasts=[]
    bc,br=get('plain','EFIE')
    for shape in BODIES:
        c,r=get(shape,'EFIE')
        depth=db(r).max(axis=1,keepdims=True)-db(r)
        u=abs(db(r)-db(c))
        fields=[get(shape,name) for name in ['PO','Hybrid']]
        settled=u<=.5
        base_good=abs(db(br)-db(bc))<=.5
        for name,t in zip(['PO','Hybrid'],fields):
            base=get('plain',name)
            a=t+br-base
            b=base+r-br
            err=db(t)-db(r)
            for i,j,p in np.ndindex(r.shape):
                at=i,j,p
                levels.append([shape,name,FREQ[i],AZ[j],0,['VV','HH'][p],db(r[at]),db(t[at]),
                    err[at],depth[at],u[at],abs(c[at]-r[at]),int(settled[at]),int(abs(err[at])>3),
                    db(a[at]),db(b[at]),int(base_good[at])])
            for p,pol in enumerate(['VV','HH']):
                good=settled[:,:,p]
                miss=abs(err[:,:,p])>3
                for low,high in [(0,10),(10,20),(20,30),(30,40),(40,np.inf),(0,np.inf)]:
                    mask=(depth[:,:,p]>=low)&(depth[:,:,p]<high)
                    valid=mask&good
                    counts.append([shape,name,pol,low,high,mask.sum(),(miss&mask).sum(),valid.sum(),
                        (miss&valid).sum(),(valid&(abs(err[:,:,p])>3+u[:,:,p])).sum()])
                if shape=='plain':continue
                valid=good&base_good[:,:,p]
                for label,test in [('bare',a),('increment',b)]:
                    after=abs(db(test[:,:,p])-db(r[:,:,p]))>3
                    contrasts.append([shape,name,pol,label,valid.sum(),(valid&miss).sum(),
                        (valid&miss&~after).sum(),(valid&~miss&after).sum(),(valid&after).sum()])
        if shape!='plain':
            plots(shape,r,c,fields,fields[0]+br-get('plain','PO'))
    table('looks','model test GHz az el pol ref_dBsm test_dBsm delta_dB depth_dB refinement_dB refinement_m screen over3 replace_bare_dBsm replace_increment_dBsm bare_screen',levels)
    table('depth','model test pol lo hi total over3 screened screened_over3 beyond3_plus_movement',counts)
    table('allocation','model test pol replaced paired before_over3 recovered lost after_over3',contrasts)

if __name__=='__main__':main()
