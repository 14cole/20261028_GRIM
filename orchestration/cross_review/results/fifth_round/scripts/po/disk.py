"""disk.py TREE RADIUS THICK FILLET STEPS SIDES GHZ...: disk with rounded rim (fillet radius <= thick/2), nose at +z"""
from my import *
A,h,r=(float(v) for v in sys.argv[2:5]); n,s=int(sys.argv[5]),int(sys.argv[6]); ghz=[float(a) for a in sys.argv[7:] if a[0]!='-']
asp=np.r_[0,1,2,3.,np.arange(5,91,2.5)]
def disk(A,h,r,n):
    up=[tuple(p) for p in arc(A-r,h/2-r,r,90,-90,n)]; dn=[tuple(p) for p in arc(A-r,-h/2+r,r,0,-90,n)]
    out=[(0.,h/2)]+up+dn+[(0.,-h/2)]; q=[out[0]]
    for p in out[1:]:
        if math.dist(p,q[-1])>1e-9: q.append(p)
    return q
if __name__=='__main__':
    line=disk(A,h,r,n); fine=disk(A,h,r,24); t=turned(line,s); B=MeshBody(MeshShape(t),bounces=1)
    for g in ghz:
        ex=exact3(fine,g,asp); o,w=(lev(B,looks3(asp),g,q)[:,0] for q in (False,True))
        print(f'disk {A} in radius, {h} thick, rim {r}, {n} steps {s} sides {g} GHz: rim radius {r*g/11.80285:.3f} wl, disk {A*g/11.80285:.2f} wl')
        told3('  ',ex,o,w,asp,((0,10),(10,30),(30,60),(60,80),(80,90)))
        if '-v' in sys.argv:
            for k,p in ((0,'VV'),(1,'HH')): print('   ',p,'asp',row(asp[::2])); print('     ex ',row(ex[::2,k])); print('     old',drow((o-ex)[::2,k])); print('     new',drow((w-ex)[::2,k]))
