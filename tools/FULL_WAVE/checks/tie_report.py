"""Test the local cut-cell treatment against continuous sphere controls."""
from argparse import ArgumentParser
import csv
import numpy as np

from .tie_sweeps import CASES,MODES,truth
from .volume_series_report import ROOT,read,field,CHANNELS,error


def compare(row,y,x0,sink):
    d = row['details']
    a = field(row).reshape(-1,4)
    assert a.shape==y.shape and np.isfinite(a).all()
    sym = d['volume_symmetry']
    meta = row['meta'] or d.get('interface_projection',{})
    m = error(a[:,None,:],y[:,None,:])
    mask = m['main'][:,0]
    assert mask[:,:2].all() and m['zeros'][:,0,2:].all()
    x = error(a[:,None,:2],x0[:,None,:2])
    for i,j in np.argwhere(mask & (abs(m['db'][:,0])>1.)):
        sink.writerow([row['test'],row['mode'],i*360./len(a),CHANNELS[j],
                       abs(a[i,j]),abs(y[i,j]),m['db'][i,0,j],x['db'][i,0,j]])
    extra = meta.get('extra_cpu',0.)
    return (f"| {row['test']} | {row['mode']} | {meta.get('point','–')} | "
            f"{meta.get('changed','–')} | {sym['order']} | {d['independent_looks']} | "
            f"{row['wall']:.3f} | {row['cpu_s']:.3f} | {extra*1.e3:.2f} | {row['peak_MiB']:.1f} | "
            f"{m['pct']:.2f} | {m['band']:.6g} | {m['off']} | {m['peak']:.5g} | "
            f"{m['leak']:.5g} | {x['band']:.5g} | {len(d['alerts'])} |")


def run(release=False):
    data = read(ROOT/'tie_sweeps.jsonl')
    modes = MODES
    if release:
        data += read(ROOT/'tie_sweeps_release.jsonl')
        modes += ('release',)
    host = data[0]
    assert all(r['system']=='linux' and r['cpu']==host['cpu'] and r['threads']==1 for r in data)
    records = {(r['test'],r['mode']):r for r in data}
    assert len(records)==len(data)==len(CASES)*len(modes)
    doc = [
        '# Direction of a cut through an edge','',
        'When the closest point is on a mesh edge or vertex, several facets can '
        'be tied. Face order and roundoff can then affect the direction used '
        'by the laminate, breaking a symmetry of the physical surface. Compare '
        'four methods at the same resolution and residual tolerance.','',
        '* Plain uses the normal of the nearest triangle.',
        '* Point uses the line from cell center to the closest boundary point '
        'if longer than one millionth of a cell. This gives the same direction '
        'up to sign when the projection is interior to a face.',
        '* Align averages fill fractions and outer products of normals over '
        'verified symmetries of the labeled mesh. Require a vertex permutation '
        'and an oriented triangle permutation with unchanged labels. Reflections '
        'reverse winding. Check every active cell. Require absolute differences '
        'in fill below 5e−13. For the averaged outer product use the leading '
        'eigenvector only if the largest eigenvalue exceeds 0.995 to avoid '
        'smoothing across large angles.',
        '* Both combines point with align, in that order.','',
        'All candidates undergo the original [full tensor check](VOLUME_ORBITS.md) '
        'before reusing a solved direction. No material tensors are averaged. '
        'Compare complete azimuth cuts against [sphere controls](TENSORS.md). '
        'The input is a translated icosahedron refined three times with vertices '
        'on a 0.1 m sphere. Sphere uses εᵣ = 2.5 − 0.1j and μᵣ = 1. Radial '
        'has a varying tensor permittivity and permeability about the center. '
        'Mapped applies a nonradial change of coordinates to a uniform material. '
        'Its property field breaks the symmetry of the boundary.','',
        '| ID | medium | side count | azimuths | k₀a | elevation, degrees |',
        '|---:|---|---:|---:|---:|---:|']
    for i,(name,n,count,x,el) in enumerate(CASES):
        doc.append(f'| {i} | {name} | {n} | {count} | {x:g} | {el:g} |')
    doc += [
        '','## Complete sweeps','',
        f"Linux x64, {host['cpu']}, shared four-core quota, one worker per "
        f"low-priority process, NumPy {host['numpy']} and SciPy {host['scipy']}. "
        'Use a fresh process for each row. Times include the solve and '
        'diagnostics. Extra CPU gives the time in the pilot hook, including '
        'the repeated closest point search where applicable. MiB gives peak '
        'RSS. Counts for point and align use an angular sine threshold of '
        '1e−8. Order counts accepted transforms of the constitutive tensors. '
        'Solved includes checks and fallbacks. Give VV and HH errors, maximum '
        'complex error divided by peak across all channels, maximum absolute '
        'leakage at the true cross-polarized zeros, largest VV or HH change '
        'from plain and number of alerts. All co-polarized samples exceed '
        'the −40 dB floor. [See errors over 1 dB](tie_misses.csv).','',
        '| ID | mode | point | align | order | solved | wall s | CPU s | extra ms | '
        'MiB | % in 1 dB | worst dB | >3 | ΔF | cross m | vs plain dB | alerts |',
        '|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    with (ROOT/'tie_misses.csv').open('w',encoding='utf-8',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['test','mode','azimuth','polarization','field_m','control_m','signed_dB','change_dB'])
        for i in range(len(CASES)):
            y = truth(i)
            base = field(records[i,'plain']).reshape(-1,4)
            for mode in modes:
                doc.append(compare(records[i,mode],y,base,w))
    if release:
        doc += ['','Release at `7e4b64b` uses only small turns toward the '
                'closest point (absolute cosine above 0.995) and requires '
                'component agreement within 1e−8 up to sign after the '
                'direction change. The pilot hook time is zero on this path.']
    doc += [
        '','## Choice','',
        'Point alone cannot recover symmetries lost through roundoff in very '
        'small fill fractions. Both recovers the full discrete symmetry in '
        'the uniform and radial examples. The mapped case retains only the '
        'identity. The improvement in directions does not ensure a speedup '
        'on short cuts. The second radial example still misses the 1 dB '
        'target at every co-polarized sample. Keep the independent grid check. '
        'In the pilot combining point and align there was no need to turn '
        'any normal by more than roundoff after the point step. Limit the '
        'second step to small numerical differences.','',
        '## Repeat from the tool directory','','```bash',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'mkdir -p scratch/tie_control','git archive 428a05e -- fullwave | tar -xf - -C scratch/tie_control',
        'export PYTHONPATH="$PWD/scratch/tie_control:$PWD"',
        'for i in {0..6}; do','  for m in plain align point both; do',
        '    nice -n 19 python -P -m checks.tie_sweeps "$i" "$m" || exit',
        '  done','done >results/tie_sweeps.jsonl','unset PYTHONPATH']
    if release:
        doc += ['mkdir -p scratch/tie_release',
                'git archive 7e4b64b -- fullwave | tar -xf - -C scratch/tie_release',
                'export PYTHONPATH="$PWD/scratch/tie_release:$PWD"',
                'for i in {0..6}; do','  nice -n 19 python -P -m checks.tie_sweeps "$i" release || exit',
                'done >results/tie_sweeps_release.jsonl','unset PYTHONPATH']
    doc += ['python -m checks.tie_report'+(' --release' if release else ''),'```','']
    (ROOT/'TIES.md').write_text('\n'.join(doc),encoding='utf-8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--release',action='store_true')
    run(**vars(p.parse_args()))
