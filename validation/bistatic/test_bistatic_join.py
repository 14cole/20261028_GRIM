"""End-to-end standalone GRIM recovery export contract and transaction checks."""
from pathlib import Path
from functools import partial
import json
import tempfile
import unittest
from unittest.mock import patch
import zipfile
import numpy as np

from ghost_backend.execution import recovery_export as joins
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.io.solver_export import export_solver_result
from ghost_backend.twod.samples import append_bistatic_cut


class BistaticJoinTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.freq = [2.0, 0.5]
        self.inc = [29.0, -17.0, 3.0]
        self.obs = np.array([-5., 0., 3.5, 42.])
        args = dict(geometry_snapshot={'segments':[]}, geometry_units='meters',
                    frequencies_ghz=self.freq, incidence_angles_deg=self.inc, observation_angles_deg=self.obs.tolist())
        self.run = RecoveryRun.create(self.folder, args, {}, 'double', False, source_path='fixture.geo')
        for f in self.freq:
            channels = {'VV':[], 'HH':[]}
            for p,rows in channels.items():
                for i in self.inc:
                    z = (f + self.obs + i + (p == 'HH')) * (0.2 + 0.3j)
                    widths = np.abs(z)**2 / (8*np.pi*f*1e9/299792458.)
                    append_bistatic_cut(rows,f,i,self.obs,widths,10.*np.log10(np.maximum(widths,1.e-40)),z,0.01*f)
                for row in rows:
                    row['polarization']=p
            value = dict(samples=[row for pair in zip(channels['VV'], channels['HH']) for row in pair], co_solved_samples=channels,
                         scattering_mode='bistatic', solver='fixture', polarization='TE',
                         polarizations=['VV','HH'], polarization_mapping={'VV':'TE','HH':'TM'},
                         metadata={'notes':['λ','independently saved'], 'freq':f})
            self.run.save(f,value)
        self.run.status('completed')
        self.reopened = RecoveryRun.open(self.run.directory)
        self.result = self.reopened.result()
        self.callbacks = dict(source_path='example.geo',history='fixture λ, μ',context={})
        self.standard = partial(export_solver_result,**self.callbacks)

    def paths(self, prefix):
        return [self.folder/f'{prefix}-{i}.grim' for i in range(len(self.inc))]

    def test_all_members_and_cut_history_match_legacy_join(self):
        ref = self.paths('ref')
        candidate = self.paths('optimized')
        with patch.object(RecoveryRun,'status',autospec=True), patch.object(joins,'_metadata_file',wraps=joins._metadata_file) as m:
            joins.export_run(self.result,ref,self.standard)
            self.assertEqual(m.call_count,3)
        with patch.object(joins,'_metadata_file',wraps=joins._metadata_file) as m, patch.object(joins,'_inputs_file',wraps=joins._inputs_file) as inp:
            saved = joins.export_run(self.result,candidate,**self.callbacks)
            self.assertEqual((m.call_count,inp.call_count),(1,1))
        self.assertEqual([str(x.resolve()) for x in candidate],saved)
        self.assertEqual(RecoveryRun.open(self.run.directory).manifest['state'],'exported')
        for inc,old,new in zip(sorted(self.inc),ref,candidate):
            with zipfile.ZipFile(new) as archive:
                self.assertIsNone(archive.testzip())
            with np.load(old,allow_pickle=False) as a, np.load(new,allow_pickle=False) as b:
                self.assertEqual(set(a.files), set(b.files))
                for k in a.files:
                    self.assertEqual(a[k].dtype,b[k].dtype)
                    np.testing.assert_array_equal(a[k],b[k])
                hist = next(k for k in b.files if 'history' in k)
                self.assertIn('theta_inc_deg=' + format(inc,'g'),str(b[hist]))
                np.testing.assert_array_equal(b['frequencies'],sorted(self.freq))
                diagnostic = json.loads(str(b['solver_metadata_json']))['sample_diagnostics']
                self.assertEqual(len(diagnostic),2*len(self.freq)*len(self.inc)*len(self.obs))
                self.assertEqual({x['theta_inc_deg'] for x in diagnostic},set(self.inc))

    def test_custom_writer_keeps_its_per_cut_metadata(self):
        def custom(single,path):
            names=self.standard(single,path)
            for i,name in enumerate(names):
                with np.load(name,allow_pickle=False) as data:
                    fields={k:data[k] for k in data.files}
                meta=json.loads(str(fields['solver_metadata_json']))
                meta['cut_marker']=i
                for diag in meta['sample_diagnostics']:
                    diag['cut_marker']=i
                fields['solver_metadata_json']=json.dumps(meta)
                with open(name,'wb') as stream:
                    np.savez_compressed(stream,**fields)
            return names
        outputs=joins.export_run(self.result,self.paths('custom'),custom)
        for i,name in enumerate(outputs):
            with np.load(name,allow_pickle=False) as data:
                meta=json.loads(str(data['solver_metadata_json']))
                self.assertEqual(meta['cut_marker'],i)
                self.assertEqual({x['cut_marker'] for x in meta['sample_diagnostics']},{i})

    def test_late_failure_preserves_existing_files_and_removes_workspace(self):
        outputs=self.paths('old')
        for p in outputs:
            p.write_bytes(b'previous content')
        original=joins.join_frequency_files
        calls=[]
        def fail_second(*args,**kwargs):
            calls.append(kwargs['metadata_archive'])
            if len(calls)==2:
                raise IOError('injected failure while preparing second incidence')
            return original(*args,**kwargs)
        with patch.object(joins,'join_frequency_files',side_effect=fail_second):
            with self.assertRaisesRegex(OSError,'second incidence'):
                joins.export_run(self.result,outputs,**self.callbacks)
        self.assertEqual(len(calls),2)
        self.assertEqual(calls[0],calls[1])
        self.assertFalse(calls[0].exists())
        self.assertEqual(list(self.run.directory.glob('export_*')),[])
        self.assertEqual([p.read_bytes() for p in outputs],[b'previous content']*3)
        self.assertEqual(RecoveryRun.open(self.run.directory).manifest['state'],'completed')

if __name__=='__main__':
    unittest.main()
