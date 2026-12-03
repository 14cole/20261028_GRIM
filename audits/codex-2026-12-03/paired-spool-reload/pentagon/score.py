"""Compare the two fresh candidate channels against the two published same-mesh archived solves."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np

p=argparse.ArgumentParser()
p.add_argument('candidate', type=Path)
p.add_argument('references', type=Path)
args=p.parse_args()

expected={'d3000_dense':'3199fe0dc788c48736fe4741ef27ee719177e03d483aaf5e308f52ced797d06a',
          'd3000_c_b9':'d0e6cb4f2b5cde2ef0b1945e5e5e072b3440fabe2eef86a853b6a640365c172a'}
scores={}
with np.load(args.candidate) as trial:
    assert np.array_equal(trial['angles'],np.arange(0,360,2))
    for name,digest in expected.items():
        path=args.references/(name+'.npz')
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
        desc=json.loads(path.with_suffix('.json').read_text())
        assert desc['outcome']=='published' and desc['panel_count']==2999 and desc['quality_gate']['passed']
        settings=desc['options']
        assert settings['factorization']==('dense' if name=='d3000_dense' else 'compressed')
        assert settings['basis_order']==1 and settings['mesh_strategy']=='global' and not settings['mesh_grading']
        argv=desc['argv']
        assert argv[argv.index('--geo')+1].endswith('diel3000.geo')
        assert float(argv[argv.index('--freq')+1])==3.
        assert float(argv[argv.index('--budget')+1])==9.
        with np.load(path) as reference:
            scores[name]={}
            for channel in ('TE','TM'):
                a=trial[channel]
                b=reference[channel]
                assert a.shape==b.shape==(180,) and a.dtype==b.dtype==np.complex128
                assert np.isfinite(a).all() and np.isfinite(b).all()
                errors=np.abs(a-b)
                worst=int(errors.argmax())
                scores[name][channel]={'samples':len(errors),'normalized_max':float(errors[worst]/np.max(np.abs(b))),
                                      'absolute_max':float(errors[worst]),'angle_of_max_deg':int(trial['angles'][worst]),
                                      'byte_identical':a.tobytes()==b.tobytes()}
print(json.dumps(scores,indent=2))
