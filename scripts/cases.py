"""Held-out, clockwise P1 loops in metres. Use distinct material identifiers."""
import numpy as np
def shape(b,case):
    family,f,n=case.split('_')
    f,n=int(f)/1000.,int(n)
    mats=['1 3.4 -0.08 1 0','2 400 0 1 0']
    lines=['Title: cross-validation '+case]
    def loop(label,count,mat,rx,ry,x=0.,y=0.,turn=0.,fac=0.,skew=0.):
        t=-2*np.pi*np.arange(count)/count
        t+=skew*np.sin(t+.4)
        u=rx*np.cos(t);v=ry*np.sin(t)
        scale=1+fac*(np.cos(3*t+.2)+.25*np.sin(5*t))
        xy=np.stack([u,v],axis=1)*scale[:,None]
        c,s=np.cos(turn),np.sin(turn)
        xy=xy@np.array([[c,s],[-s,c]])+np.array([x,y])
        kind=3 if mat.endswith(' 0') else 5
        lines.extend([f'Segment: {label} {kind}',f'properties: {kind} 1 0 {mat}'])
        for p,q in zip(xy,np.roll(xy,-1,axis=0)): lines.append(' '.join('%.16g'%z for z in [*p,*q]))
    if family in ('petal','ferrite','weak','split'):
        loop('shell',n,'1 0',.10,.086,turn=.16,fac=.075)
        loop('core',n,'1 2',.046,.036,.013,-.008,.57,.085,.26)
        if family=='ferrite':mats=['1 4.1 -0.13 1.7 -0.03','2 24 -1.2 2.5 -0.08']
        if family=='weak':mats[1]='2 400 -0.05 1 0'
        if family=='split':mats[1]='2 72 -0.4 1 0'
    elif family in ('twins','speck','tiny'):
        mats+=['3 11 -0.4 1.8 -0.04']
        loop('shell',n,'1 0',.1,.087,turn=.09,fac=.035)
        loop('a',3*n//4,'1 2',.032,.024,-.036,.006,.53,.05,.14)
        loop('b',dict(twins=n//4,speck=32,tiny=16)[family],'1 3',.020 if family=='twins' else .002,.013 if family=='twins' else .0013,.039,-.006,-.36,.12,-.12)
    elif family=='gap':
        mats=['1 8.7 -0.03 1 0','2 15 -1.1 2.25 -0.04']
        loop('a',n,'1 0',.046,.031,-.04603,0.,skew=.38)
        loop('b',3*n//4,'2 0',.029,.042,.02903,0.,skew=-.43)
    elif family=='mag':
        mats=['1 4.1 -0.13 1.7 -0.03','2 24 -1.2 2.5 -0.08']
        loop('shell',n,'1 0',.1,.1)
        loop('core',n,'1 2',.045,.045)
    else:raise ValueError(case)
    lines+=['','Dielectrics:',*mats,'']
    return b.build_geometry_snapshot(*b.parse_geometry('\n'.join(lines))),str(b.ROOT),f,'meters'
