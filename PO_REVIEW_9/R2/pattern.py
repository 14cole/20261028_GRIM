"""Transfer one direction of root-current change across numerical interventions."""
from records import *

def compare(a):
    x=a['s1_std']['root_xyz']
    r=permutation(x)
    w=weight(x)
    train=np.repeat(np.arange(18)%2==0,6)
    delta=shifts(a['s1_std'],a['s2_std'],w)
    U,s,_=np.linalg.svd(delta[:,train],full_matrices=False)
    u=U[:,0]
    # Absolute phase is arbitrary. Set the largest component to positive real.
    u*=np.exp(-1j*np.angle(u[np.argmax(abs(u))]))
    alt=(u-u[r]+u[r[r]]-u[r[r[r]]])/4
    mid=x.mean(1)
    out=pd.DataFrame(dict(x_mm=1000*mid[:,0],y_mm=1000*mid[:,1],z_mm=1000*mid[:,2],
                    edge_mm=1000/w**2,real=u.real,imag=u.imag,share=abs(u)**2,alternating_share=abs(alt)**2))
    out.to_csv(HERE/'pattern.csv',index=False)
    rows=[]
    pairs=[('s1_std',j) for j in ('s2_std','s3_std','s1_reverse','s1_wall','s1_fins','old_shell','finer_rule')]
    pairs.extend([('s1_wall','s3_std'),('s1_fins','s1_reverse'),('finer_rule','old_shell'),
            ('s2_std','s3_std'),('s2_reverse','s3_reverse'),('s3_std','s3_reverse')])
    for i,j in pairs:
        y=shifts(a[i],a[j],w)
        coef=u.conj()@y
        # Probe a one-coordinate reciprocal model for the *change*, not a solver.
        # In a rank-one reciprocal perturbation its drive and receive factors coincide.
        q=coef**2
        da=(a[j]['amp'][-1,:18]-a[i]['amp'][-1,:18]).ravel()
        c=np.vdot(q[train],da[train])/np.vdot(q[train],q[train])
        for label,take in [('fit',train),('held',~train)]:
            share=np.linalg.norm(coef[take])**2/np.linalg.norm(y[:,take])**2
            err=np.linalg.norm((da-c*q)[take])/np.linalg.norm(da[take])
            rows.append(dict(first=i,second=j,split=label,n=take.sum(),current_share=share,
                    current_norm=np.linalg.norm(y[:,take]),field_relative_error=err,
                    field_skill=1-err**2,field_norm_m=np.linalg.norm(da[take]),
                    gain_real=c.real,gain_imag=c.imag))
    paired=pd.DataFrame(rows)
    paired.to_csv(HERE/'transfer.csv',index=False)
    return out,paired

def draw(profile,paired):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    p=paired[paired.split=='held']
    fig,ax=plt.subplots(1,2,figsize=(12.7,5.4),gridspec_kw={'width_ratios':[1,1.5]},layout='constrained')
    by=profile.groupby('z_mm').share.sum()
    ax[0].bar(by.index,by*100,width=3.6,color='#175899')
    ax[0].set(xlabel='Axial station (mm)',ylabel='Share of squared pattern norm (%)',title='Pattern along the four roots')
    names={('s1_std','s2_std'):'1 → 2 rows',('s1_std','s3_std'):'1 → 3 rows',
           ('s2_std','s3_std'):'2 → 3 rows',('s1_std','s1_reverse'):'Diagonals, 1 row',
           ('s3_std','s3_reverse'):'Diagonals, 3 rows',('s1_std','s1_wall'):'Wall, 1 row',
           ('s1_std','s1_fins'):'Fins, 1 row',('s2_reverse','s3_reverse'):'Reversed, 2 → 3 rows',
           ('finer_rule','old_shell'):'Finer integration → coarser ends'}
    data=p.set_index(['first','second']).loc[list(names)]
    y=np.arange(len(data))
    ax[1].barh(y-.17,100*data.current_share,height=.31,color='#175899',label='Root projection')
    ax[1].barh(y+.17,100*data.field_skill,height=.31,color='#c45321',label='Field score')
    ax[1].set(yticks=y,yticklabels=list(names.values()),xlabel='Held-back score (%)',
              title='Transfer to the other nine azimuths')
    ax[1].invert_yaxis()
    ax[1].axvline(0,lw=.8,c='#333333')
    ax[1].legend(loc='lower center',bbox_to_anchor=(.5,1.06),ncol=2,frameon=False)
    for q in ax:q.spines[['right','top']].set_visible(False)
    fig.savefig(HERE/'transfer.png',dpi=150)
    plt.close(fig)
if __name__=='__main__':
    draw(*compare({k:load(k) for k in paths if k not in ['band5','band7']}))
