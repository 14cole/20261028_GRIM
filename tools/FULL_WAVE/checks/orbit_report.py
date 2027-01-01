"""Summary of the projection work under identical input panels."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median

from .rocket_report import read


def produce(files):
    out = ['# Writing all symmetry sectors from one physical panel','',
        'Use the 100 inch GRIM assembly rocket with the historical mesh ordering and '
        'survey resolution. PEC uses the combined field. Loaded uses a local 100 + 15j Ω '
        'boundary. Retain the last physical test strip on the first half of the body '
        'and the listed source leaves on its right. Reuse the same integrated slabs '
        'for every candidate. Wall and process CPU times cover map preparation, signed '
        'reduction, casting to single precision and, for PEC, the independent double '
        'precision test. They exclude the common mesh and quadrature. MiB is peak RSS '
        'through scoring including all retained inputs and the control. Take medians, '
        'including the initial pass. The first cycle starts with the control, later '
        'cycles use shuffled order. Each rectangle is one process.','',
        'Ordinary does one reduction per signed map per slab. One dispatches the maps '
        'together and writes directly into the final arrays. The numbered variants '
        'also divide each output into equal fractions, chosen to keep roughly the stated '
        'number of physical input columns in cache. Values are folded in their original '
        'order. Error is peak absolute change of any matrix entry. Check is maximum relative '
        'Frobenius change of the projected sample rows. The reciprocal path checks full rows '
        'separately. No currents are solved here.','',
        'Linux x64 on a four-core quota. The one-worker processes run at low priority '
        'during the [revised](../METHOD.md) 4 GHz timing. They isolate CPU work only. '
        'Other trials use the same thread count for the BLAS and native kernels. '
        'Short checks and one lower-priority volume study shared the host.']
    commands = []
    count = 0
    for file in files:
        groups = {}
        for r in read(file):
            a = r['args']
            assert a['threads']==r['threads'] and r['system']=='linux'
            assert r['max_abs']==0 and 0<=r['max_sketch']<=1.e-13
            key = a['kind'],a['ghz'],a['leaf'],a['width']
            groups.setdefault(key,[]).append(r)
        commands.append('(')
        for rows in groups.values():
            count += 1
            first = rows[0]
            a,n = first['args'],first['size']
            assert all(r['size']==n and r['args']==a and r['cpu']==first['cpu'] for r in rows)
            threads = a['threads']
            cases = [-1,*a['tiles']]
            assert len(rows)==len(cases)*a['cycles']
            out += ['',f"## {count}. {a['kind']} at {a['ghz']:g} GHz with {threads} worker(s)",'',
                f"{first['cpu']}. {n['dof']:,} currents. Test strip {n['strip']} of {n['strips']} "
                f"from zero. Source leaves [{n['source'][0]}, {n['source'][1]}). "
                f"{n['n']:,} physical rows × {n['w']:,} columns in {n['slabs']} slab(s).",'',
                '| Layout | Trials | Wall s | CPU s | CPU ratio | MiB | Error | Check |',
                '|:---|---:|---:|---:|---:|---:|---:|---:|']
            for tile in cases:
                sub = [r for r in rows if r['layout']==tile]
                assert sorted(r['cycle'] for r in sub)==list(range(a['cycles']))
                wall,cpu = (median(r[k] for r in sub) for k in ('wall_s','worker_s'))
                if tile<0:
                    control = cpu
                test = '–' if n['symmetric'] else format(max(r['max_sketch'] for r in sub),'.4g')
                name = {-1:'Ordinary',0:'One'}.get(tile,str(tile))
                out.append(f"| {name} | {len(sub)} | {wall:.4f} | {cpu:.4f} | {control/cpu:.3f}× | "
                           f"{max(r['peak_MiB'] for r in sub):.1f} | {max(r['max_abs'] for r in sub):.4g} | {test} |")
            nice = 'nice -n 19 ' if threads==1 else ''
            commands.append(f"  OPENBLAS_NUM_THREADS={threads} MKL_NUM_THREADS={threads} OMP_NUM_THREADS={threads} "
                f"{nice}python -m checks.orbit_trial {a['kind']} {a['ghz']:g} --leaf {a['leaf']} "
                f"--width {a['width']} --cycles {a['cycles']} --threads {threads} "
                "--tiles "+' '.join(map(str,a['tiles']))+" || exit")
        commands.append(') >'+file)
    out += ['','## Repeat in tools/FULL_WAVE','',
        'Developer trial uses Zig 0.13.0. The solver needs the bundled libraries only.','',
        '~~~bash',*commands,'python -m checks.orbit_report '+' '.join(files),'~~~','']
    Path('results/ORBITS.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    produce(p.parse_args().files)
