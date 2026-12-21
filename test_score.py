"""Tamper and negative controls. Offline, no solver import."""
import copy,math,unittest
from score import *
class Validity(unittest.TestCase):
    def setUp(self):
        self.rs=list(load([Path('main0.gz')]))
        self.a,self.b=self.rs[:2]
    def test_work(self):
        pair(self.a,self.b)
        self.b['rhs']+=1
        with self.assertRaises(ValueError):pair(self.a,self.b)
    def test_mesh(self):
        self.b['mesh']='e'*64
        with self.assertRaises(ValueError):pair(self.a,self.b)
    def test_reject_changes(self):
        for k,val in [('fields','3'*64),('cap',5.75),('seeds',[]),('retries',1),('quality',False),
                      ('backend','cpu'),('calls',{}),('condition',1.1e6),('precision','complex64')]:
            with self.assertRaises(ValueError):pair(self.a,dict(self.b,**{k:val}))
    def test_rank(self):
        self.b['factors'][0]['max_rank']+=1
        with self.assertRaises(ValueError):pair(self.a,self.b)
    def test_nominal(self):
        z=rows(self.rs)
        self.assertEqual(z[0]['count'],6)
        self.assertEqual(aggregate(z,self.rs)['pairs'],3)
    def test_incomplete(self):
        z=rows(self.rs[:-1])
        self.assertEqual(z[0]['flag'],'incomplete')
        self.assertEqual(aggregate(z,self.rs[:-1])['status'],'incomplete')
    def test_order(self):
        self.rs[2],self.rs[3]=self.rs[3],self.rs[2]
        with self.assertRaises(ValueError):rows(self.rs)
    def test_failures(self):
        self.a['error']='MemoryError'
        self.assertEqual(rows(self.rs)[0]['flag'],'refusal')
        with self.assertRaises(ValueError):finite([0,dict(k=float('nan'))])
    def test_control(self):
        data=list(load([Path('controls0.gz')]))
        p2=next(r for r in data if r['arm']=='trial' and r['case']=='p2')
        basic(p2)
        with self.assertRaises(ValueError):basic(dict(p2,calls={'p1_fixed':1}))
    def test_dense_guard(self):
        sample=next(load([Path('audit0.gz')]))
        data=list(load([Path('controls0.gz')]))
        self.assertEqual(accuracy(sample,data)['flag'],'pass')
        sample['audit']['ref']['batches'][0]['trial']['either']=1
        self.assertEqual(accuracy(sample,data)['flag'],'over_limit')
        sample['audit']['ref']['rhs']=8
        with self.assertRaises(ValueError):accuracy(sample,data)
    def test_fields(self):
        sample=next(load([Path('audit0.gz')]))
        data=list(load([Path('controls0.gz')]))
        sample['audit']['trial']['vs_dense']['misses']=3
        self.assertEqual(accuracy(sample,data)['flag'],'over_limit')
        sample['audit']['trial']['reference_batches']=False
        with self.assertRaises(ValueError):accuracy(sample,data)
if __name__=='__main__':unittest.main()
