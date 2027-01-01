"""Decode cost and grouped substitution timing on the same rocket as SECTORS."""
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
from statistics import median

import numpy as np

from .inverse_report import FIELDS as DENSE
from .large_pec import collect,load
from .metrics import score
from .rocket_report import read
from .rocket_suite import detail
from .sector_report import FIELDS as ORIGINAL,label as original,reproduce


ROOT = Path('results')
REPLAY = ROOT/'warm_replay.jsonl'
SWEEPS = ROOT/'warm_sweeps.jsonl'
FIELDS = 'warm_fields.csv'


def label(r):
    return Path(r['save']).stem.removeprefix('warm-').split('-rocket-')[0]


def audit(r):
    z = np.array(r['values']).view(complex)
    base = np.array(r['control']).view(complex)
    assert z.shape==(r['columns'],)
    for k,v in score(z,base).items():
        np.testing.assert_allclose(r[k],v,rtol=1.e-10,atol=1.e-10)
    assert r['disk']['live_bytes']==0 and r['defect']['columns']==r['columns']
    if r['mode']=='cold':
        assert not r['memory']
    else:
        m, = r['memory']
        assert 0<=m['stacks']<=m['decoded']<=m['allowance']<=m['cap']
        if m['transfer']==0:
            assert r['reads']==r['upload']


