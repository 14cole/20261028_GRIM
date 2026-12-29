"""A thin sleeve used to test the one-frequency background timing trial."""
from workflow_cases import *
from GRIM_Backend.po.calculation import estimate_advice as ad,mesh_estimate as me
from unittest.mock import patch

def step(p,h):
    xy=np.array([[-1,-1],[1,-1],[1,1],[-1,1]])
    rings=[np.column_stack((xy*r,np.full(4,z)))[:,[0,2,1]]
           for z,r in [(0,.05),(.4,.05),(.4,.05+h),(.6,.05+h),(.6,.05),(1,.05)]]
    faces=[]
    for a,b in zip(rings,rings[1:]):
        for i in range(4):
            j=(i+1)%4
            faces.extend([(a[i],b[i],b[j]),(a[i],b[j],a[j])])
    for s in [rings[0],rings[-1][::-1]]:
        faces.extend([(s[0],s[1],s[2]),(s[0],s[2],s[3])])
    p.write_text('solid sleeve\n'+''.join('facet normal 0 0 0\nouter loop\n'+
                 ''.join('vertex %.17g %.17g %.17g\n'%tuple(v) for v in tri)+
                 'endloop\nendfacet\n' for tri in faces)+'endsolid sleeve\n')

def run(d,h):
    p=d/'sleeve.stl'
    step(p,h)
    shape=ad.shape_of(read_surface_blocks(str(p))[0])
    e,elapsed=ad.tried_edges(shape)
    print('h',h,'open parts',shape.open_part_count,'step heights',e.low.height,'rungs',e.rungs.shape)
    if not len(e.low.height):return
    t,w=make_tab()
    w.mesh.set_path(str(p))
    w._choose_units('meters')
    for test in ('as-is','aligned'):
        def matching(self,directions,f,*,edges=None,**kw):
            if edges is not None and edges.rungs.shape[1]!=len(f):
                edges=edges._replace(rungs=edges.rungs[:,:len(f)])
            return normal(self,directions,f,edges=edges,**kw)
        normal=me.MeshBody.fields
        with patch.object(me.MeshBody,'fields',matching if test=='aligned' else normal):
            obj=MeshSurvey(str(p))
            obj._thread.join()
            print(test,'problem',repr(obj.problem),'available modes',len(obj.speeds),'surface',obj.count)
            w._survey=obj
            w._tell_the_skin()
            w._tell_the_mesh()
            print('UI',repr(w.mesh_hint.text()),'size',repr(w.mesh_size.text()),'settings accepted',bool(w.settings()))
    t.close()
    q=d/'sleeve.grim'
    solve(**args(p,q))
    print('direct one-frequency solve VV dBsm',db(q))

if __name__=='__main__':
    app=QApplication([])
    with TemporaryDirectory(dir='.') as tmp:
        run(Path(tmp).resolve(),.001)
