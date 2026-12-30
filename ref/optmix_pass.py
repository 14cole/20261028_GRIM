"""Validate 14.4% A and 10% A against same −13 dB requirement."""
from optmix import *
j=json.loads(Path('cases/optmix400.json').read_text())
out=dict(target=-13,expected='10% A passes and 14.4% A fails the same target.',cases=[])
for x in (.144,.1):
    ix=np.argmin(abs(np.asarray(j['proposals'])-x))
    e,m=np.array(j['a'])*x+np.array(j['b'])*(1-x)
    l=j['l']
    f=j['f'][0]
    cfg=dict(layers=[[j['d'],e,m,l]],R=None,tol=[j['tol'],0,0],GHz=[f])
    t=j['witnesses'][ix]
    res=certify(cfg,[t,1.,1.,f])
    db=responses(f,0,'te',j['d'],e*(1-1j*l),m*(1-1j*l),t)['metal_loss_db']
    assert abs(res['lower']-db)<1e-7
    out['cases'].append(dict(x=x,t=t,e=e,m=m,l=l,f=f,d=j['d'],**res))
print(out)
Path('cases/optmix_pass.json').write_text(json.dumps(out,indent=1))
