"""Run from ghost-next/bench/round with frozen environment and PYTHONPATH."""
import argparse,json
import numpy as np
from cases import SPHERES, EDGES, PROFILES, C0, A
from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor_certified as solve

def run(name,n=0,facets=0,units='meters',preserve_volume=False):
    segments = []
    def line(pts,kind=3):
        points = np.array(pts)*A/(.0254 if units=='inches' else 1)
        pp = [dict(x1=x,y1=y,x2=z,y2=w) for (x,y),(z,w) in zip(points,points[1:])]
        segments.append(dict(name='shell'+str(kind),seg_type=kind,
            properties=[str(kind),str(n),'0','1','0'],point_pairs=pp))
    if name in SPHERES:
        k,e,m,r,count = SPHERES[name]
        angles = [0.] if name=='dip' else [0.,45.,90.]
        a = np.linspace(0,np.pi,(facets or count)+1)
        p = np.column_stack([np.sin(a),np.cos(a)])
        p[-1,0] = 0
        if preserve_volume:
            from dip import volume_ratio
            p *= volume_ratio(facets or count)**(-1/3)
        line(p)
        if r:
            line(r*p,4)
    else:
        k,e,m = EDGES[name]
        angles = [0.]
        line(PROFILES[name.split('-')[0]])
    geo = dict(segments=segments,title=name,segment_count=len(segments),ibcs=[],
               dielectrics=[['1',str(e.real),str(e.imag),str(m.real),str(m.imag)]])
    f = k*C0/(2*np.pi*A)*1e-9
    record = dict(name=name,n=n,facets=facets,units=units)
    if preserve_volume:
        record["volume"]=True
    try:
        out = solve(geo,[f],angles,geometry_units=units,workers=1)
    except (ValueError,RuntimeError) as ex:
        return dict(record,error=str(ex))
    meta = out['metadata']
    record.update(condition=meta['condition_est_max'],warnings=meta['warnings'],
        elements=meta['per_frequency'][0]['mesh_elements_by_surface'])
    for pol,samples in out['co_solved_samples'].items():
        record[pol] = [[a['theta_inc_deg'],a['rcs_amp_real'],a['rcs_amp_imag']]
                       for a in samples]
    return record


if __name__=='__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cases',nargs='*',default=list(EDGES)+list(SPHERES))
    ap.add_argument('--n',type=int,default=0)
    ap.add_argument('--facets',type=int,default=0)
    ap.add_argument('--units',default='meters')
    ap.add_argument("--volume",action="store_true")
    args = ap.parse_args()
    for name in args.cases:
        print(json.dumps(run(name,args.n,args.facets,args.units,args.volume)),flush=True)
