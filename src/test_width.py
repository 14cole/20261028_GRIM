"""Checks of the actual patched scheduler helpers and admission logic."""
import unittest,random,math,os,sys
from unittest.mock import patch
sys.path.insert(0,os.environ['G'])
from ghost_backend.execution import frequency_sweep as fs
def rec(frequency,work,memory,cpus=1):
    return dict(frequency=frequency,cost=work,memory_gib=memory,cpus=cpus,
                angle_batch_size=256,temporary_disk_bytes=0,selection={'selected':'dense'})
class Plans(unittest.TestCase):
    def setUp(self):
        self.first=[rec(i,c,m) for i,(c,m) in enumerate([(19,1.1),(14,1.0),(5,.59),(3,.59),(2,.59)])]
        self.alt=[dict(r,cpus=2,cost=r['cost']/2) for r in self.first]
        self.plan=(3,1.8,self.first)
        self.opts={'assembly_threads':4,'blas_threads':4}
    def decide(self,plan=None,options=None):
        data=plan or self.plan
        return fs._compare_dense_width(data,dict(frequencies_ghz=list(range(5))),options or self.opts,3.3,4)
    def test_span(self):
        self.assertEqual(fs._dispatch_span(self.first,3,1.8),33.)
        self.assertEqual(fs._dispatch_span(self.first,2,2.3),22.)
        self.assertEqual(fs._dispatch_span(self.first,3,1.0),math.inf)
    def test_reprice(self):
        with patch.object(fs,'_plan',return_value=self.alt) as f:
            count,available,jobs=self.decide()
            self.assertEqual((count,available),(2,2.3))
            self.assertIs(jobs,self.alt)
            self.assertEqual(f.call_args.args[4:],(2,2.3,4))
    def test_tight_grant_and_drift(self):
        for change in (dict(temporary_disk_bytes=1),dict(selection={'selected':'compressed'}),
                       dict(angle_batch_size=128),dict(memory_gib=20.)):
            q=[dict(self.alt[0],**change)]+self.alt[1:]
            with patch.object(fs,'_plan',return_value=q):
                self.assertIs(self.decide(),self.plan)
        for alt in ([],self.alt[:-1]):
            with patch.object(fs,'_plan',return_value=alt):
                self.assertIs(self.decide(),self.plan)
    def test_exceptions(self):
        with patch.object(fs,'_plan',side_effect=MemoryError):
            self.assertIs(self.decide(),self.plan)
        with patch.object(fs,'_plan',side_effect=InterruptedError):
            self.assertRaises(InterruptedError,self.decide)
    def test_protected(self):
        with patch.object(fs,'_plan',side_effect=AssertionError):
            for bad in (dict(temporary_disk_bytes=1),dict(selection=None),dict(cost=math.nan)):
                p=(3,1.8,[dict(self.first[0],**bad)]+self.first[1:])
                self.assertIs(self.decide(p),p)
            self.assertIs(self.decide(options=dict(self.opts,blas_threads=1)),self.plan)
            p=(3,2.,[rec(f,1,.5) for f in range(5)])
            self.assertIs(self.decide(p),p)
    def test_extra(self):
        data=[r.copy() for r in self.first]
        fs._fund_copy_slack(data,3,1.8)
        self.assertEqual(data,self.first)
        fs._fund_copy_slack(data,2,2.3)
        self.assertGreater(data[0]['memory_gib'],1.1)
        self.assertLessEqual(data[0]['memory_gib']+data[1]['memory_gib'],2.3)
        for bad in (dict(selection=None),dict(temporary_disk_bytes=10),dict(selection={'selected':'compressed'})):
            data=[dict(self.first[0],**bad)]+self.first[1:]
            fs._fund_copy_slack(data,2,3.5)
            self.assertEqual(data[0]['memory_gib'],1.1)
    def test_random_caps(self):
        rng=random.Random(567382)
        for _ in range(2000):
            n=rng.randint(2,32)
            w=rng.randint(2,n)
            rows=[rec(i,rng.random(),.125+rng.random()*2) for i in range(n)]
            initial=[r['memory_gib'] for r in rows]
            peak=sum(sorted(initial,reverse=True)[:w])
            avail=peak*rng.uniform(.5,1.8)
            fs._fund_copy_slack(rows,w,avail)
            current=[r['memory_gib'] for r in rows]
            self.assertTrue(all(0<=a-b<=.2500000001 for a,b in zip(current,initial)))
            if peak>=avail:self.assertEqual(current,initial)
            else:self.assertLessEqual(sum(sorted(current,reverse=True)[:w]),avail+1.e-10)
if __name__=='__main__':unittest.main()
