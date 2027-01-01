"""Time complete cuts on the Windows test runner. Only the baseline needs psutil."""
from argparse import ArgumentParser
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import zlib

import numpy as np

from .audit import csv_fields,independent,require
from .baseline import SHARP
from .coated_suite import model
from .current import PROFILES


SPLIT = dict(algorithm='axial',spacing=.142,grading=.58,fin_refine=True)
OPTIONS = dict(default=PROFILES['default'],lean=PROFILES['lean'],splitRim=SPLIT,
               skin=dict(SPLIT,algorithm='symmetric'))
TASKS = [
    ('splitRim',1.5), ('sharp',1.5), ('lean',3.), ('default',3.), ('sharp',3.),
    ('default',4.), ('lean',4.), ('skin',1.5), ('sharpSkin',1.5), ('sharp',4.),
]


def key(name,g):
    return f'{name}-{g:g}'


def reference(name,g):
    if name in ('skin','sharpSkin'):
        data = csv_fields('loaded_fields')
        return dict(fine=data['fine'],highRim=data['highRim'])
    return dict(original=csv_fields('matched_fields',2)[str(g),'reference'],
                tight=csv_fields('current_fields')[f'tight-{g:g}'])


def linux(name,g):
    if name=='sharp':
        return csv_fields('sharp_fields',2)[str(g),'1.0']
    if name in ('skin','sharpSkin'):
        return csv_fields('loaded_fields')['sharp' if name=='sharpSkin' else 'splitRim']
    if name=='splitRim':
        return csv_fields('intermediate_fields',2)['metal','splitRim']
    return csv_fields('current_fields')[key(name,g)]


def encode(value):
    data = np.ascontiguousarray(value,dtype='<c16')
    return base64.b64encode(zlib.compress(data.tobytes())).decode('ascii')


def decode(text):
    raw = zlib.decompress(base64.b64decode(text,validate=True))
    x = np.frombuffer(raw,dtype='<c16').reshape(360,-1)
    require(x.shape[1] in (3,4) and np.isfinite(x).all(),'Malformed comparison field')
    return x


def show(tag,row,field=None):
    if field is not None:
        text = encode(field)
        np.testing.assert_array_equal(decode(text),field)
        row['blocks'] = (len(text)+1799)//1800
        for i in range(row['blocks']):
            print(f'FW_DATA {tag} {i} '+text[1800*i:1800*(i+1)],flush=True)
    print('FW_CASE '+json.dumps(row,separators=(',',':'),allow_nan=False),flush=True)


def sequence(first=False,four=False):
    if first and four:
        raise ValueError("Choose either the original comparison or the focused one")
    if four:
        return [t for t in reversed(TASKS) if t[1]==4.]
    return TASKS if first else TASKS[::-1]


def external_limit(total,available,first=False,four=False):
    """Reproduce earlier guards. Keep a 2.5 GiB total reserve on the focused job."""
    if first:
        return min(.82*available,.80*total)/2**30
    return max(0.,min(available/2**30-(.75 if four else 1.),total/2**30-2.5))


def test_one(name,g,*,plan=False,first=False,four=False):
    import psutil
    tag = key(name,g)
    print('Timing '+tag,flush=True)
    folder = Path('scratch')
    folder.mkdir(exist_ok=True)
    save = folder/f'windows-{tag}.npy'
    control = folder/'windows-control.npy'
    ref = reference(name,g)
    np.save(control,next(iter(ref.values())))
    m = psutil.virtual_memory()
    limit = external_limit(m.total,m.available,first,four)
    env = dict(os.environ,OPENBLAS_NUM_THREADS='4',MKL_NUM_THREADS='4',OMP_NUM_THREADS='4')
    if name=='sharp':
        args = ['checks.baseline','rocket',str(g),'--sharp','--limit',str(limit),'--record-guard',
                '--compare',str(control),'--save',str(save)]
    elif name=='sharpSkin':
        save = folder/f'loaded-sharp-rocket-{g:g}.npy'
        args = ['checks.loaded_baseline','--ghz',str(g),'--sharp','--reference','windows',
                '--limit',str(limit)]
        np.save(folder/f'loaded-windows-rocket-{g:g}.npy',ref['fine'])
    else:
        options = dict(OPTIONS[name],threads=4)
        args = ['checks.measure','rocket',str(g),'--options',json.dumps(options),'--save',str(save),
                '--grid',str(save.with_suffix('.grim')),'--compare',str(control)]
        if name=='skin':
            args += ['--model',json.dumps(model('loaded'))]
    if plan:
        args += ['--plan']
    r = json.loads(subprocess.check_output([sys.executable,'-m',*args],env=env,text=True))
    row = {k:r[k] for k in ['case','ghz','cpu','threads','system','numpy','scipy','seconds','peak_MiB']}
    row.update(tag=tag,method=name,logical_cpus=os.cpu_count(),total_bytes=m.total,available_bytes=m.available,
               process_s=r.get('process_s',r.get('elapsed_cpu_s')))
    if name.startswith('sharp'):
        require(r['rev']==SHARP,'Comparison source changed')
        row.update(revision=SHARP,limit_GiB=limit,estimate_GiB=r.get('estimated_GiB'),dof=r.get('dof'))
    else:
        d = r.get('details',r.get('plans',[{}])[0])
        row.update(dof=d.get('dof'),options=options,warnings=d.get('alerts',[]),
                   estimate_bytes=d.get('estimated_bytes'),expected_s=d.get('estimated_seconds'),
                   residual=d.get('relative_residual'))
    if r['case']=='refused':
        row.update(reason=r['reason'])
    if r['case'] in ('plan','refused'):
        if not plan:
            require(r.get('over_limit') or r['case']=='refused','Unexplained partial benchmark')
        show(tag,row)
        return
    f = np.load(save)
    require(f.shape==(360,3 if name.startswith('sharp') else 4),'Wrong channel or look count')
    if not name.startswith('sharp'):
        from GRIM_Backend.datasets.grid import RcsGrid
        grid = RcsGrid.load(str(save.with_suffix('.grim')))
        np.testing.assert_array_equal(f,grid._complex[:,0,0])
        np.testing.assert_allclose(grid.rcs_power,4*np.pi*abs(grid._complex)**2)
        row['loaded'] = True
    row['scores'] = {k:independent(f,x) for k,x in ref.items()}
    row['linux'] = independent(f,linux(name,g))
    show(tag,row,f)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--only',choices=[key(*t) for t in TASKS])
    p.add_argument('--plan',action='store_true')
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--first',action='store_true',help='Replay the original order and fractional reserve')
    mode.add_argument('--four',action='store_true',help='Focus on 4 GHz and leave 768 MiB available')
    a = p.parse_args()
    for t in sequence(a.first,a.four):
        if a.only is None or a.only==key(*t):
            test_one(*t,plan=a.plan,first=a.first,four=a.four)
