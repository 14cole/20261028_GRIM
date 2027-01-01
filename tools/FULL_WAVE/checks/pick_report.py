"""Selection time around the native integration on real testing and source slabs."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median

from .pick import METHODS
from .rocket_report import read


def write(files):
    out = ['# Locating active triangle halves before integration','',
        'On a single logical worker, perform the same sparse selections as the four '
        'native workers for one physical rectangle at the middle of the 100 inch '
        'rocket. The rectangle has one test leaf. Source leaves start in the middle. '
        'Use the historical survey order and 100 + 15j Ω for loaded. All measurements '
        'are on Linux x64 under a four-core quota. Mini shared the host at low priority '
        'during the 4 GHz revised external timing. Detail processes ran one at a time, sharing the host with development tests.','',
        'Current restricts a CSR map by column and locates active faces by scanning all '
        'triangles. Col takes a CSC copy and extracts active faces from each slice before '
        'returning a CSR map. Keep reuses a source selection after exact index comparison. '
        'Colkeep does both. Take the median for each timer, in milliseconds. Build constructs '
        'the initial copy. Work is the time in the source and test calls, including the '
        'first. CPU includes the build. No quadrature or field calculation is timed. '
        'MiB includes meshing and checking every face index and signed map against the '
        'original. A changed entry fails the measurement. Each rectangle has a fresh process.']
    commands = []
    for path in files:
        cases = {}
        mini = 'mini' in path
        for r in read(path):
            assert r['threads']==1 and r['args']['workers']==4 and r['system']=='linux'
            assert r['maximum_error']==0.
            a = r['args']
            cases.setdefault((a['kind'],a['ghz'],a['width']),[]).append(r)
        commands.append('(')
        for rows in cases.values():
            r = rows[0]
            a,h = r['args'],r['rectangle']
            assert all(all(x[k]==r[k] for k in ('rectangle','args','cpu','maps','faces','entries')) for x in rows)
            assert len(rows)==a['cycles']*len(METHODS)
            title = 'Mini' if mini else 'Detail'
            out.extend(['',f"## {title} {a['kind']} at {a['ghz']:g} GHz with {h['columns']:,} source columns",'',
                f"{r['cpu']}. {h['dof']:,} currents, {h['rows']} physical rows, {h['slabs']} slabs. "
                f"{r['maps']} selections, {r['faces']:,} active faces and {r['entries']:,} half currents "
                f"including repeats. {a['cycles']} cycles in shuffled order.",'',
                '| Mode | Build ms | Source ms | Test ms | Work ms | CPU ms | CPU ratio | MiB | Error |',
                '|:---|---:|---:|---:|---:|---:|---:|---:|---:|'])
            for mode in METHODS:
                group = [x for x in rows if x['method']==mode]
                assert sorted(x['cycle'] for x in group)==list(range(a['cycles']))
                values = [1000*median(x[k] for x in group) for k in
                          ('build_s','column_s','row_s','wall_s','worker_s')]
                if mode=='current':
                    control = values[-1]
                durations = ' | '.join(f'{v:.3f}' for v in values)
                out.append(f"| {mode} | {durations} | {control/values[-1]:.3f}× | "
                           f"{max(x['peak_MiB'] for x in group):.1f} | {max(x['maximum_error'] for x in group):g} |")
            priority = 'nice -n 19 ' if mini else ''
            commands.append(f"  {priority}python -m checks.pick {a['kind']} {a['ghz']:g} --leaf {a['leaf']} "
                            f"--width {a['width']} --workers 4 --cycles {a['cycles']} || exit")
        commands.append(') >'+path)
    out += ['','## Repeat in tools/FULL_WAVE','',
        '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        *commands,'python -m checks.pick_report '+' '.join(files),'~~~','']
    Path('results/SELECTION.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    write(p.parse_args().files)
