from rocket import *
def ordered(t,label):
    # Duffy quadrature is sensitive to local vertex order.
    a=np.round(t,11)
    rot=a[:,:,[2,1,0]]*[-1,1,1]
    def key(p):return tuple(p.ravel())
    triangles=set(key(p) for p in a)
    matched=[key(p) in triangles for p in rot]
    assert all(matched)
    print(label,len(t),'ordered C4 failures',len(t)-sum(matched),flush=True)
for cut in ['0','48','30','48+35']:
 ordered(shape(cut),cut)
for name in ['four','cup']:
 for n in [3,4]:ordered(model(name,n),name+str(n))
