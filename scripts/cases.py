"""New cases fixed before running. Caller installs no product changes."""
import numpy as np
import sample as driver
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
previous=driver.shape
cases={}
for j in range(18):
    names=['lobes','skew','sister','pinch','lens','mild']
    p=[1,1,1,1,2,1,1,2,1,1,1,1,2,1,2,1,1,1][j]
    n=[324,336,292,348,164,320,360,156,300,352,288,376,172,328,188,304,316,340][j]
    core=[9,80,5,6,17,4,120,22,24,160,11,8,6,400,8,7,200,27][j]
    key=names[j%6]+str(j//6)
    cases[key]=f"{n},{core},g{j},{[.72,1.,1.21,1.48,.83,1.66][(j+j//6)%6]},{8008+47*j},{p},1,auto"
for n in (288,416,576):
    cases['ring'+str(n)]=f'{n},17,circle,0.87,1637,1,1,auto'

extra={}
for j,(n,c,f,d) in enumerate([(368,16,1.3,1),(340,220,.68,1),(292,12,1.05,1),
        (360,18,1.15,1),(156,15,1.12,2),(352,6,.69,1),(378,300,1.07,1),(184,55,.95,2)],18):
    extra['test'+str(j)]=f'{n},{c},g{j},{f},{1791+39*j},{d},1,auto'
cases.update(extra)

def shape(n,core,kind):
    if kind=='circle': return previous(n,core,kind)
    j=int(kind[1:])
    family=j%6
    rng=np.random.default_rng(39000+j)
    angle,phase=rng.uniform(-np.pi,np.pi,size=2)
    t=-2*np.pi*np.arange(n)/n
    def rot(xy,theta):
        c,s=np.cos(theta),np.sin(theta)
        return xy@np.array([[c,s],[-s,c]])
    def ring(a,b,phi,power,warp,dx,dy):
        r=1+warp*(np.cos(power*t+phase)+.38*np.sin(3*t-.6))
        return rot(rot(np.column_stack([a*r*np.cos(t),b*r*np.sin(t)]),phi)+[dx,dy],angle)
    tag='5 1 0 1 2'
    if family==2:
        out=ring(.094,.056,0,4,.035,0,0)
        inside=ring(.057,.036,.22,3,.074,.161,.009)
        tag='3 1 0 2 0'
    elif family==3:
        out=ring(.123,.082,0,3,0,0,0)
        inside=ring(.052,.027,0,5,0,.071-[.0006,.00021,.000077,.000132][j//6],0)
    else:
        out=ring(.137,.098,0,4+family,[.123,.053,0,0,.062,.018][family],0,0)
        inside=ring(.049,.016+.004*(j%5),.71+phase,3+j%4,.12,.019,-.012)
    text=['Title: held out']
    for i,(flag,xy) in enumerate([('3 1 0 1 0',out),(tag,inside)]):
        text+=['Segment: loop'+str(i),'properties: '+flag]
        text+=[' '.join('%.16g'%z for z in (*a,*b)) for a,b in zip(xy,np.roll(xy,-1,axis=0))]
    shell='1 3.07 -0.063 1 0'
    fill=f'2 {core} 0 1 0'
    if j in (0,4,8,14,15,18,20,22,24):fill=f'2 {core} -1.2 1.36 -0.08'
    if j in (2,5,7,11,12,19,23):shell='1 1.55 -0.025 2.37 -0.35'
    if j==17:fill=f'2 1.5 -0.12 {core} -0.3'
    text+=['','IBCS_Resistances:','','Dielectrics:',shell,fill,'']
    return build_geometry_snapshot(*parse_geometry('\n'.join(text)))
driver.shape=shape
