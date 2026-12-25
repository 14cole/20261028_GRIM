"""Run the FMM study; every measurement is a fresh process, one at a time.

    python studies/fmm_backend/run_study.py tables                          # print the saved results
    python studies/fmm_backend/run_study.py quick --results new.jsonl       # about a minute
    python studies/fmm_backend/run_study.py full --results new.jsonl        # about 50 minutes
    python studies/fmm_backend/run_study.py large --results new.jsonl       # about 25 minutes, compiled FMM
    python studies/fmm_backend/run_study.py inverse --results new.jsonl     # about 35 minutes, smaller inverses
    python studies/fmm_backend/run_study.py check --results new.jsonl       # about 15 minutes, cost of the self-check
    python studies/fmm_backend/run_study.py direct --results new.jsonl      # about 30 minutes, the direct solver
    python studies/fmm_backend/run_study.py order --results new.jsonl       # about 15 minutes, higher-order elements
    python studies/fmm_backend/run_study.py twice --results new.jsonl       # about 20 minutes, with the complete self-check
    python studies/fmm_backend/run_study.py corners --results new.jsonl     # about 20 minutes, order with the new corner panels
    python studies/fmm_backend/run_study.py automatic --results new.jsonl   # about an hour, GHOST's default mode
    python studies/fmm_backend/run_study.py leaner --results new.jsonl      # about 10 minutes, ``twice`` with less memory
    python studies/fmm_backend/run_study.py angles --repeats 3 --results new.jsonl

Records are appended to ``--results``. The default is ``results.jsonl`` beside
this file, which holds the study's own results. A measurement that its section
already holds is skipped unless ``--again`` is given, so name a new file to
measure again. Fields are compared with the first backend of each group: Dense,
or Compressed where Dense is not run. Those reference fields go to a private
temporary folder.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from native import private_folder

RESULTS = HERE/'results.jsonl'
METHODS = {'dense': ('dense',), 'compressed': ('compressed',),
           'fmm stored': ('fmm', '--profile', 'fast'), 'fmm lean': ('fmm', '--profile', 'lean'),
           **{'fmm '+p: ('fmm', '--profile', p) for p in ('compiled', 'compact', 'quick', 'direct', 'smallest')},
           'fmm compact, first check': ('fmm', '--profile', 'compact', '--set', 'checked=False')}
AUTOMATIC = {'automatic': ('automatic', '--automatic'), 'fmm direct, automatic': ('fmm', '--profile', 'direct', '--automatic')}
METHODS.update(AUTOMATIC)
PYTHON = ('dense', 'compressed', 'fmm stored', 'fmm lean')


def sweep(section, geometry, frequency, angles=361, methods=PYTHON, batch=64, against=None, **options):
    extra = [str(v) for k, value in options.items() for v in ('--'+k, value)]
    return [dict(section=section, method=m, against=against or methods[0], reference='{}-{:g}-{}{}'.format(geometry, frequency, angles, ''.join(extra)),
                 command=['pipeline.py', geometry, str(frequency), *METHODS[m], '--angles', str(angles),
                          '--batch', str(batch), *extra]) for m in methods]


def strategies(section, study, geometry, frequency, polarization, *extra):
    return [dict(section=section, method=study, command=['strategies.py', study, geometry, str(frequency),
                                                         polarization, *map(str, extra)])]


LARGE = ('compressed', 'fmm stored', 'fmm lean')
SMALLER = ('fmm compact', 'fmm smallest')
COMPILED = ('dense', 'compressed', 'fmm lean', 'fmm compiled')
DIRECT = ('dense', 'compressed', 'fmm compact', 'fmm quick', 'fmm direct')
CHOICE = ('compressed', 'fmm direct')
SECTIONS = dict(
    quick=sweep('size', 'kite', 3) + strategies('concurrency', 'concurrency', 'kite', 1, 'TE', '--angles', 181),
    concurrency=strategies('concurrency', 'concurrency', 'kite', 3, 'TE')
                + strategies('concurrency', 'concurrency', 'kite', 6, 'TE'),
    iteration=[job for case in (('kite', 3, 'TE'), ('duct', 3, 'TE'), ('glass', 1, 'TE'), ('airfoil', .5, 'TM'))
               for job in strategies('iteration', 'iteration', *case)],
    accuracy=strategies('accuracy', 'accuracy', 'kite', 6, 'TE') + strategies('accuracy', 'accuracy', 'glass', 2, 'TE'),
    size=[job for f in (1, 3, 6, 10, 16) for job in sweep('size', 'kite', f)] + sweep('size', 'kite', 32, methods=LARGE),
    angles=[job for n in (1, 37, 181, 721, 1441) for job in sweep('angles', 'kite', 6, n)],
    batch=[job for b in (16, 64, 256) for job in sweep('batch', 'kite', 10, 1441, ('compressed', 'fmm lean'), b)],
    materials=[job for case in (('duct', 12), ('glass', 4), ('airfoil', 1.5)) for job in sweep('materials', *case)],
    large=[job for case in (('glass', 8), ('airfoil', 3)) for job in sweep('large', *case, methods=COMPILED)]
          + [job for case in (('glass', 16), ('airfoil', 8)) for job in sweep('large', *case, methods=COMPILED[1::2])],
    inverse=sweep('inverse', 'kite', 32, methods=('compressed', 'fmm compiled', *SMALLER))
            + [job for case in (('glass', 16), ('airfoil', 8)) for job in sweep(
                'inverse', *case, methods=('compressed', 'fmm compiled', *SMALLER))],
    check=[job for case in (('kite', 3), ('airfoil', 1.5), ('kite', 32), ('glass', 16), ('airfoil', 8))
           for job in sweep('check', *case, methods=('fmm compact, first check', 'fmm compact'))],
    direct=[job for case in (('kite', 3), ('kite', 10), ('duct', 12), ('glass', 4), ('airfoil', 1.5))
            for job in sweep('direct', *case, methods=DIRECT)]
           + [job for case in (('kite', 32), ('glass', 16), ('airfoil', 8)) for job in sweep('direct', *case, methods=DIRECT[1:])]
           + sweep('direct', 'kite', 64, methods=DIRECT[-1:]),
    order=[job for case in (('kite', 32), ('glass', 16), ('airfoil', 8)) for degree, density in ((2, 5), (3, 4))
           for job in sweep('order', *case, methods=(DIRECT[1], DIRECT[-1]), degree=degree, density=density)],
    # Since GHOST's corner panels shrink by a fifth, and ``direct`` evaluates its near field twice.
    corners=[job for case in (('duct', 32), ('airfoil', 8)) for degree, density in ((1, 20), (2, 5), (3, 4))
             for job in sweep('corners', *case, methods=CHOICE, degree=degree, density=density)],
    # GHOST's window by default: certified, on long quadratic and cubic elements.
    automatic=[job for case in (('kite', 10), ('kite', 12), ('kite', 16), ('kite', 32), ('airfoil', 3), ('airfoil', 5), ('airfoil', 8),
                                ('glass', 8), ('glass', 16), ('duct', 12), ('duct', 32), ('tapered body', 100), ('card and metal', 20),
                                ('card and metal', 40), ('card on glass', 20))
               for job in sweep('automatic', *case, methods=tuple(AUTOMATIC), batch=256)],
    # ``twice`` again after the products learned to share transforms and threads one heap.
    leaner=[job for case in (('kite', 3), ('airfoil', 1.5), ('glass', 4), ('kite', 10), ('duct', 12))
            for job in sweep('leaner', *case, methods=('dense', *CHOICE))]
           + [job for case in (('duct', 32), ('kite', 32), ('glass', 16), ('airfoil', 8), ('kite', 64))
              for job in sweep('leaner', *case, methods=CHOICE[1:])],
    twice=[job for case in (('kite', 3), ('airfoil', 1.5), ('glass', 4), ('kite', 10), ('duct', 12))
           for job in sweep('twice', *case, methods=('dense', *CHOICE))]
          + [job for case in (('kite', 32), ('glass', 16)) for job in sweep('twice', *case, methods=CHOICE)]
          + sweep('twice', 'kite', 64, methods=CHOICE[1:]),
    degree=sweep('degree', 'kite', 6, degree=2, density=10) + sweep('degree', 'kite', 6, degree=3, density=7))


def key(job):
    return ' '.join(job['command'])


def load():
    return [json.loads(l) for l in RESULTS.read_text().splitlines()] if RESULTS.exists() else []


def execute(jobs, repeats, again):
    folder, skipped = private_folder(), 0
    for repeat in range(repeats):
        counts = {}
        for record in load():
            # Each section keeps its own runs, so its comparisons stay back-to-back.
            counts.setdefault((record['section'], record['command']), set()).add(record.get('run', 0))
        for job in jobs:
            done = len(counts.get((job['section'], key(job)), ()))
            if done > repeat and not again:
                skipped += 1
                continue
            command = [sys.executable, str(HERE/job['command'][0]), *job['command'][1:]]
            if 'reference' in job:
                saved = folder/(job['reference']+'.npz')
                if job['method'] == job['against']:
                    command += ['--save', str(saved)]
                elif saved.exists():
                    command += ['--reference', str(saved)]
            print('>', key(job), flush=True)
            result = subprocess.run(command, capture_output=True, text=True, cwd=str(HERE))
            lines = [l for l in result.stdout.splitlines() if l.startswith('{')]
            if result.returncode or not lines:
                errors = result.stderr.strip().splitlines() or ['no output']
                lines.append(json.dumps(dict(failed=errors[-1][-400:],
                                             warnings=[l.replace(str(HERE.parents[1]), '')[-400:] for l in errors if 'Warning:' in l])))
            with RESULTS.open('a') as out:
                for line in lines:
                    record = dict(json.loads(line), section=job['section'], label=job['method'],
                                  command=key(job), run=done, against=job.get('against'))
                    out.write(json.dumps(record)+'\n')
                    print('  ', brief(record), flush=True)
    return skipped, repeats*len(jobs)


def brief(r):
    if 'failed' in r:
        return 'FAILED '+r['failed']
    if 'ms_per_angle' in r:
        return '{method} {inverse}{width}: {ms_per_angle:.1f} ms/angle, {iterations_max} its, {workspace_mib:.0f} MiB'.format(
            **{**dict(inverse='', width=''), **r})
    return '{label}: {unknowns} unknowns, {seconds:.1f} s, +{added_mib:.0f} MiB, field {field}'.format(
        field='/'.join('%.0e' % e for e in r.get('field_error', [])), **r)


def best(records):
    """Fastest repeat of each command in a section, with the worst field error of them all."""
    groups = {}
    for r in records:
        identity = (r['section'], r['command'], r.get('method', r['label'].split()[0]), r.get('inverse'), r.get('width'), r.get('engine'), r.get('fmm_tolerance'))
        groups.setdefault(identity, []).append(r)
    chosen = []
    for group in groups.values():
        failed = sum('failed' in r for r in group)
        fastest = dict(min(group, key=lambda r: r.get('seconds', 1e99)), repeats='{}{}'.format(len(group), ' ({} failed)'.format(failed) if failed else ''),
                       against=next((r['against'] for r in group if r.get('against')), 'dense'))
        errors = [r['field_error'] for r in group if r.get('field_error') is not None]
        fastest['field_error'] = np.max(errors, axis=0).tolist() if errors else []
        chosen.append(fastest)
    return chosen


def compared(r):
    if r['field_error']:
        return '/'.join('%.0e' % v for v in r['field_error'])+('' if r['against'] == 'dense' else ' (against '+r['against']+')')
    return 'reference' if r['label'] == r['against'] else 'not compared'


def tables():
    records = best(load())
    for section in dict.fromkeys(r['section'] for r in records):
        print('\n## '+section)
        part = [r for r in records if r['section'] == section]
        if section in ('concurrency', 'iteration', 'accuracy'):
            print('| case | method | inverse | angles | together | ms/angle | iterations | workspace MiB | inverse MiB '
                  '| field error |\n|'+'---|'*10)
            for r in part:
                if 'failed' in r:
                    print('| '+r['command']+' | FAILED '+r['failed']+' |'); continue
                if section == 'accuracy':
                    r = dict(r, method='{engine} {fmm_tolerance:g} ({far_seconds:.1f} s, {far_mib:.0f} MiB far)'.format(**r),
                             inverse='hierarchical {:g}'.format(max(1e-6, r['fmm_tolerance'])))
                print('| {geometry} {polarization} {unknowns} | {method} | {inverse} | {angles} | {width} | {ms_per_angle:.1f} | '
                      '{iterations_median:.0f}/{iterations_max} | {workspace_mib:.1f} | {inverse_mib:.1f} | '
                      '{error} |'.format(**{**dict(inverse='hierarchical 1e-6', width=''), **r},
                                         error='%.0e' % r['field_error'] if r['converged'] else 'not converged'))
            continue
        print('| case | backend | unknowns | ka | angles | batch | runs | seconds | added MiB | operator MiB | inverse MiB | '
              'assembly s | inverse s | solve s | field error VV/HH |\n|'+'---|'*15)
        for r in part:
            if 'failed' in r:
                print('| '+r['command']+' | FAILED '+r['failed']+' |'); continue
            stage = r['stages'].get
            print('| {geometry} {frequency:g} GHz {mesh} | {label} | {unknowns} | {ka:.0f} | {angles} | {batch} | {repeats} | '
                  '{seconds:.1f} | {added_mib:.0f} | {op} | {inv} | {a:.1f} | {f:.1f} | {s:.1f} | {e} |'.format(
                      **r, mesh='P{}'.format(r['degree']) if r['degree'] else 'adaptive', batch=r['command'].split('--batch ')[1].split()[0],
                      op='{:.0f}'.format(r['operator_mib'][0]) if 'operator_mib' in r else '{:.0f}'.format(
                          16*r['unknowns']**2/2**20),
                      inv='{:.0f}'.format(r['inverse_mib'][0]) if 'inverse_mib' in r else '',
                      a=stage('compressed_assembly', stage('operators', 0)), f=stage('factorization', 0),
                      s=stage('linear_solve', 0), e=compared(r)))


def main():
    global RESULTS
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('section', choices=(*SECTIONS, 'full', 'tables'))
    p.add_argument('--repeats', type=int, default=1); p.add_argument('--again', action='store_true')
    p.add_argument('--results', type=Path, default=RESULTS)
    a = p.parse_args()
    RESULTS = a.results.resolve()
    skipped = total = 0
    if a.section != 'tables':
        skipped, total = execute([j for name, jobs in SECTIONS.items() if name not in ('quick', 'large', 'inverse', 'check', 'direct', 'order', 'corners', 'twice', 'automatic', 'leaner') for j in jobs]
                if a.section == 'full' else SECTIONS[a.section], a.repeats, a.again)
    tables()
    if skipped:
        print('\nSaved numbers: {} of {} measurements were not run, because {} already holds them. '
              'Use --results NEWFILE to measure them again.'.format(skipped, total, RESULTS.name))


if __name__ == '__main__':
    main()
