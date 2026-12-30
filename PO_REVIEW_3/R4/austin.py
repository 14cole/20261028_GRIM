"""Austin aircraft controls on the unmodified GRIM PO solver. Run from the review branch."""
import os
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'

import argparse
import csv
import sys
import tempfile
import time
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen
from zipfile import ZipFile

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT/'PO_REVIEW_2/R5'), str(ROOT), str(ROOT/'tools/GHOST')]
from sources import BASE, FILES

AZ = np.arange(361) / 2
POLS = ('VV', 'HH')
FREQ = {'IVC': [2.56, 2.58, 5.12, 7., 10.24], 'IVB': [2.58, 5.12, 7., 10.25]}
MESH = {
    'AA': (6118, 12236, 'f7d62207692857a737a2f57e5e09eca019707370d13d01e2f1934a3f70955f75'),
    'AB': (11813, 23626, '580f9224ce45a4c3e9548161ca5aa81dc0b3e8c397de3461d460c4f906467ea0'),
}


def fetch(path, name, digest):
    with urlopen(BASE + quote(path), timeout=90) as response:
        data = response.read(1_100_000)
    if sha256(data).hexdigest() != digest:
        raise ValueError(f'Unexpected source content at {path}')
    Path(name).write_bytes(data)


def load_sources(cases, mesh='AA'):
    fetch('LICENSE.txt', 'LICENSE.txt',
          'cbb390802ec61bf070d1bbfbdcd9051fbd842d9635739cd87b07a1d7b03036af')
    if Path('LICENSE.txt').read_text().split() != (HERE/'AUSTIN_LICENSE.txt').read_text().split():
        raise ValueError('Recheck the UT Austin license before copying')
    archives = (['IVA', 'IVB'] if 'IVB' in cases else []) + (['IVC'] if 'IVC' in cases else [])
    for case in archives:
        folder, digest = FILES[case]
        fetch(folder + '/' + case + '-Reference Data.zip', case+'.zip', digest)
    if 'IVC' not in cases:
        return
    path = 'Problem IV-PRIME Aircrafts/INP_Meshes/Open-Duct_PRIME_model_mesh'
    fetch(path + mesh + '.zip', mesh + '.zip', MESH[mesh][2])


def orient(t, v):
    # The archive indices sometimes direct both adjacent facets along the same edge.
    # Propagate orientation around the connected shell, without sewing or moving vertices.
    adjacent = [[] for _ in t]
    edges = {}
    for i, tri in enumerate(t):
        for a, b in zip(tri, tri[[1, 2, 0]]):
            k = min(a, b), max(a, b)
            if k not in edges:
                edges[k] = (i, a)
            else:
                j, start = edges.pop(k)
                adjacent[i].append((j, a == start))
                adjacent[j].append((i, a == start))
    assert not edges
    pending = [0]
    reverse = {0: False}
    while pending:
        i = pending.pop()
        for j, change in adjacent[i]:
            flip = reverse[i] ^ change
            if j in reverse:
                assert reverse[j] == flip
            else:
                reverse[j] = flip
                pending.append(j)
    assert len(reverse) == len(t)
    mask = np.array([reverse[i] for i in range(len(t))])
    t[mask] = t[mask, ::-1]
    if np.linalg.det(v[t]).sum() < 0:
        t = t[:, ::-1].copy()
        mask = ~mask
    e = np.stack([t, np.roll(t, 1, axis=1)], axis=-1).reshape(-1, 2)
    assert len(np.unique(e, axis=0)) == len(e)
    _, counts = np.unique(np.sort(e, axis=1), axis=0, return_counts=True)
    assert np.all(counts == 2) and len(v) - len(counts) + len(t) == 0
    return t, int(mask.sum())


def plane(tag):
    path = Path(tag+'.zip')
    assert sha256(path.read_bytes()).hexdigest() == MESH[tag][2]
    with ZipFile(path) as archive:
        with archive.open('Open-Duct_PRIME_model_mesh'+tag+'.inp') as f:
            nv, nt = map(int, f.readline().split())
            v = np.loadtxt(f, max_rows=nv)
            t = np.loadtxt(f, dtype=int) - 1
    assert (nv, nt) == MESH[tag][:2]
    assert t.shape == (nt, 3) and v.shape == (nv, 3)
    assert np.array_equal(np.unique(t), np.arange(nv))
    length = np.ptp(v[:, 0])
    assert abs(length - 581.3927*.0254) < 1e-4
    assert v[v[:, 2].argmax(), 0] > .9*length
    assert np.ptp(v[v[:, 0] < .05*length, 1]) < .05*length
    v = (v-v.mean(axis=0)) * np.array([-1, -1, 1]) * (9.0116*.0254/length)
    t, count = orient(t, v)
    vol = np.linalg.det(v[t]).sum()/6
    assert vol > 0
    print(tag, nt, 'reversed', count, 'm', np.ptp(v, axis=0), 'cm^3', vol*1e6, flush=True)
    return v[t]


