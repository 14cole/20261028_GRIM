"""FINDING. A plain fin 8 in deep, 16 in span, 0.25 in thick with a half-round front in 5 steps and a rear cut square, bare metal. The same flat faces in three meshes:
A one row of triangles per step, B every triangle split into four, C the crease lines between rounding and wall divided four times finer. f2_fans.py TREE"""
from lib import *
src=open('s5.py').read(); exec(src[src.index('src=open'):src.index("if __name__")])
def loft(p,rows,span=16.):
    """rows[i]: into how many parts line i of the outline is divided along the span; triangles between neighboring lines, flat faces"""
    q=p[:-1]; n=len(q); out=[]; Y=[np.linspace(-span/2,span/2,r+1) for r in rows]
    at=lambda i,k: np.array([q[i,0],Y[i][k],q[i,1]])
    for i in range(n):
        j=(i+1)%n; a=b=0
        while a<rows[i] or b<rows[j]:
            if b==rows[j] or (a<rows[i] and Y[i][a+1]<=Y[j][b+1]+1e-9): out.append((at(i,a),at(j,b),at(i,a+1))); a+=1
            else: out.append((at(i,a),at(j,b),at(j,b+1))); b+=1
    for a,b,c in ears(q):
        out+=[(at(a,0),at(b,0),at(c,0)),(at(c,rows[c]),at(b,rows[b]),at(a,rows[a]))]
    out=np.array(out)*INCH; vol=np.einsum('ij,ij->i',out[:,0],np.cross(out[:,1],out[:,2])).sum(); return out if vol>0 else out[:,::-1]
p=orient(section(8,.25,5)); n=len(p)-1; crease=[i for i in range(n) if abs(p[i,0]-(4-.125))<1e-3]
A=loft(p,[24]*n); C=loft(p,[96 if i in crease else 24 for i in range(n)]); B=split4(A)
az=np.arange(0,181,1.); a=np.radians(az); L=np.concatenate([np.stack([np.cos(a),np.sin(a),0*a],1),np.stack([np.cos(a)*.985,np.sin(a)*.985,0*a+.1725],1)]); L/=np.linalg.norm(L,axis=1)[:,None]
for g in (1.5,3.,6.):
    v={}
    for lab,t in (('A',A),('B',B),('C',C)):
        body=MeshBody(MeshShape(t),bounces=1); r=body.shape.roundings; al=JOINED(r,np.array([WAVE/g]))[1][:,0]; ln=r.length/INCH; one=r.single
        v[lab]=db(field(body,L,g,True)[:,0,:2]); v[lab+' old']=db(field(body,L,g,False)[:,0,:2]); print(f'{g} GHz mesh {lab} {len(t):5d} triangles: creases {ln[one].sum():.0f} in, {(ln*al)[one].sum():.0f} in counted a second time by themselves',flush=True)
    some=v['A']>v['A'].max(0)-20
    for lab in ('B','C'):
        for q,k in (('HH',1),('VV',0)):
            d=np.where(some[:,k],np.abs(v[lab]-v['A'])[:,k],0); i=d.argmax(); do=np.where(some[:,k],np.abs(v[lab+' old']-v['A old'])[:,k],0)
            print(f'    {lab} against A, {q}: up to {d[i]:.1f} dB (azimuth {az[i%181]:.0f}, elevation {0 if i<181 else 10}: A {v["A"][i,k]:.1f}, {lab} {v[lab][i,k]:.1f}, peak {v["A"][:,k].max():.1f} dBsm), {100*np.mean(d[some[:,k]]>1):.0f}% of looks by more than 1 dB; old version up to {do.max():.2f} dB')
