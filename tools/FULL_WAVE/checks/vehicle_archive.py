"""Verify review inputs and archive the complete measured vehicle sweeps."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from .vehicle_runs import receive,validate_file
from .vehicle_sizes import CUTS,LAYERS,geometry_summary
from .vehicles import (AZ,EL,CHANNELS,COMMIT,CONTROLS,FINE,REFERENCED,ROOT,WORK,
                       case,grid_digest,inputs,reference)

OUT = Path('results')
ARCHIVE = OUT/'vehicle_controls.npz'
METADATA = OUT/'vehicle_inputs.json'
LINUX = ('cruise-pec-1.5','seven-pec-3-A','seven-pec-3-B')
SIZES = tuple(CUTS)+tuple(LAYERS)
SETS = dict(linux=LINUX,review=tuple(CONTROLS),fine=tuple(FINE),pairs=tuple(CUTS),
            layer=tuple(LAYERS))
# Timing versions refer to the commit containing the test harness.
# The solver, native libraries and numerical options have not changed.
RUNS = {
    'review':(53196513217,'4cb270db160b7f7ce2aefed4118367499bec19ff'),
    'pairs':(53197012577,'0ed9adf4cb24221e88957b5b6c4530ef4c7ab6fc'),
    'fine':(53197482537,'97533964922ec9a12d8dd38c6a9c18ac2ccd3e64'),
}
RUNS['layer'] = RUNS['pairs']


def require(test,msg):
    if not test:
        raise ValueError(msg)


def files(group,root=OUT):
    return root/f'vehicle_{group}.jsonl',root/f'vehicle_{group}.npz'


def metadata():
    return json.loads(METADATA.read_text(encoding='utf8'))


def controls():
    table = {}
    data = dict(source=COMMIT,files={},references={},geometry=geometry_summary(),
                azimuth=AZ[::-1].tolist(),elevation=EL.tolist(),channels=list(CHANNELS))
    for name in inputs():
        data['files'][name] = sha256((ROOT/name).read_bytes()).hexdigest()
    for key,args in CONTROLS.items():
        f,n,digest = reference(*args)
        table[key] = f
        data['references'][key] = dict(dof=n,sha256=digest,field_sha256=grid_digest(f))
    if METADATA.exists():
        other = metadata()
        for name in ('source','files','references','azimuth','elevation','channels'):
            require(data[name]==other[name],f'Changed {name}')
        with np.load(ARCHIVE,allow_pickle=False) as a:
            for key,x in table.items():
                np.testing.assert_array_equal(a[key],x)
        return
    METADATA.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf8')
    np.savez_compressed(ARCHIVE,**table)


def read_controls():
    m = metadata()
    require(m['source']==COMMIT and m['azimuth']==AZ[::-1].tolist() and
            m['elevation']==EL.tolist() and m['channels']==list(CHANNELS),'Reference domain changed')
    with np.load(ARCHIVE,allow_pickle=False) as storage:
        data = {key:storage[key] for key in CONTROLS}
    for key,f in data.items():
        require(f.shape==(len(AZ)*len(EL),2) and np.isfinite(f).all() and
                grid_digest(f)==m['references'][key]['field_sha256'],f'Bad reference {key}')
    return data


def check(row,f,ref,source=False):
    tag = row['tag']
    require(row['threads']==4 and row['looks']==len(AZ)*len(EL),'Unexpected benchmark size')
    require(row['seconds']>0 and row['peak_MiB']>0,'Missing cost')
    if source:
        mesh,model,option,g,az,el = case(tag)
        t = mesh[0] if isinstance(mesh,tuple) else mesh
        stored = dict(row['options'],scratch_dir=str(WORK))
        require(g==row['ghz'] and row['inputs']==model and option==stored,'Mismatched case settings')
        require(sha256(t.tobytes()).hexdigest()==row['geometry'],'CAD coordinates changed')
        np.testing.assert_array_equal(az,AZ)
        np.testing.assert_array_equal(el,EL)
    if row['case']=='refused':
        require(f is None and row['reason'],'Refusals need a reason and no data')
        return
    require(row['case']=='solved' and row['loaded'],'Missing verified grid')
    require(f.shape==(len(AZ)*len(EL),4) and grid_digest(f)==row['sha256'] and
            np.isfinite(f).all(),'Bad measured fields')
    d = row['details']
    io = d['hierarchy']['scratch_io']
    require(io['live_bytes']==0 and 0<=io['peak_bytes']<=d['estimated_disk_bytes'],
            'Temporary file accounting changed')
    if tag in CUTS:
        require(d['sectors']==2 and len(d['sizes'])==2,'One mirror should give two systems')
    if tag in REFERENCED:
        key = tag.removeprefix('fine-')
        y = ref[key]
        rec = metadata()['references'][key]
        require(rec['dof']==row['reference_dof'] and rec['sha256']==row['reference_sha256'],
                'Different accepted control')
        np.testing.assert_allclose(abs(f[:,:2]-y).max()/abs(y).max(),row['complex_peak'],
                                   rtol=1.e-10,atol=1.e-14)


def local(tag):
    data = json.loads((WORK/(tag+'.json')).read_text(encoding='utf8'))
    require(data['tag']==tag,'Unmatched record')
    f = None
    if data['case']=='solved':
        f = np.load(WORK/(tag+'.npy'),allow_pickle=False)
        validate_file(WORK/(tag+'.grim'),f)
        data['loaded'] = True
    return data,f


def write(group,source,root=OUT):
    controls()
    ref = read_controls()
    rows,data = {},{}
    for row,f in source:
        tag = row['tag']
        require(tag not in rows,f'Duplicate record {tag}')
        check(row,f,ref,source=True)
        rows[tag] = row
        if f is not None:
            data[tag] = f
            print(tag,row['case'],row['details']['dof'],round(row['seconds'],2))
        else:
            print(tag,row['case'],row['reason'])
    if group in SETS:
        keys = SETS[group]
        require(set(keys)==set(rows),f'Incomplete group {group}. Missing {set(keys)-set(rows)}')
    else:
        keys = sorted(rows)
    records,fields = files(group,root)
    np.savez_compressed(fields,**{k:data[k] for k in keys if k in data})
    records.write_text(''.join(json.dumps(rows[k],allow_nan=False)+'\n' for k in keys),encoding='utf8')


def windows(group,jobs):
    run,version = RUNS[group]
    for job in jobs:
        for _,row,f in receive(WORK/f'win{int(job)}.packet'):
            require(row['system']=='win32','Expected Windows result')
            row.update(run=run,version=version,job=int(job))
            yield row,f


def load(group,root=OUT):
    ref = read_controls()
    records,fields = files(group,root)
    rows = [json.loads(line) for line in records.read_text(encoding='utf8').splitlines()]
    require(len(rows)==len({row['tag'] for row in rows}),'Repeated row')
    if group in SETS:
        require(tuple(r['tag'] for r in rows)==SETS[group],'Wrong benchmark sequence')
    with np.load(fields,allow_pickle=False) as storage:
        values = {k:storage[k] for k in storage.files}
    require({row['tag'] for row in rows if row['case']=='solved'}==set(values),'Field list changed')
    for row in rows:
        check(row,values.get(row['tag']),ref)
    return {r['tag']:r for r in rows},values


if __name__=='__main__':
    cmd,*args = sys.argv[1:]
    if cmd=='controls':
        controls()
    elif cmd=='linux':
        write(cmd,(local(key) for key in LINUX))
    elif cmd in RUNS:
        write(cmd,windows(cmd,args))
    elif cmd=='local':
        write('local',(local(k) for k in args),WORK)
    else:
        raise SystemExit('Use controls, linux, review, fine, pairs, layer or local followed by run identifiers')
