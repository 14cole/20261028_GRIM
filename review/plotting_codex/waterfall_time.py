"""Az x frequency, one elevation. Compare native frequency reduction for dBsm."""
from setup_grid import np, grid, request
from GRIM_Backend.plotting.requests import prepare_image_plane
import resource
import time
import sys
import subprocess
import tempfile
from pathlib import Path
if len(sys.argv)==1:
    with tempfile.TemporaryDirectory() as tmp:
        for size in ('small','large'):
            for i in range(3):
                for mode in ('base','trial'):
                    subprocess.run([sys.executable,__file__,size,mode,tmp],check=True)
    sys.exit()
size,mode,folder = sys.argv[1:]
n,m = (721,401) if size=='small' else (7200,2000)
a = np.arange(n)*360/n
f = np.linspace(9e9,11e9,m)
z = np.empty((n,m),complex)
for i in range(0,n,64):
    z[i:i+64] = .9+np.exp(1j*np.cos(np.radians(a[i:i+64,None]))*f*1.e-8)
z[1::3,::19] = np.nan
z[::4,::23] = 0
z[0] = 0
z[1] = np.nan
d = grid(a,f,z)
del z
q = request(d,'waterfall',axes=('azimuth','elevation'))
t = time.perf_counter()
if mode=='base':
    plane = prepare_image_plane(q,q.plans[0])
else:
    from waterfall_trial import trial
    plane = trial(q)
elapsed = time.perf_counter()-t
rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
file = Path(folder)/'base.npy'
print(size,mode,round(elapsed,5),round(rss,1),flush=True)
if mode=='base':
    np.save(file,plane)
else:
    ref = np.load(file)
    assert np.array_equal(np.isnan(ref),np.isnan(plane))
    print('max dB diff',np.nanmax(abs(ref-plane)),flush=True)
