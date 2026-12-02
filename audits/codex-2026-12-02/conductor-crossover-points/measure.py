"""Paired unprofiled public solves with relative complex-field checks and native team evidence."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

import numpy as np
import psutil


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def max_error(reference, candidate):
    return {pol:float(np.max(np.abs(reference[pol]-candidate[pol])) / np.max(np.abs(reference[pol])))
            for pol in ('TE','TM')}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('product',type=Path)
    p.add_argument('prof',type=Path)
    p.add_argument('out',type=Path)
    p.add_argument('--cpus',type=int,required=True)
    a=p.parse_args()
    a.product, a.out = a.product.resolve(), a.out.resolve()
    a.out.mkdir()
    (a.out/'fields').mkdir()
    (a.out/'diagnostics').mkdir()
    (a.out/'working').mkdir()
    sys.path.insert(0,str(a.product/'tools/GHOST'))
    from ghost_backend.twod.assembly import native
    from ghost_backend.twod.assembly.native import near, far, table
    kernels={}
    for k,probe in [('near',near._dll),('far',far.library),('table',table.library)]:
        path=Path(native.library_path(k))
        assert probe() is not None,k
        kernels[k]=dict(filename=path.name,sha256=sha(path))
    affinity=sorted(os.sched_getaffinity(0))
    physical={(Path('/sys/devices/system/cpu')/f'cpu{c}/topology/thread_siblings_list').read_text().strip() for c in affinity}
    from ghost_backend.execution.options import fresh_cpu_budget
    def optional_text(path):
        return path.read_text().strip() if path.is_file() else None
    cpu_max=optional_text(Path('/sys/fs/cgroup/cpu.max'))
    capacity=min(len(affinity),fresh_cpu_budget())
    assert capacity>=a.cpus, (capacity,a.cpus)
    model=next(line.partition(':')[2].strip() for line in Path('/proc/cpuinfo').read_text().splitlines() if line.startswith('model name'))
    host=dict(product=subprocess.check_output(['git','-C',str(a.product),'rev-parse','HEAD'],text=True).strip(),
        platform=platform.platform(),provider=Path('/sys/class/dmi/id/sys_vendor').read_text().strip(),
        product_name=Path('/sys/class/dmi/id/product_name').read_text().strip(),cpu_model=model,
        physical_cores_in_affinity=len(physical),affinity=affinity,available_cpu_slots=capacity,cpu_max=cpu_max,
        ram_bytes=psutil.virtual_memory().total,memory_max=optional_text(Path('/sys/fs/cgroup/memory.max')),
        requested_cpus=a.cpus,kernels=kernels,
        driver_sha256=sha(a.prof))
    output=dict(host=host,pairs=[])
    reference={}
    driver_env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'}
    # Mirror both geometry order and every backend pair in the second half.
    for round_no,sizes in ((1,[4000,5000,8000]),(2,[8000,5000,4000])):
        for size in sizes:
            geo=Path(__file__).resolve().parent/'fixtures'/f'p{size}.geo'
            modes=['dense','compressed'] if size!=5000 else ['compressed','dense']
            if round_no==2:
                modes.reverse()
            records, fields={},{}
            for mode in modes:
                label=f'r{round_no}-{size}-{mode}'
                prefix=a.out/'working'/label
                command=[sys.executable,str(a.prof),'--root',str(a.product),'--geo',str(geo),
                         '--freq','2','--factorization',mode,'--basis','1','--angles','180',
                         '--cpus',str(a.cpus),'--noprofile','--out',str(prefix)]
                start=time.monotonic()
                subprocess.run(command,check=True,env=driver_env)
                wall=time.monotonic()-start
                raw=json.loads(prefix.with_suffix('.json').read_text())
                m=json.loads(prefix.with_suffix('.meta.json').read_text())
                assert m['quality_gate']['passed'] and m['panel_count']==size and m['polynomial_degree']==1
                assert m['linear_backend']==('cpu' if mode=='dense' else 'cpu_hmatrix'), (size,mode,m['linear_backend'])
                all_blas=m['linear_algebra_execution']
                assert max(row['matrix_size'] for row in all_blas)==size
                threads=sorted({p['num_threads'] for t in all_blas for p in t['pools']})
                assert threads and min(threads)>=1 and max(threads)<=a.cpus and 1<=m['execution_threads']['assembly']<=a.cpus
                path=prefix.with_suffix('.npz')
                with np.load(path,allow_pickle=False) as arrays:
                    fields[mode]={channel:arrays[channel] for channel in ('TE','TM')}
                assert all(v.shape==(180,) and np.isfinite(v).all() and np.max(np.abs(v))>0 for v in fields[mode].values())
                records[mode]=dict(solve_seconds=raw['wall'],process_to_fields_seconds=wall,rss_mib=raw['peak_rss_mib'],
                    cpu_user_seconds=raw['cpu_user'],cpu_sys_seconds=raw['cpu_sys'],reported_backend=m['linear_backend'],
                    assembly_threads=m['execution_threads']['assembly'],blas_pool_threads=threads,confirmed_unknowns=size,
                    residual=m['residual_norm_max'],quality_pass=True,field_file_sha256=sha(path))
                if size in reference:
                    records[mode]['against_first_dense']=max_error(reference[size],fields[mode])
                path.replace(a.out/'fields'/f'{label}.npz')
                (a.out/'diagnostics'/f'{label}.json').write_text(json.dumps(dict(
                    stages=raw['runtime_profile'],quality=m['quality_gate'],
                    matrix_team_records=all_blas,source_geometry_sha256=sha(geo)),indent=2)+'\n')
            errors=max_error(fields['dense'],fields['compressed'])
            reference.setdefault(size,fields['dense'])
            pair=dict(size=size,round=round_no,order=modes,records=records,max_normalized_field_error=errors)
            output['pairs'].append(pair)
            (a.out/'summary.json').write_text(json.dumps(output,indent=2)+'\n')
            print(size,round_no,{k:round(r['solve_seconds'],2) for k,r in records.items()},errors,flush=True)
            assert max(errors.values())<1e-8
            assert all(max(r.get('against_first_dense',{'noop':0}).values())<1e-8 for r in records.values())


if __name__=='__main__':
    main()
