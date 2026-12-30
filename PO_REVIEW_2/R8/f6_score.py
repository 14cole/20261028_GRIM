"""Score rigid-motion tests and the existing independent calibration data separately."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
MODES = ['original','turned','moved','random','quarter','fan','compound','diagonal']
METHODS = ['stock','stock_F5','patch','patch_F5']


def level(z):
    return 10*np.log10(4*np.pi*abs(z)**2 + 1e-100)


def comparisons():
    parts = []
    with np.load(HERE/'f6.npz') as z:
        for model in ['rocket','four']:
            grid = [z[f'{model}_{q}'] for q in ('az','el','GHz')] + [['VV','HH','VH']]
            by = pd.MultiIndex.from_product(grid, names=['az','el','GHz','pol'])
            for mode in MODES:
                for method in METHODS:
                    target = level(z[f'{model}_{mode}_{method}'])
                    for test in ['motion','wave']:
                        if test=='motion' and mode=='original':continue
                        if test=='wave' and model!='four':continue
                        ref = level(z[f'{model}_original_{method}']) if test=='motion' else level(z['ref1'])
                        u = np.zeros_like(ref) if test=='motion' else abs(ref-level(z['ref0']))
                        depth = ref.max()-ref
                        delta = target-ref
                        frame = by.to_frame(index=False).assign(shape=model,method=method,mode=mode,test=test,
                              ref_dBsm=ref.ravel(),test_dBsm=target.ravel(),delta_dB=delta.ravel(),
                              depth_dB=depth.ravel(),movement_dB=u.ravel(),valid=(u.ravel()<=.5).astype(int),
                              over3=(abs(delta.ravel())>3).astype(int))
                        parts.append(frame)
    return pd.concat(parts, ignore_index=True)


def plots(z, model, test, method):
    a,e,f = [z[f'{model}_{q}'] for q in ('az','el','GHz')]
    ref = level(z[f'{model}_original_{method}']) if test=='motion' else level(z['ref1'])
    fig,axes=plt.subplots(len(e)*4,len(f),figsize=(12,5*len(e)),sharex=True,layout='constrained')
    for i, j, p in np.ndindex(len(e),len(f),2):
        q = slice(None),i,j,p
        row = 4*i+2*p
        top,bottom = axes[row:row+2,j]
        top.plot(a,ref[q],color='black',lw=2,label='base' if test=='motion' else 'EFIE')
        bottom.axhspan(-3,3,color='#e1eeea')
        for mode in MODES[int(test=='motion'):]:
            vals=level(z[f'{model}_{mode}_{method}'])[q]
            line, = top.plot(a,vals,'-o',ms=2,lw=1,label=mode)
            bottom.plot(a,vals-ref[q],'-o',ms=2,lw=1,color=line.get_color())
        if not j:
            top.set_ylabel(f"{('VV','HH')[p]} · {e[i]}° el\ndBsm")
            bottom.set_ylabel("Difference (dB)")
        if not row: top.set_title(f"{f[j]} GHz")
        for ax in [top,bottom]:
            ax.grid(alpha=.2)
            ax.set_xticks(np.arange(0,331,60))
        if row==len(e)*4-2:bottom.set_xlabel('Original azimuth (degrees)')
    axes[0,-1].legend(loc='upper left',bbox_to_anchor=(1,1),ncol=1,fontsize=8)
    fig.suptitle(f"{model.capitalize()} · {method} · "+("same views after transformation" if test=="motion" else "all views versus EFIE, including unresolved"))
    fig.savefig(HERE/f'f6_{model}_{test}_{method}.png', dpi=120)
    plt.close(fig)


if __name__=='__main__':
    d = comparisons()
    d.to_csv(HERE/'f6_levels.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    d = d[d.valid==1].copy()
    d['bin_low']=(d.depth_dB//10).astype(int)*10
    d['absolute']=abs(d.delta_dB)
    keys=['shape','test','mode','method','pol']
    for name,group in [('summary',keys),('depth',keys+['bin_low'])]:
        d.groupby(group).agg(n=('over3','size'),misses=('over3','sum'),maximum=('absolute','max'),
                              median=('absolute','median')).reset_index().to_csv(HERE/f'f6_{name}.csv',index=False)
    with np.load(HERE/'f6.npz') as z:
        for model, test in [('rocket','motion'),('four','motion'),('four','wave')]:
            for method in ['stock','patch_F5']:
                plots(z,model,test,method)
