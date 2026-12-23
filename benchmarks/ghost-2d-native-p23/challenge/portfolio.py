from pathlib import Path
import numpy as np
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
import shapes,unseen
from math import sqrt
def make(g,key):
    if key.startswith("big"):
        name=key[5:]
        degree=int(key[3])
        scene,path,u=shapes.geometry(g,name)
        for seg in scene["segments"]:
            c=int(seg["properties"][1])
            if c>0:seg["properties"][1]=str(max(8,round(c*7/degree)))
        return scene,path,u,shapes.FREQ[name],degree
    if key.startswith("circle"):
        scene,path,u,f,_=concentric(g,"cyl"+key[8:])
        return scene,path,u,f,int(key[6])
    if key.startswith(('p2_','p3_')):
        degree=int(key[1])
        name=key[3:]
        scene,path,u=shapes.geometry(g,name)
        for seg in scene['segments']:
            c=int(seg['properties'][1])
            if c>0:seg['properties'][1]=str(max(8,round(c*2.25/degree)))
        return scene,path,u,shapes.FREQ[name],degree
    if key in ('pecnear','skew400'):
        from specimens import extra_case
        return extra_case(g,key)
    if key.startswith('test_'):
        from specimens import extra_case
        _,name,f=key.split('_')
        scene,path,u,_,p=extra_case(g,name)
        return scene,path,u,float(f),p
    if key.startswith('xfer'):
        parent, eps, loss, mu, freq, degree = {
          'xfer_skew': ('core','400','-0.15','1',.73,1),
          'xfer_weak': ('weak','2.6','0','1',1.05,1),
          'xfer_mag':  ('ecc','170','-3','1.45',1.08,1),
          'xfer_three':('stack','215','-1.3','1.2',.92,1),
          'xfer_p2':   ('core','135','-0.25','1',1.06,2),
          'xfer_loss': ('loss','200','-40','1.6',.6,1)
        }[key]
        scene,path,u,_,_=variant(g,parent)
        scene['dielectrics'][-1][1:4]=[eps,loss,mu]
        return scene,path,u,freq,degree
    if key in ('talon','pebbles','sails'):return other(g,key)
    if key in ('stack','ecc','loss','extreme'):return variant(g,key)
    if key.startswith('cyl'):return concentric(g,key)
    if key in ('offsetP2','finP3'):
        return (*shapes.geometry(g,key[:-2]),shapes.FREQ[key[:-2]],int(key[-1]))
    if key.startswith('wide'):
        k,scale,fs=key[4:].split('_')
        if k in unseen.SHAPES:
            s,p,u=build_geometry_snapshot(*parse_geometry(unseen.text(k))),str(g),'meters'
            f=unseen.SHAPES[k][0]
        else:
            s,p,u=shapes.geometry(g,k)
            f=shapes.FREQ[k] if k!='foil' else .31*float(scale)
        for seg in s['segments']:
            c=int(seg['properties'][1])
            if c>0:seg['properties'][1]=str(max(8,round(c*float(scale))))
        return s,p,u,f*float(fs),1
    s,p,u=shapes.geometry(g,key)
    if key!='foil':
        for seg in s['segments']:seg['properties'][1]=str(round(int(seg['properties'][1])*2.25))
    return s,p,u,shapes.FREQ[key],1
def other(g,key):
    lines=['Title: '+key]
    def add(code,count,materials,coords):
        lines.extend(['Segment: part'+str(len(lines)),'properties: %d %d %s'%(code,count,materials)])
        for a,b in zip(coords,coords[1:]+([] if code==1 else coords[:1])):
            lines.append(' '.join('%.14g'%(x*.001) for x in (*a,*b)))
        lines.append('')
    if key=='talon':
        add(2,408,'0 0 0',[(-321,-33),(-268,64),(-108,91),(-72,32),(-21,60),(56,18),
            (199,43),(260,-19),(97,-86),(-147,-106)])
        f=12.7
    elif key=='pebbles':
        add(3,176,'0 1 0',[(-216,-61),(-221,49),(-133,107),(-31,62),(-28,-46),(-127,-105)])
        add(3,193,'0 2 0',[(15,4),(69,100),(185,46),(164,-68),(78,-33)])
        f=6.35
    elif key=='sails':
        add(3,242,'0 1 0',[(-104,-14),(-52,47),(73,39),(117,-32),(-15,-75)])
        add(1,356,'10 0 0',[(-234,72),(-75,92),(65,134),(228,68)])
        add(1,318,'11 0 0',[(-211,-127),(22,-119),(146,-167)])
        f=6.8
    else:raise ValueError(key)
    lines+=['IBCS_Resistances:','10 linear 33 2 140 18','11 constant 48 -9 0 0','','Dielectrics:',
        '1 3.7 -0.2 1 0','2 2.24 -0.03 1.69 -0.018','']
    return build_geometry_snapshot(*parse_geometry('\n'.join(lines))),str(g),'meters',f,1
def concentric(g,key):
    r,s=.100,.045
    n=int(key[3:])
    angle=-2*np.pi*np.arange(n)/n
    lines=['Title: concentric transmission control']
    for label,prop,radius in [('annulus','3 1 0 1 0',r),('core','5 1 0 1 2',s)]:
        lines+=['Segment: '+label,'properties: '+prop]
        z=radius*np.exp(1j*angle)
        for p,q in zip(z,np.roll(z,-1)):
            lines.append(' '.join('%.16g'%v for v in (p.real,p.imag,q.real,q.imag)))
        lines.append('')
    lines+=['IBCS_Resistances:','','Dielectrics:','1 3.4 -0.08 1 0','2 100 0 1 0','']
    return build_geometry_snapshot(*parse_geometry('\n'.join(lines))),str(g),'meters',1.,1
def variant(g,key):
    if key=='extreme':
        scene,path,u,f,p=concentric(g,'cyl768')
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
    return build_geometry_snapshot(*parse_geometry('\n'.join(desc))),str(g),'meters',dict(loss=.82,ecc=1.34,stack=1.11,weak=1.6,core=1.)[key],1
