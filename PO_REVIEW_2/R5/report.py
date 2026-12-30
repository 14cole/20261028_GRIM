"""Measured m1 is the sole reference for scoring. No level or angle adjustment."""
import csv
import itertools
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from sources import HERE, audit
from almond import AZ, FREQ, MESHES

DEPTH = [0,10,20,30,40,50,np.inf]
POLS = ('VV','HH')
METHODS = ('po','efie','archie','m2')
COLORS = dict(m1='#15202b',m2='#7d8a96',po='#ce5010',efie='#0065a4',archie='#138b69')
LABELS = dict(m1='Measured m1',m2='Scaled measurement m2',po='GRIM PO',
              efie='Codex EFIE',archie='UT ARCHIE-AIM')
SIZES = [2*(nx-1)*np_ for nx,np_ in MESHES]


def save(name, rows):
    with (HERE/name).open('w', newline='') as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def plots(f, data, title='Austin IIIA   /   PEC almond', out=HERE):
    fig, axes = plt.subplots(2, 2, figsize=(13, 6.8), sharex=True)
    for col,pol in enumerate(POLS):
        upper, lower = axes[:,col]
        upper.set_title(pol,fontsize=13,fontweight='bold')
        upper.set_ylabel('Level (dBsm)')
        lower.set_ylabel('Difference from m1 (dB)')
        lower.set_xlabel('Azimuth (degrees)')
        lower.axhspan(-3,3,color='#e1f2ee')
        lower.axhline(0,color='#65717f',lw=.7)
        for ax in (upper,lower):
            ax.set_xticks(np.arange(0,181,30))
            ax.set_xlim(0,180)
            ax.grid(color='#ccd7db',alpha=.6,lw=.55)
            ax.spines[['top','right']].set_visible(False)
        for key in ('m1','m2','po','efie','archie'):
            if key not in data[pol]:
                continue
            z = data[pol][key]
            if not np.isfinite(z).any():
                continue
            kw=dict(color=COLORS[key],label=LABELS[key],lw=1.35 if key!='m2' else 1.,
                    ls='--' if key in ('m2','archie') else '-')
            upper.plot(AZ,z,**kw)
            if key!='m1':
                lower.plot(AZ,z-data[pol]['m1'],**kw)
    fig.suptitle(f'{title}   /   {f:g} GHz   /   elevation 0°',
                 x=.055,y=.98,ha='left',weight='bold',fontsize=15)
    handles, labels = axes[0,0].get_legend_handles_labels()
    fig.legend(handles,labels,ncol=len(labels),loc='upper center',bbox_to_anchor=(.50,.933),
               frameon=False)
    fig.tight_layout(rect=[0,0,1,.895])
    fig.savefig(out/f'azimuth_{f:g}.png',dpi=140)
    plt.close(fig)


def calculate():
    data = audit()
    rows, runs = [], []
    for j,f in enumerate(FREQ,1):
        plot = {}
        for k,pol in enumerate(POLS):
            d = {}
            for prefix,key,scale in [('meas.m1','m1',1),('meas.m2','m2',2),('ref','archie',1)]:
                raw,z = data[prefix,'fx'+str(j),pol]
                d[key] = z if raw*scale == f else np.full(len(AZ),np.nan)
            assert np.isfinite(d['m1']).all()
            assert np.isfinite(d['m2']).all() == (j!=2)
            assert np.isfinite(d['archie']).all() == (j!=2)
            d['depth'] = d['m1'].max()-d['m1']
            for method in ('po','efie'):
                for mesh,size in zip(MESHES,SIZES):
                    d[f'{method}_{size}'] = np.load(f'{method}_{mesh[0]}_{f}.npy')[:,k]
                d[method] = d[f'{method}_{SIZES[-1]}']
                d[method+'_movement'] = abs(d[method]-d[f'{method}_{SIZES[-2]}'])
            for key in METHODS:
                d['diff_'+key] = d[key]-d['m1']
            d['efie_minus_archie'] = d['efie']-d['archie']
            plot[pol] = d
            runs.append((f,pol,d))
            for i,az in enumerate(AZ):
                row = dict(GHz=f,az_deg=az,el_deg=0,pol=pol)
                row.update({key:'' if np.isnan(z[i]) else f'{z[i]:.9f}' for key,z in d.items()
                            if key not in ('po','efie')})
                rows.append(row)
        plots(f,plot)
    save('levels.csv',rows)
    return runs


def summarize(runs):
    rows, moves = [], []
    groups = list(FREQ)+['in_band']
    for f,pol in itertools.product(groups,POLS):
        subset = [d for freq,p,d in runs if pol==p and
                  ((f=='in_band' and freq<=10) or freq==f)]
        d = {k:np.concatenate([part[k] for part in subset]) for k in subset[0]}
        for method in METHODS:
            diff = d['diff_'+method]
            for lo,hi in [(0,np.inf)]+list(zip(DEPTH,DEPTH[1:])):
                choose = np.isfinite(diff)&(d['depth']>=lo)&(d['depth']<hi)
                x = abs(diff[choose])
                if len(x)==0:
                    continue
                rows.append(dict(GHz=f,pol=pol,method=method,depth_min=lo,depth_max=hi,
                                 n=x.size,over3=(x>3).sum(),median_abs_dB=f'{np.median(x):.5f}',
                                 p95_abs_dB=f'{np.quantile(x,.95):.5f}'))
        for method in ('po','efie'):
            for q,size in enumerate(SIZES):
                x = d[f'{method}_{size}']
                prev = d[f'{method}_{SIZES[max(0,q-1)]}']
                moves.append(dict(GHz=f,pol=pol,method=method,triangles=size,n=len(x),
                                  over3=(abs(x-d['m1'])>3).sum(),
                                  moved_over_05=(abs(x-prev)>.5).sum() if q else '',
                                  moved_over_3=(abs(x-prev)>3).sum() if q else ''))
    save('depth.csv',rows)
    save('mesh.csv',moves)


if __name__=='__main__':
    summarize(calculate())
