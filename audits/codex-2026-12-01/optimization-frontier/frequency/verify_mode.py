"""Recheck the targeted modal counterexample at the stored frequency in 50-digit arithmetic."""
from pathlib import Path
import json
import sys
import numpy as np
import mpmath as mp

directory=Path(sys.argv[1])
settings=json.loads((directory/"cylinder_mode.json").read_text())
with np.load(directory/"cylinder_mode.npz") as z:
    i=settings["alignment_index"]; expected=z["fields"][i,:,0]; f=float(z["frequencies"][i])
mp.mp.dps=50
k=2*mp.pi*mp.mpf(f)*1_000_000_000/299_792_458
x=k*mp.mpf(settings["radius_m"]); m=mp.sqrt(settings["epsilon"]); y=x*m
N=48
J=[mp.besselj(n,x) for n in range(-1,N+2)]
Y=[mp.bessely(n,x) for n in range(-1,N+2)]
inside=[mp.besselj(n,y) for n in range(-1,N+2)]
H=[j-1j*v for j,v in zip(J,Y)]
fields=[]
for beta in (settings["epsilon"],1):
    total=mp.mpc(0)
    for n in range(N+1):
        j=n+1; g=m*(inside[j-1]-inside[j+1])/(2*beta)
        an=(inside[j]*(J[j-1]-J[j+1])/2-g*J[j])/(g*H[j]-inside[j]*(H[j-1]-H[j+1])/2)
        total+=(1 if n==0 else 2*(-1)**n)*an
    fields.append(complex(-4j*total))
delta=(np.abs(np.array(fields)-expected)/np.abs(np.array(fields))).tolist()
print(delta)
(directory/"cylinder_mode_precision.json").write_text(json.dumps(dict(relative_difference=delta,precision=50,order=N),indent=2))
