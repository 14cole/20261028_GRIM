from pathlib import Path
import subprocess,sys,os,time,json
root=Path(__file__).resolve().parent
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
for k in (8,32,64):
    for method,m,z,g in [('reference',180,4.,2.),('checkref',144,3.5,1.8),('hna',140,3.5,2.)]:
        key=f'rectangle-k{k}-{method}'
        cfg=root/'cases'/(key+'.json')
        cfg.write_text(json.dumps(dict(vertices=[[-1.,-.4],[1.,-.4],[1.,.4],[-1.,.4]],k=k,
                    method=method,margin=m,qfactor=z,grade=g),indent=2)+'\n')
        out=root/'results'/key
        tic=time.perf_counter()
        subprocess.run([sys.executable,str(root/'rectangle.py'),str(cfg),str(out)],env=env,check=True)
        elapsed=time.perf_counter()-tic
        j=out.with_suffix('.json')
        d=json.loads(j.read_text());d['process_launch_to_exit_s']=elapsed;j.write_text(json.dumps(d,indent=2)+'\n')
        print(key,d['dofs'],elapsed,flush=True)
