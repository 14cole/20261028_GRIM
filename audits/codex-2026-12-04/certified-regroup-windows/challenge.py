"""On one dedicated Windows VM run one predeclared 5.25 GiB pentagon policy."""
import hashlib
import json
import os
import platform
import sys
import subprocess
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import psutil
import scipy
from windows import PRODUCT, REVIEW, AUDIT, run, write, fields, compare

def main(mode):
    assert mode in ('stock','inner','remaining') and sys.platform=='win32'
    local=Path(__file__).resolve().parent
    baseline=Path('export').resolve()
    study=Path('study').resolve()/AUDIT
    target=Path('results').resolve()
    target.mkdir(exist_ok=True)
    for checkout, sha, paths, directory in [('product', PRODUCT, ['tools/GHOST'], baseline),
                                           ('review', REVIEW, [AUDIT], Path('study').resolve())]:
        assert subprocess.check_output(['git','-C',checkout,'rev-parse','HEAD'],text=True).strip()==sha
        archive=Path(checkout+'.zip').resolve()
        run('git','-C',checkout,'archive','--format=zip','--output='+str(archive),sha,*paths)
        with ZipFile(archive) as z:z.extractall(directory)
        archive.unlink()
    tree=baseline if mode=='stock' else Path(mode).resolve()
    if mode=='inner': run(sys.executable,str(study/'build_overlay_inner.py'),str(baseline),str(tree))
    elif mode=='remaining': run(sys.executable,str(local/'build_dense_subject.py'),str(baseline),str(tree))
    sys.path.insert(0,str(tree/'tools/GHOST'))
    from ghost_backend.twod.assembly.native import far, library_path, near, table
    assert near.available() and far.tile_library() and table.library()
    host=dict(product=PRODUCT,review=REVIEW,workflow_commit=os.environ['GITHUB_SHA'],system=platform.platform(),
         python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,psutil=psutil.__version__,
         physical=psutil.cpu_count(logical=False),logical=psutil.cpu_count(),ram_gib=psutil.virtual_memory().total/2**30,
         available_at_start_gib=psutil.virtual_memory().available/2**30,
         libraries={k:{'name':Path(library_path(k)).name,'sha256':hashlib.sha256(Path(library_path(k)).read_bytes()).hexdigest()} for k in ('near','far','table')})
    print('CHALLENGE_HOST',json.dumps(host),flush=True);write(target/'host.json',host)
    run(sys.executable,str(study/'measure.py'),str(target/'peak.json'),sys.executable,str(local/'observe.py'),
        str(study/'cert.py'),str(tree),str(study/'results/pentagon.geo'),'500',str(target/'job'),'--budget','5.25',
        *(['--recovery'] if mode=='inner' else []))
    measured=json.loads((target/'peak.json').read_text())
    assert measured['returncode']==0
    record=json.loads((target/'job.json').read_text())
    summary=dict(mode=mode,grant=5.25,outcome=record['outcome'],error=record.get('message'),quality_gate=record.get('quality_gate'),
                 certified=record.get('mesh_convergence_certified'),panels=record.get('panel_count'),nodes=record.get('linear_node_count'),
                 degree=record.get('polynomial_degree'),regroup_events=record.get('regroup_events',[]),regroup_orderings=record.get('regrouped_orderings',0),
                 elapsed=measured['wall_seconds'],peak_gib=measured['peak_tree_rss_gib'],mesh_convergence=record.get('mesh_convergence'),
                 certified_steps=[{k:s.get(k) for k in ('backend','polynomial_degree','panels','nodes','status')} for s in record.get('adaptive',{}).get('steps',[])],
                 remaining_dense_admissions=[{k:a[k] for k in ('unknowns','dense_peak_gib','budget_gib','angle_batch_size')}
                  for s in record.get('adaptive',{}).get('steps',[]) for f in (s.get('failed_backends') or []) if (a:=f.get('remaining_dense_admission'))])
    if record['outcome']=='published':
        vals=fields(target/'job.npz'); summary['comparable_references']={}
        for ref in ['pent500_13','pent500_ref_dense']:
            refinfo=json.loads((study/'results'/(ref+'.json')).read_text())
            if all(record.get(k)==refinfo.get(k) for k in ('panel_count','linear_node_count','polynomial_degree')):
                delta=compare(vals,fields(study/'results'/(ref+'.npz')))
                summary['comparable_references'][ref]=delta
    write(target/'summary.json',summary)
    print('CHALLENGE_RESULT',json.dumps(summary),flush=True)
    # A reported numerical or resource refusal is a measured study outcome.
    if record['outcome']=='published':
        assert summary['certified'] and summary['quality_gate']
        for errs in summary['comparable_references'].values(): assert max(errs.values())<1e-9

if __name__=='__main__':main(sys.argv[1])
