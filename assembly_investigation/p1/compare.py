"""Run with GRIM dependencies after generating the reference fields."""
from fixed import build
import numpy as np
import csv
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt

def db(v):
    return 20*np.log10(np.maximum(abs(v),1.e-30))

def pod(d,p):
    x=lambda s:d[p+s]
    b=x('0')
    singles=[x('0'+i)-b for i in '123']
    sets={'isolated':[x(i) for i in '123'],'separate':singles}
    pairs=[]
    for i,j,k in ['123','132','231']:
        sets['group'+i+j]=[x('0'+i+j)-b,x('0'+k)-b]
        pairs.append(x('0'+i+j)-x('0'+i)-x('0'+j)+b)
    sets['allpairs']=singles+pairs
    return b,sets,x('0123'),{s:x(s) for s in ('bistar','two','three')}

def tube(fs,z,l,cut):
    def field(s):
        return np.stack([np.load(f'cache/{f}_{z}_{l}_{s}.npz')['F'] for f in fs])
    b,a,h,r=map(field,('0','A','B','AB'))
    sets={'omitB':[a-b], 'omitA':[h-b],'separate':[a-b,h-b]}
    if cut=='mixed':
        for span in [.5,2.]:
            x=lambda name: np.load(f'cache/mixed{span}_{name}_{l}.npz')['F'][None]
            sets['mixed'+str(span)]=[a-b,h-b,x('AB')-x('A')-x('B')+x('0')]
            sets['local'+str(span)]=[x('AB')-x('0')]
    elif cut:
        for span in [.25,.5,1.,1.5]:
            x=lambda name: np.load(f'cache/cut{span}_{name}_{2.05 if span==.25 and l==1.85 else l}.npz')['F'][None]
            sets['cut'+str(span)]=[x('AB')-x('0')]
    return b,sets,r,{}

def compare(name,fs,az,hi,lo):
    b,parts,ref,extra=hi
    b0,p0,r0,e0=lo
    result={}
    coarse={}
    for s,ps in parts.items():
        result[s]=build(fs,az,b,*ps)
        coarse[s]=b0+sum(p0[s])
        assert np.max(abs(result[s]-(b+sum(ps))))<1e-10
    result.update(extra)
    coarse.update(e0)
    e=db(r0)-db(ref)
    cutoff=abs(e)<.5
    if name.startswith(('tube','mixed','cuts')):
        z=.35 if name=='tube0.35' else 0.
        alt=np.stack([np.load(f'check{f}_{z}.npz')['F'] for f in fs])
        diff=db(alt)-db(ref)
        print(name,'alternate check',abs(diff).max())
        cutoff &= abs(diff)<.5
    else: diff=e
    down=db(ref).max(axis=-1,keepdims=True)-db(ref)
    aznose=abs((az-90+180)%360-180)<=30
    print(name,'max ref shift',np.max(abs(e)),'excluded',np.sum(~cutoff))
    keys=list(result)
    with open(name+'.csv','w',newline='') as file:
        w=csv.writer(file)
        w.writerow(['GHz','pol','az_deg','ref_dBsm','down_dB','coarse_minus_fine_dB','ref_pass','check_minus_fine_dB']+
                   [s+suffix for s in keys for suffix in ['_error_dB','_coarse_minus_fine_dB']])
        for i in np.ndindex(ref.shape):
            w.writerow([fs[i[0]],['VV','HH'][i[1]],az[i[2]],round(db(ref[i]),6),round(down[i],6),round(e[i],6),int(cutoff[i]),round(diff[i],6)]+
                       [round(v,6) for s in keys for v in [db(result[s][i])-db(ref[i]),db(coarse[s][i])-db(result[s][i])]])
    for s,y in result.items():
        err=db(y)-db(ref)
        move=db(coarse[s])-db(y)
        valid=cutoff&(abs(move)<.5)
        for band,mask in [('all',valid),('nose',valid & aznose),('rest',valid & ~aznose),('top20',valid&(down<=20)),*[(f'{f}GHz',valid&(np.asarray(fs)[:,None,None]==f)) for f in fs],*[(f'{f}GHz_nose',valid&(np.asarray(fs)[:,None,None]==f)&aznose) for f in fs]]:
            ab=abs(err[mask])
            i=np.unravel_index(np.argmax(np.where(mask,abs(err),-1)),err.shape)
            summary.writerow([name,s,band,ab.size,(ab<=3).sum(),round(100*np.mean(ab<=3),3),round(np.median(ab),5),round(np.percentile(ab,95),5),round(err[i],5),fs[i[0]],['VV','HH'][i[1]],az[i[2]],round(down[i],3)])
        print(s,'shift',round(abs(move).max(),4),'N fail',np.sum(~valid),'pass',round(np.mean(abs(err[valid])<=3)*100,2))
    fig,axs=plt.subplots(len(fs),2,figsize=(12,3.1*len(fs)+1.2),squeeze=False,sharex=True)
    lines={'mixed0.5':'#007171','mixed2.0':'#253c87','local2.0':'#9d7300','separate':'#b4331f','group12':'#007171','allpairs':'#253c87','cut0.25':'#9d7300','cut0.5':'#007171','cut1.0':'#253c87','cut1.5':'#6c309e'}
    for i,a in np.ndenumerate(axs):
        a.axhspan(-3,3,color='#e0ede5')
        for s,c in lines.items():
            if s not in result:continue
            err=db(result[s][i])-db(ref[i])
            a.plot(az,err,label=s,color=c,lw=1)
            bad=(abs(db(coarse[s][i])-db(result[s][i]))>=.5)|~cutoff[i]
            a.scatter(az[bad],err[bad],marker='x',s=18,c='black',zorder=4)
        a.set(xlim=(az.min(),az.max()),title=f'{fs[i[0]]:g} GHz   '+['VV','HH'][i[1]])
        a.grid(alpha=.25);a.spines[['right','top']].set_visible(False)
    fig.supylabel('Prediction minus reference (dB)')
    fig.supxlabel('Azimuth (degrees)      •      Shading marks ±3 dB      •      × fails refinement')
    fig.legend(*axs[0,0].get_legend_handles_labels(),ncol=5,loc='upper center',frameon=False)
    fig.tight_layout(rect=[.015,.04,1,.93])
    fig.savefig(name+'.png',dpi=130)
    plt.close(fig)

if __name__=='__main__':
    with open('summary.csv','w',newline='') as table:
        summary=csv.writer(table)
        summary.writerow('case method sector judged within3 pct median_abs p95_abs worst_signed GHz pol az_deg down_dB'.split())
        for z,stem in [(0.,'cluster'),(.35,'cluster_z')]:
            d=dict(np.load(stem+'.npz'))
            compare(stem,d['f'],d['az'],pod(d,''),pod(d,'lo_'))
            for cut in ([False,'cuts','mixed'] if z==0. else [False]):
                fs=[4.5] if cut=='mixed' else [2.] if cut else [.75,2.,4.5]
                compare(cut if cut else 'tube'+str(z),fs,np.arange(-90,91),*[tube(fs,z,l,cut) for l in [1.85,1.45]])
    with open('cost.csv','w',newline='') as file:
        w=csv.writer(file)
        w.writerow(['case','rings','max_mode','check_rms','worker_high_water_MiB','seconds'])
        for path in sorted(Path('cache').glob('*.npz')):
            d=np.load(path)
            w.writerow([path.stem]+[round(float(d[k]),6) for k in ['N','M','rms','rss','seconds']])
