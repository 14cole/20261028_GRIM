"""Run one supervised worker over archived inputs. Invoke with IDs to reproduce."""
import csv,json,sys,multiprocessing as mp
from zipfile import ZipFile
from pathlib import Path
CASES=list(csv.DictReader(open('seeds.csv')))

def worker(pipe):
    from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
    from ghost_backend.geometry.validation import GeometryAudit
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey,solve_bistatic_rcs_2d_survey
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor_survey
    from identities import identities
    import numpy as np
    f=ZipFile('extra.zip' if 'extra' in sys.argv else 'drawings.zip')
    def compute(i):
        case=CASES[i]
        stage='parse'
        mode=case['mode']
        bor=mode=='bor'
        units='inches' if 'extra' in sys.argv else case['units']
        scale=.0254 if units=='inches' else 1.
        try:
            parsed=parse_geometry(f.read(case['file']).decode())
            stage='audit'
            found,_=GeometryAudit(*parsed[1:],material_dir='.',mode=mode,meters_scale=scale).run()
            errors=[msg for status,_,msg in found if status=='ERROR']
            if errors:return dict(stage=stage,error=' | '.join(errors))
            stage='solve'
            snap=build_geometry_snapshot(*parsed)
            looks=np.arange(0,181 if bor else 360,15).tolist()
            bi=not bor and case['action']=='base'
            options=dict(assembly_threads=1,blas_threads=1,mesh_strategy='global')
            if bor:
                out=solve_monostatic_rcs_bor_survey(snap,[1.],looks,geometry_units=units,workers=1)
            elif bi:
                out=solve_bistatic_rcs_2d_survey(snap,[1.],looks,looks,units,execution_options=options)
            else:
                out=solve_monostatic_rcs_2d_survey(snap,[1.],looks,units,execution_options=options)
            stage='fields'
            data=dict(stage='solved',power_error=0.)
            for pol in ('VV','HH'):
                samples=out['co_solved_samples'][pol]
                B=np.array([complex(x['rcs_amp_real'],x['rcs_amp_imag']) for x in samples])
                power=np.array([x['rcs_linear'] for x in samples])
                assert np.isfinite(B).all() and np.isfinite(power).all() and (power>=0).all()
                expect=abs(B)**2*(4*np.pi if bor else .299792458/(8*np.pi))
                data['power_error']=float(max(data['power_error'],np.max(abs(power-expect))/np.max(power)))
                if bi:
                    B=B.reshape(len(looks),-1)
                    data[pol+'_matrix']=[B.real.tolist(),B.imag.tolist()]
                    data[pol+'_laws']=identities(B)
                    B=B.diagonal()
                assert len(B)==len(looks)
                data[pol]=[B.real.tolist(),B.imag.tolist()]
            return data
        except (ValueError,RuntimeError) as e:
            return dict(stage=stage,error=str(e))
        except Exception as e:
            return dict(stage='crash',error=stage+' '+repr(e))
    while True:
        i=pipe.recv()
        if i is None:break
        pipe.send(compute(i))

def run(indices,handle):
    proc=None
    for k,i in enumerate(indices):
        if proc is None:
            pipe,child=mp.Pipe()
            proc=mp.Process(target=worker,args=(child,))
            proc.start()
            child.close()
        try:
            pipe.send(i)
            if pipe.poll(90): result=pipe.recv()
            else:
                result=dict(stage='hung',error='90 seconds')
                proc.kill();proc.join();proc=None
        except (BrokenPipeError,EOFError,ConnectionError):
            proc.join()
            result=dict(stage='crash',error='worker exit '+str(proc.exitcode))
            proc=None
        print(json.dumps(dict(id=i,**result),separators=(',',':')),file=handle,flush=True)
        if k%500==0 or i<123: print(k,i,result['stage'],str(result.get('error',''))[:120],file=sys.stderr,flush=True)
    if proc:
        pipe.send(None);proc.join()
if __name__=='__main__':
    if 'extra' in sys.argv:
        with open('extra.jsonl','w') as handle:run(range(43,115),handle)
    elif len(sys.argv)>1:
        run(list(map(int,sys.argv[1:])),sys.stdout)
    else:
        order=list(range(123,10000))+list(range(123))
        path=Path('results.jsonl')
        done={json.loads(s)['id'] for s in path.open()} if path.exists() else set()
        with path.open('a') as f:run([i for i in order if i not in done],f)
