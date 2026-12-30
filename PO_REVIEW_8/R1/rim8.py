"""Additional tests for partial and hidden corners. No field calls or tuning."""
from round8 import *

def cases():
    for key in ['X42','X28','B35','B40']:
        lo,hi,extra,inside,f,r,L=CASES[key]
        for offset in [-1.,-.6,-.4,-.2,-.1,0.,.1,.2,.4,.6,.8,1.,1.5,2.0,2.5,3.]:
            yield key,lo,hi,offset,inside,f,r,L

def run_rim(mode):
    rows=[]
    for key,lo,hi,extra,inside,f,r,L in cases():
        A,B,U=outlines(lo,hi,extra,inside,f,r,L)
        n=40
        xyz=mesh(U,n) if mode=='union' else np.concatenate([mesh(A,n),mesh(B,n)])
        shape=m.MeshShape(xyz)
        assert not shape.open_part_count and shape.part_count==(1 if mode=='union' or (inside==0 and extra==0) else 2),(mode,key,extra,shape.open_part_count,shape.part_count)
        body=m.MeshBody(shape,bounces=1)
        def rim(fs):
            e=body.edges_at(fs)
            hit=(abs(e.middle[:,2])<.01)&(abs(e.along[:,2])<.1)
            return e.length[hit]@e.share[hit]@e.rungs[:,0]*1e3
        one=rim([f]);group=rim([f,1.,10.])
        count=2*n*r*np.sin(np.pi/n)
        rows.append(dict(case=key,mode=mode,triangles=len(xyz),parts=shape.part_count,used=len(shape.triangles),offset_mm=extra,penetration_mm=inside,
                over_tube_at_z0_mm=extra-inside*np.tan(np.radians(hi)),
                GHz=f,full_mm=count,alone_mm=one,group_mm=group,ratio=one/count,
                level_mm=body._joints.level*1e3))
    df=pd.DataFrame(rows)
    df.to_csv(HERE/f'{mode}_rim.csv',index=False)
    print(mode,df.pivot(index='offset_mm',columns='case',values='ratio').round(3),flush=True)
    origin()

if __name__=='__main__':run_rim(sys.argv[1])
