"""Evaluate a fixed grazing extrapolation on the Round 1 finite wing pair."""
import os
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
from pathlib import Path
import shutil, sys, tempfile, subprocess, csv, time, resource
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
AZ=np.arange(0,360,12)
EL=np.array([0,2,5,8,10])
FREQ=[1.,3.]

def generate(core, shapes=("plain", "wing"), output=HERE, transform=None):
    with tempfile.TemporaryDirectory() as folder:
        work=Path(folder)
        for name in ['models.py','independent.py','cyclic.py','start.py','runpo.py']:
            shutil.copy(core/name,work/name)
        sys.path[:0]=[folder,str(ROOT),str(ROOT/'tools/GHOST')]
        for stem in ['kernel','orbit']:
            subprocess.run(['g++','-O3','-std=c++17','-fPIC','-shared',str(core/(stem+'.cpp')),
                            '-o',str(work/(stem+'.so'))],check=True)
        import cyclic
        from runpo import stl,m,model
        cyclic.A,cyclic.E=AZ,EL
        if transform is not None:
            def geometry(name, n):
                return transform(name, model(name, n))
            cyclic.model = geometry
        else:
            geometry = model
        for shape in shapes:
            t=time.perf_counter()
            mesh=work/(shape+'.stl')
            stl(mesh,geometry(shape,1))
            meta=m.estimate_body_from_mesh(mesh,units='meters',output_grim=work/(shape+'.grim'),
                  frequencies_ghz=FREQ,azimuths_deg=AZ,elevations_deg=EL)
            with np.load(meta['output']) as z:
                np.save(output/(shape+'_PO.npy'),z['rcs_complex'][:,:,:,:2].transpose(2,0,1,3))
            print(shape,'PO seconds',time.perf_counter()-t,'max KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)
            for n in ([2,3] if shape!='plain' else [2]):
                out=[cyclic.cyclic(shape,n,f,2 if shape=='wing' else 4)[...,:2] for f in FREQ]
                np.save(output/f'{shape}_{n}.npy',np.array(out))

def db(z):return 10*np.log10(4*np.pi*abs(z)**2+1e-100)
def extrapolate(increment):
    s=np.sin(np.radians(EL))**2
    a,b=s[2],s[4]
    return increment[:,:,2,None]*s*(s-b)/(a*(a-b))+increment[:,:,4,None]*s*(s-a)/(b*(b-a))

def analyze():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    load=lambda name:np.load(HERE/(name+'.npy'))
    t,r,c,b=map(load,['wing_PO','wing_3','wing_2','plain_PO'])
    sample=[0,1,3]
    tic=time.perf_counter()
    for _ in range(1000):
        trial=t.copy()
        trial[:,:,:,0]=b[:,:,:,0]+extrapolate((t-b)[:,:,:,0])
    print('increment microseconds',(time.perf_counter()-tic)*1000)
    assert np.max(abs(trial[:,:,[2,4]]-t[:,:,[2,4]]))<1e-10
    # Diagnostic with computed EFIE anchors, deliberately using n=2 for both bodies.
    bc=load('plain_2')[:,:,:,0]
    oracle=bc+extrapolate(c[:,:,:,0]-bc)
    depth=db(r).max(axis=1,keepdims=True)-db(r)
    delta=abs(db(r)-db(c))
    with (HERE/'levels.csv').open('w') as file:
        w=csv.writer(file,lineterminator='\n')
        w.writerow('GHz az el pol ref_dBsm depth_dB refinement_dB PO_dBsm PO_delta trial_dBsm trial_delta coarse_extrapolation_dBsm'.split())
        for i,j,k,p in np.ndindex(t.shape):
            at=i,j,k,p
            w.writerow([FREQ[i],AZ[j],EL[k],['VV','HH'][p],db(r[at]),depth[at],delta[at],db(t[at]),
                        db(t[at])-db(r[at]),db(trial[at]),db(trial[at])-db(r[at]),db(oracle[i,j,k]) if p==0 else ''])
    with (HERE/'counts.csv').open('w') as file:
        w=csv.writer(file,lineterminator='\n')
        w.writerow('GHz pol low high screened PO_miss trial_miss recovered lost'.split())
        for i,p in np.ndindex(2,2):
            at=i,slice(None),sample,p
            a=abs(db(t[at])-db(r[at]))>3
            b=abs(db(trial[at])-db(r[at]))>3
            for lo,hi in [(0,10),(10,20),(20,30),(30,40),(40,np.inf),(0,np.inf)]:
                valid=(delta[at]<=.5)&(depth[at]>=lo)&(depth[at]<hi)
                w.writerow([FREQ[i],['VV','HH'][p],lo,hi,valid.sum(),(valid&a).sum(),(valid&b).sum(),
                            (valid&a&~b).sum(),(valid&b&~a).sum()])
    fig,ax=plt.subplots(4,3,figsize=(13,9),layout='constrained',sharex=True)
    for i in range(2):
        for j,k in enumerate(sample):
            x,y=ax[2*i,j],ax[2*i+1,j]
            x.set_title(f'{FREQ[i]:g} GHz  ·  VV  ·  {EL[k]}°')
            for arr,label,color in zip([r,t,trial],['EFIE','PO','Trial'],['#162a49','#dd722b','#048575']):
                at=i,slice(None),k,0
                x.plot(AZ,db(arr[at]),label=label,color=color)
                if arr is not r:y.plot(AZ,db(arr[at])-db(r[at]),color=color)
            y.axhspan(-3,3,color='#8192a2',alpha=.2)
            if not j:x.set_ylabel('Level (dBsm)');y.set_ylabel('Difference (dB)')
            if i:y.set_xlabel('Azimuth (degrees)')
            if not i and not j:x.legend(fontsize=8)
    fig.savefig(HERE/'trial.png',dpi=150)

if __name__=='__main__':
    if len(sys.argv)>1:generate(Path(sys.argv[1]))
    analyze()
