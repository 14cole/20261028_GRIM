"""Material volumes and orientations after resolving CAD overlaps."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

from fullwave import Options,solve
from fullwave.regions import incidence_sign
from fullwave.solids import resolve
from fullwave.topology import signed_volume,contacts,index
from orchestration.checks.full_wave.bodies import box
from .test_regions import divided_box


LEFT = box([-.1,-.05,-.05],[.04,.05,.05])
RIGHT = box([0.,-.05,-.05],[.1,.05,.05])
HOLE = box([-.02,-.1,-.02],[.02,.1,.02])
ORDER = ('A','B')
MEDIA = dict(left=dict(eps=2.1),right=dict(eps=3.2,mu=1.1))


def assembly(pieces=(LEFT,RIGHT),interiors=('left','right')):
    names = tuple('ABCDEFG'[:len(pieces)])
    mesh = np.concatenate(pieces),np.repeat(np.arange(len(pieces)),list(map(len,pieces))),names
    return mesh,{k:dict(minus=m,plus='air') for k,m in zip(names,interiors)}


def cut(mesh,blocks,order=None):
    return resolve(*mesh,blocks,MEDIA,order or mesh[2],None,None)


def volumes(output):
    t,b,names,rules,info = output
    assert not len(contacts(index(t,b)))
    pairs = info.get('exposed_interfaces',info['interfaces'])
    result = {}
    for name in {k for pair in pairs for k in pair}-{'air'}:
        sign = np.array([incidence_sign(p,name) for p in pairs])[b]
        skin = np.concatenate([t[sign<0],t[sign>0,::-1]])
        result[name] = signed_volume(skin)
    return result


class Solids(unittest.TestCase):
    def test_order(self):
        shape,rules = assembly()
        for order,want in [(ORDER,[.001,.001]),(ORDER[::-1],[.0014,.0006])]:
            out = cut(shape,rules,order)
            v = volumes(out)
            np.testing.assert_allclose([v['left'],v['right']],want,rtol=1.e-12)
            np.testing.assert_allclose(list(out[-1]['volume_m3'].values()),want,rtol=1.e-12)
            self.assertTrue(out[-1]['junctions'])
            self.assertEqual(len(out[-1]['interfaces']),3)
        with self.assertRaisesRegex(ValueError,'same volume'):
            solve(shape,[.5],[0.],blocks=rules,materials=MEDIA,progress=None,plan=True)

    def test_hole_and_rotations(self):
        # A through-cut removes equal volumes from the two halves.
        (t,b,names),rules = assembly((LEFT,RIGHT,HOLE),('left','right','air'))
        rng = np.random.default_rng(74)
        for turn in [np.eye(3),Rotation.random(random_state=rng).as_matrix()]:
            xyz = t@turn+[.51,-.26,.03]
            ref = cut((xyz,b,names),rules)
            v = volumes(ref)
            self.assertEqual(set(v),{'left','right'})
            np.testing.assert_allclose(list(v.values()),.001-.02*.04*.1,atol=1.e-14)
            p = rng.permutation(len(t))
            mix = xyz[p].copy()
            mix[::2] = mix[::2,::-1]
            out = cut((mix,2-b[p],names[::-1]),rules,names)
            np.testing.assert_array_equal(out[0],ref[0])
            np.testing.assert_array_equal(out[1],ref[1])
            self.assertEqual(out[-1],ref[-1])

    def test_enclosed(self):
        cube = box([-.04]*3,[.04]*3)
        inner = .5*cube
        for layer in ['pec','right','air']:
            mesh,rules = assembly((cube,inner),('left',layer))
            v = volumes(cut(mesh,rules))
            self.assertAlmostEqual(v['left'],.08**3-.04**3)
            if layer!='air':
                self.assertAlmostEqual(v[layer],.04**3)
            buried = cut(mesh,rules,ORDER[::-1])
            self.assertEqual(len(buried[0]),12)
            self.assertAlmostEqual(volumes(buried)['left'],.08**3)
        # Two components in one named block, only one inside.
        mesh,rules = assembly((cube,np.r_[inner,inner+.16]))
        v = volumes(cut(mesh,rules))
        self.assertAlmostEqual(v['left'],.08**3-.04**3)
        self.assertAlmostEqual(v['right'],2*.04**3)

    def test_coincident(self):
        for layer in ['left','right','pec']:
            out = cut(*assembly((RIGHT,RIGHT),('left',layer)))
            self.assertEqual(len(out[0]),12)
            self.assertAlmostEqual(volumes(out)[layer],.001)
        shape,rules = assembly((LEFT,RIGHT),('left','left'))
        self.assertAlmostEqual(volumes(cut(shape,rules))['left'],.002)
        with self.assertRaisesRegex(ValueError,'no exposed'):
            cut(*assembly((RIGHT,RIGHT),('left','air')))

    def test_reject(self):
        mesh,blocks = assembly()
        for bad in [True,'AB',['A','A'],['*','B'],['A',3],[],['A']]:
            with self.assertRaisesRegex(ValueError,'solid_order'):
                Options(solid_order=bad).settings()
        for rules in [{},dict(blocks,A={'sheet':2.}),dict(blocks,A=dict(minus='pec',plus='air',impedance=10.)),
                      dict(blocks,B=dict(minus='bad',plus='air')),dict(blocks,A=dict(minus='left',plus='right'))]:
            with self.assertRaisesRegex(ValueError,'solid_order|Unknown'):
                cut(mesh,rules)
        with self.assertRaisesRegex(ValueError,'solid_order'):
            cut(mesh,blocks,['B','C'])
        with self.assertRaisesRegex(ValueError,'Open rim'):
            cut(*assembly((LEFT[:-1],RIGHT)))
        with self.assertRaisesRegex(ValueError,'point'):
            cut(*assembly((RIGHT,RIGHT+[.1,.1,.1])))
        with self.assertRaisesRegex(ValueError,'bordering|junction'):
            cut(*assembly((RIGHT,RIGHT+[.1,.1,0.])))
        count = 0
        def stop():
            nonlocal count
            count += 1
            return count==9
        with self.assertRaises(InterruptedError):
            resolve(*mesh,blocks,MEDIA,ORDER,None,stop)

    def test_surface_and_resume(self):
        mesh,blocks = assembly()
        args = dict(mesh=mesh,frequencies=[.42],azimuths=[12.,67.],elevations=[13.],
                    blocks=blocks,materials=MEDIA,progress=None)
        options = dict(solid_order=list(ORDER),minimum=100,threads=1)
        plan = solve(**args,options=options,plan=True)
        with TemporaryDirectory() as base:
            runs = Path(base)/'runs'
            a = solve(**args,options=options,resume_dir=runs)
            b = solve(**args,options=options,resume_dir=runs)
            c = solve(**args,options=dict(options,solid_order=ORDER[::-1]),resume_dir=runs)
        self.assertEqual(plan[0]['solid_partition'],a.diagnostics[0]['solid_partition'])
        self.assertEqual(b.diagnostics[0]['solid_partition'],a.diagnostics[0]['solid_partition'])
        np.testing.assert_array_equal(a.field,b.field)
        self.assertGreater(abs(a.field-c.field).max(),1.e-5)

    def test_shield(self):
        args = dict(frequencies=[.43],azimuths=[-13.,22.],elevations=[18.],progress=None)
        options = dict(minimum=150,threads=1)
        ref = solve(LEFT,options=options,**args)
        for pieces,interiors in [
                ((LEFT,.4*HOLE),('pec','left')),
                ((LEFT,.45*HOLE,.2*HOLE),('pec','air','left')),
                # A dielectric intersects the sealed air cavity from inside
                # the metal. Its exposed portion is still behind a shield.
                ((LEFT,.45*HOLE,.2*RIGHT),('pec','air','left'))]:
            mesh,rules = assembly(pieces,interiors)
            out = cut(mesh,rules)
            self.assertEqual(len(out[0]),12)
            self.assertGreaterEqual(out[-1]['shielded_patches'],1)
            self.assertGreater(out[-1]['volume_m3']['left'],0.)
            materials = dict(left=dict(eps={'diagonal':[2.,2.1,2.3]}))
            a = solve(mesh,blocks=rules,materials=materials,
                      options=dict(options,solid_order=mesh[-1],volume_cells=8),**args)
            self.assertEqual(a.diagnostics[0]['solid_partition']['unused_materials'],['left'])
            np.testing.assert_allclose(a.field,ref.field,atol=1.e-12)

    def test_open_bore(self):
        out = cut(*assembly((LEFT,HOLE),('pec','air')))
        self.assertNotIn('shielded_faces',out[-1])
        self.assertEqual(out[-1]['exposed_interfaces'],[['pec','air']])
        np.testing.assert_allclose(volumes(out)['pec'],.00124)
        # A separate material component can live in an open channel.
        out = cut(*assembly((LEFT,HOLE,.2*HOLE),('pec','air','left')))
        self.assertNotIn('shielded_faces',out[-1])
        self.assertIn(['left','air'],out[-1]['exposed_interfaces'])

    def test_volume(self):
        mesh,blocks = assembly()
        media = dict(MEDIA,right=dict(eps={'diagonal':[2.3,2.7,2.5]}))
        args = dict(frequencies=[.53],azimuths=[7.,41.],elevations=[9.],materials=media,progress=None)
        opts = dict(threads=1,volume_cells=8)
        a = solve(mesh,blocks=blocks,options=dict(opts,solid_order=ORDER),**args)
        t,b,spec = divided_box()
        names = ('left','right','seam')
        ref = solve((t,b,names),blocks=dict(zip(names,spec)),options=opts,**args)
        self.assertEqual(a.diagnostics[0]['solid_partition']['order'],list(ORDER))
        np.testing.assert_allclose(a.field,ref.field,atol=1.e-10)
