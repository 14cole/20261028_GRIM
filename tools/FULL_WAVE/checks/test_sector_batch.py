"""Grouped projected waves against dense currents, including weight and lift parity."""
from unittest import TestCase,main
from contextlib import nullcontext

import numpy as np
from scipy.sparse import csr_matrix

from fullwave.direct import Stats,contract
from fullwave.symmetry import Sector
from .test_defect import problem,active,data
from fullwave.projection import sector,size,project


def input_set(h,A,rng,looks,count):
    n = len(A)
    mult = rng.integers(1,5,n)
    which = np.repeat(np.arange(n),mult)
    full = len(which)*count
    lifts = []
    for i in range(count):
        rows = np.arange(len(which))+i*len(which)
        lifts.append(csr_matrix((rng.choice([-1.,1.],len(which)),(rows,which)),shape=(full,n)))
    q = Sector(np.arange(n),tuple(lifts),mult)
    h.weight = mult[h.order]
    # Only a few independent directions. The second lift has one
    # exactly absent polarization. The last look lies in no sector.
    b = data(rng,(full,6))@data(rng,(6,2*looks))
    if count>1:
        b[len(which):,1::2] = 0.
    b[:,-2:] = 0.
    gold = np.zeros((looks,2,2),complex)
    currents = []
    for p in lifts:
        u = p.T@b
        x = np.empty_like(u)
        x[h.order] = np.linalg.solve(A,u[h.order])
        gold += contract(u,x)
        currents.append(x)
    return q,b,gold,currents


