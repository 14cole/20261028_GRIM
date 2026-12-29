"""The trial of grazing.py on airfoils and on fins with sharp or square rears: grazing_wings.py TREE GHZ"""
import sys
from pathlib import Path
src0=open('grazing.py').read(); exec(src0[:src0.index("if __name__=='__main__':")])
U=load(R/'PO_rim/unswept_wing.py')
print(f'{ghz:g} GHz, airfoils with a sharp rear edge and fins with a round front and a sharp or square rear; VV average off and share within 3 dB, 0-10 | 10-60 deg off the plane')
cases=[(f'airfoil {c:g} in, {100*t:.0f}%',U['airfoil'](c,t),c) for c in (12.,16.,30.) for t in (.04,.06,.12)]
def fin(chord,thick,rear):
    r=thick/2; x0,x1=chord/2,-chord/2; back=[[x1+3*thick,r],[x1,0.],[x1+3*thick,-r]][::-1] if rear=='sharp' else [[x1,-r],[x1,r]]
    return np.r_[arc(x0-r,0,r,90,-180,12),np.array(back)]
cases+=[(f'fin {c:g} x {t:g} in, {rear} rear',fin(c,t,rear),c) for c in (12.,) for t in (.25,.5) for rear in ('sharp','square')]
for name,p,c in cases:
    ex,out=run(orient(p),c)
    print(f'{name:30s}: '+'  ||  '.join(f'{n} {d[low,0].mean():+5.1f} ({np.mean(np.abs(d[low,0])<=3):4.0%}) {d[~low,0].mean():+5.1f} ({np.mean(np.abs(d[~low,0])<=3):4.0%})' for n,d in out)+f'  | exact 0, 5, 10, 20 deg: '+' '.join(f'{ex[np.argmin(np.abs(ang-a)),0]:5.1f}' for a in (0,5,10,20))+', trial '+' '.join(f'{out[2][1][np.argmin(np.abs(ang-a)),0]:+5.1f}' for a in (0,5,10,20)),flush=True)
