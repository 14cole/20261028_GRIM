"""Long integration tests, executed explicitly and on Windows."""
import unittest

import numpy as np
from orchestration.checks.full_wave import bodies
from fullwave.topology import contacts, orient, prepare_pec
from fullwave.symmetry import detect, symmetric_mesh
from fullwave.files import read_surface_blocks
from .test_files import ROOT
from .reference import fields
from .long_material import MaterialSweeps  # included in this suite


class Long(unittest.TestCase):
    @unittest.skipUnless((ROOT/'GRIM_Backend').is_dir(), 'Needs the GRIM checkout')
    def test_prism_command(self):
        """Load a verified physical coating, including complex change data, with GRIM."""
        import json
        import os
        import subprocess
        import sys
        from pathlib import Path
        from tempfile import TemporaryDirectory
        sys.path[:0] = [str(ROOT),str(ROOT/'tools/GHOST')]
        from GRIM_Backend.datasets.grid import RcsGrid
        env = dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
        args = [sys.executable,'-m','fullwave','examples/prism.json']
        folder = ROOT/'tools'/'FULL_WAVE'
        plans = json.loads(subprocess.check_output(args+['--plan'],env=env,cwd=folder,text=True))
        self.assertEqual([r['prisms']['intervals'] for r in plans],[1,2])
        with TemporaryDirectory() as tmp:
            path = str(Path(tmp)/'layers.grim')
            subprocess.run(args+['-o',path],env=env,cwd=folder,check=True)
            grid = RcsGrid.load(path)
            self.assertEqual(grid._storage_domain,'raw_field')
            self.assertEqual(grid._complex.shape,(31,2,1,4))
            np.testing.assert_array_equal(grid.polarizations,['VV','HH','VH','HV'])
            with np.load(path,allow_pickle=False) as data:
                np.testing.assert_array_equal(grid._complex,data['rcs_complex'])
                np.testing.assert_allclose(grid.rcs_power,4*np.pi*abs(grid._complex)**2)

    @unittest.skipUnless((ROOT/'GRIM_Backend').is_dir(), 'Needs the GRIM checkout')
    def test_mesh_order(self):
        """Check geometric ties in the production mesh against the Linux archive."""
        import json
        from .mesh_trace import trace
        from pathlib import Path
        path = Path(__file__).resolve().parents[1]/'results/release_trace.jsonl'
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        for medium in ('pec','loaded'):
            stable = trace(medium,stable=True)
            stable['sequence'] = stable['sequence'][:3]+stable['sequence'][-1:]
            for row in rows:
                if row['medium']==medium and row['stable']:
                    self.assertEqual(row['dof'],stable['dof'])
                    self.assertEqual(row['sequence'],stable['sequence'])
            print('FULL_WAVE trace '+json.dumps(stable),flush=True)

    @unittest.skipUnless((ROOT/'GRIM_Backend').is_dir(), 'Needs the GRIM checkout')
    def test_cli_restart(self):
        """Interrupt verification, repair missing steps and reload the files through GRIM."""
        import json
        import os
        import subprocess
        import sys
        folder = ROOT/'tools'/'FULL_WAVE'
        command = [sys.executable,'-m','checks.restart','--small']
        env = dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
        lines = subprocess.check_output(command,cwd=folder,env=env,text=True).splitlines()
        self.assertEqual([json.loads(row)['code'] for row in lines],[0,130,0,0,0,2])
        for row in lines:
            print('FULL_WAVE restart '+row,flush=True)

    @unittest.skipUnless((ROOT/'GRIM_Backend').is_dir(), 'Needs the GRIM checkout')
    def test_release_grids(self):
        """Run a full 360-look sweep in its own process on each platform."""
        import json
        import os
        from pathlib import Path
        import subprocess
        import sys
        folder = Path(__file__).resolve().parents[1]
        env = dict(os.environ,OPENBLAS_NUM_THREADS='4',OMP_NUM_THREADS='4',MKL_NUM_THREADS='4')
        for medium in ('pec','loaded'):
            with self.subTest(medium=medium):
                cmd = [sys.executable,'-m','checks.release',medium]
                out = subprocess.check_output(cmd,cwd=folder,env=env,text=True)
                row = json.loads(out)
                self.assertEqual(row['medium'],medium)
                self.assertEqual(row['looks'],720)
                if medium=='loaded':
                    self.assertTrue(any('coarse ungraded crease' in msg for msg in row['alerts']))
                print('FULL_WAVE grid '+out.strip(),flush=True)

    def test_magnetic_shell_coarse_cells(self):
        # At order two the interactions of the fine conductor with
        # these coarse cells shifted both channels by more than 3 dB.
        from fullwave import solve
        from .sweeps import exact
        t = bodies.ball_mesh(.1,2)
        shape = np.concatenate([t,.6*t]),np.repeat([0,1],len(t)),('a','m')
        eps,mu = 1.65-.01j,1.19-.003j
        out = solve(shape,[.52],[12.],[24.],
                    blocks=dict(a=dict(minus='v',plus='air'),m=dict(minus='pec',plus='v')),
                    materials=dict(v=dict(eps=eps,mu=mu)),progress=None,
                    options=dict(volume_cells=6,minimum=650))
        info = out.diagnostics[0]
        self.assertEqual(info['conductor']['cut_cell_order'],3)
        truth = exact.sphere(.06,[(.1,eps,mu)],.52)
        self.assertLess(abs(20*np.log10(abs(out.field.reshape(4)[:2]/truth))).max(),1.)
        self.assertTrue(any('mean thickness' in s for s in info['alerts']))

    def test_dense_convergence(self):
        r, v, _ = bodies.looks_of(np.array([0., 31., 90.]), np.zeros(3))
        exact = bodies.ball_field(.1, .5)
        error = []
        for i in (0, 1, 2):
            t = bodies.ball_mesh(.1, i)
            f = fields(t, .5, r, v, order=6)
            error.append(np.max(abs(f/exact-1)))
        self.assertTrue(error[0]>error[1]>error[2])
        self.assertLess(error[-1], .014)

    @unittest.skipUnless((ROOT/'GRIM_Backend').is_dir(), 'Needs example mesh in checkout')
    def test_rocket_symmetry(self):
        t = read_surface_blocks(ROOT/'GRIM_Backend/assembly/example/rocket.stl')[0]
        m = prepare_pec(t*(.0254*100/60))
        s = detect(m)
        self.assertEqual(s.order, 8)
        from fullwave.alignment import align
        from fullwave import Options
        from scipy.spatial.transform import Rotation
        rot = Rotation.from_rotvec([.14,.82,-.32]).as_matrix()
        transformed,_ = align(t@rot.T+[1.,.32,.55],Options())
        self.assertEqual(detect(prepare_pec(transformed)).order,8)
        v = symmetric_mesh(m, s, .022)
        orient(v)
        self.assertFalse(len(contacts(v)))


    def test_power(self):
        from .balance import balance
        for name in ['sphere','can','sheet','resistive','loaded','reactive','hard',
                     'solid','loss','layer','joint','tensor','aperture','film','film_loss','step','step_loss',
                     'coupled','coupled_loss']:
            with self.subTest(name=name):
                result = (balance(name,minimum=240,ghz=.52,order=11,volume_cells=6)
                          if name.startswith('coupled') else balance(name))
                self.assertLess(result['violation'],.012)
                self.assertGreater(min(result['extinction_m2']),0.)
                if result['lossy']:
                    self.assertGreater(min(result['residual_fraction']),.01)

    def test_rigid(self):
        import io
        import contextlib
        from .rigid import transformed
        for name in ('pec','solid','sheet','opaque'):
            with self.subTest(name=name),contextlib.redirect_stdout(io.StringIO()):
                for row in transformed(name,300,.82):
                    self.assertLess(row['worst_dB'],.5)
                    self.assertLess(row['relative_complex_peak'],.015)
                    if row['transform']!='reciprocal':
                        self.assertEqual(row['dof'],row['original_dof'])
                        self.assertLess(row['relative_complex_peak'],1.e-10)


if __name__ == '__main__':
    unittest.main()
