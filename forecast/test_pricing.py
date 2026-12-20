"""In-process #78 forecast experiment. Run from the pinned tree's tools/GHOST."""
import sys,unittest,random,contextlib,contextvars
from unittest.mock import patch
from pathlib import Path
sys.path[:0]=[str(Path.cwd()),str(Path.cwd()/'tests')]
from ghost_backend.execution import frequency_retry as fr, selection, options
from ghost_backend.twod.samples import compact_samples
from test_twod_frequency_retry import LocalRetryTests
base=fr._result_estimate
preflight=fr._preflight
counter=contextvars.ContextVar("pair_count")
hold=int(sys.argv[1])
def trial(*a,**kw):
    t=counter.set(0)
    try:return preflight(*a,**kw)
    finally:counter.reset(t)
def price(n,plan):
    value=base(n,plan)
    if plan['selected']=='compressed' and plan['candidates']['compressed'].get('hmatrix'):
        i=counter.get(0)
        counter.set(i+1)
        value+=8192*(i>=hold)
    return value
class Check(unittest.TestCase):
    def test_mixed_prefix(self):
        rng=random.Random(917)
        profile=options.automatic_options(3.)
        plans=[dict(selected='dense'),dict(selected='compressed',candidates={'compressed':{}}),
               dict(selected='compressed',candidates={'compressed':{'hmatrix':True}})]
        for n in (1,7,360,361,1024):
            for usecompact in (False,True):
                ctx=compact_samples() if usecompact else contextlib.nullcontext()
                with ctx:
                    for repeat in range(10):
                        order=[rng.randrange(3) for _ in range(rng.randint(5,70))]
                        count=0
                        def select(*args,**kwargs):
                            nonlocal count
                            expected=sum(base(n,plans[i]) for i in order[:count])+8192*max(0,order[:count].count(2)-hold)
                            self.assertEqual(round((3.-options.allocated_memory_budget())*2**29),expected)
                            count+=1
                            return plans[order[count-1]]
                        with patch.object(selection,'select_backend',select):
                            fr._preflight(dict(elevations_deg=range(n),frequencies_ghz=range(1,len(order)+1)),profile,3.,lambda:None)
                        self.assertEqual(count,len(order))
                        self.assertIsNone(options.allocated_memory_budget())
                        self.assertIsNone(counter.get(None))
if __name__=='__main__':
    with patch.object(fr,'_preflight',trial),patch.object(fr,'_result_estimate',price):
        suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(c) for c in (Check,LocalRetryTests))
        result=unittest.TextTestRunner(verbosity=1).run(suite)
        if hold==0:
            assert not result.errors and len(result.failures)==1
            assert result.failures[0][0]._testMethodName=='test_mixed_preflight_accumulates_each_backend_once'
            print('Only the pinned 192 KiB assertion failed. Report separately.')
        else:assert result.wasSuccessful()
