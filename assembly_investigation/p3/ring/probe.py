"""Geometry detector and downstream synthetic test on GRIM 86a88420."""
import sys,csv
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from GRIM_Backend.assembly.calculation.ring_gaps import gap_places
from GRIM_Backend.tests.test_assembly_features import RingGaps, load, amplitude

start=[(0,.5),(.1,.5)]
A=[(.1,.20),(.09,.19),(.1,.18)]
B=[(.1,.02),(.0995,0),(.1,-.02)]
tail=[(.1,-.021),(.12,-.05),(.12,-.5),(0,-.5)]

def build():
    g=RingGaps()
    g.setUp()
    try:
        g.round("clean.grim",start+tail)
        g.round("extra.grim",start+[(.1,0)]+tail)
        g.round("both.grim",start+A+B+tail,.12)
        g.round("shallow.grim",start+B+tail,.10)
        def test(body,without):
            plan=g.ringed(body+'.grim',g.pair('both.grim',without+'.grim'))
            print(body,without,len(plan.ring_paths_cad_m['Joint']),plan.validation_warnings)
            g.features(plan)
            return amplitude(load(plan.output_path))
        reference=amplitude(load(g.dir/'both.grim'))
        outcome=test('shallow','clean')
        np.testing.assert_allclose(outcome-reference,
            amplitude(load(g.dir/'shallow.grim'))-amplitude(load(g.dir/'clean.grim')),atol=1e-12)
        db=lambda x:20*np.log10(np.sqrt(4*np.pi)*abs(x[:,:,:,:2]))
        ref=db(reference)
        err=db(outcome)-ref
        down=ref.max(axis=0,keepdims=True)-ref
        print("max",np.nanmax(abs(err)),"within",np.sum(abs(err)<=3),err.size)
        with open('duplicate.csv','w',newline='') as output:
            w=csv.writer(output)
            w.writerow("GHz,az_deg,el_deg,pol,ref_dBsm,down_dB,as_built_dBsm,error_dB".split(","))
            for i in np.ndindex(err.shape):
                w.writerow([3.,g.AZIMUTHS[i[0]],g.ELEVATIONS[i[1]],['VV','HH'][i[-1]],
                            ref[i],down[i],ref[i]+err[i],err[i]])
        from matplotlib import pyplot as plt
        fig,ax=plt.subplots(figsize=(7,3.4))
        ax.axhspan(-3,3,color='#dbecdf')
        for k,channel in enumerate(['VV','HH']):
            ax.plot(g.AZIMUTHS,err[:,1,0,k],'.-',label=channel)
        ax.set_title('Duplicate shallow ring  •  synthetic, 3 GHz, elevation 0°')
        ax.set(xlabel='Azimuth (degrees)',ylabel='Build minus both rings once (dB)')
        ax.grid(alpha=.2)
        ax.legend(frameon=False)
        fig.tight_layout()
        fig.savefig('duplicate.png',dpi=140)
        plt.close(fig)
        for body,without in [('shallow','extra'),('shallow','shallow'),('clean','clean')]:
            try:
                trial=test(body,without)
                assert without!='extra'
                np.testing.assert_allclose(trial,reference,atol=1e-12)
            except ValueError as ex:
                assert without=='extra' and 'twice' in str(ex)
                print(ex)
    finally:
        g.doCleanups()

if __name__=='__main__':
    build()

def cylinder_witness(featured,clean):
    """Extra check only. Return deepest stations of surveyed deviations
    with both lips strictly inside one straight cylindrical run."""
    f,c=map(np.array,(featured,clean))
    epsilon=1e-10
    limit=2e-5*max(np.ptp(c,axis=0))
    seen=[]
    i=0
    while i<len(c)-1:
        j=i
        r=c[i,0]
        while j+1<len(c) and abs(c[j+1,0]-r)<epsilon:
            j+=1
        if j>i:
            a,b=sorted([c[i,1],c[j,1]])
            lips=np.flatnonzero((abs(f[:,0]-r)<epsilon)&(f[:,1]>a+epsilon)&(f[:,1]<b-epsilon))
            for l,h in zip(lips,lips[1:]):
                inner=f[l+1:h]
                if len(inner) and np.all((inner[:,1]>a)&(inner[:,1]<b)):
                    idx=np.argmin(inner[:,0])
                    if r-inner[idx,0]>limit:
                        seen.append(inner[idx,1])
        i=max(i+1,j)
    return seen

def sweep():
    with open('geometry.csv','w',newline='') as output:
        w=csv.writer(output)
        w.writerow('case,mm_to_flare,extra_clean_station_mm,expected,grim,witness'.split(','))
        for space in [.1,1.,3.,5.,10.,15.]:
            for z in [None,-10.,0.,10.]:
                rest=[(.1,-.020-space*.001)]+tail[1:]
                clean=start+([] if z is None else [(.1,z*.001)])+rest
                f=start+A+B+rest
                w.writerow(['two',space,z,2,len(gap_places(np.array(f),np.array(clean))),
                            len(cylinder_witness(f,clean))])
        for n in [10,20,40,80]:
            def curve(m):
                x=np.linspace(0,np.pi/2,m)
                return np.vstack([np.c_[.1*np.sin(x),.3+.2*np.cos(x)],tail])
            f,c=curve(n),curve(2*n-1)
            w.writerow(['resampled_'+str(n),'','',0,len(gap_places(f,c)),len(cylinder_witness(f,c))])

if __name__=='__main__':
    sweep()
