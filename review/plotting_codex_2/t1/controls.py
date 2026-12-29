"""Direct API controls, extra acquired support, holdout checks and figures."""
from study import *
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def controls():
    rows = []
    for c in base()+[Case('miss0.05',level=30,dx=.05), Case('tilt1',tilt=1),
                     Case('shadow0.01',shadow=.01),Case('near',level=30,distance=5)]:
        a,f,l,p,s,r,g,v = c.fields()
        pred,_,point = fit(s,l,p)
        for mode in ('cut','clean_then_cut','wider','joint','difference'):
            if mode=='wider':
                aa,ff,_,_,ss,_,gg,_ = replace(c,half=25,bw=6).fields()
                x = full(aa,ff,ss,box(c.length,4),'coherent')[0][20:-20,20:-20]
                assert np.allclose(g,gg[20:-20,20:-20])
            elif mode in ('cut','clean_then_cut'):
                x = full(a,f,s if mode=='cut' else s-point,box(c.length,4),'coherent')[0]
            else:
                x = pred if mode=='joint' else s-r
            e = abs(db(x[v])-db(g[v]))
            rows.append(dict(name=c.name, method=mode, pct=100*np.mean(e<=3),
                             median=np.median(e), p90=np.percentile(e,90), worst=e.max()))
    write('controls.csv',rows)


def report():
    data = list(csv.DictReader(open(OUT/'summary.csv')))
    cuts = [r for r in data if r['method']=='cut']
    main = [r for r in cuts if r['margin']=='4']
    groups = dict(baseline=lambda n:n in BASE, holdout=lambda n:n.startswith('hold'),
                  noise=lambda n:'_snr' in n, misplaced=lambda n:n.startswith('miss'),
                  taper=lambda n:n.startswith('tilt'), hidden=lambda n:n.startswith('shadow'))
    tally = []
    for name,test in groups.items():
        group = [r for r in main if test(r['name'])]
        def total(field):
            return sum(int(r[field]) for r in group)
        good = sum(round(float(r['within3_pct'])*int(r['scored'])/100) for r in group)
        tally.append(dict(group=name, cases=len(group), n=total('scored'), good=good,
                          green=total('safe'), wrong_green=total('false_safe'),
                          missed_good=total('unsafe_missed'), covered=total('risk_covers')))
    write('screen.csv',tally)
    for field in ['joint_ms','fit_ms']:
        print(field,'median',np.median([float(r[field]) for r in main]))
    def find(n,m):
        return float(next(r['within3_pct'] for r in cuts if r['name']==n and int(r['margin'])==m))
    def fraction(d,level,m):
        return np.mean([find(f'point{level}' if d==20 and level in (10,30) and k==0
                             else f'point{level}_d{d}_k{k}',m) for k in range(4)])
    margins = [1,2,3,4,6,8,12]
    distances = [5,8,12,16,20,24,32,40]
    fig,axs = plt.subplots(1,3,figsize=(12,4.2),layout='constrained')
    for ax,level in zip(axs,[0,10,30]):
        z = np.array([[fraction(d,level,m) for m in margins] for d in distances])
        im = ax.imshow(z, vmin=0,vmax=100, cmap='viridis',aspect='auto')
        for (i,j),val in np.ndenumerate(z):
            ax.text(j,i,f'{val:.0f}',ha='center',va='center',color='w' if val<52 else 'black',fontsize=9)
        ax.set(xticks=range(7),xticklabels=margins,yticks=range(8),yticklabels=distances,
               xlabel='Margin (in)',title=f'Point {level:+} dB')
    axs[0].set_ylabel('Point behind line (in)')
    fig.suptitle('Samples within 3 dB (%)   /   24 in line, 8–12 GHz, ±15°, four point phases')
    fig.savefig(OUT/'map.png',dpi=145)
    s = np.load(OUT/'samples.npz')
    fig,axs = plt.subplots(2,2,figsize=(11,6),layout='constrained',sharex=True,sharey=True)
    slices=[]
    for ax,n in zip(axs.flat,BASE):
        def get(k):
            return s[n+'_'+k]
        v,a,f,g = map(get,['scored','az_deg','f_Hz','truth'])
        e = db(get('cut'))-db(g)
        ax.set_facecolor('#eeeeee')
        im = ax.pcolormesh(a,f/1e9,np.where(v,e,np.nan).T,vmin=-9,vmax=9,cmap='RdBu_r',shading='nearest')
        ax.set_title(n+'     '+f'{find(n,4):.1f}% within 3 dB')
        for i,j in zip(*np.nonzero(v)):
            slices.append(dict(name=n,az_deg=a[i],GHz=f[j]/1e9,truth_db=db(g[i,j]),cut_error_db=e[i,j],
                               screen_db=get('risk_dB')[i,j]))
    write('per_sample.csv',slices)
    fig.colorbar(im,ax=axs.ravel().tolist(),label='Cut − truth (dB)',extend='both')
    fig.supxlabel('Azimuth (°)     /     gray excluded from score')
    fig.supylabel('Frequency (GHz)')
    fig.savefig(OUT/'errors.png',dpi=150)


if __name__ == '__main__':
    controls()
    report()
