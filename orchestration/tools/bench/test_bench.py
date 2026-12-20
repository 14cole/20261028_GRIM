"""Local tests. Only the explicit --integration option runs a real solver."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import numpy as np
import psutil
import board
import campaign
import catalog
import host


class Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.spec = catalog.settings('smoke', 1, 'auto', None)
        self.plan = campaign.identity([self.spec], 3, True)

    def test_alternation(self):
        self.assertEqual([(j['arm'], j['pair']) for j in catalog.jobs(self.plan)],
                         list(zip('ABABBAAB', [0,0,1,1,2,2,3,3])))

    def test_lock(self):
        with host.exclusive(self.root):
            with self.assertRaises(OSError), host.exclusive(self.root):
                self.fail('double writer')
        with host.exclusive(self.root):
            pass

    def test_identity(self):
        campaign.initialize(self.root, self.plan)
        for k in ('base','candidate','pairs','code','workloads','platform','assignment'):
            with self.assertRaisesRegex(ValueError, 'changed'):
                campaign.initialize(self.root, {**self.plan, k:'changed'})

    def test_unrelated_directory(self):
        (self.root/'old').touch()
        with self.assertRaises(ValueError):
            campaign.initialize(self.root, self.plan)

    def test_duplicate_json(self):
        record = self.root/'a.json'
        record.write_text('{"a":1,"a":1}')
        with self.assertRaises(ValueError):
            campaign.read(record)

    def test_dropped_directory(self):
        campaign.initialize(self.root, self.plan)
        (self.root/'done-0009-invalid').mkdir()
        with self.assertRaises(OSError):
            campaign.verify(self.root, self.plan)

    def test_no_overwrite(self):
        (self.root/'done-0000-different').mkdir()
        stage = self.root/'attempt'
        stage.mkdir()
        with self.assertRaises(ValueError):
            campaign.commit(self.root, stage, 0, {})

    def test_nans_and_sizes(self):
        path = self.root/'f'
        for v in (np.ones(2), np.full(1444, np.nan), np.full(1444, np.inf)):
            v.astype('<c16').tofile(path)
            with self.assertRaises(ValueError):
                catalog.fields(path, self.spec)

    def test_peak_per_frequency_and_channel(self):
        ref = np.ones((2,361,2), complex)
        ref[1,:,0] = 1e-10
        bad = ref.copy()
        bad[1,0,0] += 2e-20
        with self.assertRaisesRegex(ValueError, 'field'):
            catalog.limits(catalog.compare(bad,ref), [])

    def test_nulls_and_phase(self):
        ref = np.ones((1,361,2), complex)
        ref[0,0,0] = 0
        ref[0,0,1] = -1 - 1j*1e-12
        actual = ref.copy()
        actual[0,0,0] = 2e-11
        actual[0,0,1] = -1 + 1j*1e-12
        diff = catalog.compare(actual, ref)
        self.assertEqual(diff['nulls'], 1)
        self.assertAlmostEqual(diff['below'], 2e-11, places=16)
        self.assertLess(diff['degrees'], 1e-8)
        self.assertFalse(catalog.limits(diff, []))  # investigative indicator only
        with self.assertRaises(ValueError):
            catalog.compare(actual, ref*0)

    def test_both_residuals(self):
        for name in ('physical', 'equilibrated'):
            with self.assertRaises(ValueError):
                catalog.limits({'field':0},[{'physical':0,'equilibrated':0,name:1.01e-12}])

    def test_channel_coverage(self):
        checks = [dict(channel=f'{i}-{p}', first=a, columns=b) for i in (0,1)
                  for p in ('TE','TM') for a,b in ((0,256),(256,105))]
        campaign.check_rows(checks, self.spec)
        for partial in (checks[1:],checks[:-1],checks+checks[:1]):
            with self.assertRaises(ValueError):
                campaign.check_rows(partial, self.spec)

    def test_memory(self):
        self.assertFalse(host.admitted(2,4096,2500))
        self.assertFalse(host.admitted(2,2500,4096))
        self.assertTrue(host.admitted(2,4096,4096))
        self.assertTrue(host.admitted(2,4096,None))
        free, commit = host.headroom()
        self.assertGreater(free,0)
        self.assertEqual(commit is not None,host.WINDOWS)
        with patch.object(host,'headroom',return_value=(2000,100)), \
             patch.object(host.subprocess,'Popen') as start:
            with self.assertRaises(ValueError):
                host.measure(self.root,self.root/'log',1,30)
            start.assert_not_called()

    def test_board(self):
        task = board.read(HERE.parents[1]/'assignments'/'G2D-0006-v001.json')
        item = board.start(task)
        item.update(state='running', at=board.now())
        ledger = {'G2D-0006':item, 'G2D-0005':dict(state='completed')}
        with patch.object(board, 'load', return_value=ledger):
            campaign.binding(self.root,item['token'])
            with self.assertRaises(ValueError):
                campaign.binding(self.root,'stale')
            for state in ('queued','paused','blocked','submitted','superseded'):
                item['state'] = state
                with self.assertRaises(ValueError):
                    campaign.binding(self.root,item['token'])
            item.update(state='running', at='2020-01-01T00:00:00Z')
            with self.assertRaises(ValueError):
                campaign.binding(self.root,item['token'])
            item['at'] = board.now()
            ledger['G2D-0005']['state'] = 'running'
            with self.assertRaises(ValueError):
                campaign.binding(self.root,item['token'])
            ledger['G2D-0005']['state'] = 'completed'
            item['task']['candidate'] = '9'*40
            with self.assertRaises(ValueError):
                campaign.binding(self.root,item['token'])

    def test_unsafe_revision(self):
        with self.assertRaises(KeyError):
            catalog.export(self.root, 'HEAD', self.root/'x')

    def test_interruption(self):
        # A real child and grandchild, isolated from the solver and any other run.
        child = "import time; time.sleep(60)"
        cmd = ("import subprocess,sys,time; sys.stdin.read(1); "
               f"p=subprocess.Popen([sys.executable,'-c',{child!r}]); "
               "print(p.pid,flush=True);time.sleep(60)")
        with subprocess.Popen([sys.executable,'-c',cmd], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              start_new_session=not host.WINDOWS) as p:
            try:
                with self.assertRaises(KeyboardInterrupt), host.containment(p):
                    p.stdin.write(b'1')
                    p.stdin.close()
                    pid = int(p.stdout.readline())
                    raise KeyboardInterrupt
            finally:
                if p.poll() is None:
                    p.kill()
                p.wait(timeout=5)
        for _ in range(50):
            try:
                if psutil.Process(pid).status() == psutil.STATUS_ZOMBIE:
                    return
            except psutil.NoSuchProcess:
                return
            time.sleep(.1)
        self.fail('grandchild leaked')


def integration(args):
    def invoke(*cmd, fail=False):
        p = subprocess.run([sys.executable,'-I','-B',str(HERE/'run.py'),*cmd], text=True,
                           stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        if bool(p.returncode) != fail:
            for f in out.glob('pending-*/*.log'):
                print(f.read_text(errors='replace')[-1600:])
            raise RuntimeError(p.stdout[-2000:])
        return p.stdout

    with tempfile.TemporaryDirectory() as name:
        out = Path(name)/'spaced run'
        cmd = ['run','--repo',args.repo,'--candidate-repo',args.candidate_repo or args.repo,
               '--cases',*args.cases,'--pairs',str(args.pairs),'--rehearsal','--out',str(out)]
        invoke(*cmd,'--limit','1')
        initial = next(out.glob('done-*'))
        first = (initial/'result.json').stat().st_mtime_ns
        invoke('verify','--out',str(out),fail=True)
        (out/'STOP').touch()
        invoke(*cmd)
        assert len(list(out.glob('done-*'))) == 1
        (out/'STOP').unlink()
        invoke(*cmd,'--threads','1',fail=True)
        invoke(*cmd,'--limit','1','--timeout','1',fail=True)
        assert len(list(out.glob('pending-*'))) == 1
        invoke(*cmd,fail=True)
        invoke(*cmd,'--recover','--limit','2')
        assert not campaign.read(out/'report.json')['cases'][0].get('A')
        invoke(*cmd)
        summary = json.loads(invoke('verify','--out',str(out)))
        assert summary['complete'] and summary['rehearsal'] and summary['task'] is None
        assert summary['total'] == (2+args.pairs*2)*len(args.cases)
        assert all(r['pairs']==args.pairs for r in summary['cases'])
        assert len(list(out.glob('abandoned-*'))) == 1
        invoke(*cmd)
        assert first == (initial/'result.json').stat().st_mtime_ns
        assert summary == json.loads(invoke('verify','--out',str(out)))
        print(json.dumps(summary, sort_keys=True), flush=True)
        invoke('verify','--out',str(out),'--draft',fail=True)
        last = sorted(out.glob('done-*'))[-1]
        last.rename(out/'missing')
        invoke(*cmd,fail=True)
        (out/'missing').rename(last)
        damaged = initial/'fields.bin'
        old = damaged.read_bytes()
        damaged.write_bytes(old[:-1])
        invoke('verify','--out',str(out),fail=True)
        invoke(*cmd,'--recover',fail=True)
        damaged.write_bytes(old)
        (initial/'result.json').write_bytes(b'{}')
        invoke('verify','--out',str(out),fail=True)
        print('Restart, partial pair, no-op resume and tamper checks passed')


if __name__ == '__main__':
    if '--integration' in sys.argv:
        parser = argparse.ArgumentParser()
        parser.add_argument('--integration', action='store_true')
        parser.add_argument('--repo', required=True)
        parser.add_argument('--candidate-repo')
        parser.add_argument('--cases', nargs='+', default=['smoke','spawn','compressed'])
        parser.add_argument('--pairs', type=int, default=1)
        integration(parser.parse_args())
    else:
        unittest.main()
