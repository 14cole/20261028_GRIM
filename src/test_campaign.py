import tempfile,unittest,sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import campaign as c
from unittest.mock import patch
from types import SimpleNamespace
from host import admitted,exclusive
import numpy as np

class Trials(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out=Path(tmp.name)
        self.o=SimpleNamespace(out=self.out,repo='unused',threads=4,cap=12,limit=1,group='control')
    def test_plan(self):
        a,b=[set(c.jobs(k)) for k in ('control','sweep')]
        self.assertEqual((len(a),len(b),len(a & b),len(a|b)),(81,90,9,162))
        for name,f in c.GROUPS['sweep']:
            x=[arm for n,q,r,arm in c.jobs('sweep') if n==name and q==f]
            self.assertEqual(''.join(x),'ABCBCACAB')
    def test_atomic(self):
        f=self.out/'test'
        c.publish(f,[1])
        with self.assertRaises(FileExistsError):c.publish(f,[2])
        self.assertEqual(c.restore(f),[1])
        f.write_bytes(f.read_bytes().replace(b'[1]',b'[0]'))
        with self.assertRaises(RuntimeError):c.restore(f)
    def test_budget(self):
        self.assertFalse(admitted(12,32000,12000))
        self.assertFalse(admitted(12,12000,None))
        self.assertTrue(admitted(12,16000,14000))
    def test_exclusive(self):
        with exclusive(self.out):
            with self.assertRaises(OSError):
                with exclusive(self.out): self.fail('duplicate writer')
    def test_stop_resume_changed_host(self):
        def stub(root,log,cap,timeout,args):
            name,f,threads,out=args
            val=np.ones((361,4))
            Path(out).write_bytes(c.encode(dict(values=val.tolist(),case=name,frequency=float(f),mode='automatic',
                 field_sha=c.digest(val.tobytes()),seconds=1,peak=2)))
            return {}
        with patch.object(c,'export'),patch.object(c,'measure',side_effect=stub) as run:
            c.run(self.o)
            with patch.object(c,'measure',side_effect=KeyboardInterrupt):
                with self.assertRaises(KeyboardInterrupt):c.run(self.o)
            c.run(self.o)
            self.assertEqual([a.args[0].name for a in run.call_args_list],['A','B'])
            self.o.threads=1
            with self.assertRaises(RuntimeError):c.run(self.o)
            self.o.threads=4
            row=c.restore(next(self.out.glob('*-A.json')))
            row['result']['values'][7][2]=0.
            with self.assertRaises(RuntimeError):c.validate(row,tuple(row['job']),row['campaign'])
            with self.assertRaises(RuntimeError):c.validate(row,('metal',2.15,1,'B'),row['campaign'])
if __name__=='__main__':unittest.main()
