"""Rebuild the volume timing, paired product and absolute field comparisons."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median
import numpy as np

from .metrics import score
from .rocket_report import read


ROOT = Path('results')


def panels(lines,name,rows):
    modes = rows[0]['methods']
    assert modes[0]=='original' and all(r['methods']==modes for r in rows)
    assert len(rows)==12
    lines.extend(['','## '+name,'',
        'Report the sum of the per-grid medians and the median CPU ratio to original '
        'on the same grid. Minimum and maximum are the extremes of those ratios. '
        'MiB is the maximum process RSS for the paired experiment. A win means '
        'lowest median CPU seconds among all candidates in that row. Error is the '
        'maximum relative Euclidean error over every complex vector.','',
        '| Product | Sum wall s | Sum CPU s | Median ratio | Min | Max | Wins | MiB | Max Δ |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|'])
    def med(r,k,col):
        assert len(r['times'][k])==r['cycles']
        return median(v[col] for v in r['times'][k])
    for k in modes:
        wall = sum(med(r,k,0) for r in rows)
        cpu = sum(med(r,k,1) for r in rows)
        rel = [med(r,k,1)/med(r,'original',1) for r in rows]
        wins = sum(min(modes,key=lambda u:med(r,u,1))==k for r in rows)
        peak = max(r['peak_MiB'] for r in rows)
        err = max(r['errors'][k] for r in rows)
        assert err<3.e-13
        lines.append(f'| {k} | {wall:.5f} | {cpu:.5f} | {median(rel):.4f} | {min(rel):.4f} | '
                     f'{max(rel):.4f} | {wins} | {peak:.1f} | {err:.4g} |')
    lines.extend(['','Median milliseconds of process CPU per product. The two systems use electric '
        'polarizations only, or both electric and magnetic. A fresh process runs all '
        'methods for one grid and system.','',
        '| Grid | System | MiB | '+' | '.join(modes)+' |',
        '|:---|:---|---:|'+'---:|'*len(modes)])
    for r in rows:
        times = ' | '.join(f'{med(r,k,1)*1000:.4f}' for k in modes)
        lines.append(f"| {'×'.join(map(str,r['shape']))} | {r['kind']} | {r['peak_MiB']:.1f} | {times} |")


def performance(lines,title,rows,controls):
    lines.extend(['','## '+title,'',
        'CPU breakdown includes input-to-grid material sampling, formation of the '
        'Toeplitz kernel and repeated applications. Transforms include the setup FFT '
        'when it was in the timed module. Some columns overlap. Compare complete fields '
        'to the original run at the same grid in the last column, including the phase '
        'of every weak channel. ΔF is normalized by the original field peak.','',
        '| Profile | Cells | Method | DOF | Wall s | CPU s | MiB | Grid | Kernel | Apply | FFTs | Products | '
        'Residual | Worst dB | Leakage m | Max ΔF / peak |',
        '|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for r in rows:
        d = r['details']
        a,b = [np.array(r[k]).view(complex) for k in ('field','truth')]
        assert a.shape==(r['count'],4) and b.shape==(r['count'],2)
        s = score(a[:,:2],b)
        np.testing.assert_allclose(s['worst_dB'],r['worst_dB'],atol=1.e-12)
        np.testing.assert_allclose(abs(a[:,2:]).max(),r['cross_m'],atol=1.e-14)
        key = (r['name'],r['size'],r['count'],r['ka'])
        if key not in controls:
            assert r['method']=='original'
            controls[key] = a,b
        x,y = controls[key]
        np.testing.assert_allclose(b,y,atol=1.e-13)
        error = float(abs(a-x).max()/abs(x).max())
        assert error<1.e-9
        t = r['cpu_times']
        fft = sum(t.get(k,0.) for k in ('fft','ifft','fftn','ifftn'))
        lines.append(f"| {r['name']} | {r['size']} | {r['method']} | {d['dof']:,} | {r['wall_s']:.3f} | "
                     f"{r['cpu_s']:.3f} | {r['peak_MiB']:.1f} | {t['_grid']:.3f} | {t['__init__']:.3f} | "
                     f"{t['apply']:.3f} | {fft:.3f} | {r['calls']['apply']:.0f} | {d['relative_residual']:.4g} | "
                     f"{r['worst_dB']:.6g} | {r['cross_m']:.4g} | {error:.4g} |")


def command(r):
    return (f"  nice -n 19 python -m checks.fft_trial {r['name']} {r['size']} {r['method']} "
            f"--turn {r['turn']} --ka {r['ka']:g} --count {r['count']} --threads {r['threads']} || exit")


def write(whole,release):
    tables = ['fft_profile','fft_panel','fft_tile']
    if whole or release:
        tables += ['fft_whole']
    if release:
        tables += ['fft_release']
    rows = {t:read(ROOT/(t+'.jsonl')) for t in tables}
    all_data = sum(rows.values(),[])
    assert all(r['threads']==1 and r['system']=='linux' for r in all_data)
    assert all(r.get('nthreads',1)==1 for r in all_data)
    cpu, = {r['cpu'] for r in all_data}
    lines = ['# Profiling and pruning the volume FFT','',
        f'Linux x64 on {cpu}. One low-priority worker and one BLAS thread with concurrent '
        'jobs on a four-core quota. CPU seconds are process time. Wall seconds include '
        'contention. Each complete solve starts a fresh process. RSS includes its Python '
        'interpreter and small reference. All linear algebra uses complex double precision.','',
        'A fixed monostatic sweep on a translated sphere uses both incident polarizations '
        'and all four output channels. Compare the co-polarized fields to the separate '
        'Mie series for the electric sphere or the [transformed tensor solution](TENSORS.md) '
        'for the radial case. Report absolute leakage for the zero cross channels. '
        'Cells refers to the requested number of cells across the diameter. These manual grids '
        'disable extrapolation. A small Krylov residual alone does not measure the physical error.']
    controls = {}
    performance(lines,'Original full-grid profile',rows['fft_profile'],controls)
    lines.extend(['','## Experiments','',
        'Test random complex polarizations against the complete padded convolution at '
        'identical occupancy and Fourier coefficients. Use a new vector each cycle. Mix '
        'the order of the trials and reverse it in the following cycle. Omit the warm-up '
        'cycle from the paired timings and check its output too. See '
        '[the first run](fft_panel.jsonl) and [the blocked variants](fft_tile.jsonl).','',
        '* Original transforms every padded row along all three axes. Whole repeats that '
        'path in the trial harness. Fused replaces the broadcast products by a native loop '
        'using one symmetric dyad and the electric and magnetic curl terms at each frequency.',
        '* X or Z starts at that coordinate, leaves all-zero rows untransformed, then '
        'uses reverse order after multiplication. The plain variants keep the original '
        'NumPy products. Copy grows a compact array one transform axis at a time.',
        '* Tile and thin execute the last forward transform, multiplication and first '
        'inverse transform on a group of lines. The suffix is the approximate maximum '
        'complex values per component in units of 1,024. Thin also grows compact '
        'storage along the other two axes.'])
    panels(lines,'Separate changes',rows['fft_panel'])
    panels(lines,'Tiling the last axis',rows['fft_tile'])
    if 'fft_whole' in rows:
        assert len(rows['fft_whole'])==24
        performance(lines,'Full solves with the candidate products',rows['fft_whole'],controls)
    if release:
        assert len(rows['fft_release'])==6
        performance(lines,'Packaged implementation',rows['fft_release'],controls)
    lines.extend(['','## Repeat','',
        'The prototype products use GCC on Linux. The release library uses the normal '
        '[Zig build](../README.md#tests-and-rebuild). Run from the tool directory.','',
        '~~~sh','mkdir -p scratch','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'gcc -std=c11 -O3 -fno-math-errno -ffp-contract=off -Wall -Wextra -Werror -fPIC -shared '
        '-o scratch/fft_product.so checks/fft_product.c','cp scratch/fft_product.so scratch/fft_strip.so'])
    for table,part in rows.items():
        lines.append('(')
        if table in ('fft_panel','fft_tile'):
            for r in part:
                lines.append(f"  nice -n 19 python -m checks.fft_panel {r['name']} {r['kind']} "
                             f"--cycles {r['cycles']} --methods {' '.join(r['methods'])} || exit")
        else:
            lines.extend(command(r) for r in part)
        lines.append(f') >results/{table}.jsonl')
    lines.extend(['python -m checks.fft_report'+(' --release' if release else ' --whole' if whole else ''),'~~~',''])
    (ROOT/'FFT.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--whole',action='store_true')
    p.add_argument('--release',action='store_true')
    write(**vars(p.parse_args()))
