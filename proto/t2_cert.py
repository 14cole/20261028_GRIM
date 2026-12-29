"""P2: sufficient proof of an exact interior short for lossless dielectrics.
Front shunt optional. Positive materials, normal incidence, PEC termination.
Run via refenv/bin/python proto/t2_cert.py. Never return an unsupported pass.
"""
from pathlib import Path
from mpmath import iv
import time,json
iv.dps=36
I=iv.mpf
def short(case,panels=16):
    if any(e<=0 or m<=0 or l!=0 for d,e,m,l in case['layers']):return None
    t,a,b=map(I,case['tol'])
    last=case.get('last_only',False)
    if last and (a!=0 or b!=0):return None
    if min(case['tol'])<0 or max(case['tol'])>=1:return None
    # All three scales vary along one feasible diagonal. A common real
    # impedance multiplier cancels from the locations of short circuits.
    for f in case['GHz']:
        orientation=0
        for i in range(panels+1):
            s=I(i)*2/panels-1
            x=(1+t*s)*iv.sqrt((1+a*s)*(1+b*s))
            u,v=I(0),I(1)
            for k,(d,e,m,l) in enumerate(reversed(case['layers'])):
                z=iv.sqrt(I(m)/I(e))
                angle=2*iv.pi*I(f)*10**9*I('0.0254')/299792458*I(d)*(1 if last and k else x)*iv.sqrt(I(e)*I(m))
                co,si=iv.cos(angle),iv.sin(angle)
                u,v=u*co+v*z*si,v*co-u/z*si
            sign=1 if u>0 else -1 if u<0 else 0
            if sign*orientation<0:
                return 0.0   # exact worst reflection, dB
            if sign:orientation=sign
    return None
if __name__=='__main__':
    for j in json.loads(Path('cases/t2.json').read_text())+json.loads(Path('cases/t2_last.json').read_text()):
        if 'independent' in j and not j.get('last_only'):continue
        tic=time.process_time()
        val=short(j)
        print(j['name'],val,round(time.process_time()-tic,5),flush=True)
