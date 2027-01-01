"""Verify labeled rotation tests, phase, projected fields and sensitivity flags."""
from dataclasses import replace
from unittest import TestCase

import numpy as np

from fullwave import axis_cycle as cycle,solve
from fullwave.files import frame
from fullwave.materials import C0
from fullwave.topology import index
from orchestration.checks.full_wave.bodies import ball_mesh

from .loaded_loops import truth,R,CENTER
from .tensor_cases import compare,directions


def run(ka=2.e-6,**kw):
    az,el,tx = directions(False)
    z = 85.+15j
    out = solve(ball_mesh(R,3)+CENTER,[ka*C0/(R*2.e9*np.pi)],az,el,
                transmitter=tx,blocks={'*':dict(sheet=z)},progress=None,
                options=dict(threads=1,minimum=300,**kw))
    return out,compare(out.field.reshape(-1,4),truth(ka,z),False)


class AxisCycle(TestCase):
    def test_triangle_mapping(self):
        mesh = index(ball_mesh(.15,1)+CENTER)
        self.assertTrue(cycle.invariant(mesh,CENTER,None))
        t = mesh.triangles-CENTER
        labels = (t.mean(1).sum(1)>.03).astype(int)
        self.assertTrue(cycle.invariant(replace(mesh,block=labels),CENTER,None))
        labels[4] = 1-labels[4]
        marked = replace(mesh,block=labels)
        self.assertFalse(cycle.invariant(marked,CENTER,None))
        self.assertIsNone(cycle.lost(marked,mesh,None))
        np.testing.assert_allclose(cycle.lost(mesh,marked,None),CENTER)
        self.assertIsNone(cycle.lost(mesh,mesh,None))
        near = mesh.points.copy()
        near[7] += 1.e-10
        self.assertFalse(cycle.invariant(replace(mesh,points=near),CENTER,None))
        # Same point cloud but a single broken edge.
        faces = mesh.faces.copy()
        faces[0] = faces[1]
        self.assertFalse(cycle.invariant(replace(mesh,faces=faces),CENTER,None))
        with self.assertRaises(InterruptedError):
            cycle.invariant(mesh,CENTER,lambda:True)

    def test_interface_winding(self):
        mesh = index(ball_mesh(.15,1)+CENTER)
        faces = mesh.faces.copy()
        faces[0] = np.roll(faces[0],1)
        self.assertTrue(cycle.invariant(replace(mesh,faces=faces),CENTER,None,oriented=True))
        faces[0] = faces[0,::-1]
        other = replace(mesh,faces=faces)
        self.assertTrue(cycle.invariant(other,CENTER,None))
        self.assertFalse(cycle.invariant(other,CENTER,None,oriented=True))
        self.assertIsNone(cycle.lost(other,mesh,None,oriented=True))

    def test_subtracted_transmission(self):
        a,e = 27.,-37.
        d,pol = frame([a],[e])
        dr = cycle.turn(d,1)[0]
        b,c = np.rad2deg(np.arctan2(dr[1],dr[0])),np.rad2deg(np.arcsin(dr[2]))
        _,basis = frame([b],[c])
        rotation = cycle.turn(pol,1)[0]@basis[0].T
        ghz = .019
        out = solve(ball_mesh(R,3)+CENTER,[ghz],[a,b],[e,c],
                    blocks={'*':dict(minus='body',plus='air')},
                    materials={'body':dict(eps=1.001-.0001j)},progress=None,
                    options=dict(threads=1,algorithm='loop_tree',minimum=180,
                                 align=False,power_check='passive'))
        meta = out.diagnostics[0]
        # Four directions, two incident fields, three frames, then
        # the same set for the transparent comparison.
        self.assertEqual(meta['columns'],48)
        np.testing.assert_allclose(meta['axis_cycle']['working_center_m'],CENTER)
        self.assertEqual(meta['air_reference']['reference_columns'],24)
        first,last = [out.field[i,i,0,[0,2,3,1]].reshape(2,2) for i in (0,1)]
        phase = np.exp(4j*np.pi*1.e9*ghz/C0*((d[0]-dr)@CENTER))
        np.testing.assert_allclose(first,phase*(rotation@last@rotation.T),
                                   atol=abs(first).max()*2.e-9,rtol=1.e-9)
        self.assertLess(meta['dipole_check']['relative_change'],.01)

    def test_scattering(self):
        out,s = run(power_check='passive')
        d = out.diagnostics[0]
        a = d['axis_cycle']
        self.assertEqual(a['frames'],3)
        self.assertGreaterEqual(a['weak_changed'],14)
        self.assertEqual(d['columns'],6)
        self.assertLess(s['worst_dB'],.5)
        self.assertLess(s['weak_worst_dB'],.5)
        self.assertLess(d['power_check']['relative_sheet_mismatch'],1.e-4)
        self.assertLess(d['dipole_check']['relative_change'],1.e-4)
        self.assertTrue(any('rotations' in m for m in d['alerts']))

    def test_automatic(self):
        def plan(**opts):
            return solve(ball_mesh(R,3)+CENTER,[.01],[11.,12.,17.],progress=None,
                         blocks={'*':dict(sheet=2.e6)},options=dict(threads=1,minimum=300,**opts),
                         plan=True)[0]
        automatic = plan()
        self.assertEqual(automatic['algorithm'],'loop_tree')
        self.assertEqual(automatic['axis_cycle']['frames'],3)
        for arg in [dict(algorithm='dense'),dict(precision='mixed'),dict(symmetry=False)]:
            with self.subTest(arg=arg):
                d = plan(**arg)
                self.assertNotIn('axis_cycle',d)
                self.assertNotEqual(d['algorithm'],'loop_tree')

    def test_translated_mono(self):
        # A monostatic frame rotated about an off-origin target must
        # give the same dyadic after basis change and removal of phase.
        a,e = 27.,-37.
        d,pol = frame([a],[e])
        dr = cycle.turn(d,1)[0]
        b,c = np.rad2deg(np.arctan2(dr[1],dr[0])),np.rad2deg(np.arcsin(dr[2]))
        _,basis = frame([b],[c])
        rotation = cycle.turn(pol,1)[0]@basis[0].T
        ghz = .019
        out = solve(ball_mesh(R,3)+CENTER,[ghz],[a,b],[e,c],
                    blocks={'*':dict(sheet=370.)},progress=None,
                    options=dict(threads=1,minimum=300,align=False,power_check='passive'))
        meta = out.diagnostics[0]
        self.assertEqual(meta['columns'],24)
        np.testing.assert_allclose(meta['axis_cycle']['working_center_m'],CENTER)
        first,last = [out.field[i,i,0,[0,2,3,1]].reshape(2,2) for i in (0,1)]
        phase = np.exp(4j*np.pi*1.e9*ghz/C0*((d[0]-dr)@CENTER))
        np.testing.assert_allclose(first,phase*(rotation@last@rotation.T),
                                   atol=abs(first).max()*1.e-9,rtol=1.e-9)
        self.assertLess(meta['power_check']['relative_sheet_mismatch'],.01)
