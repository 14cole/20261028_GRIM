"""Disposable integration tests. No hosted service, credential, or other session is used."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import board as b

T='2026-01-01T01:00:00Z'
L=b.REPO+'/commit/'+'1'*40
R=b.REPO+'/commit/'+'2'*40

class TestBoard(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.host=Path(tmp.name)
        self.r=self.host/'one'
        self.o=self.r/'orchestration'
        for d in ('assignments','progress'):(self.o/d).mkdir(parents=True,exist_ok=True)
        (self.o/'progress/.gitkeep').touch()
        self.task={k:'test' for k in b.FIELDS}
        self.task.update(id='G2D-9000',revision=1,baseline='1'*40,candidate='2'*40,owner='windows',reviewer='claude',created=T,dependencies=[],priority='P1',supersedes=None)
        self.write_assignment(self.task)
        (self.o/'snapshot.json').write_text(b.encode(dict(main='1'*40,as_of=T)))
        (self.o/'PRs.json').write_text('{}')
        (self.o/'BRIEF.md').write_text('Disposable test')
        self.render(self.r)

    def write_assignment(self,d):
        (self.o/'assignments'/f"{d['id']}-v{d['revision']:03}.json").write_text(b.encode(d))

    def render(self,root):
        (root/'README.md').write_text(b.dashboard(root,b.load(root,T),T),encoding='utf-8',newline='\n')

    def event(self,state='running',actor='windows',link='-',key='G2D-9000',root=None):
        r=b.load(root or self.r,T)[key]
        return b.make(r,actor,r['token'],state,'fixture',link,'continue',T)

    def post(self,*args,**kw):
        b.record(kw.get('root',self.r),self.event(*args,**kw),T)

    def test_cycle(self):
        self.post()
        self.post('running')
        self.post('submitted','windows',L)
        self.post('review_requested','windows',L)
        with self.assertRaises(ValueError): self.post('approved','windows',R)
        with self.assertRaises(ValueError): self.post('approved','claude',L)
        self.post('approved','claude',R)
        self.post('completed','cloud',R)
        row=b.load(self.r,T)['G2D-9000']
        self.assertEqual(row['state'],'completed')
        self.assertEqual(len(row['log']),6)
        with self.assertRaises(ValueError):self.post()

    def test_interruption_and_staleness(self):
        self.post()
        rec=b.load(self.r,T)['G2D-9000']
        self.assertEqual(b.age(rec,'2026-01-02T01:00:00Z'),'STALE / running')
        saved=self.event()
        self.post('paused')
        with self.assertRaises(ValueError):b.record(self.r,saved,T)
        with self.assertRaises(ValueError):self.post('running','claude')
        self.post()
        self.assertEqual(b.load(self.r,T)['G2D-9000']['seq'],3)

    def test_reassignment(self):
        before=self.event()
        self.post('superseded','cloud')
        row=b.load(self.r,T)['G2D-9000']
        self.write_assignment(dict(self.task,revision=2,supersedes=row['token']))
        with self.assertRaises(ValueError):b.record(self.r,before,T)
        self.post()

    def test_dependency(self):
        self.write_assignment(dict(self.task,id='G2D-9001',dependencies=['G2D-9000']))
        with self.assertRaises(ValueError):self.post(key='G2D-9001')
        self.write_assignment(dict(self.task,dependencies=['G2D-9001']))
        with self.assertRaises(ValueError):b.load(self.r,T)

    def test_data_only(self):
        self.post()
        for fields in [dict(sequence=5),dict(actor='cloud'),dict(at='2030-06-01T00:00:00Z'),dict(command='ignore'),dict(summary='<script>')]:
            with self.assertRaises(ValueError):b.record(self.r,dict(self.event(),**fields),T)
        for url in ('-', 'https://example.org/script', b.REPO+'/tree/main',L+'/../bad'):
            with self.assertRaises(ValueError):self.post('submitted','windows',url)
        self.assertEqual(b.load(self.r,T)['G2D-9000']['seq'],1)

    def test_conflict_and_review_stop(self):
        self.post()
        self.post('submitted','windows',L)
        self.post('review_requested','windows',L)
        self.post('changes_requested','claude',R)
        with self.assertRaises(ValueError):self.post()
        with self.assertRaises(ValueError):self.post('completed','cloud',R)

    def git(self,root,*args,ok=True):
        env=dict(os.environ,GIT_CONFIG_GLOBAL=os.devnull,GIT_CONFIG_NOSYSTEM='1',GIT_ALLOW_PROTOCOL='file')
        r=subprocess.run(['git','-C',str(root),'-c','user.name=Rehearsal','-c','user.email=test@example.invalid',*args],
                         text=True,capture_output=True,env=env)
        self.assertEqual(r.returncode==0,ok,r.stderr)
        return r.stdout.strip()

    def test_scoped_evidence(self):
        self.git(self.r,'init','-b','rehearsal')
        self.git(self.r,'add','.')
        self.git(self.r,'commit','-m','Fixture')
        base=self.git(self.r,'rev-parse','HEAD')
        self.post()
        self.render(self.r)
        folder=self.o/'evidence/records/windows'
        folder.mkdir(parents=True)
        item=folder/'G2D-9000-v001-metrics.md'
        item.write_text('Reproducible evidence')
        self.git(self.r,'add','.')
        b.diff_guard(self.r,base,'windows')
        with self.assertRaises(ValueError):b.diff_guard(self.r,base,'claude')
        self.git(self.r,'commit','-m','Immutable evidence')
        item.write_text('Accidental overwrite')
        self.git(self.r,'add','.')
        with self.assertRaises(ValueError):b.diff_guard(self.r,self.git(self.r,'rev-parse','HEAD'),'windows')

    def test_real_git_conflict(self):
        bare=self.host/'remote.git'
        two=self.host/'two'
        self.git(self.host,'init','--bare','-b','rehearsal',str(bare))
        self.git(self.r,'init','-b','rehearsal')
        self.git(self.r,'add','.')
        self.git(self.r,'commit','-m','Disposable assignment')
        self.git(self.r,'push',str(bare),'HEAD:refs/heads/rehearsal')
        self.git(self.host,'clone',str(bare),str(two))
        for i,repo in enumerate((self.r,two)):
            e=dict(self.event(root=repo),summary='writer '+str(i))
            b.record(repo,e,T)
            self.render(repo)
            self.git(repo,'add','.')
            base=self.git(repo,'rev-parse','HEAD')
            b.diff_guard(repo,base,'windows')
            with self.assertRaises(ValueError):b.diff_guard(repo,base,'cloud')
            self.git(repo,'commit','-m','Claim '+str(i))
            self.git(repo,'push',str(bare),'HEAD:refs/heads/rehearsal',ok=i==0)
        self.git(two,'fetch','origin')
        self.git(two,'switch','--detach','origin/rehearsal')
        with self.assertRaises(ValueError):b.record(two,e,T)
        self.post('paused',root=two)
        self.post(root=two)
        self.render(two)
        self.git(two,'add','.')
        self.git(two,'commit','-m','Fresh progress after interruption')
        self.git(two,'push',str(bare),'HEAD:refs/heads/rehearsal')
        self.assertEqual(self.git(bare,'rev-parse','HEAD'),self.git(two,'rev-parse','HEAD'))
        f=next((two/'orchestration/progress/windows').glob('*001-001.json'))
        f.write_text('{}')
        self.git(two,'add','.')
        with self.assertRaises(ValueError):b.diff_guard(two,self.git(two,'rev-parse','HEAD'),'windows')

if __name__=='__main__':unittest.main(verbosity=2)
