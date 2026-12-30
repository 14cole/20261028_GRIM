"""Create whole-run summary and maximum absolute error at each azimuth."""
from compare import compare,_load_grim
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt

def stages(tag,kind):
    with open(f'{tag}_{kind}.csv') as f:
        rows=list(csv.DictReader(f))
    field=sum(float(r['elapsed_s'])*(1 if r['stage'].startswith('exit') else -1) for r in rows if '_' in r['stage'])
    return (float(rows[2]['elapsed_s']),field,float(rows[-1]['elapsed_s']),float(rows[-1]['peak_MiB']))

def summarize():
    with open('summary.csv','w',newline='') as out:
        w=csv.writer(out)
        w.writerow('case version prefield_s sum_s total_s peak_MiB ratio output max_abs_dB max_abs_F_m samples within3'.split())
        for tag in ('test4','mid','scale','full'):
            with open(tag+'_diff.csv') as f:
                data=list(csv.DictReader(f))
            for kind in ('base','fast'):
                stats=stages(tag,kind)
                for product in ('whole','_parts'):
                    rows=[r for r in data if r['output']==product]
                    w.writerow([tag,kind,*stats,stages(tag,'base')[2]/stats[2],product,
                            max(float(r['max_abs_dB']) for r in rows),max(float(r['max_abs_F_m']) for r in rows),
                            sum(int(r['samples']) for r in rows),sum(int(r['within3']) for r in rows)])

def by_angle(d):
    fig,axs=plt.subplots(2,1,figsize=(12,6),layout='constrained')
    with open('full_az.csv','w',newline='') as out:
        w=csv.writer(out)
        w.writerow('output az GHz el pol signed_dB down_dB max_abs_F_m'.split())
        for suffix,ax in zip(['','_parts'],axs):
            aa,bb=[_load_grim(str(d/k/('vehicle'+suffix+'.grim'))) for k in ('base','fast')]
            a,b=aa['_amp'],bb['_amp']
            with np.errstate(divide='ignore',invalid='ignore'):
                err=20*np.log10(abs(b)/abs(a))
            err[(a==0)&(b==0)]=0.
            peak=abs(a).max(axis=0)
            for i,x in enumerate(aa['azimuths']):
                l,j,p=np.unravel_index(abs(err[i]).argmax(),err[i].shape)
                w.writerow([suffix or 'whole',x,aa['frequencies'][j],aa['elevations'][l],aa['polarizations'][p],
                            err[i,l,j,p],20*np.log10(peak[l,j,p]/abs(a[i,l,j,p])),abs(a[i]-b[i]).max()])
            ax.semilogy(aa['azimuths'],abs(err).max(axis=(1,2,3)),lw=.8)
            ax.set(xlim=(0,360),ylabel='Max |change| (dB)',title='Parts only' if suffix else 'Whole vehicle')
            ax.grid(alpha=.18)
            del aa,bb,a,b,err
    axs[1].set_xlabel('Azimuth (degrees)')
    fig.savefig('full.png',dpi=130)

if __name__=='__main__':
    import sys
    d=Path(sys.argv[1])
    compare(d)
    summarize()
    by_angle(d)
