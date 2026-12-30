from draw import *
from ghost_backend.bor import solver as sol,dispatch
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from unittest.mock import patch
import json,time,sys
def run(job):
    x=job['x'];unit=job.get('unit','meters')
    looks=job.get('looks',[0.])
    geo=build_geometry_snapshot(*parse_geometry(drawing(**job)))
    cert=job.get('cert',False)
    fn=dispatch.solve_monostatic_rcs_bor_certified if cert else dispatch.solve_monostatic_rcs_bor
    rows=[];weights=[]
    frows=sol._magnetic_rows;fweights=sol._region_equation_weights
    def probe(a):
        r=frows(a)
        row=(int(a.Nn),int(r[0].stop-r[0].start))
        if row not in rows:rows.append(row)
        return r
    def probew(*args,**kw):
        w=fweights(*args,**kw);row=[float(round(np.angle(z,deg=True),6)) for z in w]
        if row not in weights:weights.append(row)
        return w
    result=dict(job=job,rows=rows,weights=weights)
    with patch.object(sol,'_magnetic_rows',probe),patch.object(sol,'_region_equation_weights',probew):
        try:
            v=fn(geo,[x*LIGHT/(2*np.pi*A)*1.e-9],looks,geometry_units=unit,workers=1)
        except Exception as ex:
            result['error']=str(ex)[:500]
            return result
    meta=v['metadata']
    result.update(panels=meta['per_frequency'][0]['mesh_elements_by_surface'],cond=meta.get('condition_est_max'),cert=meta.get('mesh_convergence_certified'),warnings=meta.get('warnings',[]))
    for p in ['VV','HH']:
        result[p]=[[s['theta_inc_deg'],s['rcs_amp_real'],s['rcs_amp_imag']] for s in v['co_solved_samples'][p]]
    return result
def workflow(path,jobs):
    path=Path(path)
    done=[json.loads(l)['job'] for l in path.read_text().splitlines()] if path.exists() else []
    for j in jobs:
        if j in done:continue
        t=time.monotonic();z=run(j)
        with path.open('a') as a:a.write(json.dumps(z)+'\n')
        done.append(j)
        print(len(done),round(time.monotonic()-t,3),j,z.get('error','')[:120],z['rows'],z['weights'],flush=True)
if __name__=='__main__':workflow('screen.jsonl',screens())
