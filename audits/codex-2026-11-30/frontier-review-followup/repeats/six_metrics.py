"""Call shipping's six complex-field checks on candidate low/fine maps; they do not establish a physical bound."""
from pathlib import Path
import os,sys,json
import numpy as np
here=Path(__file__).resolve().parent

def test(low,high):
    src=Path(os.environ.get('GRIM_ROOT',here.parent/'main'))
    sys.path.insert(0,str(src/'tools/GHOST'))
    from ghost_backend.runs.quality import evaluate_mesh_convergence
    def samples(arr):
        samples=[dict(frequency_ghz=5.,theta_inc_deg=float(a),theta_scat_deg=float(a),rcs_amp_real=z.real,rcs_amp_imag=z.imag,rcs_linear=float(abs(z)**2))
                 for a,z in zip(np.arange(0,360,2),arr)]
        return dict(samples=samples)
    return {p:evaluate_mesh_convergence(samples(low[p]),samples(high[p]),rms_limit_db=.02,max_abs_limit_db=.1,
            complex_rms_limit=.0005,complex_max_limit=.001,phase_rms_limit_deg=.2,phase_max_limit_deg=1.,
            phase_floor_relative=.03,db_floor_relative=.03) for p in ('TE','TM')}

if __name__=='__main__':
    out={}
    for p in sorted((here/'results').glob('*-maps-*.npz')):
        with np.load(p) as a:
            v=2
            while f'level{v}_TE' in a:
                low={ch:a[f'level{v-1}_{ch}'] for ch in ('TE','TM')};hi={ch:a[f'level{v}_{ch}'] for ch in low}
                result=test(low,hi)
                out[f'{p.stem}-level{v}']=result
                print(p.stem,v,[(ch,r['passed'],r.get('violations')) for ch,r in result.items()])
                v+=1
    (here/'six-metric-crosscheck.json').write_text(json.dumps(out,indent=2,default=str)+'\n')
