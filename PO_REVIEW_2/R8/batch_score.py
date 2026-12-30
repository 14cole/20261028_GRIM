"""Check all 501-frequency controls without resolving any fields."""
from batch import AZ, EL, F, HERE, np, csv
import matplotlib.pyplot as plt

def db(z):
    return 10*np.log10(4*np.pi*abs(z)**2+1e-100)

with np.load(HERE/'batch.npz') as z, (HERE/'batch_summary.csv').open('w') as table, (HERE/'batch_depth.csv').open('w') as depth_table:
    w = csv.writer(table,lineterminator='\n')
    v = csv.writer(depth_table,lineterminator='\n')
    w.writerow("trial reference samples over3 max_abs_m GHz az el pol reference_dBsm trial_dBsm delta_dB depth_dB".split())
    v.writerow("trial reference pol lower_dB samples over3 max_abs_dB".split())
    fig,axes = plt.subplots(2,2,figsize=(10,6),layout="constrained",sharex=True)
    column = 0
    for test, base, lo, hi in [('zero','bare',0,501),('mixed','bare',0,1),('mixed','fixed',1,501),
                                ('mixed','whole',0,501),('fixed','single',0,501)]:
        t,r = [z[k][:,:,lo:hi] for k in (test,base)]
        diff = db(t)-db(r)
        depth = db(r).max(axis=0,keepdims=True)-db(r)
        i,j,k,p = np.unravel_index(abs(diff).argmax(),diff.shape)
        at = (i,j,k,p)
        w.writerow([test,base,diff.size,(abs(diff)>3).sum(),abs(t-r).max(),F[k+lo],AZ[i],EL[j],
                    ['VV','HH'][p],db(r)[at],db(t)[at],diff[at],depth[at]])
        for ch,name in enumerate(['VV','HH']):
            for start in range(0,1+int(depth[...,ch].max()),10):
                valid = (depth[...,ch]>=start)&(depth[...,ch]<start+10)
                u = abs(diff[...,ch][valid])
                v.writerow([test,base,name,start,u.size,(u>3).sum(),u.max(initial=0.)])
        if test=='mixed' and base in ['fixed','whole']:
            top,error=axes[:,column]
            top.set_title(f"{F[k+lo]:g} GHz, elevation {EL[j]:g}°")
            for ch,name,color in [(0,'VV','#286089'),(1,'HH','#b25728')]:
                cut = slice(None),j,k,ch
                top.plot(AZ,db(r)[cut],color=color,lw=1.7,label=name+' '+base)
                top.scatter(AZ,db(t)[cut],facecolors='none',edgecolors=color,label=name+' '+test)
                error.plot(AZ,diff[cut],color=color,marker='.',ms=6)
            if not column:
                top.set_ylabel("Level (dBsm)")
                error.set_ylabel("Change (dB)")
                top.legend(ncol=2,fontsize=8)
            for ax in [top,error]: ax.grid(alpha=.2)
            error.set_xlabel('Azimuth (degrees)')
            column += 1
    fig.savefig(HERE/'batch.png',dpi=145)
