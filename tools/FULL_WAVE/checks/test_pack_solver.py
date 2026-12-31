"""Limit work file truncation to the intended off-diagonal stage."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np

from fullwave import solve
from fullwave.disk import Files,Packed,Spool,Stored
from fullwave.hierarchy import Budget,Settings
from fullwave.solver import Options
from orchestration.checks.full_wave.bodies import box


class TestSolverPacking(TestCase):
    def test_validation(self):
        default = dict(algorithm='hierarchical',scratch_dir='.',pack_scratch=True)
        Options(**default).settings()
        for value in (dict(pack_scratch='true'),dict(algorithm='auto'),
                      dict(scratch_dir=None),dict(precision='double'),
                      dict(rank_tolerance=5.e-6)):
            with self.assertRaisesRegex(ValueError,'pack_scratch'):
                Options(**{**default,**value}).settings()

    def test_hard_cap(self):
        with TemporaryDirectory() as folder:
            files = Files(folder)
            try:
                a = np.ones((85,100),np.complex64)
                pool = Spool(files,a.nbytes+Packed.size(a))
                cfg = Settings(a.dtype,1.e-5,128,96,Budget(200_000),None,
                               spool=pool,retain_limit=a.nbytes,pack_scratch=True)
                diag = cfg.store(a,diagonal=True)
                self.assertIs(type(diag),Stored)
                piece = cfg.store(a)
                self.assertIs(type(piece),Packed)
                self.assertEqual(pool.room,0)
                ram = cfg.store(a)
                self.assertIs(type(ram),np.ndarray)
                self.assertEqual(cfg.budget.bytes,a.nbytes)
                with self.assertRaisesRegex(ValueError,'RAM allowance'):
                    cfg.store(a)
                diag.release()
                piece.release()
                self.assertEqual(pool.live,0)
                self.assertEqual(pool.pack_raw,a.nbytes)
            finally:
                files.close()

    def test_physical(self):
        mesh = box([-.13,-.2,-.025],[.13,.2,.025])
        sides = {'*':dict(minus='pec',plus='air',impedance=[100.,15.])}
        def run(options):
            return solve(mesh,[.6],[0.,16.,72.],[0.,-45.],blocks=sides,options=options,progress=None)
        settings = dict(minimum=160,threads=1,leaf_size=128,symmetry=False)
        dense = run(dict(settings,algorithm='dense',precision='double'))
        with TemporaryDirectory() as folder:
            for method in ('hierarchical','symmetric'):
                packed = run(dict(settings,scratch_dir=folder,algorithm=method,pack_scratch=True))
                io = packed.diagnostics[0]['hierarchy']['scratch_io']
                self.assertEqual(io['live_bytes'],0)
                self.assertGreater(io['pack_input_bytes'],io['pack_output_bytes'])
                self.assertLessEqual(io['pack_relative_error'],4.1e-7)
                self.assertEqual(list(Path(folder).iterdir()),[])
                np.testing.assert_allclose(packed.field,dense.field,atol=2.e-6)
