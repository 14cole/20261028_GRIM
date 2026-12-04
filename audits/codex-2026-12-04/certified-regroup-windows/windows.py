"""Run one certified fixture twice on a native Windows runner. Invoke from its experiment workspace."""
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
from zipfile import ZipFile

import numpy as np
import psutil
import scipy

PRODUCT = '5d39208da8635c4390de291b92991aed0ff39937'
REVIEW = 'b25a308068135c79c6cefb19c9472f11920cb38e'
AUDIT = 'audits/claude-2026-12-04/certified-retry'

def run(*args):
    subprocess.run(args, check=True)

def write(path, record):
    path.write_text(json.dumps(record, indent=2, default=str), encoding='utf-8')

def fields(name):
    with np.load(name) as file:
        result = {}
        for channel in ('TE', 'TM'):
            a = file[channel]
            if a.shape != (180,) or not np.iscomplexobj(a) or not np.isfinite(a).all():
                raise ValueError(f'Unexpected {channel} fields in {name}: {a.shape}')
            result[channel] = a
        return result

def compare(candidate, reference):
    return {k:float(abs(candidate[k]-reference[k]).max()/abs(reference[k]).max()) for k in reference}

def attempts(record):
    return [[s['polynomial_degree'], s['panels'], s['nodes'], s['backend'], s['status'],
             [f['backend'] for f in (s.get('failed_backends') or [])]]
            for s in record.get('adaptive', {}).get('steps', [])]

def main(fixture):
    assert sys.platform == 'win32'
    if fixture not in ('pentagon', 'chevron'):
        raise ValueError(fixture)
    freq = 500 if fixture == 'pentagon' else 410
    ref = 'pent500_ref_dense' if fixture == 'pentagon' else 'chev410_6'
    base, overlay = Path('export').resolve(), Path('overlay').resolve()
    out = Path('results').resolve()
    out.mkdir(exist_ok=True)
    for checkout, sha, paths, directory in (
        ('product', PRODUCT, ['tools/GHOST'], base),
        ('review', REVIEW, [AUDIT], Path('study').resolve())
    ):
        assert subprocess.check_output(['git', '-C', checkout, 'rev-parse', 'HEAD'], text=True).strip() == sha
        archive = (Path.cwd() / (checkout + '.zip')).resolve()
        run('git','-C',checkout,'archive','--format=zip','--output='+str(archive),sha,*paths)
        with ZipFile(archive) as z:
            z.extractall(directory)
        archive.unlink()

    study = Path('study').resolve() / AUDIT
    run(sys.executable, str(study/'build_overlay_inner.py'), str(base), str(overlay))
    sys.path.insert(0, str(base/'tools/GHOST'))
    from ghost_backend.twod.assembly.native import far, library_path, near, table
    assert near.available() and far.tile_library() and table.library()
    host = dict(product=PRODUCT, review=REVIEW, workflow_commit=os.environ['GITHUB_SHA'],
                fixture=fixture, system=platform.platform(), python=platform.python_version(),
                numpy=np.__version__, scipy=scipy.__version__, psutil=psutil.__version__,
                logical=psutil.cpu_count(), physical=psutil.cpu_count(logical=False),
                ram_gib=psutil.virtual_memory().total/2**30, threads=os.environ['OPENBLAS_NUM_THREADS'],
                libraries={k:dict(name=Path(library_path(k)).name, sha256=hashlib.sha256(Path(library_path(k)).read_bytes()).hexdigest())
                           for k in ('near','far','table')})
    print('WINDOWS_HOST', json.dumps(host),flush=True)
    write(out/'host.json',host)
    g = study/'results'/(fixture+'.geo')
    reference = fields(study/'results'/(ref+'.npz'))
    reference_record = json.loads((study/'results'/(ref+'.json')).read_text())
    records, products, summary = {}, {}, dict(reference=ref,geometry_sha256=hashlib.sha256(g.read_bytes()).hexdigest())
    for label, tree, extra in [('stock',base,[]),('inner',overlay,['--recovery'])]:
        target = out/label
        measurement = out/(label+'.peak.json')
        start=time.monotonic()
        run(sys.executable,str(study/'measure.py'),str(measurement),sys.executable,str(study/'cert.py'),
            str(tree),str(g),str(freq),str(target),'--budget','6',*extra)
        elapsed=time.monotonic()-start
        peak=json.loads(measurement.read_text())
        if peak['returncode'] != 0:
            raise RuntimeError(f'{label} process exited with code {peak["returncode"]}')
        rec = json.loads(target.with_suffix('.json').read_text()); records[label]=rec
        summary[label] = dict(outcome=rec['outcome'],message=rec.get('message'), certified=rec.get('mesh_convergence_certified'),
                              quality_gate=rec.get('quality_gate'),panels=rec.get('panel_count'),nodes=rec.get('linear_node_count'),
                              degree=rec.get('polynomial_degree'), attempted=attempts(rec), events=rec.get('regroup_events',[]),
                              regroup_orderings=rec.get('regrouped_orderings',0),wall_seconds=elapsed, peak_gib=peak['peak_tree_rss_gib'])
        if rec['outcome']=='published':
            products[label]=fields(target.with_suffix('.npz'))
            match=all(rec.get(k)==reference_record.get(k) for k in ('panel_count','linear_node_count','polynomial_degree'))
            summary[label].update(reference_mesh_counts_match=match,
                                  reference_mesh_counts={k: reference_record.get(k) for k in ('panel_count','linear_node_count','polynomial_degree')},
                                  delta_to_linux_reference=compare(products[label], reference))
        write(out/'summary.json',summary)
        print('WINDOWS_JOB', label, json.dumps(summary[label]), flush=True)
    if {'stock','inner'}<=products.keys():
        summary['inner_vs_stock'] = compare(products['inner'],products['stock'])
        summary['bit_identical'] = all(np.array_equal(products['inner'][k],products['stock'][k]) for k in products['stock'])
    b,c = summary['stock'],summary['inner']
    if fixture=='chevron':
        accepted = (b['outcome']==c['outcome']=='published' and b['certified'] and c['certified'] and b['quality_gate'] and c['quality_gate']
                    and not c['events'] and not c['regroup_orderings'] and c['attempted']==b['attempted']
                    and max(summary['inner_vs_stock'].values())<1e-9)
    else:
        accepted = (c['outcome']=='published' and c['certified'] and c['quality_gate']
                    and c['reference_mesh_counts_match'] and max(c['delta_to_linux_reference'].values())<1e-9
                    and (b['outcome']=='raised' and len(c['events'])==1 or b['outcome']=='published' and not c['events']
                         and not c['regroup_orderings'] and max(summary['inner_vs_stock'].values())<1e-9))
    summary['criterion_passed']=bool(accepted)
    write(out/'summary.json',summary)
    print('WINDOWS_RESULT',json.dumps(summary),flush=True)
    if not accepted:
        raise RuntimeError('Windows observations differ from the preregistered result. See summary.json.')

if __name__=='__main__':
    main(sys.argv[1])
