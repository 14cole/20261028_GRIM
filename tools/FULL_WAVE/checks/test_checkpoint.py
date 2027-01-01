"""Interrupt a real CLI run and check identity and invalidation of frequency checkpoints."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from fullwave import solve
from fullwave.__main__ import main
from fullwave.checkpoint import Checkpoints
from orchestration.checks.full_wave.bodies import box, write_stl


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.cache = self.folder/'completed'
        self.mesh = self.folder/'body.stl'
        write_stl(self.mesh,box([-.025]*3,[.025]*3))
        self.opts = dict(quality='survey',minimum=32,threads=1)
        self.args = dict(mesh=self.mesh, frequencies=[.45,.55], azimuths=[12.,22.,70.],
                         elevations=[0.,31.], options=self.opts, progress=None)

    def test_cli_interrupted_then_verified_fields_and_previous_output(self):
        job = self.folder/'job.json'
        spec = dict(self.args,mesh=self.mesh.name,units='m')
        del spec['progress']
        job.write_text(json.dumps(spec))
        output = job.with_suffix('.grim')
        output.write_bytes(b'previous')
        stop = self.folder/'stop'
        argv = [str(job),'--verify','--resume',str(self.cache),'--stop-file',str(stop)]
        messages = io.StringIO()
        save = Checkpoints.save
        def single(checkpoints, *args):
            save(checkpoints,*args)
            stop.touch()
        with contextlib.redirect_stderr(messages), contextlib.redirect_stdout(messages):
            self.assertEqual(main(argv+['--plan']),0)
            self.assertFalse(self.cache.exists())
            with patch.object(Checkpoints,'save',single):
                self.assertEqual(main(argv),130,messages.getvalue())
            self.assertEqual(output.read_bytes(),b'previous')
            self.assertEqual(len(list(self.cache.glob('*.grim'))),1)
            stop.unlink()
            self.assertEqual(main(argv),0,messages.getvalue())
        self.assertIn('Reusing completed frequency',messages.getvalue())
        self.assertEqual(len(list(self.cache.iterdir())),2)
        direct = solve(**dict(self.args,options=dict(self.opts,verify=True)))
        with np.load(output,allow_pickle=False) as data:
            for name, value in [('rcs_complex',direct.field), ('full_wave_change_db',direct.change_db),
                                ('full_wave_change_complex',direct.change_field)]:
                np.testing.assert_array_equal(data[name],value)
            d = json.loads(str(data['full_wave_diagnostics_json']))
            self.assertTrue(d[0]['resumed'])
            self.assertNotIn('resumed',d[1])

    def test_integrity_and_input_changes(self):
        args = dict(self.args,frequencies=[.8],resume_dir=self.cache)
        solve(**args)
        path, = self.cache.glob('*.grim')
        with patch('fullwave.solver._run',side_effect=AssertionError('Unexpected assembly')):
            self.assertTrue(solve(**args).diagnostics[0]['resumed'])
        with np.load(path,allow_pickle=False) as data:
            payload = dict(data)
        payload['rcs_complex'] *= -1.
        with path.open('wb') as stream:
            np.savez(stream,**payload)
        with self.assertRaisesRegex(ValueError,'Invalid checkpoint'):
            solve(**args)
        path.write_bytes(b'not a zip archive')
        with self.assertRaisesRegex(ValueError,'Invalid checkpoint'):
            solve(**args)
        for changes in (dict(azimuths=[12.,22.,71.]),dict(frequencies=[.81]),
                        dict(options=dict(self.opts,share=.036)),dict(transmitter=[20.,40.])):
            self.assertNotIn('resumed',solve(**dict(args,**changes)).diagnostics[0])
        write_stl(self.mesh,box([-.029]*3,[.025]*3))
        self.assertNotIn('resumed',solve(**args).diagnostics[0])

    def test_material_inputs(self):
        path = self.folder/'wall.csv'
        def write(re):
            path.write_text(f'f_ghz,resistance_ohm,reactance_ohm\n.4,{re},0\n1,{re},0\n')
        args = dict(self.args,root=self.folder,blocks={'*':dict(minus='pec',plus='air',impedance=path.name)},
                    resume_dir=self.cache,frequencies=[.5])
        write(105)
        first = solve(**args)
        self.assertTrue(solve(**args).diagnostics[0]['resumed'])
        write(119)
        changed = solve(**args)
        self.assertNotIn('resumed',changed.diagnostics[0])
        self.assertGreater(abs(first.field-changed.field).max(),1e-8)
        with self.assertRaisesRegex(ValueError,'changed during'):
            solve(**dict(args,frequencies=[.52],progress=lambda _:write(1200)))

    def test_volume_bistatic(self):
        args = dict(self.args, blocks={'*':dict(minus='bulk',plus='air')},
                    materials={'bulk':dict(eps=1.65-.02j)}, transmitter=(15.,-24.),
                    resume_dir=self.cache, frequencies=[.55],
                    options=dict(self.opts,volume_cells=6,verify=True))
        original = solve(**args)
        with patch('fullwave.volume._grid',side_effect=AssertionError('Unexpected volume assembly')):
            restored = solve(**args)
        self.assertTrue(restored.diagnostics[0]['resumed'])
        for name in ('field','change_field','change_db'):
            np.testing.assert_array_equal(getattr(original,name),getattr(restored,name))

    def test_grid_contents_and_frequency_order(self):
        path = self.folder/'medium.npz'
        medium = dict(materials={'bulk':dict(eps={'grid':path.name})},
                      blocks={'*':dict(minus='bulk',plus='air')})
        args = dict(self.args,**medium,root=self.folder,transmitter=(12.,21.),
                    resume_dir=self.cache,options=dict(self.opts,volume_cells=6))
        coords = np.array([-.05,.05])
        def fill(x):
            np.savez(path,x_m=coords,y_m=coords,z_m=coords,eps=np.full((2,2,2),x))
        fill(1.4)
        solve(**args)
        self.assertTrue(all(d.get('resumed') for d in solve(**args).diagnostics))
        reordered = solve(**dict(args,frequencies=args['frequencies'][::-1]))
        self.assertFalse(any(d.get('resumed') for d in reordered.diagnostics))
        fill(1.5)
        self.assertFalse(any(d.get('resumed') for d in solve(**args).diagnostics))

    def test_input_snapshot_across_callbacks(self):
        # A progress handler can edit the job being prepared for the next sweep.
        # The current one must keep its original laws, axes and block assignments.
        surface = box([-.025]*3,[.025]*3)
        labels = np.zeros(len(surface),int)
        spec = dict(impedance=[65.,5.],minus='pec',plus='air')
        args = dict(self.args,mesh=(surface,labels,['m','empty']),
                    blocks={'*':spec},frequencies=np.array([.49,.53]),
                    azimuths=np.array([12.,24.,35.]),resume_dir=self.cache)
        def edit_next(_):
            spec['impedance'][1] = 90.
            args['azimuths'][2] = 11.
            labels[:] = 1
        direct = solve(**dict(args,resume_dir=None))
        first = solve(**dict(args,progress=edit_next))
        np.testing.assert_array_equal(first.azimuths,[12.,24.,35.])
        np.testing.assert_array_equal(first.field,direct.field)
        spec['impedance'][1] = 5.
        args['azimuths'][2] = 35.
        labels[:] = 0
        again = solve(**args)
        self.assertTrue(all(d['resumed'] for d in again.diagnostics))
        np.testing.assert_array_equal(again.field,first.field)

    def test_material_cache_separates_types(self):
        # A malformed array input must not hit the checkpoint of a valid pair.
        args = dict(self.args,resume_dir=self.cache)
        def config(v):
            return {'*':dict(impedance=dict(axis='x',at_m=v,values=[30.,90.]),
                             minus='pec',plus='air')}
        solve(**args,blocks=config([-.1,.1]))
        with self.assertRaises((ValueError,TypeError)):
            solve(**args,blocks=config(-.1+.1j))

    def test_air_and_unsupported(self):
        args = dict(self.args,resume_dir=self.cache)
        air = {'*':dict(minus='air',plus='air')}
        solve(**args,blocks=air)
        self.assertTrue(all(r['resumed'] for r in solve(**args,blocks=air).diagnostics))
        with self.assertRaisesRegex(ValueError,'frequency_tolerance'):
            solve(**dict(args,options=dict(self.opts,frequency_tolerance=.001)))
        with self.assertRaisesRegex(ValueError,'callables'):
            solve(**args,blocks=air,materials={'m':dict(eps=lambda x,y:1.)})
