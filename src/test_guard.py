import unittest
import json
import numpy as np
from pathlib import Path
from unittest.mock import patch
import guard as g
import spectrum as s
from test_spectrum import mesh
from ghost_backend.twod.assembly import kernels as k

class TestCoverage(unittest.TestCase):
    def test_acceptance(self):
        for m in (None,49,81,107):
            self.assertFalse(g.allows(np.linspace(179,181,999),m))
            self.assertFalse(g.allows(np.linspace(0,360,71),m))
            if m is None:continue
            self.assertTrue(g.allows(np.arange(0,360.,.5),m))
            self.assertFalse(g.allows(np.linspace(-730,0,500),m))
            self.assertFalse(g.allows(np.full(900,np.nan),m))
    def test_safety(self):
        rng=np.random.default_rng(34)
        a=np.arange(360.)
        x=rng.uniform(-1,1,size=(320,2))
        obj=mesh(160,2)
        for angles in [a,np.geomspace(.01,.1,361)]:
            plan=k.GridProjection(obj,16.,angles)
            args=(obj,x,16.,angles,'DLP',8,None,'grid',plan)
            r=g.guarded(*args)
            np.testing.assert_array_equal(r,(s.spectral if len(angles)==360 else k.farfield)(*args))
        with patch.object(s,'synth',side_effect=MemoryError):
            with self.assertRaises(MemoryError):
                g.guarded(obj,x,16.,a,'SLP',8,None,'grid',k.GridProjection(obj,16.,a))
    def test_study_schedules(self):
        for p in Path('raw').glob('*-dense.npz'):
            with np.load(p) as a:angles=a['obs']
            rec=json.loads(p.with_suffix('.json').read_text())
            for _,m,*_ in rec['trace']:self.assertTrue(g.allows(angles,m))
        for p in Path('timing').glob('*-spectral-1.json'):
            rec=json.loads(p.read_text())
            z=json.loads(Path('raw/'+rec['case']+'-points.json').read_text())['roots'][0]
            n=rec['obs']
            obs=np.r_[np.mod(z['obs']+np.arange(n-1)*360/(n-1),360.),z['obs']+.003]
            for _,m,*_ in rec['trace']:self.assertTrue(g.allows(obs,m))
if __name__=='__main__':unittest.main()
