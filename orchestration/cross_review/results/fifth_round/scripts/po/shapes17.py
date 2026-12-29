"""body makers (inches unless said)"""
from my import *
def clean(q):
    out=[q[0]]
    for p in q[1:]:
        if math.dist(p,out[-1])>1e-9: out.append(p)
    return out
def disk(A,h,r,n):
    up=[tuple(p) for p in arc(A-r,h/2-r,r,90,-90,n)]; dn=[tuple(p) for p in arc(A-r,-h/2+r,r,0,-90,n)]
    return clean([(0.,h/2)]+up+dn+[(0.,-h/2)])
def plate(c,h,n): r=h/2; return orient(np.r_[[[-c/2,-h/2],[-c/2,h/2]],arc(c/2-r,0,r,90,-180,n)])
