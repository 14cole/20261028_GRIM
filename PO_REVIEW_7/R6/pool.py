"""Record worker ownership across two unmodified classes in one interpreter."""
from pathlib import Path
import os,sys,multiprocessing,unittest,json,time
ROOT=Path(os.environ['GRIM_ROOT']).resolve()
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'tools/GHOST')]
os.chdir(ROOT)
if __name__=='__main__':
    from ghost_backend.bor import near_parallel as near
    from GRIM_Backend.tests import test_assembly_mesh as mesh
    assert Path(mesh.__file__).resolve().is_relative_to(ROOT)
    assert Path(near.__file__).resolve().is_relative_to(ROOT)
    data={}
    def snapshot(label):
        active=sorted(proc.pid for proc in multiprocessing.active_children())
        owner=near._PERSISTENT['executor']
        pool=sorted(owner._processes) if owner is not None else []
        data[label]=dict(children=active,ghost=pool)
        print(label,data[label],flush=True)
        assert active==pool
        return active
    def run(name,label):
        suite=unittest.defaultTestLoader.loadTestsFromName(name,mesh)
        start=time.perf_counter()
        r=unittest.TestResult()
        suite.run(r)
        assert not r.errors and not r.skipped
        data[label]=dict(count=r.testsRun,failed=[case.id() for case,msg in r.failures],wall_s=time.perf_counter()-start)
        print(label,data[label],flush=True)
        return r
    assert not snapshot('initial')
    try:
        assert run('Joints.test_nearer_to_the_exact_solution','joints').wasSuccessful()
        kept=snapshot('after_joints')
        r=run('SharedLooks','first')
        assert len(r.failures)==(5 if kept else 0)
        for case,message in r.failures:
            assert 'multiprocessing.active_children()' in message
            assert all('pid='+str(pid)+' ' in message for pid in kept)
        assert snapshot('after_first')==kept
    finally:
        near.close_near_process_pool()
    assert not snapshot('after_close')
    assert run('SharedLooks','second').wasSuccessful()
    assert not snapshot('final')
    (HERE/'pool.json').write_text(json.dumps(data,indent=2)+'\n')
