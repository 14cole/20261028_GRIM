"""Write every frozen case to cases/*.json. Units are metres and GHz."""
import json,sys
import numpy as np
from pathlib import Path
OUT=Path(__file__).resolve().parents[1]/'cases';z=lambda v:[complex(v).real,complex(v).imag]
S={}
def add(name,**k):S[name]=dict(name=name,**k)
trio=[dict(c=(-.21,.03),a=.13,kind='pec'),dict(c=(.06,.17),a=.11,eps=z(4-.3j),mu=z(1.8-.2j)),
      dict(c=(.05,-.14),a=.17,eps=z(6-.02j),inside=[dict(c=(.09,-.12),a=.06,eps=z(2)),dict(c=(-.03,-.18),a=.04,kind='pec')])]
pair=lambda g:[dict(c=(-.17,.02),a=.16,kind='pec'),dict(c=(-.17+(.28+g)*np.cos(.4),.02+(.28+g)*np.sin(.4)),a=.12,eps=z(7-.05j),mu=z(1.5))]
coat=[dict(c=(-.05,.02),a=.2,eps=z(8-2j),mu=z(2.5-.8j),inside=[dict(c=(-.044,.026),a=.19,kind='pec')]),dict(c=(.27,-.06),a=.07,kind='ibc',zs=z(150-70j))]
nest=[dict(c=(.02,.01),a=.22,eps=z(2.2),inside=[dict(c=(-.05,.03),a=.12,eps=z(36-.5j),inside=[dict(c=(-.08,.05),a=.05,eps=z(4),mu=z(3))]),dict(c=(.15,-.05),a=.03,kind='pec')])]
high=lambda e:[dict(c=(.013,-.021),a=.1,eps=z(e*(1-1e-3j)),inside=[dict(c=(.04,-.04),a=.03,eps=z(2))]),dict(c=(-.19,.06),a=.035,kind='pec')]
lossy=lambda i:[dict(c=(.02,.01),a=.1,eps=z(5-1j*i),inside=[dict(c=(.05,.03),a=.04,eps=z(1))]),dict(c=(-.16,.04),a=.05,eps=z(3-.1j))]
solo=[dict(c=(.07,-.04),a=.15,eps=z(6-.01j),mu=z(2))]
rod=lambda tan=0.:[dict(c=(.013,-.021),a=.1,eps=z(20*(1-1j*tan)),inside=[dict(c=(.031,-.012),a=.018,eps=z(1))]),dict(c=(-.19,.06),a=.035,kind='pec')]
def box(h):
    """Slotted conducting box, 0.30 by 0.22 inside, 0.02 walls, 0.03 slot, turned by 0.3 rad."""
    p=[(-.17,-.13),(-.17,.13),(.17,.13),(.17,.06),(.15,.06),(.15,.11),(-.15,.11),(-.15,-.11),(.15,-.11),(.15,.03),(.17,.03),(.17,-.13)]
    q=[complex(*v)*np.exp(.3j) for v in p];out=[]
    for a,b in zip(q,q[1:]+q[:1]):
        m=int(np.ceil(abs(b-a)/h));out+=[[w.real,w.imag] for w in a+(b-a)*np.arange(m)/m]
    return out
def shard(h):
    """Irregular seven-sided magnetic dielectric and a conducting wedge 4 mm away."""
    def cut(q):
        out=[]
        for a,b in zip(q,q[1:]+q[:1]):
            m=int(np.ceil(abs(b-a)/h));out+=[[w.real,w.imag] for w in a+(b-a)*np.arange(m)/m]
        return out
    a=[-.13-.05j,-.10+.09j,.01+.06j,.05+.15j,.12+.08j,.07-.02j,.11-.12j];w=[.0755-.0205j,.21+.05j,.24-.09j]
    # the wedge tip sits off the concave corner at 0.07-0.02j
    w=[.07-.02j+.004*np.exp(.1j)+x for x in(0,.14+.06j,.17-.05j)]
    return [[cut(a),'3 1 0 1 0'],[cut(w),'2 1 0 0 0']]
for d in(30,60,120):add(f'trio_{d}',ghz=1.,density=d,bodies=trio,group='series')
for g,t in((.03,'a'),(.003,'b'),(.0003,'c')):
    for d in(40,160):add(f'gap{t}_{d}',ghz=1.,density=d,bodies=pair(g),group='series',extra=30 if t=='a' else 120,series=t!='c')
for d in(20,40):
    add(f'coat_{d}',ghz=1.,density=d,bodies=coat,group='series',extra=60)
for d in(20,80):add(f'nest_{d}',ghz=1.,density=d,bodies=nest,group='series')
for e,f in((100,.668),(400,.334),(1000,.211)):
    for d in(30,120):add(f'contrast{e}_{d}',ghz=f,density=d,bodies=high(e),group='series')