class Projected(TestCase):
    def test_fields_and_monitors(self):
        for lifts,coarse in [(1,None),(2,None),(2,.03)]:
            with self.subTest(lifts=lifts,coarse=coarse),problem(True,True,True) as (h,A,rng):
                n = len(h)
                q,b,expected,currents = input_set(h,A,rng,71,lifts)
                seen = [np.zeros_like(row) for row in currents]
                def observe(sl):
                    def record(p,x):
                        i, = [i for i,d in enumerate(q.lifts) if d is p]
                        seen[i][:,2*sl.start:2*sl.stop] += x
                    return record
                fetched = []
                def waves(sl):
                    v = np.asfortranarray(b[:,2*sl.start:2*sl.stop])
                    fetched.extend(range(sl.start,sl.stop))
                    return v,v
                with active(coarse) if coarse else nullcontext():
                    stats = Stats()
                    f = h.factor(stats,None)
                    guard = h.cfg.budget
                    guard.enter('substitution',guard.limit)
                    result = np.zeros_like(expected)
                    info = sector(h,f,q,7,waves,len(b),n,result,1,None,True,stats,observe,42)
                    self.assertEqual(info['groups'],2)
                    self.assertLess(info['uses'],info['incident'])
                    self.assertEqual(fetched,list(range(len(result))))
                    np.testing.assert_allclose(result,expected,rtol=1.e-4,atol=.04)
                    self.assertLess(np.max(abs(result-expected))/np.max(abs(expected)),1.e-5)
                    for x,ref in zip(seen,currents):
                        self.assertLess(np.linalg.norm(x-ref)/np.linalg.norm(ref),1.e-5)
                    guard.finish_factor(f)
                    self.assertEqual(guard.bytes,0)
                    self.assertEqual(h.cfg.spool.live,0)

    def test_streamed_grid(self):
        from functools import partial
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from orchestration.checks.full_wave.bodies import box
        from fullwave import solver
        from .sector_trial import trial

        with TemporaryDirectory() as temp:
            t = box([0.]*3,[.12,.097,.084])+[.4,-.21,7.]
            opt = dict(quality='survey',algorithm='symmetric',minimum=120,
                       threads=1,scratch_dir=temp,pack_scratch=True,cache_waves=True,
                       angular_interpolation=False)
            kw = dict(mesh=t,azimuths=np.arange(24)*5.,elevations=[0.,31.],frequencies=[.82],
                      blocks={'*':dict(minus='pec',plus='air',impedance=[100,15])},
                      options=opt,progress=None)
            ref = solver.solve(**kw)
            log = []
            runner = partial(trial,group_log=log,maximum=19,panels=3,merge=True)
            with patch.object(solver,'solve_blocks',runner),active(.03):
                actual = solver.solve(**kw)
            self.assertTrue(all(r['groups']<r['panels'] for r in log))
            self.assertGreater(len(log),1)
            np.testing.assert_allclose(actual.field,ref.field,atol=1.e-7)
            for key in ['max_field','rms_field']:
                np.testing.assert_allclose(actual.diagnostics[0]['interior'][key],
                                           ref.diagnostics[0]['interior'][key],rtol=1.e-5)
            self.assertEqual(list(Path(temp).iterdir()),[])

    def test_public_controls(self):
        from fullwave import Options,solve

        base = dict(algorithm='symmetric',scratch_dir='.',projection_looks=144,defer_merges=True)
        Options(**base).settings()
        for bad in (dict(projection_looks=-1),dict(projection_looks=True),
                    dict(projection_looks=3.2),dict(algorithm='axial'),dict(chief_points=2),
                    dict(scratch_dir=None),dict(defer_merges='false')):
            with self.subTest(options=bad),self.assertRaisesRegex(ValueError,'projection_looks|defer_merges'):
                Options(**{**base,**bad}).settings()
        with self.assertRaisesRegex(ValueError,'defer_merges'):
            Options(algorithm='hierarchical',scratch_dir='.',defer_merges=True).settings()
        with self.assertRaisesRegex(ValueError,'monostatic'):
            solve(None,[1.],[0.],options=base,transmitter=(3,4),progress=None)
        with self.assertRaisesRegex(ValueError,'surface'):
            solve(None,[1.],[0.],options=dict(base,volume_cells=15),progress=None)

    def test_public_groups(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from orchestration.checks.full_wave.bodies import box
        from fullwave import solve

        t = box([-.052,-.043,-.026],[.052,.043,.026])
        args = dict(mesh=t,azimuths=np.arange(109)*1.51,elevations=[13.,36.],
                    frequencies=[.85],progress=None,
                    blocks={'*':dict(minus='pec',plus='air',impedance=[100.,15.])})
        with TemporaryDirectory() as folder:
            cfg = dict(quality='survey',minimum=107,threads=1,scratch_dir=folder,
                       algorithm='symmetric',angular_interpolation=False,cache_waves=True,
                       leaf_size=128,pack_scratch=True,compress_rhs=True)
            control = solve(**args,options=cfg)
            self.assertNotIn('projection_groups',control.diagnostics[0]['hierarchy'])
            for sym,coarse in [(False,None),(True,.03)]:
                with self.subTest(sym=sym,coarse=coarse):
                    opts = dict(cfg,projection_looks=192,defer_merges=True,
                                symmetry=sym,factor_tolerance=coarse,
                                correction_cache_gb=.07 if coarse else None)
                    if not sym:
                        ref = solve(**args,options=dict(cfg,symmetry=sym))
                    else:
                        ref = control
                    expected = solve(**args,options=opts,plan=True)[0]['hierarchy']
                    self.assertTrue(expected['defer_merges'])
                    self.assertIn('projection_allowance',expected)
                    actual = solve(**args,options=opts)
                    diag = actual.diagnostics[0]
                    h = diag['hierarchy']
                    self.assertNotIn('early_merge',h['axial'])
                    if coarse:
                        records = h['current_correction']['operator_cache']
                        self.assertGreater(sum(v['decoded_bytes'] for v in records),0)
                        self.assertLessEqual(max(v['decoded_bytes'] for v in records),70000000)
                        actual.save(Path(folder)/'test.grim')
                        (Path(folder)/'test.grim').unlink()
                    log = h['projection_groups']
                    self.assertEqual(len(log),len(diag['sizes']))
                    self.assertTrue(all(g['groups']<g['panels'] for g in log))
                    self.assertEqual(diag['columns'],sum(g['uses'] for g in log))
                    self.assertEqual(diag['nonzero_columns'],sum(g['incident'] for g in log))
                    self.assertLess(abs(actual.field-ref.field).max()/abs(ref.field).max(),2.e-5)
                    for key in ('max_field','rms_field'):
                        np.testing.assert_allclose(diag['interior'][key],ref.diagnostics[0]['interior'][key],
                                                   rtol=1.e-4,atol=3.e-6)
                    self.assertEqual(list(Path(folder).iterdir()),[])

    def test_budgets_and_cancellation(self):
        with problem() as (h,A,rng):
            q,b,_,_ = input_set(h,A,rng,47,2)
            f = h.factor(Stats(),None)
            guard = h.cfg.budget
            self.assertEqual(size(h,f,q,6,47,48,len(b),len(h))[0],47)
            guard.limit = guard.bytes
            self.assertEqual(size(h,f,q,6,47,48,len(b),len(h)),(6,0))
            with self.assertRaisesRegex(ValueError,'identical'):
                project(h,q,0,3,6,lambda sl:(b,b.copy()),1,None)
            with self.assertRaises(InterruptedError):
                project(h,q,0,3,6,lambda sl:(b,b),1,lambda:True)
            guard.finish_factor(f)


if __name__=='__main__':
    main()
