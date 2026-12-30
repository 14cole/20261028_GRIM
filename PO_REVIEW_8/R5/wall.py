"""Matched meshes, deliberately different subdivisions and a seam-only experiment."""
from seams import *
import csv
STYLES=['whole','matched','split','shift','mixed','fine','remove','pairs','rings']
def inner(e):
    # Both circular joints lie within 1 cm of the origin.
    return (abs(e.middle[:,0])<.01)&(abs(e.along[:,0])<.1)
def replace(e,r,w,labels,remove=False):
    # Keep all other edges and the original visibility and surface terms.
    out=~inner(e)
    cols={key:getattr(e,key)[out] for key in e._fields[:-2]}
    if not remove:
        b,re=setup(r,w,96,'whole',labels)
        assert np.array_equal(re.rungs,e.rungs)
        ins=inner(re)
        for key in cols:
            cols[key]=np.concatenate([cols[key],getattr(re,key)[ins]])
    return e._replace(**cols)

def run(style):
    result={}
    for name,(r,w,n,labels) in CASES.items():
        t=time.process_time();wall=time.perf_counter()
        typ='mixed' if style in ('rings','remove','fine','pairs') else style
        count=2*n if style=='fine' else n
        body,edges=setup(r,w,count,typ,labels)
        if style in ('rings','remove'):
            edges=replace(edges,r,w,labels,style=='remove')
        if style=='pairs':
            corrected=edges.skins.copy()
            for side,pair in [(1,labels[:2]),(-1,labels[1:])]:
                mask=inner(edges)&(edges.middle[:,0]*side>0)
                corrected[mask]=sorted(pair,reverse=True)
            edges=edges._replace(skins=corrected)
        amp=body.fields(LOOK,BAND,edges=edges,impedance=Z,workers=1)[:,:,:2]
        ans=dict(amp=amp,cpu_s=time.process_time()-t,wall_s=time.perf_counter()-wall,
            triangles=len(body.shape.triangles),solids=body.shape.part_count,
            peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
            length=lengths(edges,r,w,count,labels))
        print(style,name,ans['cpu_s'],ans['peak_MiB'],ans['length'][:,0],flush=True)
        result.update({name+'_'+k:v for k,v in ans.items()})
    np.savez_compressed(HERE/f'po_{style}.npz',**result)
if __name__=='__main__':
    for style in sys.argv[1:]:
        assert style in STYLES
        run(style)
