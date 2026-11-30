"""Apply every shipping pointwise field comparison to the saved same-panel enriched fields."""
import argparse,json,sys
from pathlib import Path
import numpy as np
from common import ANG,GHz,HERE

parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('checkout',type=Path);args=parser.parse_args()
sys.path.insert(0,str(args.checkout.resolve()/'tools/GHOST'))
from ghost_backend.runs.quality import evaluate_mesh_convergence

def record(v):
    return {'samples':[dict(frequency_ghz=GHz,theta_inc_deg=a,theta_scat_deg=a,rcs_amp_real=z.real,rcs_amp_imag=z.imag,rcs_db=20*np.log10(abs(z))) for a,z in zip(ANG,v)]}

all_results={}
for fp in sorted((HERE/'confirmation').glob('*.npz')):
    raw=next((HERE/s/fp.with_suffix('.json').name for s in ('bracket','supplement') if (HERE/s/fp.with_suffix('.json').name).exists()))
    policy=json.loads(raw.read_text())['policy'];policy.pop('fine_factor')
    with np.load(fp) as arr:
        all_results[fp.stem]={}
        for p,d in [(1,2),(2,3),(1,3)]:
            all_results[fp.stem][f'{p}-{d}']={pol:evaluate_mesh_convergence(record(arr[f'p{p}_{pol}']),record(arr[f'p{d}_{pol}']),**policy) for pol in ('TE','TM')}
print(json.dumps(all_results,indent=2))
