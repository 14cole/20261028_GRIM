"""Audit full projected strips after exploiting current parity."""
from argparse import ArgumentParser
from itertools import groupby
from pathlib import Path
from statistics import median
from .rocket_report import read


def write(files):
    rows = [r for f in files for r in read(f)]
    cores, = {r['threads'] for r in rows}
    cpu, = {r['cpu'] for r in rows}
    assert all(r['case']=='parity' and r['system']=='linux' and r['args']['threads']==cores for r in rows)
    lines = ['# Can parity sectors share a compression?','',
        f'Linux x64 on {cpu}, shared four-core quota, {cores} native workers and BLAS threads. '
        'Use the 100 inch impedance rocket at 100 + 15j Ω on the survey mesh with '
        'the earlier edge ordering. Time compression only, after the full direct '
        'projection and before the double precision audit of every stored entry. '
        'Rows and columns count reduced currents in one sector. Use the median of '
        'the forward and reversed trials. CPU ratio divides ordinary by shared CPU '
        'seconds. MiB is cumulative process peak resident memory including the '
        'input and earlier audits. These are matrix approximation errors. No '
        'RCS was evaluated here.','',
        '## Rotation of the current pair','',
        'Let C send (J,M) to (−M,J). The nonlocal terms Z contain equal '
        'and opposite diagonal kernels and identical off-diagonal kernels. '
        'Cᵀ Z C = −Z. The impedance adds local terms which need separate '
        'treatment. A reflection of the mesh reverses the relative sign '
        'of the current types. For two symmetry lifts P and R check the '
        'relation C P = R S with S a signed permutation. Then Sᵀ Rᵀ Z R S '
        'equals −Pᵀ Z P only away from the local terms. Cut between complete '
        'current pairs and check the relation within each strip.','',
        'For distinct sectors, compress one strip and transfer the factors '
        'using S. For repeated sectors check that S is an involution. In the '
        'real sum and difference coordinates of each signed pair the nonlocal '
        'terms couple only opposite signs. Compress those two rectangles and '
        'transform their factors back. In both cases use the measured defect '
        'to retain exceptional rows exactly. Keep enough large rows to meet '
        'the strip error budget. Use orthogonal coordinate columns for these '
        'rows. A failed rank limit triggers ordinary compression including its '
        'dense fallback. All variants store complete factors for later use.','',
        'The table gives CPU times for both paths and wall time for each. MB '
        'counts the stored complex values in all sectors named in that row, '
        'using decimal units. Hold is the number of rows set aside before '
        'compression, per matrix. Width reports retained ranks in sector order. '
        'A D means dense. Error is the largest measured relative Frobenius '
        'error over all listed matrices. See [the method](../checks/sector_parity.py) '
        'and the JSON records in the commands below.','',
        '| GHz | Strip | Source leaves | Sectors | Rows × columns | Mode | Hold | Fallback | Width | MB | Wall s | CPU s | Ratio | MiB | Error |',
        '|---:|---:|:---|:---|---:|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|']
    commands = []
    for _,group in groupby(rows,key=lambda r:r['args']):
        records = list(group)
        args = records[0]['args']
        for _,pair in groupby(records,key=lambda r:r['sectors']):
            trial = list(pair)
            for mode in ('independent','shared'):
                obs = [x for x in trial if x['mode']==mode]
                assert len(obs)==args['cycles']
                r = obs[0]
                assert all(o['storage']==r['storage'] and o['fallback']==r['fallback'] for o in obs)
                cpu = median(x['cpu_s'] for x in obs)
                wall = median(x['wall_s'] for x in obs)
                if mode=='independent':
                    ordinary = cpu
                ranks = ', '.join(str(d['width'] or 'D') for d in r['audits'])
                sectors = ', '.join(map(str,r['sectors']))
                a,b = r['columns']
                hold = r['details'].get('retained','–')
                worst = max(d['relative'] for x in obs for d in x['audits'])
                assert worst<=args['tolerance']*.46
                memory = max(o['peak_MiB'] for o in obs)
                lines.append(f"| {args['ghz']:g} | {r['strip']} | [{a}, {b}) | {sectors} | "
                     f"{r['m']:,} × {r['n']:,} | {mode} | {hold} | {'yes' if r['fallback'] else 'no'} | "
                     f"{ranks} | {r['storage']/1.e6:.2f} | {wall:.4f} | {cpu:.4f} | {ordinary/cpu:.3f} | "
                     f"{memory:.1f} | {worst:.4g} |")
        commands.append(f"  python -m checks.parity_trial {args['ghz']:g} {args['width']} "
                        f"--offset {args['offset']} --cycles {args['cycles']} --threads {cores} "
                        f"--tolerance {args['tolerance']:g} --groups {args['groups']} || exit")
    lines += ['','## Repeat in tools/FULL_WAVE','',
              '~~~bash',f'export OPENBLAS_NUM_THREADS={cores} MKL_NUM_THREADS={cores} OMP_NUM_THREADS={cores}',
              '(',*commands,') >results/parity_sweeps.jsonl','python -m checks.parity_report results/parity_sweeps.jsonl',
              '~~~','']
    Path('results/PARITY.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('files',nargs='+')
    write(**vars(p.parse_args()))
