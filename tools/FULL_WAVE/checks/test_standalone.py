"""Run only the packaged code and examples, with no checkout on PYTHONPATH."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import hashlib
import json
import os
import subprocess
import sys
import unittest
from zipfile import ZipFile

import numpy as np
import bundle


def child(folder,*args,status=0):
    env = os.environ.copy()
    for name in ('PYTHONPATH','PYTHONHOME','PYTHONSAFEPATH'):
        env.pop(name,None)
    env['PYTHONUTF8'] = '1'
    p = subprocess.run([sys.executable,'-B',*args],cwd=folder,env=env,capture_output=True,
                       text=True,encoding='utf8',timeout=120)
    if p.returncode!=status:
        raise AssertionError(p.stderr or p.stdout or str(p.returncode))
    return p.stdout


def unpack(path):
    folder = path/'FULL_WAVE'
    archive = path/'portable.zip'
    key = bundle.build(archive)
    with ZipFile(archive) as z:
        assert z.testzip() is None
        z.extractall(path)
    with (folder/'SHA256SUMS').open(encoding='ascii') as f:
        for line in f:
            code,name = line.rstrip('\n').split('  ',1)
            assert hashlib.sha256((folder/name).read_bytes()).hexdigest()==code
    return folder,key


class Standalone(unittest.TestCase):
    def test_missing_lazy_import(self):
        incomplete = [name for name in bundle.MODULES if name!='axis_cycle']
        with patch.object(bundle,'MODULES',incomplete),self.assertRaisesRegex(ValueError,'axis_cycle'):
            bundle.content()

    def test_packaged(self):
        with TemporaryDirectory() as temp:
            folder,key = unpack(Path(temp))
            self.assertEqual(set(p.name for p in (folder/'fullwave').glob('*.py')),
                             {p.name for p in (bundle.ROOT/'fullwave').glob('*.py')})
            self.assertEqual(set(p.name for p in folder.iterdir()),
                             {'fullwave','examples','native','START.txt','SHA256SUMS',
                              'README.md','METHOD.md','SUPPORT.md','bundle.py'})
            self.assertFalse(list(folder.rglob('*.grim')))
            # Rebuild from only the shipped files and compare every byte.
            text = child(folder,'bundle.py','new.zip')
            self.assertEqual(text.split()[0],key)
            self.assertEqual((folder/'new.zip').read_bytes(),(folder.parent/'portable.zip').read_bytes())
            script = (
                'import sys,fullwave; from pathlib import Path; '
                'assert Path(fullwave.__file__).resolve().is_relative_to(Path.cwd().resolve()); '
                'assert not any(m.split(".")[0] in ("checks","GRIM_Backend","orchestration") '
                'for m in sys.modules); '
                'assert fullwave.solve("examples/box.facet",[.9],[0.],plan=True,progress=None)[0]["dof"]>0; '
                'r=fullwave.solve("examples/plate.facet",[1.e-6],[25.],[45.],blocks={"*":{"sheet":85.}},'
                'options=dict(minimum=40,threads=1),progress=None); '
                'assert r.diagnostics[0]["loop_tree"]["resistive_sheet"] and abs(r.field).max()>0.; '
                'd=fullwave.solve("examples/box.facet",[1.e-6],[25.],[45.],'
                'blocks={"*":{"minus":"d","plus":"air"}},materials={"d":{"eps":2.}},'
                'options=dict(minimum=40,threads=1),progress=None); '
                'assert d.diagnostics[0]["loop_tree"]["regional_skins"]==2 and abs(d.field).max()>0.')
            child(folder,'-c',script)
            install = json.loads(child(folder,'-m','fullwave.selftest'))
            self.assertIn(install['lanes'],[2,4,8])
            self.assertEqual([r['name'] for r in install['checks']],['metal','magnetic'])
            self.assertTrue(all(r['worst_dB']<.5 for r in install['checks']))
            self.assertFalse(list(folder.rglob('*.grim')))
            print('Portable exact checks',json.dumps(install),flush=True)
            coating, = json.loads(child(folder,'-m','fullwave','examples/gradient_layer.json','--plan'))
            self.assertGreater(coating['prisms']['tensor_check']['observed_index'],1.)
            self.assertTrue(any('tensor coating' in msg for msg in coating['alerts']))
            insert, = json.loads(child(folder,'-m','fullwave','examples/insert.json','--plan'))
            partition = insert['solid_partition']
            self.assertEqual(partition['order'],['body','insert'])
            self.assertTrue(partition['junctions'])
            self.assertAlmostEqual(partition['volume_m3']['pec'],.048*.036*.168)
            self.assertAlmostEqual(partition['volume_m3']['host'],.002-.048*.036*.1)
            job = ('-m','fullwave','examples/box.json','-o','field.grim')
            plan = json.loads(child(folder,*job,'--plan'))
            self.assertEqual(len(plan),2)
            result = folder/'field.grim'
            self.assertFalse(result.exists())
            child(folder,*job)
            with np.load(result,allow_pickle=False) as f:
                self.assertEqual(f['rcs_complex'].shape,(360,2,2,4))
                self.assertEqual(f['storage_domain'].item(),'raw_field')
                self.assertEqual(f['grim_format_version'].item(),2)
                self.assertTrue(np.isfinite(f['rcs_complex']).all())
                self.assertGreater(abs(f['rcs_complex']).max(),1.e-5)
            data = result.read_bytes()
            child(folder,*job,'--stop-file','field.grim',status=130)
            self.assertEqual(result.read_bytes(),data)
            self.assertEqual(list(folder.rglob('*.grim')),[result])
            print(f'\nStandalone distribution SHA-256 {key}',flush=True)
