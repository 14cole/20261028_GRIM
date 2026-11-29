"""Independent cross-folder field and conservation checks from the unpacked evidence."""
from pathlib import Path
import json
import numpy as np

root=Path(__file__).resolve().parent
pols=('TE','TM')

def peak_error(a,b):
    assert a.shape==b.shape and np.isfinite(a).all() and np.isfinite(b).all()
    return float(np.max(abs(a-b))/np.max(abs(b)))

def read_json(path):
    return json.loads(path.read_text())

references={'regular32':'regular32_s16','asymmetric':'asymmetric_s128','near_gap':'near_gap_s128'}
ordinary=0
for p in sorted((root/'adaptive/results').glob('*/record.json')):
    row=read_json(p)
    if not row['accepted'] or row['angle_count']!=180:
        continue
    ix=len(row['levels'])-1
    with np.load(p.parent/'fields.npz') as got, np.load(root/'reference'/(references[row['fixture']]+'.npz')) as ref:
        assert np.array_equal(got['angles_deg'],ref['angles_deg'])
        for pol in pols:
            assert peak_error(got[f'{ix}_{pol}'],ref[pol]) < row['target']
            ordinary+=1
assert ordinary>=12

exports=0
for p in sorted((root/'shipping/results').glob('*.grim')):
    with np.load(p) as stored, np.load(p.with_suffix('.npz')) as backup:
        for i, label in enumerate(stored['polarizations']):
            pol={'VV':'TE','HH':'TM'}[str(label)]
            assert np.array_equal(stored['rcs_complex'][:,0,0,i],backup[pol])
            assert np.array_equal(stored['azimuths'],backup['angles_deg'])
        exports+=1
assert exports==30
checks=0
for p in sorted((root/'physics/results').glob('*.npz')):
    row=read_json(p.with_suffix('.json'))
    with np.load(p) as data:
        for pol in pols:
            full=data[f'{pol}_full']
            exact_loss=data[f'{pol}_forward'].imag-np.mean(abs(full)**2,axis=0)/4
            np.testing.assert_allclose(exact_loss,data[f'{pol}_loss_far'],rtol=1e-12,atol=1e-12)
            assert np.all(exact_loss>0) and np.all(data[f'{pol}_loss_trace']>0)
            assert np.isclose(np.max(abs(exact_loss-data[f'{pol}_loss_trace'])),row[pol]['energy_abs'],rtol=1e-6,atol=1e-12)
            assert np.isclose(np.max(abs(data[f'{pol}_shell_green'])),row[pol]['shell_identity_abs'])
            checks+=1
assert checks==14
print(f'Verified {ordinary} selected channel outputs, {exports} public result files, and {checks} conservation and shell-identity cases.')
