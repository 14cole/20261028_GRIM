from ref.body import *
from ref.mix import *
from ref.grid import *
from ref.line import *
import json
check()
def save(name,data):
    with open('cases/'+name+'.json','w') as file:
        json.dump(list(data),file,default=lambda x:x.tolist() if isinstance(x,np.ndarray) else [x.real,x.imag],indent=1)
save('stacks',((*case,results(*case[1:])) for case in stacks()))
save('shells',shells())
save('spectra',((name,d,e,m,f[0],f[-1],len(f),.01) for name,d,e,m,f,y in spectra()))
save('mix',recipes())
save('shapes',((r,depol(r)) for r in [.01,.1,1,10,100]))
save('search',mixsearch())
save('grid',grid())
save('box',((q,point(q=q)) for q in sorted(set(box(3)))))
save('hunt',hunt())
f=np.linspace(8,12,81)
for fc in [0,6.5]:
    S=line(4-.25j,1.2-.06j,.002,f,fc)
    if not fc:assert np.allclose(S[0,:2],results([(.002,4-.25j,1.2-.06j)],8)[:2])
    np.savetxt('cases/line%d.s2p'%fc,np.column_stack([f,S.view(float)]),header='# GHz S RI R 50',comments='')
np.savetxt('cases/models.csv',np.column_stack([f,*dispersion(f)]).view(float),delimiter=',')
