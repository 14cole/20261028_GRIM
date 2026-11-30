"""Compare raw fields and quantify application, compression and near-null differences."""
from pathlib import Path
import json
import numpy as np

ROOT=Path(__file__).resolve().parent
D=ROOT/'results'
REFS={'L5':('L5-rcip-s5-d18-q12','L5-ghost-s80-d0-q0'),
      'L15':('L15-rcip-s8-d18-q12','L15-ghost-s56-d0-q0'),
      'Lwide15':('Lwide15-rcip-s4-d18-q12','Lwide15-ghost-s27-d0-q0'),
      'twin5':('twin5-rcip-s40-d15-q10','twin5-ghost-s160-d0-q0'),
      'die':('die-rcip-s5-d15-q12-n18','die-ghost-s64-d0-q0-n0')}

def read(stem):
    with np.load(D/(stem+'.npz')) as data:
        np.testing.assert_array_equal(data['angles'],np.arange(0,360,2))
        return {k:data[k].copy() for k in ('TE','TM')}

def errors(a,b):
    out={}
    for k,gt in b.items():
        assert np.all(np.isfinite(a[k]))
        absdiff=np.abs(a[k]-gt)
        peak=np.max(np.abs(gt))
        mask=np.abs(gt)>=.01*peak
        near=np.argmin(np.abs(gt))
        out[k]=dict(max_over_peak=float(np.max(absdiff)/peak),rms_over_peak=float(np.sqrt(np.mean(absdiff**2))/peak),
            min_reference_over_peak=float(np.min(abs(gt))/peak),
            error_at_weakest_angle_over_peak=float(absdiff[near]/peak),weakest_angle_deg=int(near)*2,
            samples_above_1pct=int(mask.sum()),
            max_pointwise_relative_above_1pct=float(np.max(absdiff[mask]/np.abs(gt[mask]))))
    return out

out={}
for t in sorted(D.glob('*.time.json')):
    key=t.name[:-len('.time.json')]
    rec=json.loads(t.read_text())
    if rec['returncode']:
        rec['refusal_log']=(D/(key+'.log')).read_text().strip().splitlines()[-1]
        out[key]=rec
        continue
    rec.update(json.loads((D/(key+'.json')).read_text()))
    out[key]=rec
    a=read(key)
    if key.endswith('-transparent'):
        rec['absolute_max_field']={k:float(np.max(abs(f))) for k,f in a.items()}
        continue
    if key.startswith('square'):
        ref=key.split('-')[0]+('-ghost-s85-d0-q0' if '5p2996320000096' in key else '-ghost-s50-d0-q0')
        rec['vs_galerkin']=errors(a,read(ref));continue
    if key.startswith('pair-'):
        prefs={'L':'L5','Lwide':'Lwide15','twin':'twin5'}
        pref=prefs[key.split('-')[1]]
    else: pref=key.split('-')[0]
    high,gh=REFS[pref]
    rec['vs_high_nystrom']=errors(a,read(high))
    rec['vs_galerkin']=errors(a,read(gh))
    if '-rcip-' in key:
        full=key.replace('-rcip-','-full-')
        if (D/(full+'.npz')).is_file():
            rec['vs_identical_fine_grid']=errors(a,read(full))
(ROOT/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
