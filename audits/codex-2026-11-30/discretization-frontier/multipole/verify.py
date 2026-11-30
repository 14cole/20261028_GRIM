"""Recompute decisive comparisons from complete saved complex fields. Use --mfs for independent arrays."""
import argparse,json
from pathlib import Path
import numpy as np
args=argparse.ArgumentParser();args.add_argument('--mfs',type=Path);a=args.parse_args()
root=Path(__file__).resolve().parent
def err(lhs,rhs):
    with np.load(lhs) as x,np.load(rhs) as y:
        np.testing.assert_array_equal(x['angles'],np.arange(0,360,2));np.testing.assert_array_equal(y['angles'],x['angles'])
        assert all(np.isfinite(z[k]).all() and z[k].shape==(180,) and np.iscomplexobj(z[k]) for z in (x,y) for k in ('TE','TM'))
        return {k:float(np.max(np.abs(x[k]-y[k]))/np.max(np.abs(y[k]))) for k in ('TE','TM')}
def arr(name):return root/'results'/(name+'.npz')
circ={}
for case in ('ordinary','close','touch','trimer','contrast'):
    for f in (5,15):
        ref=arr(f'{case}-{f}-l'+('80' if case in ('ordinary','close','touch') else '48'))
        if not ref.exists(): continue
        for name in [*ref.parent.glob(f'{case}-{f}-l*.npz'),*ref.parent.glob(f'{case}{f}-prod*.npz'),*ref.parent.glob(f'{case}-p3-*-{f}-*.npz')]:
            circ[name.stem]=err(name,ref)
for case,side in [('array3',64),('array4',64)]:
    ref=arr(f'{case}-15-modes-{36 if case=="array3" else 24}-{side}')
    for name in ref.parent.glob(case+'-15-*.npz'):
        circ[name.stem]=err(name,ref)
assert max(circ['ordinary-5-l12'].values())<1e-9
assert max(circ['close-5-l48'].values())<1e-8
assert min(circ['ordinary-p3-8-5-16'].values())>.12
assert circ['contrast-p3-128-15-2']['TE']>.02
single=json.loads((root/'results/isolated-check.json').read_text())
assert max(single.values())<1e-12
cross={}
if a.mfs:
    for c,filename in [('ordinary','pair_80_0.30.npz'),('close','close_120_0.30.npz')]:
        cross[c]=err(a.mfs/filename,arr(f'{c}-5-l80'))
    assert max(cross['ordinary'].values())<1e-12 and max(cross['close'].values())<1e-8
loc={};times={};lr=root/'local/results'
for c,f,sub in [('pair',5,24),('near',5,24),('six',5,24),('six_unique',5,12),('six',15,24),('six_unique',15,16)]:
    reference=lr/f'{c}-{f}-fine-l0-s{sub}-q40.npz'
    for name in lr.glob(f'{c}-{f}-*.npz'):
        loc[name.stem]=err(name,reference)
for c,f,sub,L in [('six',15,8,9),('six_unique',15,8,9),('pair',5,6,7)]:
    for mode,ell in [('standard',0),('checked',L)]:
        sample=[]
        for repeat in range(1,4):
            stem=f'{c}-{f}-{mode}-l{ell}-s{sub}-q40-r{repeat}'
            m=json.loads((lr/(stem+'.json')).read_text());host=json.loads((lr/(stem+'.host.json')).read_text())
            sample.append([m['read_to_export_s'],host['elapsed_process_s'],m['peak_MiB']])
        times[c+'-'+mode]=dict(median=np.median(sample,axis=0).tolist(),min=np.min(sample,axis=0).tolist(),max=np.max(sample,axis=0).tolist())
assert max(loc['six-15-checked-l9-s8-q40-r1'].values())<4e-4
assert max(loc['near-5-map-l19-s6-q40'].values())>10
assert json.loads((lr/'overlap-5-map-l7-s6-q40.host.json').read_text())['exit']!=0
for file in lr.glob('twenty-15-*.npz'):
    loc[file.stem]=err(file,lr/'twenty-15-fine-l0-s12-q40.npz')
assert max(loc['twenty-15-checked-l9-s16-q40'].values())<0.001
print(json.dumps({'error_metric':'max abs difference / reference channel peak; TE,VV and TM,HH','circular':circ,'polygon':loc,'three_run_summaries_read_to_export_outer_wall_peak_MiB':times,'mfs_cross':cross},indent=2))
