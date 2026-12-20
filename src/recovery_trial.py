"""Exercise fresh solves with captured inputs, persisted per-frequency completions and restart reading."""
from pathlib import Path
import os,json,time,tempfile,sys,threading
import numpy as np
from run import solver,setup,execution_scope,compact_samples,automatic_options,run_fresh,sample
from ghost_backend.execution.recovery import RecoveryRun
def trial(case,arm):
    r=json.loads(Path('raw',case+'-main1.json').read_text())
    s,d,u=setup(r['name'])
    f=r['f']
    args=dict(geometry_snapshot=s,material_base_dir=d,geometry_units=u,frequencies_ghz=f,
              elevations_deg=list(range(361)),strict_quality_gate=False,compute_condition_number=True)
    opts=dict(automatic_options(r['budget']),mesh_strategy='global',assembly_threads=4,blas_threads=4,
              angle_batch_size=256,rhs_compression='auto',factorization='automatic')
    done=[]
    mem=[]
    stop=threading.Event()
    def observe():
        while not stop.is_set():
            mem.append(sample())
            stop.wait(.10)
    with tempfile.TemporaryDirectory() as td,execution_scope(opts,limit_blas=True),compact_samples():
        rec=RecoveryRun.create(td,args,opts,'double',False)
        monitor=threading.Thread(target=observe,daemon=True)
        monitor.start()
        try:
            t=time.perf_counter()
            output=run_fresh(solver,args,opts,'double',False,frequency_workers='auto',recovery=rec,
                             on_frequency_complete=lambda freq,result:done.append(freq))
            elapsed=time.perf_counter()-t
        finally:
            stop.set();monitor.join()
        info=output['metadata']['frequency_execution']
        rows=RecoveryRun.open(rec.directory)
        rows.verify_inputs()
        assert rows.completed()==f and sorted(done)==sorted(f)
        records=[rows.load(freq) for freq in f]
        assert all(x['metadata']['quality_gate']['passed'] for x in records)
        values=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for x in records for v in x['samples']]).reshape(len(f),361,2)
        assert [(v['frequency_ghz'],v['theta_inc_deg'],v['polarization']) for x in records for v in x['samples']]==[(fq,a,p) for fq in f for a in range(361) for p in ('VV','HH')]
        expected=np.load('raw/'+case+'-fund1.npy')
        error=float(np.max(abs(values-expected)/np.max(abs(expected),axis=1,keepdims=True)))
        assert np.isfinite(error) and error<1e-10
        data=dict(case=case,arm=arm,wall_s=elapsed,cpu=info['cpu_budget'],workers=info['workers'],
                  active=info['maximum_active_workers'],cap=r['budget'],reserved=info['peak_reserved_gib'],
                  peak_mib=np.max(mem,axis=0).tolist(),frequencies=f,vs_fund=error,callbacks=done,
                  backends=[x['metadata']['linear_backend'] for x in records],
                  attempts=[len(x['metadata']['backend_selection'].get('failed_attempts',[])) for x in records])
        assert data['reserved']<=data['cap']
        with Path('tables',f'recovery-{case}-{arm}.json').open('x') as out:json.dump(data,out,allow_nan=False)
        print(case,arm,elapsed,error,data['attempts'],flush=True)
if __name__=='__main__':trial(*sys.argv[1:])
