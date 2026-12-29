"""t21.py TREE [PART OF NAME]: fins that stand on curved feet (ribs that go around a part of the body), feet and fins of one solid; flat strips; half shells"""
from bod import *
want=sys.argv[2:]
def footed(R,t,low,high,cover,deg,span,n=36,thick=None):
    """a foot that covers `cover` degrees with a fin grown out of its middle: one solid"""
    m=max(3,int(round(n*cover/360)))|1; w=np.radians(cover); half=(thick or .006)/2/R; turn=np.r_[np.linspace(-w/2,-half,m//2+1),np.linspace(half,w/2,m//2+1)]+np.radians(deg); m=len(turn)-1; k0=m//2
    P=np.array([[R,low],[R+t,low],[R+t,high],[R,high]]); at=np.stack([P[:,None,0]*np.cos(turn),P[:,None,0]*np.sin(turn),np.repeat(P[:,1:],m+1,1)],-1); T=[]
    for i in range(4):
        j=(i+1)%4
        for k in range(m):
            if i==1 and k==k0: continue
            T+=[(at[i,k],at[i,k+1],at[j,k+1]),(at[i,k],at[j,k+1],at[j,k])]
    q=[at[1,k0],at[1,k0+1],at[2,k0+1],at[2,k0]]; d=np.array([math.cos(np.radians(deg)),math.sin(np.radians(deg)),0]); p=[x+span*d for x in q]
    T+=[(p[0],p[1],p[2]),(p[0],p[2],p[3])]+[f for i in range(4) for f in ((q[i],q[(i+1)%4],p[(i+1)%4]),(q[i],p[(i+1)%4],p[i]))]
    for k,o in ((0,1),(m,-1)): r=[at[i,k] for i in range(4)][::o]; T+=[(r[0],r[1],r[2]),(r[0],r[2],r[3])]
    T=np.array(T); return T if np.einsum('ij,ij->i',T[:,0],np.cross(T[:,1],T[:,2])).sum()>0 else T[:,::-1]
L,R=1.6,.1; H=1.2; nose=ogive(L,R,.4); one=[*nose,(R,0),(0,0)]; front=[*nose,(0,H)]; back=[(0,H),(R,H),(R,0),(0,0)]; print(TREE)
O=[('body',rev(one,40,3),one)]; S=[('body',rev(front,36,3),front),('body',rev(back,40,5),back)]
def j(name,parts):
    if not want or any(w in name for w in want): judge(name,parts)
for cover,cnt in ((50,4),(60,4),(75,4),(85,4),(80,3),(100,3),(30,8),(40,8)):
    for b,what in ((O,'one solid'),(S,'nose + tube')): j(f'{cnt} fins on feet of {cover} deg, 5 mm, {what}',b+[('fin',footed(R,.005,.05,.3,cover,10+360*i/cnt,.12),None) for i in range(cnt)])
L3=3.; n3=ogive(L3,R,.4); o3=[*n3,(R,0),(0,0)]; B3=[('body',rev(o3,40,3),o3)]; S3=[('body',rev([*n3,(0,2.6)],36,3),[*n3,(0,2.6)]),('body',rev([(0,2.6),(R,2.6),(R,0),(0,0)],40,5),[(0,2.6),(R,2.6),(R,0),(0,0)])]
for t in (1.,2.,2.9,4.):
    for b,what in ((B3,'one solid'),(S3,'nose + tube')): j(f'strip {t} mm high, 20 mm wide, 1.5 m long on 3 m, {what}',b+[('left',saddle(R,t/1e3,.5,2.,11.5,20,64),None)])
