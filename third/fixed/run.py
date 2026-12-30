"""Screen only. The optional mesh hooks apply inside one solve in this process."""
import json,sys,functools,traceback
from pathlib import Path
from time import perf_counter
from unittest.mock import patch
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[1]/'paired'))
import pair,score,lips
from ghost_backend.runs.quality import scale_snapshot_panel_density
pair.cases.update(score.cases)
controls=dict(pair.automatic_options(),assembly_threads=1,blas_threads=1,
              mesh_strategy='local',basis_order=3)
angles=np.arange(0.,180.01,5.)
def draw(t,kind,unit):
    s=pair.drawing(t,kind=='fill',unit)
    if kind=='one':
        rows=s.splitlines()
        start=rows.index('properties: 2 0 0 0 0')+1
        p=rows[start+1:start+4]
        top=' '.join(p[-1].split()[2:]+p[0].split()[:2])
        s='\n'.join(rows[:start]+p+[top]+rows[start+6:])+'\n'
    return s

def solve(t,f,kind,unit='meters',sub=0,factor=1,replay=None):
    snap=pair.build_geometry_snapshot(*pair.parse_geometry(draw(t,kind,unit)))
    if factor!=1:snap=scale_snapshot_panel_density(snap,factor)
    s=pair.s;geo=pair.geo
    build=s._build_panels;native=geo._grade_primitive_ends
    edges=[];maps={}
    @functools.wraps(build)
    def capture(*a,**k):
        assert pair.option("basis_order",1)==3 and pair.option("mesh_strategy","global")=="local"
        panels=build(*a,**k)
        edges.append(pair.canonical(pair.exterior(panels)))
        return panels
    _,h,x,w,*_=score.cases[t]
    points=np.array([[x-w/2,h/2],[x+w/2,h/2]])*.001
    @functools.wraps(native)
    def grade(*a,**k):
        pts=native(*a,**k)
        key=tuple(np.r_[pts[0],pts[-1]])
        if replay is not None:
            return replay[key].copy()
        if sub:pts=lips.grade(pts,points,w*.001,sub)
        maps[key]=pts.copy()
        return pts
    with patch.object(s,'_build_panels',capture),patch.object(geo,'_grade_primitive_ends',grade):
        result=s.solve_monostatic_rcs_2d(snap,[f],angles.tolist(),geometry_units=unit,execution_options=controls)
    info=result['metadata']
    assert len(edges)>0 and all(np.array_equal(a,edges[0]) for a in edges)
    assert not info.get('mesh_convergence_certified')
    assert info['quality_gate']['passed']
    assert info["mesh_strategy_used"]=="local" and info["linear_node_count"]>=3*info["panel_count"]
    return (pair.amplitudes(result),edges[0],maps,
            dict(n=info['panel_count'],n_outer=len(edges[0]),checked=bool(info.get("mesh_convergence_certified"))))

def run(t,f,unit='meters',factor=1,mode='screen',output='data',redo=False):
    path=root/output;path.mkdir(exist_ok=True,parents=True)
    file=path/f'{t}_{f:g}_{unit}_{factor:g}_{mode}'
    if Path(str(file)+'.json').exists() and not redo:return
    meta=dict(tag=t,f=f,units=unit,factor=factor,mode=mode)
    values={}
    def part(k,kind,sub=0,replay=None):
        z,e,m,a=solve(t,f,kind,unit,sub,factor,replay)
        meta[k]=a;values[k]=z;values[k+'_edges']=e
        return m
    def delta(label,key1,key2):
        a,b=[values[k+'_edges'] for k in (key1,key2)]
        meta[label+'_equal']=np.array_equal(a,b)
        values[label+'_diff']=values[key1]-values[key2]
        assert np.isfinite(values[label+'_diff']).all()
    start=perf_counter()
    try:
        if mode in ('screen','fixed'):
            maps=part('filled','fill')
            part('intact','plain')
            delta('fixed','filled','intact')
            if mode=='screen':
                part('simple','one')
                delta('one','filled','simple')
        if mode in ('screen','lip32','shared'):
            maps=part('filled32','fill',32)
            if mode!='shared':
                part('intact32','plain',32)
                delta('lip32','filled32','intact32')
            if mode!='lip32':
                if meta.get('lip32_equal'):
                    values['copy']=values['intact32'];values['copy_edges']=values['intact32_edges'];meta['copy']=meta['intact32']
                else:
                    part('copy','plain',replay=maps)
                delta('shared','filled32','copy')
                assert meta['shared_equal']
        meta['status']='ok'
    except Exception as ex:
        traceback.print_exc()
        meta.update(status='failed',reason=str(ex))
    np.savez(str(file)+'.npz',**values)
    Path(str(file)+'.json').write_text(json.dumps(meta,indent=1)+'\n')
    print(file.name,meta['status'],round(perf_counter()-start,2),*[x.get('n') if isinstance(x,dict) else x for k,x in meta.items() if k.endswith('equal') or isinstance(x,dict)],flush=True)
    return meta
targets=[('A',3),('E',3),('D',3.02),('B',1.93),('C',2.5),('F',10)]
todo=targets+[(t,f) for t,x in score.cases.items() for f in x[-1] if (t,f) not in targets]
if __name__=='__main__':
    if sys.argv[1:] and sys.argv[1]=='checks':
        for t,f in targets[:3]:
            run(t,f,'inches',output='checks')
            run(t,f,'meters',1.5,output='checks')
    elif sys.argv[1:]:
        run(sys.argv[1],float(sys.argv[2]),output='trial',redo=True)
    else:
        for item in todo:run(*item)
