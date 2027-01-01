"""Audit algebraic errors of five bases on exactly the same panel meshes."""
import numpy as np

from fullwave.materials import ETA0
from .krylov_report import ROOT,read,field
from .loaded_loops import KINDS,METHODS,SIZES,RESISTANCE,R,truth
from .long_wave import truth as perfect
from .screen_runs import screen_sphere
from .tensor_cases import compare


def check_series():
    limit,jump = [],[]
    for x in (.16,.09,.01,.0001,1.e-8,2.e-10):
        ref = perfect('pec',x)
        limit.append(abs(truth(x,0.)-ref).max()/abs(ref).max())
        if x>.001:
            for ohms in [.002,350.,RESISTANCE]:
                a = truth(x,ohms,True,center=np.zeros(3))
                b = R*screen_sphere(x,1.,1.,ohms/ETA0).item()
                jump.append(abs(a[:,:2]-b).max()/abs(b))
    assert max(limit+jump)<1.e-11
    return max(limit),max(jump)


def report():
    rows = read(ROOT/'loop_pilot.jsonl')
    assert [(r['name'],r['ka'],r['method']) for r in rows]==[
        (name,x,m) for name in KINDS for x in SIZES for m in METHODS]
    head = rows[0]
    assert all(r['case']=='loaded_loop' and r['threads']==1 and r['system']=='linux'
               and r['cpu']==head['cpu'] and r['ohms']==RESISTANCE for r in rows)
    controls = {(r['name'],r['ka']):r for r in rows if r['method']=='svd'}
    summaries = {}
    table = []
    for r in rows:
        key = r['name'],r['ka']
        ref = controls[key]
        f,g = field(r),field(ref)
        assert f.shape==g.shape==(168,4)
        assert r['n']==ref['n'] and r['loops']==ref['loops']
        peak = float(abs(f-g).max()/abs(g).max())
        q = summaries.setdefault(r['method'],[])
        q.append((r['rcond'],peak,r['residual']))
        table.append(f'| {r["name"]} | {r["ka"]} | {r["method"]} | {r["loaded"]}/{r["loops"]} | '
                     f'{r["rcond"]:.3g} | {r["residual"]:.3g} | {peak:.3g} | '
                     f'{r["wall"]:.3f} | {r["cpu_s"]:.3f} | {r["peak_MiB"]:.1f} |')
    limit,jump = check_series()
    lines = ['# Low-frequency pilot with free sheet resistance','',
             f'Linux x64, {head["cpu"]}, one core with NumPy {head["numpy"]} and SciPy {head["scipy"]}.',
             'Each row runs in a fresh process. Other work shared the machine.',
             'Measure assembly, change of basis, LU, both incident columns and',
             'all four receive and transmit pairs over the bistatic cut.',
             'Omit mesh creation and the subsequent condition and residual tests.',
             'Peak MiB is process-wide. This dense prototype compares stability.',
             'Small time differences here cannot select a faster implementation.','',
             f'The load is {RESISTANCE:g} Ω per square. Sphere is entirely resistive.',
             'Split replaces the lower half with PEC. Fin is a resistive annulus',
             'joined to a conducting drum, with a three-way edge. Use a = 0.1 m',
             'for the electrical size of each fixture. The panel grids are fixed.',
             'All methods split the scalar and vector potentials before scaling.','',
             '* Ordinary uses unweighted fundamental cycles of a breadth-first forest.',
             '* Scaled attenuates each of those cycles touching a resistive panel.',
             '* Tree prioritizes unloaded arcs of the triangle graph before scaling.',
             '* Star also chooses the least loaded panel as the common half of each',
             '  junction. The other bases use resistive panels first.',
             '* SVD separates the null space of the loaded half currents before',
             '  multiplying by the large load coefficient. Set the resulting exact',
             '  zeros explicitly. This provides the algebraic control.','',
             'The measured reciprocal condition number is an estimate in the',
             'one-norm. The residual is relative in the Frobenius norm. Field error',
             'means max |ΔF| divided by the largest amplitude of the corresponding',
             'SVD field. All controls share the discretization.','',
             '| method | least rcond | largest residual | largest field error |',
             '|---|---:|---:|---:|']
    for m,(cond,diff,resid) in ((m,np.array(a).T) for m,a in summaries.items()):
        lines.append(f'| {m} | {min(cond):.4g} | {max(resid):.4g} | {max(diff):.4g} |')
    lines += [
        '','## Check the control against the sphere series','',
        'For the regular Riccati function u and outgoing function h use',
        'u′²/(ζ + u′h′) and u²/(ζ + uh) for the TM and TE coefficient.',
        'Here ζ is sheet impedance divided by the free-space wave impedance.',
        'Continuity of the tangential electric field and the current jump give',
        'these forms after using uh′ − hu′ = −i. The normalized complex difference',
        f'at zero load from the PEC reference is {limit:.4g}. The difference',
        f'from the separate radial jump determinant on monostatic returns is {jump:.4g}.',
        'Run `check_series` in this script for the test frequencies and loads.','',
        'The raw prototype stores the two-by-two reaction matrix in row order',
        '(VV, VH, HV, HH). Reorder to VV, HH, VH, HV before scoring the sphere.',
        'The first group includes nonzero amplitudes within 40 dB of the peak.',
        'Weak includes all smaller amplitudes down to 1e−12 of peak. The last',
        'column reports absolute leakage at the remaining analytic zeros.','',
        '| k₀a | currents | % within 1 dB through floor | worst dB | weak dB | over 3 dB | weak over 3 dB | peak field error | leakage m |',
        '|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for x in SIZES:
        r = controls['sphere',x]
        # Stored directly from contract in row-major receive/transmit order.
        score = compare(field(r)[:,[0,3,1,2]],truth(x,RESISTANCE),False)
        assert score['all_complex_peak']<.15
        lines.append(f'| {x} | {r["n"]} | {score["pct_1dB"]:.3f} | {score["worst_dB"]:.4g} | '
                     f'{score["weak_worst_dB"]:.4g} | {score["over_3dB"]} | {score["weak_over_3dB"]} | '
                     f'{score["all_complex_peak"]:.4g} | {score["max_leakage_m"]:.4g} |')
    lines += [
        '','## Per-run measurements','',
        'Loaded is the number of cycles with nonzero load out of the cycle count.',
        'The SVD reports the rank of the half-current restriction.','',
        '| case | k₀a | basis | loaded | rcond | residual | field error | wall s | CPU s | peak MiB |',
        '|---|---:|---|---:|---:|---:|---:|---:|---:|---:|',
        *table,'','## Repeat from tools/FULL_WAVE','',
        '```sh','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'for name in sphere split fin; do',
        '  for x in .09 2.e-6 2.e-10; do',
        '    for m in ordinary scaled tree star svd; do',
        '      nice -n 19 python -m checks.loaded_loops "$name" "$x" "$m" || exit',
        '    done','  done','done >results/loop_pilot.jsonl',
        'python -m checks.loaded_report_low','```','']
    (ROOT/'SHEET_LIMIT.md').write_text('\n'.join(lines),encoding='utf-8')


if __name__=='__main__':
    report()
