"""Use all six shipping mesh comparison tests on retained fine P1 and same-mesh P2 fields."""
from pathlib import Path
import json,sys
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'tools/GHOST'))
from ghost_backend.runs.quality import evaluate_mesh_convergence

def table(z, key, freq):
    rows=[]
    for a,v in zip(z['angles'],z[key]):
        rows.append(dict(frequency_ghz=freq,theta_inc_deg=float(a),theta_scat_deg=float(a),rcs_amp_real=v.real,rcs_amp_imag=v.imag,rcs_linear=float(abs(v)**2)))
    return dict(samples=rows)

out={}
for folder in sorted((root/'results').glob('*globalP2-six-w*')):
   name=folder.name.replace('-globalP2','');spec=json.loads((folder/'record.json').read_text()); limits=dict(spec['policy']);del limits['fine_factor']
   with np.load(root/'results'/name/'fields.npz') as p1,np.load(folder/'fields.npz') as p2:
      delta={p:evaluate_mesh_convergence(table(p1,p,3),table(p2,'0_fine_'+p,3),**limits) for p in ['TE','TM']}
      out[name]=delta
print(json.dumps(out,indent=2,allow_nan=False))
