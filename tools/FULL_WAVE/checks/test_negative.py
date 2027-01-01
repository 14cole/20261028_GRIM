"""Finite loss in nonpositive real isotropic regions with direct frequency sampling."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np
from scipy.sparse import block_diag

from fullwave import solve,regions
from fullwave.assembly import Operator,fluxes
from fullwave.band_laws import inspect
from fullwave.materials import C0
from fullwave.topology import index
from orchestration.checks.full_wave.bodies import ball_mesh
from .equations import transmission
from .metrics import score
from .negative import MEDIA


BOUNDARY = {'*':dict(minus='body',plus='air')}


class Negative(TestCase):
    def test_poles(self):
        for p,pol in [('electric','TM'),('magnetic','TE'),('close','TM')]:
            v = MEDIA[p]
            mode, = regions.surface_modes([('air','body')],dict(air=(1.,1.),body=v))['planar_modes']
            q = v[int(pol=='TE')]
            beta = np.sqrt(q/(1.+q))
            self.assertEqual(mode['polarization'],pol)
            self.assertAlmostEqual(mode['index'],beta.real)
            self.assertAlmostEqual(mode['attenuation'],abs(beta.imag))
        with self.assertRaisesRegex(ValueError,'interface wave'):
            regions.surface_modes([('body','air')],dict(air=(1.,1.),body=MEDIA['slow']))

    def test_kernel(self):
        mesh = index(ball_mesh(.11,1))
        a,_ = fluxes(mesh)
        mapping = block_diag([a,a],format='csr')
        ids = np.arange(0,a.shape[1]*2,25)
        for name in ('double','electric','conductor'):
            e,m = MEDIA[name]
            op = Operator(mesh,mapping,15.,eps=e,mu=m,both=True)
            self.assertLess(op.par[2],0.)
            self.assertEqual(op.par[1]<0.,name=='double')
            native = op.submatrix(ids)
            op.par[11] = 0.
            np.testing.assert_allclose(native,op.submatrix(ids),atol=1.e-13,rtol=1.e-12)

    def test_scattered(self):
        k = .73*2.e9*np.pi/C0
        t = ball_mesh(.1,2)
        for name in ('electric','double'):
            e,m = MEDIA[name]
            truth = .1*transmission(np.array([k*.1]),e,m,'exact')[0][0]
            r = solve(t,[.73],[11.,32.,50.],[0.,23.],blocks=BOUNDARY,
                      materials=dict(body=dict(eps=e,mu=m)),progress=None,
                      options=dict(minimum=450,quality='survey',threads=1))
            self.assertLess(score(r.field[...,:2],truth)['worst_dB'],1.5)
            self.assertIn('sign_changing_media',r.diagnostics[0])
            self.assertTrue(any('nonpositive' in s for s in r.diagnostics[0]['alerts']))

    def test_table(self):
        with TemporaryDirectory() as root:
            path = Path(root)/'layer.csv'
            path.write_text('Frequency_GHz,Eps_Real,Eps_Imag,Mu_Real,Mu_Imag\n'
                            '0.6,1.2,-.14,1,0\n0.9,-2.4,-.38,1,0\n',encoding='utf8')
            freq = np.array([.61,.76,.89])
            mat = dict(body=dict(table=path.name))
            policy = inspect(freq,BOUNDARY,mat,root,None)
            self.assertFalse(policy.active)
            self.assertIn('direct frequencies',policy.reason)
            opts = dict(quality='survey',minimum=60,band_mesh=True,threads=1)
            plans = solve(ball_mesh(.1,1),freq,[1.],options=opts,progress=None,plan=True,
                          blocks=BOUNDARY,materials=mat,root=root)
            self.assertNotIn('sign_changing_media',plans[0])
            self.assertIn('sign_changing_media',plans[-1])
            opts['band_mesh'] = False
            result = solve(ball_mesh(.1,1),freq,[1.],options=opts,progress=None,
                           blocks=BOUNDARY,materials=mat,root=root)
            self.assertTrue(np.isfinite(result.field).all())
            self.assertIn('sign_changing_media',result.diagnostics[-1])
            path.write_text(path.read_text().replace(',-.14,',',0,').replace(',-.38,',',0,'))
            with self.assertRaisesRegex(ValueError,'needs measured loss'):
                solve(ball_mesh(.1,1),freq,[1.],options=opts,progress=None,plan=True,
                      blocks=BOUNDARY,materials=mat,root=root)

    def test_invalid(self):
        for value in (-1.3,0.,-1.+.03j):
            with self.assertRaisesRegex(ValueError,'loss|passive'):
                solve(ball_mesh(.1,1),[.73],[0.],blocks=BOUNDARY,
                      materials={'body':dict(eps=value)},plan=True,progress=None)
        with self.assertRaisesRegex(ValueError,'interface wave'):
            solve(ball_mesh(.1,1),[.73],[0.],blocks=BOUNDARY,
                  materials={'body':dict(eps=MEDIA['slow'][0])},plan=True,progress=None)
