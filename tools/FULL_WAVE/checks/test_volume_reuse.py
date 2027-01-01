"""Reuse of cut-cell work and resampling of dispersive or spatial properties."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from fullwave import solve,volume,volume_reuse
from .weak_boxes import problem


def job():
    args = problem('oblong',1.e-4,8)
    args['materials']['body']['eps'] = 1.8
    args.update(azimuths=[11.,53.],elevations=[-1.,0.],frequencies=[.15,.16,.17])
    return args


class Reuse(TestCase):
    def evaluate(self,args,mode,calls):
        with patch.object(volume,'_domain',wraps=volume._domain) as fn:
            out = solve(**args)
        self.assertEqual(fn.call_count,calls)
        with patch.object(volume_reuse,'MAX_BYTES',0):
            old = solve(**args)
        np.testing.assert_array_equal(out.field,old.field)
        for d,c in zip(out.diagnostics,old.diagnostics,strict=True):
            self.assertNotIn('volume_reuse',c)
            self.assertEqual(d['volume_reuse']['mode'],mode)
            self.assertEqual(d['estimated_bytes']-c['estimated_bytes'],d['volume_reuse']['reserved_bytes'])
            self.assertEqual(d['cell_fractions'],c['cell_fractions'])
            self.assertEqual(d['alerts'],c['alerts'])
            self.assertEqual(d['notes'],c['notes'])
            self.assertEqual(d['volume_resolution'],c['volume_resolution'])
        return out.diagnostics

    def test_constant_contrast(self):
        args = job()
        args['options']['volume_extrapolate'] = True
        plan = solve(**args,plan=True)
        self.assertTrue(all(d['volume_reuse']['mode']=='contrast' for d in plan))
        items = self.evaluate(args,'contrast',2)
        self.assertEqual([d['volume_reuse']['reused'] for d in items],[False,True,True])
        self.assertEqual([d['coarser']['volume_reuse']['reused'] for d in items],[False,True,True])
        items[0]['cell_fractions']['body']['occupied'] = -1
        self.assertGreater(items[1]['cell_fractions']['body']['occupied'],0)

    def test_callable_changes(self):
        args = job()
        sampled = set()
        def law(p,ghz):
            sampled.add(ghz)
            return 1.8+ghz+p[:,2]
        args['materials']['body']['eps'] = law
        d = self.evaluate(args,'geometry',1)
        self.assertEqual(sampled,set(args['frequencies']))
        self.assertTrue(d[-1]['volume_reuse']['reused'])
        self.assertNotEqual(d[0]['volume_resolution']['sampled_index'],
                            d[-1]['volume_resolution']['sampled_index'])

    def test_csv(self):
        with TemporaryDirectory() as root:
            table = Path(root)/'bulk.csv'
            table.write_text('f_GHz,eps_real,eps_imag,mu_real,mu_imag\n'
                             '.1,1.9,-.01,1.1,0\n.2,1.45,-.04,1.,0\n',encoding='ascii')
            args = job()
            args.update(root=root,materials={'body':dict(table=table.name)})
            self.evaluate(args,'geometry',1)

    def test_method_change(self):
        args = job()
        args['frequencies'] = [.03,.04,.21,.19,.05]
        d = self.evaluate(args,'contrast',3)
        self.assertEqual([v['volume_reuse']['reused'] for v in d],[False,True,False,True,False])
        self.assertTrue(any('changes across' in msg for msg in d[-1]['alerts']))

    def test_charge_reuse(self):
        args = job()
        args['frequencies'] = [.03,.04,.05]
        args['materials']['body']['eps'] = 1.0001
        d = self.evaluate(args,'contrast',1)
        s = d[1]['static_mean']
        self.assertTrue(s['applied'] and s['reused'])
        self.assertEqual(s['surface_seconds'],0.)
        self.assertEqual(s['grid_seconds'],0.)
        self.assertNotEqual(s['first_order_nulls'],d[0]['static_mean']['first_order_nulls'])

    def test_budget_and_cell_width(self):
        from fullwave.volume_reuse import Cells
        cells = Cells()
        shape = (17,21,21)
        def data(d):
            return dict(shape=shape,cell_m=d,estimated_bytes=100_000_000,
                        volume_resolution=dict(interface_normal='fraction_gradient'))
        item = data(.1)
        media = job()['materials']
        cells.plan(media,[item],100_000_001)
        self.assertNotIn('volume_reuse',item)
        for width in (.12,.12001):
            other = data(width)
            other.update(notes=[],alerts=[])
            cells.plan(media,[other],200_000_000)
            self.assertIsNone(cells.get(other,None))
            cells.put(other,True)
            self.assertTrue(cells.get(other,None))
        self.assertEqual(len(cells.entries),1)
        with self.assertRaises(InterruptedError):
            cells.get(other,lambda:True)
