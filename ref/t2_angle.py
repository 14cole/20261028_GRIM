"""Move a lossless Bragg stack to oblique TE/TM, keep the known thickness pole.
Use the exact shorted line identity and enclose the zero for the rounded layers.
"""
from t2 import *
jobs=json.load(open('cases/t2.json'))
def sign(j,t):
    u,v=I(0),I(1)
    s=iv.sin(iv.pi*j['deg']/180)
    for d,e,m,_ in reversed(j['layers']):
        h=iv.sqrt(I(m)*I(e)-s*s)
        z=I(m)/h if j['pol']=='te' else h/I(e)
        a=2*iv.pi*I(F)*10**9*I('0.0254')/C*I(d)*I(t)*h
        u,v=u*iv.cos(a)+z*v*iv.sin(a),v*iv.cos(a)-u/z*iv.sin(a)
    return u
out=[]
for a,p in itertools.product([31,57],['te','tm']):
    for j in jobs[6:14]:
        j=dict(j)
        j['deg']=a
        j['pol']=p
        j['layers']=[[d,float(e+np.sin(np.deg2rad(a))**2/m),m,l] for d,e,m,l in j['layers']]
        # Choose resistance near each wave impedance, to make nominal passage possible.
        j['R']=float(391*np.cos(np.deg2rad(a))**(-1 if p=='te' else 1))
        j.pop('nominal')
        lo,hi=j['root']
        assert 1-j['tol'][0]<lo<hi<1+j['tol'][0] and sign(j,lo)*sign(j,hi)<0
        assert j['upper']==j['lower']==0
        out.append(j)
# Arithmetic mixture of two half-volumes (0.9 and 1.1 times both properties) is
# exactly S0...S5. Share constraints fix the recipe. Reuse the interval certificates.
Path('cases/t2_angle.json').write_text(json.dumps(dict(off_angle=out,mix=jobs[:6]),indent=1))
