"""Null comparison. Twelve tessellations of one and the same perfect sphere."""
from pathlib import Path
import sys
import csv
from tempfile import TemporaryDirectory
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R4'))
from spheres import sphere, write_stl, estimate_body_from_mesh, RcsGrid
from score import standard, check
import numpy as np

NS = [12,14,16,18,20,22,24,26,28,30,32,34]
AZ = np.arange(360.)


def run(folder):
    levels,counts = [],[]
    for n in NS:
        mesh = sphere(n,25)
        counts.append(len(mesh))
        path = folder/f'sphere_{n}.stl'
        write_stl(path,mesh)
        solved = estimate_body_from_mesh(path,units="meters",output_grim=path.with_suffix(".grim"),
                                         frequencies_ghz=[3.0],azimuths_deg=AZ,elevations_deg=[0.])
        g = RcsGrid.load(solved['output'])
        np.testing.assert_array_equal(g.azimuths,AZ)
        np.testing.assert_array_equal(g.polarizations[:2],['VV','HH'])
        levels.append(10*np.log10(np.asarray(g.rcs_power[:,0,0,:2],float)))
        print(n,len(mesh),flush=True)
    return counts,np.stack(levels)


def summarize(counts,db):
    ref = standard(25,3)
    if abs(ref-check(25,3)) > 1e-9 or not np.isfinite(db).all():
        raise ValueError('Reference or results invalid')
    rows, pairs = [], []
    for length in [1,2,5,10,30]:
        power = 10**(db/10)
        means = 10*np.log10(np.mean([np.roll(power,-k,axis=1) for k in range(length)],axis=0))
        i,j = np.triu_indices(len(counts),1)
        diff = abs(means[i] - means[j])
        for channel,p in enumerate(['VV','HH']):
            d = diff[:,:,channel]
            disagree = (abs(means[i,:,channel]-ref)>3)!=(abs(means[j,:,channel]-ref)>3)
            pairs.append(dict(width=length,pol=p,all_pairs=d.size,above_0_1_dB=int((d>.1).sum()),
                              above_3_dB=int((d>3).sum()),max_gap_dB=d.max(),median_gap_dB=np.median(d),
                              opposite_sides_of_3_dB=int(disagree.sum()),
                              over3_of_4320=int((abs(means[:,:,channel]-ref)>3).sum())))
            for index,c in enumerate(counts):
                v = means[index,:,channel]
                rows.append(dict(width=length,pol=p,triangles=c,over3_of_360=int((abs(v-ref)>3).sum()),
                                 min_error_dB=v.min()-ref,max_error_dB=v.max()-ref))
    for name,subset in [('by_mesh',rows),('ties',pairs)]:
        with (HERE/(name+'.csv')).open('w',newline='') as fp:
            w=csv.DictWriter(fp,fieldnames=list(subset[0]),lineterminator='\n')
            w.writeheader()
            w.writerows(subset)
    with (HERE/'looks.csv').open('w',newline='') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow(['triangles','GHz','az_deg','el_deg','pol','Mie_dBsm','PO_dBsm','delta_dB','below_peak_dB'])
        for i,j,h in np.ndindex(db.shape):
            w.writerow([counts[i],3,j,0,['VV','HH'][h],ref,db[i,j,h],db[i,j,h]-ref,0])
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(2,1,sharex=True,figsize=(11,6.3))
    fig.subplots_adjust(left=.11,right=.8,bottom=.105,top=.86,hspace=.13)
    fig.text(.11,.935,'One conducting sphere, twelve meshes',fontsize=18,weight='bold',color='#192c42')
    fig.text(.11,.895,'25 mm radius    /    3 GHz    /    0° elevation    /    VV and HH overlap')
    for k,c in enumerate(counts):
        color=plt.cm.viridis(.08+.80*k/11)
        for h in [0,1]:
            ax[0].plot(AZ,db[k,:,h],color=color,lw=1.1)
            ax[1].plot(AZ,db[k,:,h]-ref,color=color,lw=1.1,label=f'{c:,}' if h==0 else None)
    ax[0].axhline(ref,color='k',ls=':')
    ax[0].text(4,ref+.1,'Mie',fontsize=9)
    ax[1].axhline(3,color='#a53121',ls='--')
    ax[0].set_ylabel('Level (dBsm)')
    ax[1].set_ylabel('PO − Mie (dB)')
    for a in ax:
        a.grid(alpha=.2)
        a.set_xlim(0,359)
        a.set_xticks([0,60,120,180,240,300,359])
    ax[1].set_xlabel('Azimuth (degrees)')
    fig.legend(*ax[1].get_legend_handles_labels(),title='Triangles',loc='center right',
               bbox_to_anchor=(.965,.49),frameon=False)
    fig.savefig(HERE/'comparison.png',dpi=130)
    plt.close(fig)


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        summarize(*run(Path(tmp)))
