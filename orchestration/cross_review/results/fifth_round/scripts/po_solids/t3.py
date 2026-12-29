"""t3.py TREE GHZ: finned skirt of one solid with its fins, on a rocket of one solid; reference: the same skirt and fins as separate solids"""
from lvl import *
g=float(sys.argv[2]); L,R=3.,.1; nose=ogive(L,R,.4); one=[*nose,(R,0),(0,0)]; az=np.arange(0,181,2.)
lo,hi,r1=.02,.07,.12
for name,prof,row_ in (('flared skirt 50 mm',[(R,hi),(r1,lo),(R,lo),(R,hi)],0),('sleeve 50 mm',[(R+2e-4,hi),(r1,hi),(r1,lo),(R+2e-4,lo),(R+2e-4,hi)],1)):
    B=rev(one,40,3); merged=rev(prof,36,7,None,[(4+9*k,row_,.12,0.) for k in range(4)]); ring=rev(prof,36,7,None)
    # the same fins as solids of their own: the triangles of the fins of the merged part, closed with the facet they grew from
    key=lambda t: {tuple(np.round(np.sort(x.reshape(-1)),7)) for x in t}; a,b=key(ring),key(merged)
    base=np.array([t for t in ring if tuple(np.round(np.sort(t.reshape(-1)),7)) not in b]); more=np.array([t for t in merged if tuple(np.round(np.sort(t.reshape(-1)),7)) not in a]); fins=np.concatenate([base[:,::-1],more])
    fins=fins+0.; 
    # keep corners apart by a hair, or the parts weld to one solid again
    c=fins.mean((0,1)); fins=fins*np.array([1,1,1])+np.array([0,0,3e-5])
    whole1=np.concatenate([B,merged]); whole2=np.concatenate([B,ring,fins]); print(name,g,'GHz',len(whole1),'triangles')
    s1,s2=(rb.find_round_body(MeshShape(x).triangles) for x in (whole1,whole2)); print('   taken out: of the merged',len(getattr(s1,'drawn',())),'of',len(whole1),'; of the separate',len(getattr(s2,'drawn',())),'of',len(whole2), 'radius of the outline',s1.outline[:,0].max().round(4),s2.outline[:,0].max().round(4))
    f1,f2=(fields(x,g,az) for x in (whole1,whole2)); tell('fins one solid with the skirt',f1,f2,az)
    d=db(f1)-db(f2); i=np.argsort(-np.abs(d).max(1))[:6]; print('   worst looks',[(float(az[j]),d[j].round(1).tolist(),db(f2)[j].round(1).tolist()) for j in i],flush=True)
