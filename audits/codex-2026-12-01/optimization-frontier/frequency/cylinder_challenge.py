"""Post-hoc constant-material falsification of the field-interpolation rule."""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import special as sp
from run import FIT, CHECK, differences, interpolate


def field(radius, epsilon, frequencies, padding=12):
    k = 2 * np.pi * frequencies * 1e9 / 299792458
    x = (k * radius)[:, None]
    ri = np.sqrt(complex(epsilon))
    y = x * ri
    scale = max(np.max(np.abs(y)), np.max(x))
    count = int(np.ceil(scale + 4.05 * scale ** (1/3) + 2)) + padding
    n = np.arange(count + 1)[None, :]
    parity = np.where(n==0, 1., 2*(-1.)**n)
    jx, hx = sp.jv(n,x), sp.hankel2(n,x)
    jxp, hxp = sp.jvp(n,x), sp.h2vp(n,x)
    jy, jyp = sp.jv(n,y), sp.jvp(n,y)
    result = []
    for beta in (epsilon,1.):   # TE, TM
        g = ri / beta * jyp
        an = (jy * jxp - g * jx) / (g * hx - jy * hxp)
        result.append(-4j * np.sum(parity * an, axis=1))
    return np.stack(result,axis=1)[:,:,None]


def challenge(f):
    predicted = f.copy()
    observed = set()
    false_windows = []
    def visit(a,b):
        ids=np.arange(a,b+1)
        if b-a<8:
            observed.update(ids)
            return
        nodes=a+FIT*((b-a)//8)
        checks=a+CHECK*((b-a)//8)
        observed.update(nodes); observed.update(checks)
        change=float(np.max(differences(interpolate(checks,nodes,f[nodes]),f[checks])))
        if change<=.001/4:
            p=interpolate(ids,nodes,f[nodes])
            actual= np.max(differences(p,f[ids]),axis=1)
            if max(actual)>.001:
                false_windows.append(dict(start=a,stop=b,observed_change=change,
                        worst_index=int(ids[np.argmax(actual)]),worst_error=float(max(actual))))
            predicted[ids]=p
        else:
            visit(a,(a+b)//2); visit((a+b)//2,b)
    visit(0,len(f)-1)
    predicted[list(observed)]=f[list(observed)]
    return predicted, false_windows, sorted(observed)


if __name__=="__main__":
    # Search the narrow 4-4.8 GHz band, geometries in the listed order, stop
    # on the first case with >2x overshoot on a genuinely unsolved tone.
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(Path(sys.argv[2]).resolve()/"tools/GHOST"))
    from ghost_backend.validation.cylinder import sigma_dielectric_cylinder
    freq=np.linspace(4.,4.8,65)
    attempts=[]
    for epsilon in (4.,9.,16.,25.,36.):
        for radius in np.linspace(.008,.060,27):
            values=field(radius,epsilon,freq)
            p,windows,known=challenge(values)
            excess=float(np.max(differences(p,values)))
            attempts.append([epsilon,float(radius),excess])
            if excess>.002:
                spectral=float(np.max(differences(field(radius,epsilon,freq,22),values)))
                k=2*np.pi*freq*1e9/299792458
                width_error=0.
                for i in (0,29,60,64):
                    for j,pol in enumerate(("TE","TM")):
                        width=sigma_dielectric_cylinder(radius,epsilon,1.,freq[i]*1e9,pol)
                        width_error=max(width_error,abs(abs(values[i,j,0])**2/(4*k[i])-width)/max(width,1e-300))
                np.savez(out/"cylinder.npz",frequencies=freq,fields=values,predicted=p,exact_indices=known)
                report=dict(epsilon=epsilon,radius_m=radius,solved=len(known),angles_equivalent=180,
                    max_error=excess,failed_intervals=windows,series_padding_error=spectral,
                    width_check_vs_shipping=width_error,attempts=attempts)
                (out/"cylinder.json").write_text(json.dumps(report,indent=2))
                print(epsilon,radius,excess,len(known),spectral,width_error);sys.exit()
    (out/"cylinder.json").write_text(json.dumps(dict(attempts=attempts,found=False),indent=2))