def run(tag):
    from GRIM_Backend.po.calculation import mesh_estimate as m
    from ghost_backend.execution import options
    options.fresh_cpu_budget = lambda **kw: 1
    t = plane(tag)
    path = Path(tag+'.stl')
    with path.open('w') as o:
        print('solid open_duct', file=o)
        for tri in t:
            print('facet normal 0 0 0\nouter loop', file=o)
            for v in tri:
                print('vertex %.17g %.17g %.17g' % tuple(v), file=o)
            print('endloop\nendfacet', file=o)
        print('endsolid open_duct', file=o)
    kwargs = dict(units='meters', output_grim=Path(tag+'.grim'), frequencies_ghz=FREQ['IVC'],
                  azimuths_deg=AZ, elevations_deg=[0.])
    try:
        m.estimate_body_from_mesh(path, **kwargs, round_body=True)
    except ValueError as exc:
        if 'GHOST solves a round body, and this mesh has none' not in str(exc):
            raise
        print(exc, flush=True)
    else:
        raise RuntimeError('Unexpected round-body detection')
    start = time.perf_counter()
    def progress(done, total, message):
        print(f'{done}/{total} {message}', flush=True)

    info = m.estimate_body_from_mesh(path, progress_callback=progress, **kwargs)
    assert info['triangle_count'] == len(t)
    print(time.perf_counter()-start, info['sharp_edge_count'], info['warnings'], flush=True)
    with np.load(info['output']) as z:
        np.testing.assert_allclose(z['frequencies'], FREQ['IVC'], atol=1e-7)
        np.testing.assert_array_equal(z['azimuths'], AZ)
        np.testing.assert_array_equal(z['elevations'], [0.])
        np.testing.assert_array_equal(z['polarizations'][:2], POLS)
        print(z['history'], flush=True)
        x = z['rcs_complex'][:, 0, :, :2]
    assert x.shape == (len(AZ), len(FREQ['IVC']), 2)
    y = 10*np.log10(4*np.pi*abs(x)**2)
    assert np.isfinite(y).all()
    np.save(tag+'.npy', y)
    # Recompute five looks separately to check indexing and the effect of regrouping angles.
    kwargs.update(output_grim=Path('probe.grim'), azimuths_deg=AZ[::90])
    probe = m.estimate_body_from_mesh(path, **kwargs)
    with np.load(probe['output']) as z:
        repeated = z['rcs_complex'][:, 0, :, :2]
    print('Maximum repeated field change', np.max(abs(repeated-x[::90])), flush=True)
    np.testing.assert_allclose(repeated, x[::90], rtol=1e-9, atol=1e-12)


def read_cut(case):
    path = Path(case + '.zip')
    assert sha256(path.read_bytes()).hexdigest() == FILES[case][1]
    data = {}
    with ZipFile(path) as z:
        for name in sorted(z.namelist()):
            if not name.endswith('.txt'):
                continue
            kind = name.split('_')[0]
            pol = name.split('.')[-2]*2
            assert kind in ('ref', 'meas.m1', 'meas.m2', 'meas.m3') and pol in POLS
            raw = np.loadtxt(z.open(name))
            n = 361 if kind == 'ref' else 721
            assert raw.shape == (n, 4) and np.isfinite(raw).all()
            assert np.all(raw[:, 0] == raw[0, 0]) and np.all(raw[:, 1] == 90)
            np.testing.assert_array_equal(raw[:, 2], np.linspace(0., 180., n))
            key = raw[0, 0]/1e9, pol, kind
            assert key not in data
            data[key] = raw[::(n-1)//360, 3]
    assert len(data) == {'IVA': 22, 'IVB': 16, 'IVC': 24}[case]
    return data


def save(file, rows):
    with (HERE/file).open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def plots(case, f, source, data, mesh):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    title = {'IVC': 'Open ducts, PEC', 'IVB': 'Closed ducts, resin'}[case]
    style = {
        'measurement': ('#172c44', '-', 'Measured ' + source),
        'm2': ('#798494', ':', 'Scaled measurement m2'),
        'po_'+mesh: ('#c2470b', '-', 'GRIM PO, mesh '+mesh),
        'archie': ('#048467', '--', 'UT ARCHIE-AIM'),
        'IVA_m1': ('#8c639d', ':', 'Measured closed PEC control (IVA)'),
    }
    fig, axes = plt.subplots(2, 2, figsize=(13.2, 7.2), sharex=True)
    for col, pol in enumerate(POLS):
        level, diff = axes[:, col]
        level.set_title(pol, fontsize=13, fontweight='bold')
        level.set_ylabel('Level (dBsm)')
        diff.set_ylabel('Difference from ' + source + ' (dB)')
        diff.set_xlabel('Azimuth (degrees)')
        diff.axhspan(-3, 3, color='#d7f0e9', linewidth=0)
        diff.axhline(0, color='#65717f', lw=.7)
        for ax in (level, diff):
            ax.set_xticks(np.arange(0, 181, 30))
            ax.set_xlim(0, 180)
            ax.grid(color='#ccd7db', alpha=.6, lw=.55)
            ax.spines[['top', 'right']].set_visible(False)
        for key, (color, ls, label) in style.items():
            if key not in data[pol]:
                continue
            z = data[pol][key]
            kw = dict(color=color, label=label, lw=1.4, ls=ls)
            level.plot(AZ, z, **kw)
            if key != 'measurement':
                diff.plot(AZ, z-data[pol]['measurement'], **kw)
    freq = f'{f:g} GHz' + (' equivalent' if source == 'm3' else '')
    fig.suptitle(f'Austin {case}   /   {title}   /   {freq}   /   elevation 0°',
                 x=.054, y=.98, ha='left', weight='bold', fontsize=15)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, ncol=len(labels), loc='upper center',
               bbox_to_anchor=(.50, .936), frameon=False)
    fig.tight_layout(rect=[0, 0, 1, .894])
    prefix = mesh if case == 'IVC' else case
    fig.savefig(HERE/f'{prefix}_{f:g}.png', dpi=128)
    plt.close(fig)


