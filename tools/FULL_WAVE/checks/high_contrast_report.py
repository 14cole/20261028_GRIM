"""Check volume and transmission solutions where iteration convergence proved misleading."""
import csv
import numpy as np

from .krylov_profile import PROBES,probe
from .krylov_report import ROOT,field,read
from .tensor_cases import CHANNELS,directions,compare
from .electrical_cells import result


def fields(items,ref):
    peak = abs(ref).max()
    az,el,_ = directions(False)
    tab = ['## Angular errors','',
           'Use the series peak across all four channels. Above the −40 dB floor '
           'give the percentage within 1 dB and the maximum absolute error. Report '
           'weaker finite returns separately. Count misses over 3 dB on either side. '
           'Zero weak error can mean there are no finite weaker samples. Treat '
           'series returns below 10⁻¹² of peak as nulls and show leakage in meters. '
           'The [full grid](high_contrast_fields.csv) leaves the dB column blank at nulls.','',
           '| Solution | Within 1 dB | Worst dB | Weak dB | Over 3 dB | Null m | Worst az/el/channel |',
           '|:---|---:|---:|---:|---:|---:|:---|']
    with (ROOT/'high_contrast_fields.csv').open('w',newline='',encoding='utf8') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['solution','az_deg','el_deg','channel','ref_real_m','ref_imag_m',
                    'real_m','imag_m','signed_dB'])
        for title,x in items:
            a = compare(x,ref,False)
            db = 20*np.log10(np.maximum(abs(x),1.e-15*peak)/np.maximum(abs(ref),1.e-15*peak))
            i,j = np.unravel_index(np.argmax(np.where(abs(ref)>=.01*peak,abs(db),-1.)),ref.shape)
            loc = f'{az[i//len(el)]:g}/{el[i%len(el)]:g}/{CHANNELS[j]}'
            np.testing.assert_allclose(abs(db[i,j]),a['worst_dB'],atol=1.e-12)
            tab.append(f"| {title} | {a['pct_1dB']:.3f}% | {a['worst_dB']:.5g} | {a['weak_worst_dB']:.5g} | "
                       f"{a['over_3dB']}/{a['weak_over_3dB']} | {a['max_leakage_m']:.5g} | {loc} |")
            for i,j in np.ndindex(ref.shape):
                w.writerow([title,az[i//len(el)],el[i%len(el)],CHANNELS[j],
                            ref[i,j].real,ref[i,j].imag,x[i,j].real,x[i,j].imag,
                            db[i,j] if abs(ref[i,j])>peak*1.e-12 else ''])
    return tab


def main():
    n,ka,eps,mu,tx = PROBES['contrast']
    _,ref = probe('contrast',n)
    original, = [r for r in read(ROOT/'krylov_compact.jsonl') if r['name']=='contrast']
    plans = read(ROOT/'contrast_plans.jsonl')
    vv, = read(ROOT/'contrast_volume.jsonl')
    surface = read(ROOT/'contrast_surface.jsonl')
    automatic, = read(ROOT/'contrast_routed.jsonl')
    assert automatic['detail']['constant_bulk_properties']==['a.eps']
    np.testing.assert_allclose(field(automatic),field(surface[0]),rtol=1.e-11,atol=abs(ref).max()*1.e-12)
    change = float(abs(field(automatic)-field(surface[0])).max())
    assert [r['quality'] for r in surface]==['standard','fine']
    assert [r['method'] for r in plans]==['surface','compact','auto','surface']
    text = ['# A high-contrast sphere after linear convergence','',
            'Revisit the large error in [the volume iteration study](RECURRENCE.md). '
            f'Use k₀a = {ka}, εᵣ = {eps} and μᵣ = {mu} on the same lossless sphere. '
            f'Illuminate at azimuth {tx[0]:g}° and elevation {tx[1]:g}°. Compare all '
            'four channels on 168 receive directions with the smooth-sphere series. '
            'Each job starts from the same translated triangulation. Explicit '
            'volume settings keep the diagonal ε on a tensor grid. Scalar input '
            'selects the transmission surface currents. The final trial gives the '
            'same diagonal ε without volume settings. The residual is a check on each discrete system. '
            'Only the comparison with the series tests the complete solution.','',
            f"Linux x64, {original['cpu']}, one native worker, one BLAS thread, "
            'four-core quota shared with other jobs. Peak RSS includes the reference '
            'and interpreter. The fixed-grid experiment excludes the energy check. '
            'The other solves include lossless balance.','',
            '## Historical plans','',
            'Give current counts on the surfaces and box sizes for volume grids. '
            'The volume plans here used 20 inner steps. See the [revised timing '
            'calibration](VOLUME_TIME.md) for later estimates. The automatic GMRES '
            'forecast on this model is included for the storage comparison.','',
            '| Method | Quality | Dimensions | Planned MiB | Planned s |',
            '|:---|:---|:---|---:|---:|']
    for r in plans:
        assert r['case']=='contrast_plan'
        for d in r['plan']:
            size = ' × '.join(map(str,d['shape'])) if 'shape' in d else f"{d['dof']:,}"
            text.append(f"| {r['method']} | {r['quality']} | {size} | "
                        f"{d['estimated_bytes']/2**20:.1f} | {d['estimated_seconds']:.2f} |")
    text += ['','## Measurements','',
             'Volume jobs select compact iteration. Give the finer solve size, '
             'linear residual and power violation on the direct grid in a two-grid '
             'job. Timings cover both grids. The last column gives the largest '
             'complex error of the returned result relative to the series peak.','',
             '| Request | Unknowns | Wall s | CPU s | MiB | Residual | Energy | Max ΔF |',
             '|:---|---:|---:|---:|---:|---:|---:|---:|']
    items,alerts = [],[]
    for title,r in zip(['Fixed grid','Automatic grids','Surface','Fine surface','Automatic tensor'],
                       [original,vv,*surface,automatic]):
        assert r['threads']==1 and r['cpu']==original['cpu'] and r['name']=='contrast'
        if r['case']=='contrast_refused':
            alerts.append(f"* {title} refused after {r['seconds']:.2f} wall s, {r['cpu_s']:.2f} CPU s "
                          f"and {r['peak_MiB']:.1f} MiB. {r['reason']}")
            continue
        x,d = field(r),r['detail']
        np.testing.assert_allclose(ref,field(r,'truth'),atol=1.e-13)
        a = compare(x,ref,False)
        for k in ('worst_dB','weak_worst_dB','max_leakage_m','pct_1dB','over_3dB','all_complex_peak'):
            np.testing.assert_allclose(a[k],r['score'][k],atol=1.e-12)
        p = d.get('power_check')
        energy = f"{p['relative_violation']:.4g}" if p else '—'
        text.append(f"| {title} | {d['dof']:,} | {r['wall']:.2f} | {r['cpu_s']:.2f} | "
                    f"{r['peak_MiB']:.1f} | {d['relative_residual']:.4g} | {energy} | {a['all_complex_peak']:.5g} |")
        alerts.extend(f'* {title} — {msg}' for msg in d['alerts'])
        if r is vv:
            x1,x2 = field(r,'coarse'),field(r,'fine')
            np.testing.assert_allclose(x2+d.get('extrapolation_scale',0.)*(x2-x1),x,atol=1.e-13)
            assert a['over_3dB']==12 and result(x,ref,x2,x1)['quiet']==0
            assert compare(x2,ref,False)['worst_dB']<a['worst_dB']
            items.extend([('Coarse direct',x1),('Fine direct',x2)])
        items.append((title,x))
    text += ['',*fields(items,ref),'',
             f'The exact reduction to scalar input changed the field by at most {change:.5g} m '
             'relative to direct scalar input. Keep the surface calculation on this problem. '
             'The two-grid volume extrapolation worsened the largest error of the fine direct field. '
             'The grid change flagged all twelve in-band misses over 3 dB. Exact reduction does '
             'not carry over to a spatially varying or genuinely anisotropic body.',
             '','## Warnings','',*alerts,'','## Repeat from tools/FULL_WAVE','',
             'Regenerate the fixed-grid trial in [RECURRENCE](RECURRENCE.md). '
             'New plans use the revised timing model.','',
             '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
             'for arg in surface compact auto "surface --quality fine"; do',
             '  nice -n 19 python -m checks.contrast_check contrast $arg --plan || exit',
             'done >results/contrast_plans.jsonl',
             'nice -n 19 python -m checks.contrast_check contrast compact >results/contrast_volume.jsonl',
             'for q in standard fine; do',
             '  nice -n 19 python -m checks.contrast_check contrast surface --quality "$q" || exit',
             'done >results/contrast_surface.jsonl',
             'nice -n 19 python -m checks.contrast_check contrast tensor >results/contrast_routed.jsonl',
             'python -m checks.high_contrast_report','~~~','']
    (ROOT/'HIGH_CONTRAST.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
