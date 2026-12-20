"""Offline rehearsal of a draft through the real board guard. No remote. Synthetic data."""
import contextlib
import io
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import numpy as np
import board
import campaign as c
import catalog
import run


class Exchange(unittest.TestCase):
    def test_disposable_board(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)/'isolated'
        out = Path(tmp.name)/'synthetic'
        out.mkdir()
        assignments = root/'orchestration'/'assignments'
        assignments.mkdir(parents=True)
        (assignments.parent/'progress').mkdir()
        for key in ('0002','0005','0006'):
            name = 'G2D-'+key+'-v001.json'
            shutil.copy(HERE.parents[1]/'assignments'/name, assignments/name)

        def git(*args):
            return subprocess.check_output(['git','-C',str(root),*args],text=True).strip()

        def post(key, actor, state, evidence='-'):
            row = board.load(root,board.now())[key]
            e = board.make(row,actor,row['token'],state,'Synthetic only',evidence,'Test',board.now())
            board.record(root,e,board.now())

        def token():
            return board.load(root,board.now())[catalog.TASK]['token']

        self.assertRaises(ValueError, c.binding, root, token())
        link = board.REPO+'/commit/'
        for key in ('G2D-0002','G2D-0005'):
            post(key,'windows','running')
            post(key,'windows','submitted',link+'1'*40)
            if key.endswith('2'):
                post(key,'windows','review_requested',link+'1'*40)
                post(key,'claude','approved',link+'2'*40)
            post(key,'cloud','completed',link+('2' if key.endswith('2') else '1')*40)
        post(catalog.TASK,'windows','running')
        c.binding(root,token())
        git('init','-q')
        git('add','.')
        git('-c','user.name=Test','-c','user.email=test@example.invalid','commit','-qm','Disposable')
        base = git('rev-parse','HEAD')

        # Build an entirely artificial chain. Never export the temporary directory.
        spec = catalog.settings('pair32',1,1,None)
        cfg = c.identity([spec],3,False)
        cfg['platform'] = {'system':'SYNTHETIC FIXTURE'}
        c.initialize(out,cfg)
        perf = dict(wall_s=1,sampled_cpu_s=1,peak_tree_rss_mib=1,peak_private_mib=1,
                    min_ram_mib=1,min_commit_mib=1,incomplete_samples=0)
        control = dict(seconds=1,units=[dict(n=1,mesh='test',retries=0,condition=1)],geometry='synthetic',
                       native='synthetic',plan=dict(mode='sequential'),resources=perf,stages={})
        data = np.ones(722,dtype='<c16').tobytes()
        for i,job in enumerate(catalog.jobs(cfg)):
            _,audited,parent = c.verify(out,cfg)
            stage = out/'pending'
            stage.mkdir()
            c.put(stage/'fields.bin',data)
            record = dict(job=job,run=control,parent=parent,field_hash=c.digest(data),
                          started=board.now(), ended=board.now())
            if not job['pair']:
                c.put(stage/'reference.bin',data)
                checks = [dict(channel='0-'+p,first=0,columns=361,physical=0,equilibrated=0)
                          for p in ('TE','TM')]
                record.update(reference=control,reference_hash=c.digest(data),checks=checks,
                              mesh_digest='synthetic')
            record['validation'] = c.calculate(stage,job,record,audited)
            c.commit(out,stage,i,record)
        records,_,tip = c.verify(out,cfg)
        report = dict(c.score(cfg,records,tip),abandoned=0)
        c.put(out/'report.json',c.encode(report))
        args = SimpleNamespace(action='verify',out=out,draft=True,board=root,expect=token())
        with contextlib.redirect_stdout(io.StringIO()):
            run.run(args)
            run.run(args)
        self.assertEqual(git('status','--porcelain'),'')
        evidence = root/'orchestration'/'evidence'/'records'/'windows'
        evidence.mkdir(parents=True)
        draft, = out.glob('G2D-*.json')
        shutil.copy(draft,evidence)
        git('add','.')
        board.diff_guard(root,base,'windows')
        self.assertRaises(ValueError,board.diff_guard,root,base,'cloud')
        post(catalog.TASK,'windows','paused')
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertRaises(ValueError,run.run,args)


if __name__ == '__main__':
    unittest.main()
