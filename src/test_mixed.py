"""Exercise the actual scheduler helpers in a disposable export."""
import math, random, unittest, copy
from unittest.mock import patch
from ghost_backend.execution import frequency_sweep as fs

def item(i,mode,size,cost,threads=1):
    return dict(frequency=i,selection={'selected':mode},memory_gib=size,cost=cost,cpus=threads,
                angle_batch_size=256,temporary_disk_bytes=0)
def options(**kwargs):
    return dict(dict(assembly_threads=4,blas_threads=4),**kwargs)
def alt(records):
    return [dict(r,cpus=2,cost=r['cost']/2) for r in records]
class TestMix(unittest.TestCase):
    def setUp(self):
        self.r=[item(i,'compressed' if i<4 else 'dense',2.3 if i<4 else .49,10 if i<4 else .5) for i in range(8)]
        self.f=(4,5.,self.r)
        self.a=dict(frequencies_ghz=list(range(8)))
    def decide(self,records=None,p=None,opts=None,cores=4):
        if p is None:p=alt(self.r)
        with patch.object(fs,'_plan',return_value=p):
            return fs._mixed_plan(self.f if records is None else records,self.a,opts or options(),7.,cores)
    def test_work(self):
        self.assertAlmostEqual(fs._mixed_finish(self.r,4,5.,{i:r['cost'] for i,r in enumerate(self.r)}),20.5)
        self.assertEqual(fs._mixed_finish(self.r,2,2.,{i:1 for i in range(8)}),math.inf)
        ans=self.decide()
        self.assertEqual(ans[0],2)
        self.assertGreater(ans[2][-1]['memory_gib'],.49)
        self.assertLessEqual(sum(sorted((r['memory_gib'] for r in ans[2]),reverse=True)[:2]),ans[1])
    def test_skip(self):
        for k in (1,2,3,5,8,16,64):
            self.assertIs(self.decide(cores=k),self.f)
        for opts in (options(assembly_threads=1),options(blas_threads=1)):
            self.assertIs(self.decide(opts=opts),self.f)
        for mode in ('compressed','dense'):
            f=(4,5.,[dict(r,selection={'selected':mode}) for r in self.r])
            self.assertIs(self.decide(f),f)
        f=(4,20.,self.r)
        with patch.object(fs,'_plan',side_effect=AssertionError):
            self.assertIs(fs._mixed_plan(f,self.a,options(),22.,4),f)
    def test_no_drift(self):
        for delta in [dict(selection=None),dict(selection={'selected':'dense'}),dict(temporary_disk_bytes=200),
                      dict(angle_batch_size=128),dict(cost=math.inf),dict(cost=math.nan),dict(memory_gib=8.),
                      dict(cpus=1),dict(frequency=1)]:
            a=alt(self.r)
            a[0].update(delta)
            self.assertIs(self.decide(p=a),self.f)
        self.assertIs(self.decide(p=alt(self.r)[:-1]),self.f)
        self.assertIs(self.decide(p=[dict(r,cost=20.) for r in alt(self.r)]),self.f)
    def test_exceptions(self):
        with patch.object(fs,'_plan',side_effect=MemoryError):
            self.assertIs(fs._mixed_plan(self.f,self.a,options(),7.,4),self.f)
        with patch.object(fs,'_plan',side_effect=InterruptedError):
            self.assertRaises(InterruptedError,fs._mixed_plan,self.f,self.a,options(),7.,4)
    def test_random(self):
        rng=random.Random(3704)
        accepted=0
        for k in range(3000):
            n=rng.randint(5,25)
            room=rng.uniform(2.,12.)
            count=rng.randint(1,n-1)
            raw=[item(i,'compressed' if i<count else 'dense',room*rng.uniform(.05,.8),rng.uniform(.01,12)) for i in range(n)]
            for r in raw[-4:]:r['memory_gib']*=.22
            raw.sort(key=lambda r:-r['cost'])
            funding=(4,room,raw)
            before=copy.deepcopy(raw)
            future=alt(raw)
            for r in future:
                r['memory_gib']*=rng.uniform(1.,1.32)
                if r['selection']['selected']=='dense' and rng.random()<.2:r['paired_memory_gib']=r['memory_gib']*1.1
            baseline=copy.deepcopy(future)
            with patch.object(fs,'_plan',return_value=future):
                ans=fs._mixed_plan(funding,dict(frequencies_ghz=range(n)),options(),room+2,4)
            self.assertEqual(before,raw)
            if ans is funding:continue
            accepted+=1
            w,b,jobs=ans
            self.assertEqual((w,b),(2,(room+2)-1))
            self.assertTrue(all(0<r['memory_gib']<=b and r['cpus']==2 for r in jobs))
            self.assertGreaterEqual(min(x['memory_gib']-y['memory_gib'] for x,y in zip(jobs,baseline)),0)
            self.assertLessEqual(sum(sorted(x['memory_gib'] for x in jobs)[:2]),b)
            if jobs!=baseline:
                for i,x in enumerate(jobs):
                    if x['selection']['selected']!='dense':continue
                    for j,y in enumerate(jobs):
                        if j!=i:
                            self.assertLessEqual(sum(max(z.get('paired_memory_gib',0),z['memory_gib']) for z in (x,y)),b+1e-12)
            self.assertEqual([x['frequency'] for x in jobs],[x['frequency'] for x in before])
        self.assertTrue(0<accepted<3000)
        print('random grants, proposed / held',accepted,3000-accepted)
if __name__=='__main__': unittest.main()
