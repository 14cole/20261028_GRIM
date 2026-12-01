"""Designed narrow material-line challenge to smooth interpolation in log frequency.
Evaluate the true complex material wavenumber in both extraction and reconstruction."""
import json
from pathlib import Path
import numpy as np
from scipy.interpolate import BarycentricInterpolator
from phase_frequency import fixtures, exact, multiplier, error

def medium(f):
    resonance=10.37
    # Passive Lorentz dielectric, with frequencies in GHz.
    eps=3.2 + .002*resonance**2 / (resonance**2-f**2+1j*.08*f)
    return np.sqrt(eps)

def get(fs,g):
    return np.concatenate([exact([f],medium(f),g) for f in fs])

def scales(fs,g):
    return np.concatenate([multiplier(np.array([f]),medium(f),g['sep'],True) for f in fs])

g=fixtures(64,2.)
hold=np.unique(np.r_[np.linspace(2.03,14.98,63),10.37+np.array([-.2,-.08,-.04,-.01,0,.01,.04,.08,.2])])
truth=get(hold,g)
out={}
for n in (12,24,32):
    t=np.cos(np.arange(n)*np.pi/(n-1))[::-1]
    train=np.exp((np.log(2)+np.log(15))/2 + (np.log(15)-np.log(2))/2*t)
    fit=BarycentricInterpolator(np.log(train),get(train,g)*scales(train,g),rng=123)
    model=fit(np.log(hold))/scales(hold,g)
    local_errors=np.linalg.norm(model-truth,axis=(-1,-2))/np.linalg.norm(truth,axis=(-1,-2))
    fi,pi,ch=np.unravel_index(np.argmax(local_errors),local_errors.shape)
    out[n]=dict(max_pair_relative_S_K=error(model,truth),worst_frequency_GHz=float(hold[fi]),
                nearest_train_to_material_line_GHz=float(np.min(abs(train-10.37))))
Path('dispersion.json').write_text(json.dumps(out,indent=2)+'\n')
print(out)
