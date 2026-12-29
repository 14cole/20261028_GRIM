"""ring.py TREE RADIUS_MEAN LENGTH THICK STEPS SIDES REAR(round|square|sharp) GHZ...: open tube with rounded lips"""
from my import *
A,l,h=(float(v) for v in sys.argv[2:5]); n,s=int(sys.argv[5]),int(sys.argv[6]); rear=sys.argv[7]; ghz=[float(a) for a in sys.argv[8:] if a[0]!='-']
asp=np.r_[0,1,2,3.,np.arange(5,91,5.),np.arange(100,181,10.)]
def ring(A,l,h,n,rear):
    r=h/2
    f=[tuple(p) for p in arc(A,-r,r,180,-180,n)]        # inner side over the front to the outer side
    if rear=='round': b=[tuple(p) for p in arc(A,-l+r,r,0,-180,n)]
    elif rear=='square': b=[(A+r,-l),(A-r,-l)]
    else: b=[(A,-l)]
    p=f+b; return p+[p[0]]
if __name__=='__main__':
    line=ring(A,l,h,n,rear); fine=ring(A,l,h,24,rear); t=turned(line,s); B=MeshBody(MeshShape(t),bounces=1)
    print('closed parts open:',B.shape.open_part_count,'tri',len(t))
    for g in ghz:
        ex=exact3(fine,g,asp); o,w=(lev(B,looks3(asp),g,q)[:,0] for q in (False,True))
        print(f'ring {A} in radius, {l} long, {h} thick, {n} steps {s} sides rear {rear} {g} GHz: lip radius {h/2*g/11.80285:.3f} wl, ring {A*g/11.80285:.2f} wl')
        told3('  ',ex,o,w,asp,((0,10),(10,30),(30,60),(60,80),(80,90),(90,150),(150,180)))
        if '-v' in sys.argv:
            for k,p in ((0,'VV'),(1,'HH')): print('   ',p,'asp',row(asp)); print('     ex ',row(ex[:,k])); print('     old',drow((o-ex)[:,k])); print('     new',drow((w-ex)[:,k]))
