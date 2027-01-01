"""Separate geometry-independent polarization cancellations and actual misses."""
from argparse import ArgumentParser
import csv

import numpy as np

from fullwave.files import frame,CHANNELS
from fullwave.transparent import polarization_nulls
from .dual_series import directions,MEDIA
from .dual_orbits import reference
from .ellipsoid_report import counts,label
from .krylov_report import ROOT,read,field,compare


def evaluate(e,m,x,y):
    az,el,tx = directions(False)
    r,q = frame(np.repeat(az,len(el)),np.tile(el,len(az)))
    s,p = frame(*tx)
    state = polarization_nulls([(e,m)],r,q,(s,p),x,None)
    # Independently contract each receiver and source combination.
    masks = []
    for i,j in ((0,0),(1,1),(0,1),(1,0)):
        a = q[:,i]@p[0,j]
        b = np.cross(q[:,i],r)@np.cross(p[0,j],s[0])
        masks.append(abs((e-1)*a-(m-1)*b)<=1.e-12*(abs(e-1)+abs(m-1)))
    dark = np.column_stack(masks)
    selected = dark & (abs(x)>1.e-12*abs(x).max())
    assert int(dark.sum())==state['total']
    assert int(selected.sum())==state['above_numerical_floor']
    if dark.any():
        largest = state['largest']
        j = CHANNELS.index(largest['channel'])
        i = largest['look_index']
        assert dark[i,j] and largest['field_m']==abs(x[dark]).max()
    active = abs(y)>1.e-12*abs(y).max()
    db = 20*np.log10(np.maximum(abs(x),abs(y).max()*1.e-15)/
                     np.maximum(abs(y),abs(y).max()*1.e-15))
    bad = active & (abs(db)>3.)
    return (state,selected,db,bad,active)