def replay_lines(rows):
    first = rows[0]
    columns = first['columns']
    lines = ['## Reload the assembled sector','',
        f"Use the {first['n']:,}-current reciprocal sector and {columns} columns from "
        '[TREES](TREES.md). Start with all original strips on disk. Factor once. Cold '
        'decodes the strips again with every correction. Keep restores individual arrays '
        'on first use. Stack additionally concatenates the right factors of adjacent '
        'strips. A full cap is sufficient for the sector. The partial cap is in decimal '
        'GB. Use the same factor threshold and RHS in every run, changing only the '
        'panel width, scratch encoding and decoded cache. RAM and GB refer to process '
        'peak RSS in MiB and decimal GB. Time excludes restoring the archive, the '
        'initial upload and the subsequent double precision audit. MiB includes the '
        'initial restore. Total MiB also includes the independent audit.','',
        '| Run | Width | Encoding | Mode | Cap GB | Decode GB | Stacked GB | Read GB | Factor s | Restore s | Products s | Solve s | Total s | MiB | Total MiB |',
        '|---:|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    summary = defaultdict(list)
    changes = []
    for j,r in enumerate(rows,1):
        audit(r)
        assert r['columns']==columns and r['n']==first['n'] and r['control']==first['control']
        mem = r['memory'][0] if r['memory'] else {}
        packed = 'packed' if r['packed'] else 'plain'
        mode = r['mode']
        cap = r['cache_GB'] if mem else 0.
        d = r['defect']
        assert d['final_maximum']<=d['residual_target']
        lines.append(f"| {j} | {r['width']} | {packed} | {mode} | {cap:g} | "
            f"{mem.get('decoded',0)*1.e-9:.3f} | {mem.get('stacks',0)*1.e-9:.3f} | "
            f"{r['reads']*1.e-9:.3f} | {r['factor_s']:.3f} | {mem.get('elapsed',0.):.3f} | "
            f"{d['action_s']:.3f} | {r['solve_s']:.3f} | {r['wall_s']:.3f} | "
            f"{r['peak_solve_MiB']:.1f} | {r['peak_MiB']:.1f} |")
        changes.append(f"| {j} | {d['products']} | {r['full_residual']:.4g} | {r['projected']:.4g} | "
            f"{r['current_change']:.4g} | {r['worst_dB']:.4g} | {r['weak_worst_dB']:.4g} | "
            f"{r['relative_complex_peak']:.4g} |")
        if r['packed'] and (not mem or mem['transfer']==0):
            summary[r['width'],mode].append(r['solve_s'])
    lines += ['','Read counts substitution only. Products times all row applications. '
        'Restore and products are included in solve. Plain still exploits reciprocal '
        'diagonal symmetry. GB decoded is the extra resident matrix data.','',
        '### Paired packed substitutions','',
        'Median time of two opposite orders with space for all matrix strips. '
        'Use the individual RSS and errors for these trials above and below.','',
        '| Width | Cold s | Keep s | Stack s | Cold / keep | Keep / stack |',
        '|---:|---:|---:|---:|---:|---:|']
    for w in sorted({r['width'] for r in rows}):
        assert all(len(summary[w,m])==2 for m in ('cold','keep','stack'))
        a,b,c = [median(summary[w,m]) for m in ('cold','keep','stack')]
        lines.append(f'| {w} | {a:.3f} | {b:.3f} | {c:.3f} | {a/b:.2f} | {b/c:.2f} |')
    lines += ['','### Audit against the frozen inputs','',
        'Full is the largest relative current equation residual on the original rows, '
        'after another reload of the unencoded input. Projected uses a separately '
        'integrated check. Compare every current column in relative norm and every '
        'complex sector reaction with the TREES current control. Weak means below '
        '−40 dB relative to its peak. Each reaction is one sector contribution.','',
        '| Run | Products | Full | Projected | Δ current | Worst dB | Weak dB | Δ reaction / peak |',
        '|---:|---:|---:|---:|---:|---:|---:|---:|',*changes]
    return lines


def sweep_lines(warm,cold,store):
    fixed = ['controlhi','grouphi','late','all']
    a = {original(r):r for r in cold if original(r) in fixed}
    b = {label(r):r for r in warm}
    assert set(a)==set(fixed) and set(b)=={m+'-'+k for k in fixed for m in ('keep','stack')}
    if store:
        collect({k:r for k,r in b.items() if r['case']=='production'},FIELDS)
    dense = load('disk-4',DENSE)
    lines = ['## Whole sweeps','',
        'Keep the mesh, sector sequence, magnetic currents, impedance and packed '
        'scratch settings in [SECTORS](SECTORS.md). Some warm sweeps shared '
        'short lower-priority tests of meshing, file handling and small matrix '
        'checks. Later plans in this series include the bidirectional geometry '
        'check. The comparison uses each '
        'corresponding cold run there. Full wall time includes the 3-D '
        'symmetry reduction, assembly, correction and field checks for 360 '
        'equatorial azimuths. Peak MiB is for the whole sweep. GB read includes '
        'assembly, factorization and waves. Cache GB is the largest decoded cache '
        'in any one sector. A larger cap on projected directions can change the '
        'illumination rank and number of passes through the factor.','',
        '| Setting | Mode | Wall s | Factor s | Solve s | Restore s | Products s | Reads GB | Cache GB | Peak MiB |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    scores,alerts = [],[]
    for tag in fixed:
        base = a[tag]
        for mode in ('cold','keep','stack'):
            key = tag if mode=='cold' else mode+'-'+tag
            r = base if mode=='cold' else b[key]
            assert r['options']==base['options'] and r['trial']==base['trial'] and r['model']==base['model']
            if r['case']!='production':
                alerts.append(f"* {key} refused after {r['seconds']:.2f} s, {r['peak_MiB']:.1f} MiB. {r['reason']}")
                continue
            d,g,mem = r['details'],r['defect'],r.get('memory',[])
            t = d['times']
            x = load(key,ORIGINAL if mode=='cold' else FIELDS)
            s = detail(x,dense)
            for k in ('worst_dB','weak_worst_dB','relative_complex_peak'):
                np.testing.assert_allclose(r[k],s[k],rtol=1.e-10,atol=1.e-10)
            io = d['hierarchy']['scratch_io']
            assert not io['live_bytes'] and g['final_maximum']<=g['residual_target']
            assert all(m['decoded']<=m['allowance'] for m in mem)
            restore = sum(m['elapsed'] for m in mem)
            cache = max([m['decoded'] for m in mem] or [0])
            lines.append(f"| {tag} | {mode} | {r['seconds']:.2f} | {t['factor']:.2f} | "
                f"{t['solve']:.2f} | {restore:.2f} | {g['action_s']:.2f} | "
                f"{io['read_bytes']*1.e-9:.2f} | {cache*1.e-9:.3f} | {r['peak_MiB']:.1f} |")
            scores.append(f"| {tag} | {mode} | {d['columns']} | {g['products']} | "
                f"{g['final_maximum']:.4g} | {d['relative_residual']:.4g} | "
                f"{s['worst_dB']:.4g} | {s['weak_worst_dB']:.4g} | "
                f"{s['relative_complex_peak']:.4g} | {abs(x[:,2:]).max():.4g} |")
            alerts.extend([f"* {key} — {v}" for v in d['alerts']])
    return lines+['','### Fields against the full dense factor','',
        'Check all VV and HH against [INVERSE](INVERSE.md). Use a common −40 dB '
        'floor. Cross gives the larger absolute VH or HV at any symmetry null in '
        'meters. All rows checks the stored strips after packing. Projected uses '
        'independent rows. [Complex values](warm_fields.csv) retain each look.','',
        '| Setting | Mode | Columns | Products | All rows | Projected | Worst dB | Weak dB | ΔF / peak | Cross m |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|',*scores,
        '','### Warnings and refusals','',*(alerts or ['None.'])]


def write(store):
    replays,sweeps,cold = map(read,(REPLAY,SWEEPS,ROOT/'project_trials.jsonl'))
    assert len(replays)==22 and len(sweeps)==8
    first = replays[0]
    assert all(r['system']=='linux' and r['cpu']==first['cpu'] and r['threads']==4 and
               r['ghz']==4 for rows in (replays,sweeps,cold) for r in rows)
    lines = ['# Disk transfers during defect correction','',
        f"Linux x64, {first['cpu']}, four-core quota, four native and BLAS workers. "
        'Use fresh processes and a 4 GHz loaded 100 inch rocket with 100 + 15j Ω '
        'surface impedance. The tests isolate the effect of caching from that of '
        'relaxing the reciprocal inverse to a tolerance of 0.03. '
        'No external physical truth is available on this target.','',
        *replay_lines(replays),'',*sweep_lines(sweeps,cold,store),'','## Repeat','',
        'First restore or rerun the projected trials in SECTORS. Use the tree inputs '
        'from TREES. Omit `--collect` to use archived fields.','',
        '~~~bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
        'python -m checks.tree_data scratch/tree4.npz --ghz 4 --kind loaded --leaf 1280 --sector 2 --count 128',
        'python -m checks.tree_replay scratch/tree4.npz current --label current --batch 96 --shape 3 --minrows 800',
        '(']
    for r in replays:
        cmd = f"  python -m checks.warm_trial {r['mode']} --sector {r['path']} --width {r['width']}"
        if not r['packed']:
            cmd += ' --plain'
        if r['cache_GB']!=3.:
            cmd += f" --cache {r['cache_GB']}"
        lines.append(cmd+' || exit')
    lines += [') >'+str(REPLAY),
        'python -c "import numpy as np; from checks.large_pec import load; '
        "np.save('scratch/inverse-disk-rocket-4.npy',load('disk-4','inverse_fields.csv'))\"",'(']
    for r in sweeps:
        cmd = reproduce(r).replace('checks.sector_trial','checks.warm_trial '+r['retention'])
        lines.append('  '+cmd+' || exit')
    lines += [') >'+str(SWEEPS),'python -m checks.warm_report --collect','~~~','']
    (ROOT/'WARM.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    write(p.parse_args().collect)
