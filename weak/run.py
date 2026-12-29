"""Generate all 200 comparisons or rerun individual cases."""
from cases import reference
from reference import ANGLES
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified as twod
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor_certified as bor
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
import json,numpy as np,time,pathlib,sys,traceback
CASES = json.load(open('cases.json'))
def geometry(case,units='meters',n=None):
    points = np.array(case['points'])/(.0254 if units=='inches' else 1.)
    text = 'Title: case\nSegment: target 2\nproperties: 2 %d 0 0 0\n'%(case['n'] if n is None else n)
    text += ''.join('%.17g %.17g %.17g %.17g\n'%(*a,*b) for a,b in zip(points[:-1],points[1:]))
    text += 'IBCS_Resistances:\nDielectrics:\n'
    if case["family"]=="disk":
        text = text.replace("target 2","target 1").replace("properties: 2","properties: 1").replace(
            " 0 0 0\n"," 10 0 0\n",1).replace("IBCS_Resistances:\n","IBCS_Resistances:\n10 constant 0 0 0 0\n")
    return build_geometry_snapshot(*parse_geometry(text))
def solve(case,units='meters',n=None):
    args = geometry(case,units,n),[1.],ANGLES.tolist(),units
    if case['family']=='disk':
        out = bor(*args,workers=1)
    else:
        out = twod(*args,execution_options={'assembly_threads':1,'blas_threads':1})
    meta = out['metadata']
    assert meta['mesh_convergence_certified']
    def collect(root,name):
        if isinstance(root,dict):
            if name in root and root[name] is not None: yield float(root[name])
            for k,v in root.items():
                if k not in ('estimated_published_error','limits','thresholds','policy'):
                    yield from collect(v,name)
        elif isinstance(root,list):
            for row in root: yield from collect(row,name)
    gate = meta['mesh_convergence']
    est,delta,vals=[],[],[]
    for pol in ('VV','HH'):
        polgate = gate.get('polarizations',{}).get(pol,gate)
        est.append(max(collect(polgate,'estimated_published_complex_max_normalized'),default=np.nan))
        delta.append(max(collect(polgate,'complex_max_normalized'),default=np.nan))
        samples = out['co_solved_samples'][pol]
        assert np.allclose([r['theta_inc_deg'] for r in samples],ANGLES)
        vals.append(np.sqrt([r['rcs_linear'] for r in samples]))
    return dict(ghost=np.array(vals),estimate=np.array(est),change=np.array(delta),
                degree=meta.get('polynomial_degree',1),strategy=meta.get('mesh_strategy_used','none'))
def main(indices):
    folder = pathlib.Path('out')
    folder.mkdir(exist_ok=True)
    for i in indices:
        case = CASES[i]
        f = folder/('%03d.npz'%i)
        if f.exists() and len(sys.argv)==1: continue
        t = time.perf_counter()
        try:
            data = solve(case)
        except Exception as ex:
            print(i,'refusal',str(ex)[:250],flush=True)
            if len(indices)<=2: traceback.print_exc()
            np.savez(f,refused=str(ex))
            continue
        elapsed = time.perf_counter()-t
        data['lo'] = reference(case,0)
        data['hi'] = reference(case,1)
        change = abs(data['lo']-data['hi'])/abs(data['hi'])
        valid = change<.005
        if case['family']=='disk': valid[0,180]=False
        err = abs(20*np.log10(np.maximum(1e-300,data['ghost'])/abs(data['hi'])))
        np.savez_compressed(f,**data)
        print('%03d %5.2f + %5.2f s'% (i,elapsed,time.perf_counter()-t-elapsed),data['degree'],data['strategy'],
              'dB',round(np.max(err[valid]),4),'omit', (~valid).sum(),'est',data['estimate'],'delta',data['change'],flush=True)
if __name__=='__main__':
    main(list(map(int,sys.argv[1:])) if len(sys.argv)>1 else range(200))
