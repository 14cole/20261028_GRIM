"""Recompute the numerical checks and summaries from the stored complex arrays."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from probe18 import P
import sphere,validate_rows,validate_sectors

def ratio(a,b):
    return np.linalg.norm(a-b)/np.linalg.norm(b)

def summaries():
    times=[]
    for key,tag in [('sphere',sphere),('row_tests',validate_rows),('sectors',validate_sectors)]:
        cpu,elapsed,peak=tag.audit(P/(key+'.npz'))
        times.append(dict(test=key,cpu_s=cpu,elapsed_s=elapsed,peak_MiB=peak))
    result={'timing.csv':pd.DataFrame(times)}
    with np.load(P/'sphere.npz') as q:
        rows=[]
        raw=[]
        for n,matrix in zip(q['orders'],q['rows']):
            for m,v,ref in zip(q['modes'],matrix,q['exact']):
                y=v.sum(0)
                d=[ratio(y-a,ref) for a in v]
                rows.append(dict(n=n,mode=m,sector=m%4,relative=ratio(y,ref),
                                 omit_band=d[0],omit_north=d[1],omit_south=d[2]))
                for i,pt in enumerate(q['loc']):
                    for j,c in enumerate('xyz'):
                        a,b=y[i,j],ref[i,j]
                        raw.append(dict(n=n,mode=m,site=i,component=c,x_m=pt[0],y_m=pt[1],z_m=pt[2],
                              trial_real=a.real,trial_imag=a.imag,ref_real=b.real,ref_imag=b.imag,
                              difference_real=(a-b).real,difference_imag=(a-b).imag))
        result['sphere.csv']=pd.DataFrame(rows)
        result['sphere_fields.csv.gz']=pd.DataFrame(raw)

    with np.load(P/'row_tests.npz') as q:
        rows=[]
        for i,e in enumerate(q['index']):
            area='wall' if i<5 else 'junction' if i<11 else 'fin'
            rows.append(dict(edge=e,surface=area,relative=ratio(q['tri'][i],q['dyad'][i])))
        result['triangles.csv']=pd.DataFrame(rows)
        a,b=q['modes'],q['oracle']
        result['harmonics.csv']=pd.DataFrame([dict(mode=m,sector=m%4,relative=ratio(a[:,i],b[:,i]),
              direct_norm=np.linalg.norm(b[:,i]),difference_norm=np.linalg.norm(a[:,i]-b[:,i]))
              for i,m in enumerate(q['harmonics'])])
        result['supports.csv']=pd.DataFrame([dict(end='north' if i<6 else 'south',
              node=p,relative=ratio(a[i],b[i])) for i,p in enumerate(q['nodes'].ravel())])
    with np.load(P/'sectors.npz') as q:
        vectors=[]
        for j in range(4):
            r=np.fft.fft(q['actual'],axis=0)[j]/4
            s=np.fft.fft(q['actual']-q['inc'],axis=0)[j]/4
            y=q['predicted'][j]
            p=y-q['projected'][j]
            vectors.append(dict(sector=j,total_relative=ratio(y,r),source_relative=ratio(p,s),
                                source_norm=np.linalg.norm(s),total_norm=np.linalg.norm(r)))
        result['sectors.csv']=pd.DataFrame(vectors)
        result['adjoint.csv']=pd.DataFrame(dict(mode=q['modes'],sector=q['modes']%4,relative=q['adjoint']))
        result['incident.csv']=pd.DataFrame(dict(GHz=[9.9999,10.,10.0001],relative=q['plane']))
        nm=np.linalg.norm(q['actual'])
        result['controls.csv']=pd.DataFrame([dict(change=key,relative=np.linalg.norm(q[key])/nm)
                                             for key in ('seam','pole')])
    return result

def plots(tables):
    from matplotlib import pyplot as plt
    fg='#193447'
    colors=['#255995','#ad5115','#16816c','#7c4295']
    fig,axes=plt.subplots(2,2,figsize=(12,7.5),layout='constrained')
    ax,ay,bx,by=axes.ravel()
    q=tables['sphere.csv']
    for m,c in enumerate(['#aeab47',*colors]):
        u=q[q['mode'].abs()==m].groupby('n',sort=True).relative.max()
        ax.loglog(u.index,u,marker='o',label=f'{m}',color=c)
    ax.set_xticks(sphere.COUNTS,list(map(str,sphere.COUNTS)))
    ax.set_xticks([],minor=True)
    ax.set_xlabel('Sphere meridian intervals')
    ax.legend(title='|m|',ncols=5,fontsize=9,columnspacing=1.)
    ax.set_title('Split sphere vs analytic solution',loc='left',color=fg)
    a=tables['harmonics.csv']
    for j,c in enumerate(colors):
        f=a[a.sector==j]
        ay.scatter(f['mode'],f.relative,s=22,label=str(j),color=c)
    ay.set_yscale('log')
    ay.set_xlabel('Signed end harmonic m')
    ay.legend(title='Sector',ncols=4,fontsize=9)
    ay.set_title('End currents vs Cartesian integration',loc='left',color=fg)
    w=tables['adjoint.csv'].sort_values('mode')
    bx.plot(w['mode'],w.relative,color='#8297a5',lw=.75)
    for j,c in enumerate(colors):
        f=w[w.sector==j]
        bx.scatter(f['mode'],f.relative,s=19,color=c,zorder=3)
    bx.set_xlabel('Signed end harmonic m')
    bx.set_title('Elimination vs direct solve',loc='left',color=fg)
    bx.set_ylim(bottom=0.)
    u=tables['sectors.csv']
    by.bar(u.sector-.18,u.total_relative,width=.34,color=colors[0],label='Total')
    by.bar(u.sector+.18,u.source_relative,width=.34,color=colors[1],label='Source only')
    by.set_xticks(range(4))
    by.set_xlabel('Quarter-turn sector')
    by.set_ylim(0.,3.35e-14)
    by.legend(ncols=2,loc="upper center")
    by.set_title('Fourier reconstruction vs physical copies',loc='left',color=fg)
    for a in axes.ravel():
        a.set_ylabel('Relative complex norm error')
        a.set_axisbelow(True)
        a.grid(True,alpha=.2)
        a.spines[['top','right']].set_visible(False)
    fig.savefig(P/'checks.png',dpi=145)
    plt.close(fig)

def main(make):
    data=summaries()
    for filename,a in data.items():
        assert np.isfinite(a.select_dtypes(include='number')).all().all()
        path=P/filename
        if make:a.to_csv(path,index=False,compression=dict(method='gzip',mtime=1) if filename.endswith('.gz') else None)
        b=pd.read_csv(path,float_precision='round_trip')
        pd.testing.assert_frame_equal(a,b,check_dtype=False,atol=1.e-22,rtol=2.e-10,check_exact=False)
    if make:plots(data)
    print('Verified',len(data),'tables, nine analytic modes, 81 signed end harmonics and four physical sectors.')

if __name__=='__main__':
    assert sys.argv[1:] in ([],['generate'])
    main(len(sys.argv)==2)
