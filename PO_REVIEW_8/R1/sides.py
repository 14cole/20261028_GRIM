"""Repeat the two same-radius penetrations with other polygon counts."""
from round8 import *

if __name__=='__main__':
    mode=sys.argv[1]
    d,basis=radar_frame_basis(AZ,EL,0.)
    data={}
    rows=[]
    for key in ['C30','C53']:
        case=CASES[key]
        f=case[4]
        A,B,U=outlines(*case)
        for n in [28,64]:
            t=stamp()
            xyz=np.concatenate([mesh(A,n),mesh(B,n)])
            shape=m.MeshShape(xyz)
            assert not shape.open_part_count and shape.part_count==2
            body=m.MeshBody(shape,bounces=1)
            edges=body.edges_at([f])
            hit=(abs(edges.middle[:,2])<.01)&(abs(edges.along[:,2])<.1)
            effective=edges.length[hit]@edges.share[hit]@edges.rungs[:,0]
            amp=polar(body.fields(d,[f],workers=1,edges=edges),basis)[:,:,0]
            data[f'{key}_{n}']=amp
            rows.append(dict(case=key,GHz=f,mode=mode,triangles=len(xyz),joint_mm=effective*1000,
                             side_count=n,**cost(t)))
            print(rows[-1],flush=True)
    np.savez_compressed(HERE/f'{mode}_sides.npz',**data)
    pd.DataFrame(rows).to_csv(HERE/f'{mode}_sides.csv',index=False)
    origin()
