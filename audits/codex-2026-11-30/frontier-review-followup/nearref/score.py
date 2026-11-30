"""Rescore stored native, local-map and global Nyström fields without a phase or gain fit."""
from pathlib import Path
import json
import hashlib
import numpy as np

HERE=Path(__file__).resolve().parent
EXPECTED_ANGLES=np.arange(0.,360.,2.)
POLS=('TE','TM')

def load(path):
    with np.load(path) as x:
        if 'angles' in x.files:
            np.testing.assert_array_equal(x['angles'],EXPECTED_ANGLES)
        else:
            assert path.name=='claude-graded-5.npz'  # Claude's published driver uses exactly this grid.
        out = {p:x[p] for p in POLS}
        assert all(v.shape==(180,) and np.isfinite(v).all() and np.iscomplexobj(v) for v in out.values())
        return out

def difference(a,b):
    return {p:float(np.max(abs(a[p]-b[p]))/np.max(abs(b[p]))) for p in POLS}

def verify_geometry(path):
    def segments(f):
        xy=[]
        for ln in f.read_text().splitlines():
            if ln.startswith('Segment:'):
                xy.append([])
            if ln.lower() in ('ibcs:','dielectrics:'):break
            if len(ln.split())==4 and not ln.startswith(('Title:','Segment:','properties:')):
                xy[-1].append(np.asarray(ln.split(),float).reshape(2,2))
        return [np.asarray(x) for x in xy]
    orig=segments(HERE/'near.geo')
    new=segments(path)
    for edges, refined in zip(orig,new,strict=True):
        np.testing.assert_allclose(refined[:,1],np.roll(refined[:,0],-1,axis=0),atol=3e-17,rtol=0)
        start=edges[:,0]; vec=edges[:,1]-start; lengths=np.linalg.norm(vec,axis=1)
        loc=refined[:,0,None,:]-start[None,:,:]
        project=(loc*vec[None,:,:]).sum(axis=2)/lengths[None,:]**2
        distance=np.min(np.linalg.norm(loc-np.clip(project,0,1)[:,:,None]*vec,axis=2),axis=1)
        assert max(distance)<2e-17
        assert abs(lengths.sum()-np.linalg.norm(refined[:,1]-refined[:,0],axis=1).sum())<3e-16
    labels=[ln.split()[1:2]+ln.split()[3:] for ln in (HERE/'near.geo').read_text().splitlines() if ln.startswith('properties:')]
    assert labels==[ln.split()[1:2]+ln.split()[3:] for ln in path.read_text().splitlines() if ln.startswith('properties:')]

def main():
    canonical = HERE/'near-pair-5GHz-graded-reference.npz'
    a = load(canonical)
    selected=HERE/'results/p3-n14-d13-r0.55-f6e-08/fields.npz'
    assert canonical.read_bytes()==selected.read_bytes()
    out={'canonical_sha256':hashlib.sha256(canonical.read_bytes()).hexdigest(),'reference_runs':{},'old_fields':{},'replayed':{}}
    previous=HERE/'archived-fields'
    for file in sorted((HERE/'results').glob('*/fields.npz')):
        if (file.parent/'input.geo').exists():verify_geometry(file.parent/'input.geo')
        out['reference_runs'][file.parent.name]=difference(load(file),a)
    for file in sorted(previous.glob('*.npz')):
        out['old_fields'][file.stem]=difference(load(file),a)
    for file in sorted((HERE/'replayed-maps').glob('*.npz')):
        out['replayed'][file.stem]=difference(load(file),load(previous/file.name))
    out['changes']={
       'angular_12_to_48_at_s6':difference(load(previous/'near-5-l12-s6-q32.npz'),load(previous/'near-5-l48-s6-q48.npz')),
       'angular_19_to_32_at_s24':difference(load(previous/'near-5-l19-s24-q32.npz'),load(previous/'near-5-l32-s24-q32.npz')),
       'quadrature_32_to_48_at_s24_order19':difference(load(previous/'near-5-l19-s24-q32.npz'),load(previous/'near-5-l19-s24-q48.npz'))}
    assert max(out['reference_runs']['trace-o10-d13-q48'].values())<8e-9
    assert max(out['old_fields']['claude-graded-5'].values())<2e-8
    assert out['old_fields']['near-5-l19-s24-q32']['TE']>3e-5
    assert max(x for row in out['replayed'].values() for x in row.values())<1e-13
    (HERE/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))
if __name__=='__main__':
    main()
