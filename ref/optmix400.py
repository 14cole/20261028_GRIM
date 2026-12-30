"""400 bounded binary recipes. Only one ruling lower witness required per loser."""
from optmix import *
from mpmath import iv
j=json.loads(Path('cases/optmix.json').read_text())['robust'][1]
j.update(bounds=[[.10,.90],[.10,.90]],seed_share=.456789,target=-11)
near=np.geomspace(.00001,.5,100)[:-1]
x=np.r_[j['seed_share'],.1+.8*np.r_[np.linspace(0,1,201),near,1-near]]
assert len(np.unique(x))==400
e,m=np.array(j['a'])[:,None]*x+np.array(j['b'])[:,None]*(1.-x)
l=j['l']
f=j['f'][0]
d=j['d']
tol=j['tol']
scales=np.linspace(np.nextafter(1-tol,1.),np.nextafter(1+tol,1.),4097)
p=np.sqrt(m*e)*(2*np.pi*f*1e9/299792458*.0254*d)
v=p[:,None]*scales
z=np.sqrt(m/e)[:,None]
A=(z+1/z)*np.cosh(2*l*v)+(1/z-z)*np.cos(2*v)
Q=2*np.sinh(2*l*v)
db=10*np.log10((A-Q)/(A+Q))
raw=db[:,::512].max(1)
imax=np.argmax(db,axis=1)
i=raw.argmin()
b=db.max(1).argmin()
assert np.max(abs(db[:,::512]-responses(f,0,'te',d,e[:,None]*(1-1j*l),m[:,None]*(1-1j*l),scales[::512])['metal_loss_db']))<1e-9
def proof(k):
    c=dict(layers=[[d,e[k],m[k],l]],R=None,tol=[tol,0,0],GHz=[f])
    t=scales[imax[k]]
    return dict(x=x[k],scale=t,**certify(c,[t,1.,1.,f]))
def witness(k):
    I=iv.mpf
    s=I(scales[imax[k]])
    assert 1-I(tol)<=s<=1+I(tol)
    p=iv.sqrt(I(e[k])*I(m[k]))*(2*iv.pi*I(f)*10**9/299792458*I('.0254')*I(d))*s
    z=iv.sqrt(I(m[k])/I(e[k]))
    r=iv.exp(2*I(l)*p)
    A=(z+1/z)*(r+1/r)/2+(1/z-z)*iv.cos(2*p)
    return float((10*iv.log10((A-(r-1/r))/(A+(r-1/r)))).a)-1e-9
lo=[witness(k) for k in range(len(x))]
j.update(proposals=x.tolist(),seeded_db=raw.tolist(),avg_db=db[:,::512].mean(1).tolist(),witnesses=scales[imax].tolist(),lb=lo,
    seeded_best=proof(i),robust_best=proof(b),coarse_rank=int(np.argsort(raw).tolist().index(b))+1,
    claim='The complete sampled pool includes a passing candidate at x=.1. No omitted recipe with a seeded lower bound above the retained worst score can be better. Ranked Keep 1 should return a point within .1 dB of the best, whose upper bound is certified.')
assert j['robust_best']['upper']-min(lo)<.003
print(j['seeded_best'],j['robust_best'],j['coarse_rank'],min(lo))
Path('cases/optmix400.json').write_text(json.dumps(j,indent=1))
