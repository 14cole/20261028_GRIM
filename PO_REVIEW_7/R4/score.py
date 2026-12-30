"""Compare the final two order limits against Round 6 archived fields."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]/'PO_REVIEW_6/R7'
az=np.arange(0.,360.,5.)
el=np.array([-60.,0.,60.])
pol=['VV','HH']
def db(x):
    return 10*np.log10(4*np.pi*abs(x)**2)

def chart(n,f,levels):
    fig,axs=plt.subplots(4,3,figsize=(13.2,8.5),layout='constrained',sharex=True,
                         gridspec_kw={'height_ratios':[1.4,1,1.4,1]})
    for i,e in enumerate(el):
        for j,p in enumerate(pol):
            hi,lo=axs[2*j:2*j+2,i]
            ref=levels['previous'][:,i,j]
            hi.plot(az,ref,color='#17364e',lw=2.8,label='Round 6')
            for name,title,color,ls in [('sector','Direct sector','#d25b1e','--'),('compact','Compressed','#008276',':')]:
                v=levels[name][:,i,j]
                hi.plot(az,v,color=color,lw=1.6,ls=ls,label=title)
                lo.plot(az,1.e12*(v-ref),color=color,lw=1.2,label=title)
            if not j:hi.set_title(f'{f} GHz     /     Grid {n}     /     {e:g}° elevation')
            lo.axhline(0,color='#526270',lw=.5)
            if not i:
                hi.set_ylabel(p+'   dBsm')
                lo.set_ylabel('Signed Δ   (10⁻¹² dB)')
            if j:lo.set_xlabel('Azimuth (degrees)')
            for a in [hi,lo]:
                a.set_xlim(0,360)
                a.set_xticks(range(0,361,60))
                a.grid(alpha=.18)
                a.spines[['right','top']].set_visible(False)
    fig.legend(*axs[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=3,frameon=False)
    fig.savefig(HERE/f'cuts_{n}_{f}.png',dpi=125)
    plt.close(fig)

def run():
    records=[];samples=[];timings=[]
    for n,f,M in [(2,3,24),(4,3,24),(4,5,24),(4,10,40)]:
        old=np.load(BASE/f'full_{n}_{f}_{M}.npz')
        solutions={'previous':old,**{k:np.load(HERE/f'{k}_{n}_{f}.npz') for k in ('sector','compact')}}
        for name,d in solutions.items():
            np.testing.assert_array_equal(old['root_xyz'],d['root_xyz'])
            np.testing.assert_array_equal(old['mode'][-2:],d['mode'][-2:])
            timings.append(dict(n=n,GHz=f,method=name,orders=len(d['mode']),
               **{x:d[x].item() for x in ['triangles','rows','meridian','unique','kernel_bytes']},
               **{x:d[x][-1] for x in ['cpu_s','wall_s','peak_MiB','cond','body_cond','residual','sym']},
               original_rows=5*int(d['meridian']),stored_rows=int(d['kernel_bytes'])//(16*(M+2)*int(d['unique'])),
               rank=d['audit'][:,2].max() if 'audit' in d else 0,audit=d['audit'][:,3].max() if 'audit' in d else 0,
               assembly_cpu_s=d['assembly_cpu_s'].item() if 'assembly_cpu_s' in d else None))
        for step in [-2,-1]:
            results={k:db(w['amp'][step]) for k,w in solutions.items()}
            base=results['previous']
            depth=base.max(0)-base
            a,e,p=np.meshgrid(az,el,pol,indexing='ij')
            t=pd.DataFrame(dict(n=n,GHz=f,cap=old['mode'][step],final=step==-1,az_deg=a.ravel(),el_deg=e.ravel(),pol=p.ravel(),
                 depth_dB=depth.ravel(),depth_from_dB=10*(depth.ravel()//10),ref_dBsm=base.ravel()))
            for name in ['sector','compact']:
                v=solutions[name]
                delta=results[name]-base
                t[name+'_dBsm']=results[name].ravel()
                t[name+'_dB']=delta.ravel()
                x=old['root'][step,:,:18]
                y=old['amp'][step]
                records.append(dict(n=n,GHz=f,method=name,cap=old['mode'][step],final=step==-1,
                   max_abs_dB=abs(delta).max(),root_rel=np.linalg.norm(v['root'][step]-x)/np.linalg.norm(x),
                   field_rel=np.linalg.norm(v['amp'][step]-y)/np.linalg.norm(y)))
            if step==-1:chart(n,f,results)
            samples.append(t)
    d=pd.concat(samples,ignore_index=True)
    d.to_csv(HERE/'levels.csv',index=False)
    t=pd.DataFrame(timings)
    t.to_csv(HERE/'timing.csv',index=False)
    r=pd.DataFrame(records)
    r.to_csv(HERE/'accuracy.csv',index=False)
    depth=d.groupby(['final','n','GHz','pol','depth_from_dB']).agg(
        count=('pol','size'),sector_miss=('sector_dB',lambda a:sum(abs(a)>3)),
        compact_miss=('compact_dB',lambda a:sum(abs(a)>3)),max_abs_dB=('compact_dB',lambda a:max(abs(a))))
    depth.to_csv(HERE/'depth.csv')
    print(r.groupby('method')[['max_abs_dB','root_rel','field_rel']].max())
    print(t[['n','GHz','method','original_rows','stored_rows','rank','audit','cpu_s','wall_s','peak_MiB']].to_string(index=False))
    print(t.groupby('method').cpu_s.sum())
    for q in [d,d[d.final]]:
        print(q.loc[q.compact_dB.abs().idxmax()].to_dict())
        print(q.groupby('depth_from_dB').size())
if __name__=='__main__':
    run()
