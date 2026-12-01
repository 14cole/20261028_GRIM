"""Deliberately align a lossless cylinder resonance with an unprobed requested tone."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import special as sp
from scipy.optimize import brentq
from cylinder_challenge import field, challenge, differences

out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(sys.argv[2]).resolve()/"tools/GHOST"))
from ghost_backend.validation.cylinder import sigma_dielectric_cylinder
eps=16.;index=np.sqrt(eps);radius=.030;step=.001 # GHz (1 MHz)
attempts=[]
for n in range(4,13):
    def imaginary_part(x):
        return (index / eps * sp.jvp(n,index*x) * sp.yv(n,x)
                - sp.jv(n,index*x) * sp.yvp(n,x))
    xs=np.linspace(n/index,(n+15)/index,500)
    ys=imaginary_part(xs)
    js=np.flatnonzero(ys[1:]*ys[:-1]<0)
    for j in js[:1]:
        root=brentq(imaginary_part,xs[j],xs[j+1],xtol=1e-15)
        fstar=root*299792458/(2*np.pi*radius*1e9)
        freqs=fstar+(np.arange(65)-29)*step
        truth=field(radius,eps,freqs)
        proposed,windows,known=challenge(truth)
        excess=float(np.max(differences(proposed,truth)))
        attempts.append(dict(n=n,fstar=fstar,solved=len(known),error=excess))
        if excess<=.002 or 29 in known:
            continue
        higher=field(radius,eps,freqs,padding=24)
        radius_shift=field(radius*(1+1e-12),eps,freqs)
        width=sigma_dielectric_cylinder(radius,eps,1.,fstar*1e9,"TE")
        k=2*np.pi*fstar*1e9/299792458
        saved=dict(attempts=attempts,order=n,radius_m=radius,epsilon=eps,
            fstar_GHz=fstar,step_GHz=step,alignment_index=29,
            solved=len(known),max_relative_error=excess,windows=windows,
            series_padding_change=float(np.max(differences(higher,truth))),
            perturb_radius_1e_12=float(np.max(differences(radius_shift,truth))),
            width_relative_difference=abs(abs(truth[29,0,0])**2/(4*k)-width)/width)
        (out/"cylinder_mode.json").write_text(json.dumps(saved,indent=2)+"\n")
        np.savez(out/"cylinder_mode.npz",frequencies=freqs,fields=truth,
                 predicted=proposed,exact_indices=known)
        print(saved);sys.exit()
print(attempts)
