"""Check the submitted Joints round-body comparison in isolation."""
from regress import time,csv,trial,unittest,HERE,Joints,origin,io

if __name__=='__main__':
    origin()
    with open(HERE/'bor_tests.csv','w') as file:
        writer=csv.writer(file,lineterminator='\n')
        writer.writerow(['method','test','ran','failure_count','errors','cpu_s'])
        for mode in ['base','ribbon']:
            name='test_nearer_to_the_exact_solution'
            with trial(mode):
                stream=io.StringIO()
                start=time.process_time()
                result=unittest.TextTestRunner(stream=stream).run(Joints(name))
                writer.writerow([mode,name,result.testsRun,len(result.failures),len(result.errors),
                                 time.process_time()-start])
                file.flush()
                print(mode,stream.getvalue(),flush=True)
