"""Behavioral tests for the separate angular replay and grant studies."""
import unittest,random
from unittest.mock import patch
from types import SimpleNamespace as NS
import numpy as np
from ghost_backend.twod import fields,adaptivity,solver
from ghost_backend.twod.assembly import kernels
from ghost_backend.linalg import sweep
from slack import pad

class Stub:
    def __init__(self,m,*a,**kw):
        self.a=m
        self.event=m.event
        self.relative_residual=0.

class Matrix:
    factor_class=Stub
    coordinates=np.zeros((2,2))
    compressed_operator=True
    assembly_generation=0
    def __len__(self):return 2

class TestReplay(unittest.TestCase):
    def execute(self,turns,stream=False,cancel=False):
        m=Matrix()
        m.event={}
        self.calls=[];self.progress=[];self.sent=[]
        self.ind=NS(scores={'prior':1})
        def fake(factor,b,basis,**kw):
            self.calls.append(int(b[0,0]))
            if len(self.calls) in turns:m.assembly_generation+=1
            if cancel and len(self.calls)==3:raise InterruptedError
            factor.relative_residual=m.assembly_generation*.01
            return b+100*m.assembly_generation
        def checkpoint(*args):
            if args:self.progress.append(args[0])
        def observe(*a):
            self.ind.scores['seen']=self.ind.scores.get('seen',0)+1
        with patch.object(fields,'current_state',return_value=NS(systems=[],checkpoint=checkpoint)),patch.object(
          fields,'configured_batch_size',return_value=3),patch.object(sweep,'solve',fake),patch.object(
          adaptivity,'observe',observe),patch.object(adaptivity,'_INDICATORS',NS(get=lambda:self.ind)),patch.object(
          kernels,'GridProjection',return_value=None),patch.object(solver,'_farfield_linear_density_many',
          lambda mesh,d,k,o,*a,**kw:np.ones((d.shape[1],len(o)))):
            y=fields._solve_fields(NS(nodes=[0,1]),m,1.,np.arange(8),lambda a:np.tile(a,(2,1)),None,'test',
                return_density=True,project=stream,observation_angles=[0,1] if stream else None,
                receive_cut=(lambda idx,*a:self.sent.append(idx)) if stream else None)
        np.testing.assert_array_equal(y[3],np.tile(np.arange(8)+100*m.assembly_generation,(2,1)))
        np.testing.assert_array_equal(y[2],m.assembly_generation*.01)
        self.assertEqual(self.ind.scores,{'seen':3,'prior':1})
        self.assertEqual(self.progress,sorted(self.progress))
        return m.event
    def test_clean(self):
        self.assertEqual(self.execute([]),{})
        self.assertEqual(self.calls,[0,3,6])
    def test_first(self):
        self.assertEqual(self.execute([1]),{'final_generation':1})
        self.assertEqual(self.calls,[0,3,6])
    def test_late(self):
        self.assertEqual(self.execute([2])['generation_replayed_columns'],6)
        self.assertEqual(self.calls,[0,3,0,3,6])
    def test_last(self):
        self.assertEqual(self.execute([3])['generation_replayed_columns'],8)
    def test_twice(self):
        with self.assertRaisesRegex(RuntimeError,'Unstable'):self.execute([2,3])
    def test_stream(self):
        with self.assertRaisesRegex(RuntimeError,'Discard'):self.execute([2],True)
        self.assertEqual(self.sent,[0,1,2])
    def test_interrupt(self):
        with self.assertRaises(InterruptedError):self.execute([2],cancel=True)
        self.assertEqual(self.ind.scores,{'prior':1})

class TestGrants(unittest.TestCase):
    def test_bounds(self):
        rng=random.Random(1317)
        active=0
        for _ in range(3000):
            w=rng.randrange(2,9)
            capacity=rng.uniform(.25,24)
            def row():
                r=dict(memory_gib=rng.uniform(.15,3),selection=dict(selected=rng.choice(['dense','compressed'])))
                if rng.random()<.2:r['paired_memory_gib']=r['memory_gib']+.3
                return r
            rows=[row() for i in range(rng.randrange(w,w+10))]
            saved=[r.copy() for r in rows]
            p=pad(rows,w,capacity)
            if p>0:
                active+=1
                self.assertLessEqual(sum(sorted([max(x['memory_gib'],x.get('paired_memory_gib',0)) for x in rows],reverse=True)[:w]),capacity)
            for x,y in zip(rows,saved):
                self.assertTrue(0<=x['memory_gib']-y['memory_gib']<=.2500000001)
                if not p or x['selection']['selected']=='compressed':self.assertEqual(x,y)
        self.assertTrue(0<active<3000)
    def test_spool(self):
        self.assertEqual(pad([dict(temporary_disk_bytes=1),{}],2,5),0.)
if __name__=='__main__':unittest.main()
