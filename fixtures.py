"""Held-out shapes. Two interfaces, plus a third in the stack."""
import numpy as np
from compare import trial
from probe import build_geometry_snapshot,parse_geometry
def variant(key):
    if key=='extreme':
        import circle
        scene,path,u,f,p=circle.concentric('cyl768')
        scene['dielectrics'][1][1]='400'
        return scene,path,u,f,p
    props={
        'loss':['11 -.81 1.21 -.04','53 -5 1.6 -.08'],
        'ecc':['3.3 -.075 1 0','86 -.6 1 0'],
        'stack':['4.1 -.16 1 0','38 -1.2 1.3 -.05','8.2 -.12 1 0'],
        'weak':['2.2 0 1 0','2.6 0 1 0'],
        'core':['3.4 -.08 1 0','200 0 1 0']
    }[key]
    desc=['Title: nested '+key]
    for j,mat in enumerate(props):
        label='3 1 0 1 0' if not j else '5 1 0 %d %d'%(j,j+1)
        desc+=['Segment: layer%d'%j,'properties: '+label]
        n=[420,335,215][j]
        t=np.arange(n)*(-2*np.pi/n)
        a,b,turn,x,y=[(.121,.087,.43,0,0),(.047,.031,-.4,.019,-.008),(.015,.01,.5,.011,-.008)][j]
        z=(a*np.cos(t)+1j*b*np.sin(t))*(1+.06*np.cos((3+j)*t+.8))*np.exp(1j*turn)+x+1j*y
        for u,v in zip(z,np.roll(z,-1)):
            desc.append(' '.join('%.16g'%p for p in (u.real,u.imag,v.real,v.imag)))
        desc.append('')
    desc+=['IBCS_Resistances:','','Dielectrics:']+[str(i+1)+' '+v for i,v in enumerate(props)]+['']
    return build_geometry_snapshot(*parse_geometry('\n'.join(desc))),str(trial.G),'meters',dict(loss=.82,ecc=1.34,stack=1.11,weak=1.6,core=1.)[key],1