def row(sink,tag,r,e,m,y,*,installed=False):
    x = field(r)
    assert x.shape==y.shape==(168,4) and np.isfinite(x).all()
    s = compare(x,y,False)
    state,select,db,bad,finite = evaluate(e,m,x,y)
    if installed:
        d = r['detail']['air_reference']
        assert d['first_order_nulls']==state
        assert any('First-order scattering' in msg for msg in r['detail']['alerts'])==bool(select.any())
    captured = int((bad & select).sum())
    zeros = int((select & ~finite).sum())
    good = int((select & finite & ~bad).sum())
    assert int(bad.sum())==s['over_3dB']+s['weak_over_3dB']
    az,el,_ = directions(False)
    for i,j in np.argwhere(select | (finite & (abs(db)>1.))):
        sink.writerow((tag,az[i//len(el)],el[i%len(el)],CHANNELS[j],int(select[i,j]),
                       abs(x[i,j]),abs(y[i,j]),abs(x[i,j]-y[i,j]),db[i,j] if finite[i,j] else ''))
    return (f"| {tag} | {state['total']} | {select.sum()} | {zeros} | {good} | {captured} | "
            f"{bad.sum()-captured} | {label(s)} | {counts(s)} | "
            f"{s['all_complex_peak']:.4g} |")


HEADER = [
    '| case | null | selected | zeros | within 3 dB | caught | missed | worst dB | over 3 dB | ΔF |',
    '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']


def run(surface,volume):
    text = [
        '# First-order bistatic polarization nulls','',
        'Check a geometry-independent necessary precaution for very low contrast. '
        'For each scalar medium evaluate the coefficient multiplying its '
        '[spatial Fourier integral](../METHOD.md#a-transparent-reference). '
        'If the magnitude is below 1e−12 times the sum of electric and magnetic '
        'contrast magnitudes for every medium, count one first-order null. '
        'Select it for a warning if the computed field exceeds 1e−12 of the '
        'calculated peak. The contribution can come from real multiple scattering, '
        'mesh asymmetry or roundoff. The code keeps the field. It cannot certify '
        'how much of this amplitude is physical.','',
        'Selected samples split into three groups. Zeros lie below 1e−12 of the '
        'independent peak. Other selected samples are within 3 dB or caught '
        'misses above 3 dB. Missed counts all other errors above 3 dB in the cut. '
        'Separate main and weaker finite returns at 40 dB below reference peak. '
        'Give the maximum absolute complex error divided by peak (ΔF). '
        '[Per-channel list](born_nulls.csv) includes every selection and every '
        'finite error over 1 dB. Empty dB values mark reference zeros.','',
        '## Previously measured bistatic spheres','',
        'Apply the new warning offline to the weak-contrast '
        '[installed rotation checks](DUAL_ORBITS.md). Each case gives k₀a '
        'and minimum surface panels. Use the higher precision radial series.','',
        *HEADER]
    with (ROOT/'born_nulls.csv').open('w',newline='',encoding='utf-8') as stream:
        sink = csv.writer(stream,lineterminator='\n')
        sink.writerow(('case','azimuth','elevation','channel','selected','computed_m','reference_m',
                       'complex_error_m','signed_db'))
        for r in read(ROOT/'dual_projected.jsonl'):
            if r['kind']!='weak':
                continue
            y = reference('weak',r['ka'])
            tag = f"sphere {r['ka']} / {r['minimum']}"
            text.append(row(sink,tag,r,*MEDIA['weak'],y))
        if surface:
            tilted(text,sink,'surface')
        if volume:
            tilted(text,sink,'volume')
    text += [
        '','## Repeat from the tool directory','',
        'The sphere check requires the stored radial coefficients and projected '
        'fields.','', '```bash']
    if surface or volume:
        text += ['export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
                 'mkdir -p scratch/gradient_control',
                 'git archive 1059fb6 -- fullwave | tar -xf - -C scratch/gradient_control',
                 'export PYTHONPATH="$PWD/scratch/gradient_control:$PWD"']
        for name,enabled in [('surface',surface),('volume',volume)]:
            if enabled:
                text += ['for i in {0..11}; do',
                         f'  nice -n 19 python -P -m checks.weak_ellipsoid {name} "$i" || exit',
                         f'done >results/weak_{name}.jsonl']
        text += ['unset PYTHONPATH']
    text += ['python -m checks.born_report'+(' --surface' if surface else '')+
             (' --volume' if volume else ''),'```','']
    (ROOT/'BORN_NULLS.md').write_text('\n'.join(text),encoding='utf-8')


def tilted(text,sink,mode):
    from .weak_ellipsoid import PROBES,TRIALS,setup
    rows = read(ROOT/f'weak_{mode}.jsonl')
    assert [(r['kind'],r['n']) for r in rows]==TRIALS[mode]
    host = rows[0]
    surface = mode=='surface'
    text += [
        '',f'## Tilted ellipsoids by {mode} currents','',
        'Use the [static triaxial solution](ELLIPSOIDS.md) at k₀a = 2e−8. '
        'Keep the geometry rotations and the fixed 168-look receive cut. '+
        ('The surface records include the installed diagnostic. Verify every '
         'stored selection count and the affected sample of greatest amplitude. '
         'The last number of each case is minimum panels.' if surface else
         'Apply the polarization check offline to the independent volume run. '
         'The volume solver has no transparent auxiliary solve. The last number '
         'of each case is the explicit grid size.'),'',
        f"Linux x64, {host['cpu']}, NumPy {host['numpy']}, SciPy {host['scipy']}. "
        'One worker on a shared four-core quota. Report the peak MiB of one '
        'process per row, wall and CPU seconds for the complete solve.','',
        HEADER[0]+' unknowns | wall s | CPU s | MiB |', HEADER[1]+'---:|---:|---:|---:|']
    for r in rows:
        assert r['system']=='linux' and r['threads']==1 and r['cpu']==host['cpu']
        name,n = r['kind'],r['n']
        geom,e,m = PROBES[name]
        tag = f"{mode} {name} / {geom} / {n}"
        y,_ = setup(name,mode,n)
        line = row(sink,tag,r,e,m,y,installed=surface)
        d = r['detail']
        text.append(line+f" {d['dof']} | {r['wall']:.3f} | {r['cpu_s']:.3f} | {r['peak_MiB']:.1f} |")
    if surface:
        text += ['','| law | εᵣ | μᵣ |','|---|---:|---:|']
        for name,(_,e,m) in PROBES.items():
            text.append(f"| {name} | {e} | {m} |")


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--surface',action='store_true')
    p.add_argument('--volume',action='store_true')
    run(**vars(p.parse_args()))
