"""Reconstruct the low-frequency volumes before and after mean correction."""
import csv

import numpy as np

from .ellipsoid_report import label,counts,write_misses
from .krylov_report import ROOT,read,field,compare
from .mean_polarization import WEAK,TRIALS,setup,target


def verify(r,y):
    x = field(r)
    assert x.shape==y.shape==(168,4) and np.isfinite(x).all()
    s = compare(x,y,False)
    for k,value in r['score'].items():
        np.testing.assert_allclose(s[k],value,rtol=1.e-9,atol=1.e-10)
    return s


def summarize(rows):
    a,b = rows
    assert len(a)==len(b)==len(TRIALS)
    for i,(u,v) in enumerate(zip(a,b)):
        assert u['case']=='mean_polarization' and v['case']=='mean_fast' and v['level']==1
        for r in (u,v):
            assert r['index']==i and (r['kind'],r['n'])==TRIALS[i]
            assert r['threads']==1 and r['cpu']==a[0]['cpu'] and r['system']=='linux'
            assert r['detail']['volume_resolution']['interface_normal']=='fraction_gradient'
    diff = max(abs(np.array(u['grid'])-v['grid']).max() for u,v in zip(a,b))
    assert diff<5.e-12
    return diff


def run():
    base = {(r['kind'],r['n']):r for r in read(ROOT/'ellipsoid_pilot.jsonl')
            if r['method']=='gradient'}
    base.update({(r['kind'],r['n']):r for r in read(ROOT/'weak_volume.jsonl')})
    slow,fast = [read(ROOT/(name+'.jsonl')) for name in ('mean_polarization','mean_fast')]
    diff = summarize((slow,fast))
    host = slow[0]
    text = [
        '# Correcting the average field of a single small region','',
        'A weak polarization can have a large relative error when the first '
        'variation vanishes. For one material in air, match the second variation '
        'of the electrostatic and magnetostatic dipoles, while retaining the full '
        'frequency-dependent volume solve. The correction tested here uses the '
        'same tensor N for the electric and magnetic diagonal sectors. Leave '
        'the curl interactions unchanged.','',
        '## Construction','',
        'For cell fractions fᵢ, normals nᵢ, and a constant contrast X = εᵣ − I '
        'or μᵣ − I, the [laminate law](../METHOD.md#volume-polarization-solver) '
        'has expansion fᵢX − fᵢ(1−fᵢ) X nᵢnᵢᵀ X + O(‖X‖³). Let Hᵢⱼ be the '
        'static tensor of the volume grid including the negative self term. '
        'For a uniform incident field the second variation of the mean '
        'polarization is −X Nₕ X, with','',
        '```text',
        'W   = Σᵢ fᵢ',
        'Nₕ  = [Σᵢ fᵢ(1−fᵢ) nᵢnᵢᵀ − Σᵢⱼ fᵢ Hᵢⱼ fⱼ] / W',
        'ΔEᵢ = (Nₕ − N) Σⱼ Pⱼ / W .',
        '```','',
        'P is the unknown cell polarization, already scaled by the occupied '
        'fraction. Add ΔEᵢ at every active cell in every matrix application. '
        'The update is a real symmetric rank-at-most-three matrix per sector. '
        'Its constant spatial part shifts the second variation to −X N X. '
        'The static continuum N comes from the [surface charge integral]'
        '(STATIC_CHARGE.md) on the actual input polygons. The update does not '
        'ensure accuracy at high contrast, in higher spatial moments or at '
        'larger electrical size.','',
        'The slow prototype applies the existing scalar-potential part of the '
        'complex surface operator at normalized k = 1e−8. It uses three real '
        'charge maps and sums the static grid operator on three independent '
        'uniform inputs. The fast version uses the scalar surface integral at '
        'level 1. Compute the cell pair weights Σᵢ fᵢ fᵢ₊ᵣ by one real FFT and '
        'one inverse FFT with linear padding. Contract each displacement with '
        'the same static near and far dyads. The largest entry difference in '
        f'Nₕ over all comparisons is {diff:.4g}.','',
        '## Fields against the independent limit','',
        'Keep the centered [fraction normals](INTERFACE.md), cell count, polarizations '
        'and iterative tolerances fixed. The first group uses the [near-air '
        'examples](BORN_NULLS.md) and the second the [original tilted materials]'
        '(ELLIPSOIDS.md). Use their 168 bistatic directions and all four channels '
        'at k₀a = 2e−8. Direct fields only. Give main and weak maximum dB errors, '
        'split 40 dB below peak. ΔF is maximum complex error divided by peak. '
        '[Signed misses](mean_misses.csv) include all finite errors above 1 dB.','',
        f"Linux x64, {host['cpu']}, one low-priority worker sharing a four-core "
        f"quota. NumPy {host['numpy']}, SciPy {host['scipy']}. Each corrected "
        'solve ran in a fresh process. Use the original reports for baseline '
        'timing. Wall times include competition for the host. Use process CPU '
        'times to compare the work. RSS includes the reference.','',
        '| case | grid | method | unknowns | steps | wall s | CPU s | surface CPU | grid CPU | peak MiB | main % in 1 dB | worst dB | over 3 dB | ΔF |',
        '|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    with (ROOT/'mean_misses.csv').open('w',encoding='utf-8',newline='') as stream:
        sink = csv.writer(stream,lineterminator='\n')
        sink.writerow(('case','grid','method','az_deg','el_deg','channel','weak','signed_dB','error_m'))
        for i,(name,n) in enumerate(TRIALS):
            y,_ = setup(name,'volume',n) if i<len(WEAK) else target(name)
            for mode,r in zip(('base','slow','fast'),(base[name,n],slow[i],fast[i])):
                d = r['detail']
                s = verify(r,y)
                write_misses(sink,name,n,mode,s)
                time = '– | – | – | – | –' if mode=='base' else (
                    f"{r['wall']:.3f} | {r['cpu_s']:.3f} | {r['surface_cpu']:.4f} | "
                    f"{r['volume_cpu']:.4f} | {r['peak_MiB']:.1f}")
                text.append(f"| {name} | {n} | {mode} | {d['dof']} | {d['max_iterations']} | "
                            f"{time} | {s['pct_1dB']:.2f} | {label(s)} | {counts(s)} | "
                            f"{s['all_complex_peak']:.4g} |")
    text += [
        '','## All corrected runs','',
        '| method | wall s | CPU s | surface CPU | grid CPU | peak MiB | worst weak dB near air |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for name,rows in (('slow',slow),('fast',fast)):
        totals = [sum(r[k] for r in rows) for k in ('wall','cpu_s','surface_cpu','volume_cpu')]
        text.append(f"| {name} | "+' | '.join(f'{v:.3f}' for v in totals)+
                    f" | {max(r['peak_MiB'] for r in rows):.1f} | "
                    f"{max(r['score']['weak_worst_dB'] for r in rows[:len(WEAK)]):.5g} |")
    text += [
        '','## Repeat from the tool directory','',
        'Build the prototype in [the static charge test](STATIC_CHARGE.md). '
        'Use the raw baseline records and the volume code at `1059fb6`.','',
        '```bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'mkdir -p scratch/gradient_control',
        'git archive 1059fb6 -- fullwave | tar -xf - -C scratch/gradient_control',
        'export PYTHONPATH="$PWD/scratch/gradient_control:$PWD"']
    for name in ('mean_polarization','mean_fast'):
        text += [
            f'for i in {{0..{len(TRIALS)-1}}}; do',
            f'  nice -n 19 python -P -m checks.{name} "$i" || exit',
            f'done >results/{name}.jsonl']
    text += ['unset PYTHONPATH','python -m checks.mean_report','```','']
    (ROOT/'MEAN_FIELDS.md').write_text('\n'.join(text),encoding='utf-8')


if __name__=='__main__':
    run()