def summarize(f, pol, d):
    bins = [0, 10, 20, 30, 40, 50, np.inf]
    for key, values in d.items():
        if not key.startswith('diff_'):
            continue
        for lo, hi in [(0, np.inf)] + list(zip(bins, bins[1:])):
            x = abs(values[(d['depth'] >= lo) & (d['depth'] < hi)])
            x = x[np.isfinite(x)]
            if x.size:
                yield dict(GHz=f, pol=pol, method=key[5:], depth_min=lo, depth_max=hi,
                           n=x.size, over3=(x > 3).sum(), median_abs_dB=f'{np.median(x):.6f}',
                           p95_abs_dB=f'{np.quantile(x, .95):.6f}')


def process(case, mesh='AA'):
    archive = read_cut(case)
    if case == 'IVC':
        po = np.load(mesh+'.npy')
    else:
        control = read_cut('IVA')
    rows, totals = [], []
    pooled = {pol: [] for pol in POLS}
    for j, f in enumerate(FREQ[case]):
        # UT has already scaled the m2 and m3 levels to m1's equivalent size.
        source = 'm3' if case == 'IVC' and f == 10.24 else 'm1'
        data = {}
        for k, pol in enumerate(POLS):
            y = archive[f, pol, 'meas.'+source]
            d = dict(measurement=y, archie=archive[f, pol, 'ref'])
            if case == 'IVC':
                d['po_'+mesh] = po[:, j, k]
                if f in (5.12, 7.):
                    d['m2'] = archive[f, pol, 'meas.m2']
            else:
                # Measured material contrast at the same nominal closed geometry.
                d['IVA_m1'] = control[f, pol, 'meas.m1']
            z = {f'diff_{key}': v-y for key, v in d.items() if key != 'measurement'}
            data[pol] = d.copy()
            d.update(z)
            d['depth'] = y.max()-y
            if case == 'IVC':
                if 'm2' not in d:
                    d.update(m2=np.full_like(y, np.nan), diff_m2=np.full_like(y, np.nan))
                d[mesh+'_minus_m2'] = d['po_'+mesh] - d['m2']
                d['archie_minus_m2'] = d['archie'] - d['m2']
            if f <= 10:
                pooled[pol].append(d)
            for i, az in enumerate(AZ):
                row = dict(GHz=f, az_deg=az, el_deg=0, pol=pol, reference=source)
                row.update({key: '' if np.isnan(v[i]) else f'{v[i]:.9f}' for key, v in d.items()})
                rows.append(row)
            totals.extend(summarize(f, pol, d))
        plots(case, f, source, data, mesh)
    for pol, cuts in pooled.items():
        d = {key: np.concatenate([cut[key] for cut in cuts]) for key in cuts[0]}
        totals.extend(summarize('in_band', pol, d))
    prefix = mesh if case == 'IVC' else case
    save(prefix+'_levels.csv', rows)
    save(prefix+'_depth.csv', totals)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=['IVB', 'IVC', 'both'], default='both', nargs='?')
    parser.add_argument('--mesh', choices=list(MESH), default='AA', help='IVC discretization')
    args = parser.parse_args()
    cases = ['IVB', 'IVC'] if args.case == 'both' else [args.case]
    with tempfile.TemporaryDirectory() as work:
        os.chdir(work)
        load_sources(cases, args.mesh)
        for case in cases:
            if case == 'IVC':
                run(args.mesh)
            process(case, args.mesh)
