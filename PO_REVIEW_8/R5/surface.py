"""GHOST BoR on the ideal circular wall with piecewise scalar surface impedance."""
from bor import *
from axes import *
from series import scatter

def boundary(paths,subdiv,z):
    segments=[]
    for j,(path,id) in enumerate(paths):
        pairs=[dict(x1=a,y1=b,x2=c,y2=d) for (a,b),(c,d) in zip(path,path[1:])]
        segments.append(dict(name=f'skin {j+1}',seg_type=2,
            properties=[2,subdiv,int(id),0,0],point_pairs=pairs))
    rows=[]
    for i,v in enumerate(z,1):
        q=complex(v)*376.730313668
        rows.append([str(i),'constant',*map(repr,(q.real,q.imag)*2)])
    return dict(title='surface test',segment_count=len(paths),segments=segments,
                ibcs=rows,dielectrics=[])
def cylinder(name,f,n):
    r,w,sides,labels=CASES[name]
    a,b,c,d=levels(r,w)
    paths=[([(0.,a),(r,a),(r,b)],labels[0]), ([(r,b),(r,c)],labels[1]),
           ([(r,c),(r,d),(0.,d)],labels[2])]
    return solve(boundary(paths,-n,Z[:,0]),f)
def sphere(z,f):
    r=.018
    q=np.linspace(0,np.pi,41)
    p=r*np.stack([np.sin(q),np.cos(q)],axis=1)
    p[[0,-1],0]=0.
    found=solve(boundary([(p.tolist(),1)],1,[z]),f)
    k=2*np.pi*f/C
    ref=lambda n:scatter(np.arange(1,n+1),k,r,z,z)
    v=ref(36)
    diff=abs(db(v)-db(ref(24)))
    return dict(**found,ref=v,check_dB=diff)
if __name__=='__main__':
    if sys.argv[1]=='sphere':
        for i,z in enumerate(Z[:,0],1):
            for f in FS:
                a=sphere(z,f)
                print(i,f,a['cpu_s'],a['panels'],db(a['ref']),abs(db(a['amp'])-db(a['ref'])).max(),flush=True)
                np.savez_compressed(HERE/f'ibc_{i}_{f}.npz',**a)
    else:
        for name in sys.argv[1]:
            for f in map(int,sys.argv[2:]):
                for n in (10,16):
                    a=cylinder(name,f,n)
                    print(name,f,n,a['cpu_s'],a['panels'],a['peak_MiB'],db(a['amp']).min(),flush=True)
                    np.savez_compressed(HERE/f'wall_{name}_{f}_{n}.npz',**a)
