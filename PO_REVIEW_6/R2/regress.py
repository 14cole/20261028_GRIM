"""Run submitted Joints checks on the trial. Exclude the separate BOR benchmark."""
import io,csv,unittest
from body import HERE,origin,trial,time,sys
from ghost_backend.execution import options
options.fresh_cpu_budget=lambda **kw:1
from GRIM_Backend.tests.test_assembly_mesh import Joints

if __name__=='__main__':
    mode=sys.argv[1]
    assert mode in ('ribbon','base')
    origin()
    with trial(mode),open(HERE/f'{mode}_tests.csv','w') as file:
        writer=csv.writer(file,lineterminator='\n')
        writer.writerow(['method','test','ran','failure_count','errors','cpu_s'])
        for name in unittest.defaultTestLoader.getTestCaseNames(Joints):
            if name=='test_nearer_to_the_exact_solution':continue
            text=io.StringIO()
            start=time.process_time()
            out=unittest.TextTestRunner(stream=text).run(Joints(name))
            print(mode,name,out.wasSuccessful(),round(time.process_time()-start,3),flush=True)
            if not out.wasSuccessful():print(text.getvalue(),flush=True)
            writer.writerow([mode,name,out.testsRun,len(out.failures),len(out.errors),time.process_time()-start])
            file.flush()
