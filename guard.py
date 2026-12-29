"""Prototype validation only, outside GRIM. Only homogeneous nonmagnetic bodies in vacuum."""
from bound import *
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor_certified as checked
def guard(r,name,chi):
    p=profile(name,12 if name=='ogive' else 1)
    e=radius(p,chi)
    failures=[]
    if not np.isfinite(e): return ['outside scope']
    for pol in ['HH','VV']:
        for t in r['co_solved_samples'][pol]:
            a=t['theta_inc_deg']
            amp=t['rcs_amp_real']+1j*t['rcs_amp_imag']
            c=center(name,a,chi)
            if abs(amp-c)>e+1e-12: failures.append((pol,a))
    return failures
if __name__=='__main__':
    for label in ['before','after','after2','before2']:
        start=time.perf_counter()
        r=run('guard'+label,body('ogive',.001,0),checked,[60.],workers=1)
        flags=guard(r,'ogive',.001) if label.startswith('after') else []
        print(label,'wall including save',time.perf_counter()-start,flags,field(r,'HH'),field(r,'VV'),flush=True)
    t=time.perf_counter()
    for _ in range(1000): guard(r,'ogive',.001)
    print('guard alone, average ms',time.perf_counter()-t)
    print('flat 96 per primitive',guard(read('independentFine96')['result'],'flat',.001))
