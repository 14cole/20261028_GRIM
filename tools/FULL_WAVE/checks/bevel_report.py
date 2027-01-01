"""Independent edge profiles, archived fields and a direct miter comparison."""
from argparse import ArgumentParser
import csv
from pathlib import Path
import numpy as np

from .bevel_wave import geometry
from .ghost_compare import misses
from .inverse_report import command
from .large_pec import collect,load
from .metrics import score
from .rocket_report import read
from .rocket_suite import detail


ROOT = Path('results')
CONES = ROOT/'bevel_cones.jsonl'
LARGER = ROOT/'bevel_checks.jsonl'
CONE_DATA = ROOT/'bevel_fields.csv'
ROCKET = ROOT/'bevel_rocket.jsonl'
FINE = ROOT/'bevel_fine.jsonl'
ROCKET_DATA = 'bevel_rocket.csv'


def label(r):
    if r['method']=='ghost':
        return f"{r['name']}-G{r['panels']}"
    mirror = '-mirror' if r.get('mirror') else ''
    return f"{r['name']}-{r['method']}-{r['quality']}-{r['sides']}{mirror}"


def keep(rows, archive=CONE_DATA):
    saved = {}
    with archive.open('w',encoding='ascii',newline='') as out:
        w = csv.writer(out,lineterminator='\n')
        w.writerow(['run','theta_deg']+[f'{p}_{q}_m' for p in ('VV','HH','VH','HV') for q in ('real','imag')])
        def put(name,data):
            if name in saved:
                np.testing.assert_allclose(saved[name],data,atol=1.e-11,rtol=1.e-10)
                return
            saved[name] = data
            for i,row in enumerate(data):
                # GHOST supplies co-polar fields only. Leave missing columns empty.
                w.writerow([name,i,*np.ascontiguousarray(row).view(float),*['']*(8-2*len(row))])
        for r in rows:
            if r['case']=='ghost':
                file = f"scratch/bevel-{r['name']}-{r['ghz']:g}-{r['panels']}.npz"
                with np.load(file,allow_pickle=False) as a:
                    np.testing.assert_array_equal(a['theta'],np.arange(181))
                    put(label(r),a['field'])
                    put(label(dict(r,panels=r['panels']//2)),a['old'])
            elif r['case']=='bevel':
                put(label(r),np.load(r['save']))
            elif r['case']=='wedge':
                put(r['label'],np.load(r['save'],allow_pickle=False))


def lookup(name, archive=CONE_DATA):
    with archive.open(encoding='ascii') as f:
        a = np.array([[x for x in r[1:] if x] for r in csv.reader(f) if r[0]==name],float)
    np.testing.assert_array_equal(a[:,0],np.arange(181))
    return np.ascontiguousarray(a[:,1:]).view(complex)


def table():
    return ['| Test | Reference | Through | Within 1 dB | >3 | Worst dB | Angle and channel | Weak >3 | Weak dB | ΔF / peak |',
            '|:---|:---|---:|---:|---:|---:|:---|---:|---:|---:|']


def compare(w,key,ref,x,y,record=None):
    err = detail(x,y)
    if record:
        for field in ('worst_dB','weak_worst_dB','relative_complex_peak'):
            np.testing.assert_allclose(record[field],err[field],atol=1.e-10)
    for row in misses(x[:,:2],y[:,:2],np.arange(len(y))):
        w.writerow([key,ref,int(row['theta']),row['channel'],row['signed_dB'],int(row['weak']),row['delta_m']])
    return (f"| {key} | {ref} | {err['above_floor']} | {err['pct_1dB']:.2f}% | {err['over_3dB']} | "
            f"{err['worst_dB']:.5g} | {err['worst_az']}° {err['channel']} | {err['weak_over_3dB']} | "
            f"{err['weak_worst_dB']:.5g} | {err['relative_complex_peak']:.4g} |")


def cone_cmd(r):
    cmd = ''
    if r['threads']==1:
        cmd += 'OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 '
    cmd += (f"python -m checks.bevel_wave {r['name']} {r['method']} --ghz {r['ghz']:g} "
            f"--sides {r['sides']} --panels {r['panels']} --quality {r['quality']} --threads {r['threads']}")
    return cmd+(' --mirror' if r.get('mirror') else '')


def cones(rows,w):
    profile = geometry('point')
    radius = profile[0][0][4][1][0]
    peak = profile[0][1][4][1][0]
    depth = profile[3]
    tip = geometry('flat')[0][1][4][1]
    top = max(r['panels'] for r in rows)
    lines = ['# The material at a sharp edge','',
        f"Linux x64 on {rows[0]['cpu']}, a four-core quota. Each run uses four native and BLAS "
        'threads except each single-thread GHOST pair. MiB is process peak resident memory. '
        'The host also ran short low-priority checks. Both targets carry a 2 mm layer of '
        'εr = 2.72 − 0.08j, μr = 1.15 − 0.02j over a PEC core. A flat cap and an ideal miter '
        'represent different physical bodies. Neither is a universal coating prescription.','',
        '## Bicone with a known meridian','',
        f"The circular core has radius {1000*radius:g} mm with slope 0.1. Move both faces normally "
        f"by {1000*depth:g} mm. Their ideal intersection lies {(peak-radius)*1000:.5g} mm beyond the "
        f"rim. The flat model cuts it at {1000*tip[0]:g} mm, leaving a rectangular section "
        f"{2000*tip[1]:.5g} mm high in the meridian. See [the exact profiles](../checks/bevel_wave.py). "
        'Use 1.7 GHz and polar angles 0° to 180° every degree at azimuth 0°. '
        'G denotes an independent GHOST round-body control. Each time and memory '
        'measurement covers a pair of meridian resolutions. The 3-D time covers meshing, '
        'solution and diagnostics. '
        'Automatic generates the coating from the core. Flat allows a bevel above three '
        'thicknesses. Point explicitly relaxes the miter limit to twelve. Drawn uses '
        'the specified outer profile as a second mesh with angular mirror planes. The final '
        'number in a 3-D label gives the input polygon sides. Mirror adds '
        'angular mirror planes to the automatic case.','',
        '| Run | Currents | Wall s | MiB | Relative residual | Cross m |',
        '|:---|---:|---:|---:|---:|---:|']
    fields,errors,remarks = {},[],[]
    for r in rows:
        key = label(r)
        assert r['ghz']==1.7 and r['panels'] in (32,64) and r['system']=='linux' and r['cpu']==rows[0]['cpu']
        assert r['threads']==(1 if r['method']=='ghost' else 4)
        if r['case']=='refused':
            lines.append(f"| {key} | refused | {r['seconds']:.3f} | {r['peak_MiB']:.1f} | – | – |")
            remarks.append(f"* {key}. {r['reason']}")
            continue
        x = fields[key] = lookup(key)
        ref = f"{r['name']}-G{r['panels']}"
        if r['method']=='ghost':
            lines.append(f"| {key} and G{r['panels']//2} | – | {r['seconds']:.3f} | {r['peak_MiB']:.1f} | – | – |")
            key = label(dict(r,panels=r['panels']//2))
            x = fields[key] = lookup(key)
        else:
            d = r['details']
            assert x.shape==(181,4)
            lines.append(f"| {key} | {d['dof']:,} | {r['wall_s']:.3f} | {r['peak_MiB']:.1f} | "
                         f"{d['relative_residual']:.3g} | {abs(x[:,2:]).max():.3g} |")
            remarks += [f"* {key}. {a}" for a in d['alerts']]
        errors.append(compare(w,key,ref,x,fields[ref],r))
    # Reevaluate every older 3-D run on the finer control.
    for r in rows:
        if r['case']=='bevel' and r['panels']<top:
            key = label(r)
            ref = f"{r['name']}-G{top}"
            errors.append(compare(w,key,ref,fields[key],fields[ref]))
    a,b = f'flat-G{top}',f'point-G{top}'
    change = score(fields[a],fields[b])
    lines += ['','## Every co-polar sample','',
        'The second field sets the joint co-polar peak and the −40 dB floor. '
        'The weak column reports the largest difference below this floor. '
        'The last column measures maximum complex change relative to peak. '
        'See the [complete fields](bevel_fields.csv) and [every difference over 1 dB](bevel_misses.csv). '
        'Cross is the largest of the two nominally zero channels. The final comparison '
        'changes the physical termination while holding the meridian resolution fixed.','',
        *table(),*errors,compare(w,a,b,fields[a],fields[b]),'',
        f"The termination alone changes {change['over_3dB']} samples by over 3 dB through "
        f"the pointed model’s floor. The largest change there is {change['worst_dB']:.5g} dB. "
        'Successive GHOST grids test convergence of the independent control. Flat and pointed '
        'results must each be scored against their own profile. The weak pointed result '
        'changes by over 3 dB between G16 and G32. '+
        (f"Between G32 and G64 the weak maximum drops to "
         f"{score(fields['point-G32'],fields['point-G64'])['weak_worst_dB']:.5g} dB. "
         "The finer drawn point still has large errors there. " if top==64 else
         "Treat its weak differences as unresolved. ")+
        'The automatic point case also leaks cross polarization, even '
        'on the finer mesh. The explicit drawing with mirror planes largely removes this.','',
        '## Bicone alerts','',*(remarks or ['None.'])]
    return lines


def rocket(rows,w,store):
    cases = {'flat-'+r['options']['quality']:r for r in rows if r['case']=='production'}
    if store:
        collect(cases,ROCKET_DATA)
    fields = {'point-survey':load('layer-survey-rocket-1.5','cut_fields.csv'),
              'point-standard':load('standard','mesh_layer_fields.csv')}
    lines = ['','## Finned rocket at 1.5 GHz','',
        'Use the 100 inch rocket and all 360 equatorial azimuths. This model has no '
        'independent field control. Compare with the [miter study](MESH_LAYER.md) '
        'using the same legacy mesh order. All 3-D runs are end to end. Differences '
        'include the changes to geometry and basis. Inspect the [flat cap fields](bevel_rocket.csv).','',
        '| Run | Currents | Wall s | MiB | Relative residual | Interior max | Cross m |',
        '|:---|---:|---:|---:|---:|---:|---:|']
    errors,remarks = [],[]
    for r in rows:
        assert r['ghz']==1.5 and r['threads']==4 and r['system']=='linux'
        key = 'flat-'+r['options']['quality']
        if r['case']=='refused':
            lines.append(f"| {key} | refused | {r['seconds']:.3f} | {r['peak_MiB']:.1f} | – | – | – |")
            remarks.append(f"* {key}. {r['reason']}")
            continue
        d = r['details']
        x = fields[key] = load(key,ROCKET_DATA)
        lines.append(f"| {key} | {d['dof']:,} | {r['seconds']:.3f} | {r['peak_MiB']:.1f} | "
                     f"{d['relative_residual']:.3g} | {d['interior']['max_field']:.4g} | {abs(x[:,2:]).max():.3g} |")
        ref = 'flat-standard' if key=='flat-fine' else 'point-'+r['options']['quality']
        errors.append(compare(w,key,ref,x,fields[ref],r))
        remarks += [f"* {key}. {a}" for a in d['alerts']]
    for shape in ('point','flat'):
        a,b = shape+'-standard',shape+'-survey'
        if a in fields and b in fields:
            errors.append(compare(w,a,b,fields[a],fields[b]))
    if 'flat-fine' in fields:
        errors.append(compare(w,'flat-standard','flat-fine',fields['flat-standard'],fields['flat-fine']))
        errors.append(compare(w,'flat-survey','flat-fine',fields['flat-survey'],fields['flat-fine']))
    lines += ['',*table(),*errors,'']
    if 'flat-standard' in fields and 'flat-survey' in fields:
        flat = detail(fields['flat-standard'],fields['flat-survey'])
        sharp = detail(fields['point-standard'],fields['point-survey'])
        lines += [
            'The sensitivity to remeshing depends on the termination. Moving from '
            f"survey to standard changes {sharp['over_3dB']} samples by over 3 dB through "
            f"the floor on the pointed model and {flat['over_3dB']} on the flat model. "
            f"The largest weak change on the flat model is {flat['weak_worst_dB']:.4g} dB. "
            'Agreement between these two grids cannot determine the actual shape of the '
            'ridge. Use drawings or measurements to choose it and check another resolution.','']
    return lines+['### Rocket alerts','',*(remarks or ['None.'])]


def write(store,cones_only,larger,fine=False):
    first = read(CONES)
    extra = read(LARGER) if larger else []
    rows = first+extra
    if len(first)!=9 or (larger and len(extra)!=7):
        raise ValueError('The bicone series is incomplete')
    assert len({label(r) for r in rows})==len(rows)
    if store:
        keep(rows)
    with (ROOT/'bevel_misses.csv').open('w',newline='',encoding='ascii') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['test','reference','polar_or_az_deg','channel','signed_dB','weak','complex_change_m'])
        lines = cones(rows,w)
        if not cones_only:
            other = read(ROCKET)
            assert len(other)==2 and all(r['cpu']==rows[0]['cpu'] for r in other)
            extras = read(FINE) if fine else []
            if extras:
                assert len(extras)==2 and extras[0]['case'] in ('plan','refused')
                assert extras[1]['case'] in ('production','refused')
                assert all(a['options']['quality']=='fine' and a['cpu']==rows[0]['cpu'] for a in extras)
            lines += rocket(other+extras[1:],w,store)
            if extras:
                p = extras[0]
                lines += ['','### Finer layer preflight','',
                          f"Plan alone took {p['seconds']:.3f} s at {p['peak_MiB']:.1f} MiB. "
                          'It has no field score.']
                lines += ['The fine run shared the quota intermittently with one or two '
                          'lower-priority single-thread checks. Compare the layer fields '
                          'with the same physical termination. A weak standard-to-fine '
                          'difference close to 3 dB is evidence to keep refining at those '
                          'angles. The pointed trial cannot substitute for a finer flat cap.']
                if p['case']=='plan':
                    d, = p['plans']
                    lines += [f"Predicted {d['dof']:,} currents, {d['estimated_seconds']:.1f} s, "
                              f"{d['estimated_bytes']/1.e9:.3f} GB RAM and "
                              f"{d['estimated_disk_bytes']/1.e9:.3f} GB scratch."]
                else:
                    lines += [p['reason']]
    lines += ['','## Repeat','',
        'Use the full GRIM checkout. The final command rescores the retained fields.','',
        '~~~bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
        '(',*['  '+cone_cmd(r)+' || exit' for r in first],') >'+str(CONES)]
    if extra:
        lines += ['(',*['  '+cone_cmd(r)+' || exit' for r in extra],') >'+str(LARGER)]
    if not cones_only:
        lines += ['python -c "import numpy as np; from checks.large_pec import load; '
                  "np.save('scratch/layer-survey-rocket-1.5.npy',load('layer-survey-rocket-1.5','cut_fields.csv')); "
                  "np.save('scratch/layer-standard-rocket-1.5.npy',load('standard','mesh_layer_fields.csv'))\"",
                  '(',*['  '+command(r)+' || exit' for r in other],') >'+str(ROCKET)]
        if fine:
            lines += ['(',*['  '+command(r)+' || exit' for r in extras],') >'+str(FINE)]
    cmd = 'python -m checks.bevel_report'+(' --cones-only' if cones_only else '')
    cmd += ' --fine' if fine else ''
    cmd += ' --larger' if larger else ''
    lines += [cmd+' --collect',cmd,'~~~','']
    (ROOT/'BEVEL.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true',dest='store')
    p.add_argument('--cones-only',action='store_true')
    p.add_argument('--larger',action='store_true')
    p.add_argument('--fine',action='store_true')
    write(**vars(p.parse_args()))