for i,d in((5,90),(100,40),(2000,20)):add(f'loss{i}',ghz=1.5,density=d,bodies=lossy(i),group='series',extra=30)
for d,p in((30,2),(20,3)):add(f'trio_p{p}',ghz=1.,density=d,degree=p,bodies=trio,group='series')
for f in(.3,.1,.03,.01,.003,.001,.0001):add(f'low_trio_{f:g}',ghz=f,mesh_ghz=1.,density=60,bodies=trio,group='low')
for f in(.1,.01,.001):add(f'low_coat_{f:g}',ghz=f,mesh_ghz=1.,density=20,bodies=coat,group='low',extra=60)
for f in(1.,.1,.01,.001,.0001):add(f'low_solo_{f:g}',ghz=f,mesh_ghz=1.,density=80,bodies=solo,group='low')
for f in(.01,.0001):add(f'low_pec_{f:g}',ghz=f,panels=2000,bodies=[dict(c=(-.1,.02),a=.16,kind='pec'),dict(c=(.12,.07),a=.05,kind='pec',share=.4)],group='low')
for t in 'abcd':
    try:q=json.load(open(sys.argv[1]+f'/{t}.json'))
    except FileNotFoundError:print('no tuned',t);continue
    add(f'res_{t}',ghz=q['ghz'],mesh_ghz=1.8,density=60,bodies=rod(),group='resonance',channel=q['channel'],Q=q['Q'],half_width=q['half_width'])
    if t in 'bc':add(f'res_{t}_off',ghz=q['ghz']+5*q['half_width'],mesh_ghz=1.8,density=60,bodies=rod(),group='resonance',channel=q['channel'],Q=q['Q'],half_width=q['half_width'])
    if t=='c':add('res_c_loss',ghz=q['ghz'],mesh_ghz=1.8,density=60,bodies=rod(1e-5),group='resonance',channel=q['channel'])
add('cavity_scan',ghz=.85,loops=[[box(.004),'2 1 0 0 0']],materials=[],group='tuning')
try:
    q=json.load(open(sys.argv[1]+'/box.json'));add('cavity',ghz=q['ghz'],loops=[[box(.0011),'2 1 0 0 0']],materials=[],group='resonance',channel=q['channel'])
    add('cavity_near',ghz=q['ghz']+6.3e-6,loops=[[box(.0011),'2 1 0 0 0']],materials=[],group='resonance',channel=q['channel'])
except FileNotFoundError:add('cavity',ghz=.85,loops=[[box(.0011),'2 1 0 0 0']],materials=[],group='tuning')
add('shard',ghz=2.,loops=shard(.0009),materials=[[1,z(12-.05j),z(1.4)]],group='sharp')
add('trio_10ghz',ghz=10.,density=20,bodies=trio,group='large',extra=40)
for f in(20,40):add(f'operator_{f}ghz',ghz=float(f),density=20,bodies=trio,group='operator only')
for k in('notch','widemagnet_7_6','wideprism_12_12','gap','skew400','pebbles','p3_insert','test_duet_10','test_duet_20'):add('fix_'+k,fixture=k,group='duet20' if k.endswith('_20') else 'fixture')
add('fix_sheet',ghz=1.,loops=[[[[-.3+.0012*i,.04*np.sin(.0123*i)] for i in range(500)],'1 1 10 0 0']],open=True,materials=[],ibcs=[[10,[75.,-20.]]],group='fixture')
def nulls():
    from reference import exact
    t=np.arange(0,360,.05);e=abs(exact(S['trio_60'],t));best=[]
    for c,ch in enumerate(('VV','HH')):
        i=[j for j in range(1,len(t)-1) if e[j,c]<min(e[j-1,c],e[j+1,c])];i.sort(key=lambda j:e[j,c])
        for k,j in enumerate(i[:3]):
            u=np.linspace(t[j]-.05,t[j]+.05,201);v=abs(exact(S['trio_60'],u))[:,c];best.append((ch,k,round(float(u[v.argmin()]),4),float(v.min()/e[:,c].max())))
    return best
for ch,k,a,depth in nulls():add(f'null_{ch}_{k}',**{**{q:v for q,v in S['trio_60'].items() if q!='name'},'group':'null','scan':[a-.02,a+.02,81],'channel':ch,'series_depth':depth})
for k,extra in(('again',{}),('threads4',dict(threads=4))):add('trio_60_'+k,**{**{q:v for q,v in S['trio_60'].items() if q!='name'},'group':'repeat',**extra})
OUT.mkdir(exist_ok=True)
for k,v in S.items():json.dump(v,open(OUT/(k+'.json'),'w'),separators=(',',':'),default=lambda o:o.tolist() if hasattr(o,'tolist') else float(o))
print(len(S),'cases')
