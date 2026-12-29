"""Run in the GRIM environment once solve_row.py has made the data."""
import sys
from pathlib import Path
import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'p1'))
from fixed import build

F=3.
AZ=np.arange(360)
WL=299792458/(F*1e9*.0254)
def db(f):
    return 20*np.log10(abs(f))

def recipes(data,pre=''):
    step=np.exp(4j*np.pi*float(data['pitch'])/WL*np.cos(np.deg2rad(AZ)))
    def shift(which,i):
        return data[pre+which]*step**(i-2)
    S=[shift('single',i) for i in range(5)]
    P=[shift('pair',i) for i in range(4)]
    T=[shift('triple',i) for i in range(3)]
    G=[shift('skip',i) for i in range(3)]
    C=[P[i]-S[i]-S[i+1] for i in range(4)]
    D=[T[i]-P[i]-P[i+1]+S[i+1] for i in range(3)]
    shared=[s.copy() for s in S]
    for i,c in enumerate(C):
        shared[i]+=c/2
        shared[i+1]+=c/2
    pieces=[s.copy() for s in shared]
    for i,t in enumerate(D):
        pieces[i+1]+=t
    np.testing.assert_allclose(sum(pieces),sum(T)-P[1]-P[2],atol=1e-13)
    literal=[P[0]-S[1],*(t-g for t,g in zip(T,G)),P[3]-S[3]]
    return dict(isolated=S,literal=literal,pairs=shared,balanced=pieces)

def run():
    pitches=sorted(Path('cache').glob('row_*.npz'),key=lambda a:float(a.stem[4:]))
    assert len(pitches)==10
    names=['isolated','literal','pairs','balanced']
    fig,axes=plt.subplots(5,2,figsize=(13,12),sharex=True,sharey=True,layout='constrained')
    with open('row_looks.csv','w',newline='') as a,open('row_summary.csv','w',newline='') as b:
        wr=csv.writer(a)
        sr=csv.writer(b)
        wr.writerow(['pitch_in','pitch_wavelengths','GHz','pol','az_deg','ref_dBsm','dB_down','ref_change_dB','judge']+
                    [n+'_error_dB' for n in names]+[n+'_change_dB' for n in names])
        sr.writerow(['pitch_in','pitch_wavelengths','lo','hi','max_ref_change_dB','judged','method','within3','pct','median_abs_dB','max_abs_dB','max_input_refinement_dB','assembly_max_m'])
        for j,path in enumerate(pitches):
            d=np.load(path)
            p=float(d['pitch'])
            hi=recipes(d)
            lo=recipes(d,'lo_')
            ref=d['full']
            delta=db(ref/d['lo_full'])
            judge=abs(delta)<.5
            down=db(ref).max(axis=1,keepdims=True)-db(ref)
            err={}
            change={}
            for name in names:
                val=build([F],AZ,*[u[None] for u in hi[name]])[0]
                exact=sum(hi[name])
                assembly=np.max(abs(val-exact))
                err[name]=db(val/ref)
                change[name]=db(exact/sum(lo[name]))
                e=abs(err[name][judge])
                n=(e<=3).sum()
                sr.writerow([p,round(p/WL,6),int(d['lo']),int(d['hi']),round(abs(delta).max(),6),len(e),name,n,round(100*n/len(e),3),round(np.median(e),5),round(max(e),5),round(abs(change[name]).max(),6),assembly])
            for pol,pt in enumerate(['VV','HH']):
                for az in AZ:
                    i=(pol,az)
                    wr.writerow([p,round(p/WL,6),F,pt,az,round(db(ref[i]),6),round(down[i],6),round(delta[i],6),int(judge[i])]+
                                [round(err[n][i],6) for n in names]+[round(change[n][i],6) for n in names])
                if j in [0,2,4,6,9]:
                    ax=axes[[0,2,4,6,9].index(j),pol]
                    ax.axhspan(-3,3,color='#d5eee7')
                    for n,c in zip(names,['#de7d20','#a84567','#2675be','#173745']):
                        ax.plot(AZ,err[n][pol],color=c,lw=.95,label=n)
                    ax.set_xlim(0,360)
                    ax.set_xticks([0,90,180,270,360])
                    ax.set_yscale('symlog',linthresh=3)
                    ax.set_yticks([-30,-10,-3,0,3,10,30],labels=['−30','−10','−3','0','3','10','30'])
                    ax.grid(alpha=.2)
                    if pol==0:ax.set_ylabel(f'{p:g} in   (dB)')
                    if j==0:ax.set_title(pt)
                    if j==9:ax.set_xlabel('Azimuth (degrees)')
            print('pitch',p,'reference change',abs(delta).max(),flush=True)
    fig.suptitle('Five PEC spheres in free space at 3 GHz   •   center pitch   •   green band ±3 dB, logarithmic outside')
    axes[0,0].legend(ncol=4,loc='upper right',fontsize=8)
    fig.savefig('row.png',dpi=125)
if __name__=='__main__':
    run()
