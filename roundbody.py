from blind import *
angles=[0.,19.,45.,79.,90.,127.,180.]
def meridian(name):
    p=profile(name,12 if name=='ogive' else 1)
    if p[0,1]>0: p=np.vstack([[-.065,0],p])
    if p[-1,1]>0: p=np.vstack([p,[.065,0]])
    return p[::-1,::-1]
def body(name,delta,n,offset=0):
    p=meridian(name)+[0,offset]
    segs=[bulk(p)]
    if name=='shell':
        q=meridian('flat')*[.6,.8]+[0,offset]
        segs.append((3,0,1,0,q[::-1]))
    return geo(segs,n,{1:f'{1+delta} 0 1 0'})
if __name__=='__main__':
    for name in ['flat','cone','ogive','shell']:
        for delta in [.01,.001,.0001]:
            for n in [0,-80,-200]:
                run(f'{name}_{delta}_{n}',body(name,delta,n),bor,angles,workers=1)
