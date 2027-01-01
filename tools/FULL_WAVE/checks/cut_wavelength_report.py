"""Rescore competing interface normals against four finite-frequency references."""
import csv

import numpy as np

from .cut_wavelength import JOBS,TRIALS,METHODS,truth,compare
from .electrical_cells import result
from .ellipsoid_report import label,counts,fit,write_misses
from .krylov_report import ROOT,read,field


def run():
    rows = read(ROOT/'cut_wavelength.jsonl')
    keys = [(k,n,m) for k,n in TRIALS for m in METHODS]
    assert [(r['kind'],r['n'],r['method']) for r in rows]==keys
    host = rows[0]
    refs = {k:truth(k) for k in JOBS}
    table = {}
    text = [
        '# Normal choice at finite electrical size','',
        'Use the same NPZ properties, loss, offset, input skin, reference series and '
        'receive grid as the [material wavelength check](GRID_WAVES.md). '
        'Test a closest facet, centered differences of the clipped fill fraction and '
        'the net outward area in the cell. Compare all four channels against the '
        'continuous profiles at 168 bistatic directions. Each pair below gives '
        'returns through 40 dB below the reference peak and then weaker finite '
        'returns. Treat reference amplitudes below 1e−12 of peak as zeros. '
        'Report the maximum complex error over all samples, including zeros, '
        'as a fraction of reference peak (ΔF). '
        '[Signed errors above 1 dB](cut_wave_misses.csv) include the two-grid test.','',
        f"Linux x64, {host['cpu']}, one worker on a shared four-core quota, "
        f"NumPy {host['numpy']} and SciPy {host['scipy']}. Wall and CPU time include "
        'the whole solve. Give the CPU milliseconds spent constructing normals '
        'separately. Peak process MiB are cumulative across the three methods '
        'at each size and material in table order.','',
        '| profile | k₀a | grid | normal | unknowns | steps | wall s | CPU s | normal ms | MiB | main % in 1 dB | worst dB | over 3 dB | ΔF |',
        '|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    with (ROOT/'cut_wave_misses.csv').open('w',encoding='utf-8',newline='') as stream:
        sink = csv.writer(stream,lineterminator='\n')
        sink.writerow(('profile','grid','normal','az_deg','el_deg','channel','weak','signed_dB','error_m'))
        for i,(r,(name,n,m)) in enumerate(zip(rows,keys)):
            assert r['case']=='cut_wave' and r['index']==i//len(METHODS)
            assert r['system']=='linux' and r['threads']==1 and r['cpu']==host['cpu']
            assert r['ka']==JOBS[name][0] and r['norm_cpu']<=r['cpu_s']
            x,y,d = field(r),refs[name],r['detail']
            assert x.shape==y.shape==(168,4) and np.isfinite(x).all()
            s = compare(x,y,False)
            for key,value in r['score'].items():
                np.testing.assert_allclose(s[key],value,rtol=1.e-9,atol=1.e-10)
            table[name,n,m] = x
            write_misses(sink,name,n,m,s)
            text.append(f"| {name} | {r['ka']} | {n} | {m} | {d['dof']} | {d['max_iterations']} | "
                        f"{r['wall']:.3f} | {r['cpu_s']:.3f} | {1.e3*r['norm_cpu']:.3f} | "
                        f"{r['peak_MiB']:.1f} | {s['pct_1dB']:.2f} | {label(s)} | {counts(s)} | "
                        f"{s['all_complex_peak']:.4g} |")
        text += [
            '','## Linear extrapolation on the saved fields','',
            'The nominal widths are the diameter divided by 18 or 29. Keep the '
            'finer result if the correction would exceed half of its peak. '
            'Apply the local [grid-change flags](ELECTRICAL.md) before any '
            'correction. A quiet miss exceeds 3 dB with no local flag.','',
            '| profile | normal | flags | fine worst dB | fine quiet | accepted | main % in 1 dB | projected worst dB | over 3 dB | projected quiet |',
            '|---|---|---:|---:|---:|---|---:|---:|---:|---:|']
        for name,y in refs.items():
            for m in METHODS:
                a,b = table[name,18,m],table[name,29,m]
                x,used = fit(a,b,18,29)
                v,w = result(b,y,b,a),result(x,y,b,a)
                write_misses(sink,name,'18+29',m,w)
                text.append(f"| {name} | {m} | {v['flags']} | {label(v)} | "
                            f"{v['quiet']}/{v['quiet_weak']} | {used} | {w['pct_1dB']:.2f} | "
                            f"{label(w)} | {counts(w)} | {w['quiet']}/{w['quiet_weak']} |")
    text += [
        '','## Decision','',
        'Keep nearest facets in these electrically larger cases. The centered '
        'difference reduced the direct main maximum on the graded material, '
        'but increased the weak maximum on the radial tensor. It also increased '
        'the number of main misses on the dense uniform case. All three '
        'methods rejected that extrapolation. Use the automatic scalar reduction '
        'or a higher internal wavelength target before trusting these cuts.','',
        '','## Repeat from the tool directory','',
        'Build the optional area experiment and extract `scratch/base` as in the '
        '[near-transparent study](INTERFACE.md).','',
        '```bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'export PYTHONPATH="$PWD/scratch/base:$PWD"',
        'for i in {0..7}; do',
        '  nice -n 19 python -P -m checks.cut_wavelength "$i" || exit',
        'done >results/cut_wavelength.jsonl',
        'python -m checks.cut_wavelength_report','```','']
    (ROOT/'CUT_WAVELENGTH.md').write_text('\n'.join(text),encoding='utf-8')


if __name__=='__main__':
    run()
