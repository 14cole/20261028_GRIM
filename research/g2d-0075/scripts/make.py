"""Write the frozen cases. Geometry reuses this session's G2D-0079 bodies, remeshed for each polynomial degree, plus new shapes."""
import json,sys
import numpy as np
from pathlib import Path
B=Path(__file__).resolve().parents[1];old=B.parent/'g2d-0079/cases';out=B/'cases'
def save(name,**k):json.dump(dict(k,name=name),open(out/(name+'.json'),'w'),separators=(',',':'))
def body(name,src,**k):s=json.load(open(old/(src+'.json')));s.pop('series',None);s.update(k);s.pop('name');save(name,**s)
def cut(q,h,closed=True):
    r=[]
    for a,b in zip(q,q[1:]+(q[:1] if closed else [])):
        m=int(np.ceil(abs(b-a)/h));r+=[[w.real,w.imag] for w in a+(b-a)*np.arange(m)/m]
    return r if closed else r+[[q[-1].real,q[-1].imag]]
z=lambda v:[complex(v).real,complex(v).imag]
for p,d in((1,60),(2,30),(3,20)):body(f'trio_p{p}','trio_60',density=d,degree=p)
for p,d in((2,14),(3,10)):body(f'coat_p{p}','coat_20',density=d,degree=p)
for p,d in((2,26),(3,18)):body(f'nest_p{p}','nest_20',density=d,degree=p)
body('contrast100_p2','contrast100_30',density=30,degree=2);body('contrast400_p3','contrast400_30',density=20,degree=3)
body('loss5_p3','loss5',density=25,degree=3);body('loss100_p2','loss100',density=15,degree=2)
body('low_p3','low_trio_0.01',density=20,degree=3);body('large_p3','trio_10ghz',ghz=5.,density=12,degree=3)
s=json.load(open(old/'trio_60.json'));s.pop('name');s['density']=20;s['degree']=3
for b in s['bodies']:
    b['c']=[b['c'][0]+40.,b['c'][1]-25.]
    for q in b.get('inside') or []:q['c']=[q['c'][0]+40.,q['c'][1]-25.]
save('offset_p3',**s)
a=[-.13-.05j,-.10+.09j,.01+.06j,.05+.15j,.12+.08j,.07-.02j,.11-.12j];w=[.07-.02j+.004*np.exp(.1j)+x for x in(0,.14+.06j,.17-.05j)]
for p,h in((2,.0024),(3,.0036)):save(f'shard_p{p}',ghz=2.,degree=p,loops=[[cut(a,h),'3 1 0 1 0'],[cut(w,h),'2 1 0 0 0']],materials=[[1,z(12-.05j),z(1.4)]])
p0=[(-.17,-.13),(-.17,.13),(.17,.13),(.17,.06),(.15,.06),(.15,.11),(-.15,.11),(-.15,-.11),(.15,-.11),(.15,.03),(.17,.03),(.17,-.13)];q=[complex(*v)*np.exp(.3j) for v in p0]
save('box_p3',ghz=.95,degree=3,loops=[[cut(q,.0045),'2 1 0 0 0']],materials=[])
t=np.linspace(0,1,40);arc=list((-.3+.55*t)+1j*(.05*np.sin(5*t)+.03*t))
for p,h in((1,.0006),(2,.0012),(3,.0018)):save(f'card_p{p}',ghz=1.3,degree=p,open=True,loops=[[cut(arc,h,False),'1 1 10 0 0']],materials=[],ibcs=[[10,z(140-60j)]])
# neighbouring panels up to 25 times longer than each other, all in one lossy magnetic body
g=np.random.default_rng(751);u=np.cumsum(np.r_[0,np.tile([1,1,1,25,3,3,25,8],50)*g.uniform(.8,1.2,400)]);u=-2*np.pi*u[:-1]/u[-1];rad=.16*(1+.12*np.cos(3*u+.4)+.05*np.sin(5*u))
save('uneven_p3',ghz=1.4,degree=3,loops=[[[[float(x),float(y)] for x,y in zip(rad*np.cos(u)*1.2+.02,rad*np.sin(u)-.03)],'3 1 0 1 0']],materials=[[1,z(5-.4j),z(1.6-.1j)]])
print(len(list(out.glob('*.json'))),'cases')
