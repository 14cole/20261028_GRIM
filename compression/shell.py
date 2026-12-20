"""Two nested dielectric loops, exterior air, outgoing H2 convention."""
from pathlib import Path
import numpy as np
R,A=.10,.045
SHELL=3.4-.08j
def geometry(b,eps,n):
    lines=['Title: concentric dielectrics']
    for label,kind,mat,r in [('outer',3,'1 0',R),('inner',5,'1 2',A)]:
        lines += [f'Segment: {label} {kind}',f'properties: {kind} 1 0 {mat}']
        t=-2*np.pi*np.arange(n)/n
        xy=r*np.stack([np.cos(t),np.sin(t)],axis=1)
        if label=='inner' and __import__('os').environ.get('OFFSET_TEST')=='1':
            # Offset asymmetric ellipse within circular outer shell. Keep segment IDs, orientation and material flags.
            xy=xy@np.array([[1.0,.14],[.06,.89]])+np.array([.012,.006])
            if __import__("os").environ.get("SLIM")=="1":
                a=.41
                xy=r*np.stack([np.cos(t),.5*np.sin(t)],axis=1)@np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])+np.array([.012,.006])
        for p,q in zip(xy,np.roll(xy,-1,axis=0)):lines.append(' '.join('%.16g'%z for z in [*p,*q]))
    lines += ['','Dielectrics:', '1 3.4 -0.08 1 0',f'2 {eps} 0 1 0','']
    return b.build_geometry_snapshot(*b.parse_geometry('\n'.join(lines))),str(b.ROOT),1.,'meters'
def exact(f,core,nmax,linear=False):
    from scipy import special as s
    k=2*np.pi*f*1e9/299792458.
    n=np.arange(nmax+1)
    weights=2.*(-1.)**n;weights[0]=1.
    ans=[]
    for vv in [True,False]:
        def pair(e,r,F=s.jv,D=s.jvp):
            m=np.sqrt(e+0j);z=k*m*r
            return F(n,z),D(n,z)*m/(e if vv else 1.)
        jc,dc=pair(core,A)
        ji,di=pair(SHELL,A);yi,ei=pair(SHELL,A,s.yv,s.yvp)
        jo,do=pair(SHELL,R);yo,eo=pair(SHELL,R,s.yv,s.yvp)
        j,d=pair(1.,R);h,hp=pair(1.,R,s.hankel2,s.h2vp)
        if linear:
            # Match field and normal flux across both radii, one four-by-four solve per mode.
            out=[]
            for i in n:
                matrix=np.array([[h[i],-jo[i],-yo[i],0],[hp[i],-do[i],-eo[i],0],
                                 [0,ji[i],yi[i],-jc[i]],[0,di[i],ei[i],-dc[i]]])
                scale=abs(matrix).max(axis=0)
                coef=np.linalg.solve(matrix/scale,np.array([-j[i],-d[i],0.,0.]))/scale
                out.append(coef[0])
            modes=np.array(out)
        else:
            u,v=ei*jc-yi*dc,ji*dc-di*jc
            tr,fl=jo*u+yo*v,do*u+eo*v
            modes=(j*fl-d*tr)/(hp*tr-h*fl)
        ans.append(-4j*(weights@modes))
    return np.asarray(ans)
