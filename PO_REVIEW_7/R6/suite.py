"""Run the unmodified 173 submission tests or the 15 review tests in a disposable export."""
import sys,os,time,resource,json,unittest,csv
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=Path(os.environ['GRIM_ROOT']).resolve()
assert (ROOT/'GRIM_Backend/po/calculation/mesh_estimate.py').exists()
assert not (ROOT/'.git').exists()
OUT=HERE/sys.argv[1]
kind=sys.argv[2]
OUT.mkdir(exist_ok=True)
sys.path[:0]=[str(ROOT),str(ROOT/'tools/GHOST')]
os.chdir(ROOT)

def submission():
    from ghost_backend.execution import options
    names=['GRIM_Backend.tests.test_'+x for x in ['assembly_mesh','assembly_round_body','po_solver']]
    if kind=='isolated':
        names=[names[0]+'.SharedLooks']
    suite=unittest.defaultTestLoader.loadTestsFromNames(names)
    class Record(unittest.TestResult):
        def startTest(self,test):
            super().startTest(test)
            self.status='pass'
            self.start=time.process_time()
        def addFailure(self,test,err):
            super().addFailure(test,err)
            self.status='failure'
            print(test.id(),self.failures[-1][1],flush=True)
        def addSubTest(self,test,subtest,err):
            super().addSubTest(test,subtest,err)
            if err is not None:
                self.status='failure'
                print(subtest.id(),str(err[1]),flush=True)
        def addSkip(self,test,why):
            super().addSkip(test,why)
            self.status='skip'
            print(test.id(),why,flush=True)
        def addError(self,test,err):
            super().addError(test,err)
            self.status='error'
            print(test.id(),self.errors[-1][1],flush=True)
        def stopTest(self,test):
            writer.writerow([test.id(),self.status,time.process_time()-self.start])
            fp.flush()
            super().stopTest(test)
    result=Record()
    with (OUT/(kind+'.csv')).open('w',newline='') as fp:
        writer=csv.writer(fp,lineterminator='\n')
        writer.writerow(['test','outcome','cpu_s'])
        suite.run(result)
    print('Run',result.testsRun,'failed',len(result.failures),'errors',len(result.errors),'skipped',len(result.skipped),flush=True)
    assert result.testsRun==(5 if kind=="isolated" else 173) and not result.errors and not result.skipped

if __name__=='__main__':
    start,cpu=time.perf_counter(),time.process_time()
    if kind=='strict':
        sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_3/R2'))
        import run
        sys.argv=[sys.argv[0],'--write',str(OUT)]
        assert run.main() in (0,1)
    else:
        submission()
    for name,mod in list(sys.modules.items()):
        if name.split('.')[0] in ('GRIM_Backend','ghost_backend') and getattr(mod,'__file__',None):
            assert Path(mod.__file__).resolve().is_relative_to(ROOT),name
    cost=dict(cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-start,
              peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    (OUT/(kind+'_cost.json')).write_text(json.dumps(cost,indent=2)+'\n')
