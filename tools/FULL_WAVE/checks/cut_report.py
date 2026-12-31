"""Full sweeps varying the packed leaf threshold and the physical strip layout."""
from argparse import ArgumentParser
from pathlib import Path
from .rocket_report import read
from .large_pec import collect as save,load
from .rocket_suite import detail

ROOT = Path('results')
CSV = 'cut_fields.csv'


def name(d):
    return f"{d['kind']}-{d['ghz']:g}-{d['options']['leaf_size']}-{d['tag']}"


def ref(d):
    return f"{d['reference']}-rocket-{d['ghz']:g}"


def write(files,collect):
    rows = [q for file in files for q in read(file)]
    assert len({q['cpu'] for q in rows})==1 and all(q['threads']==4 for q in rows)
    good = [d for d in rows if d['case']=='layout_fields']
    data = {name(d):d for d in good}
    assert len(good)==len(data)
    if collect:
        data.update({ref(r):dict(save='scratch/'+ref(r)+'.npy') for r in good})
        save(data,CSV)
    out = ['# Strip boundaries and diagonal thresholds on complete problems','',
        f"Linux x64, {rows[0]['cpu']} with a four-core quota. Four native and BLAS threads. "
        'Run each solve in a fresh process. The last front-1536 repeat overlapped short '
        'mesh-only diagnostics during factorization. Exclude that timing from speed claims. '
        'Wall time includes mesh construction and the sweep '
        'on the 100 inch assembly rocket. Peak MiB includes scoring. Compare all four fields on '
        '360 azimuths at zero elevation. The cross-polarized amplitudes should be zero in this '
        'cut. Record their maximum magnitude in meters. The 40 dB floor is relative to the joint '
        'peak of the co-polar reference amplitudes. [All complex fields](cut_fields.csv).','',
        'Loaded is an opaque 100 + 15j Ω boundary with two currents. PEC is bare metal with a '
        'combined field and a nonsymmetric matrix. Layer resolves a 2 mm isotropic coating with '
        'εr = 2.72 − 0.08j and μr = 1.15 − 0.02j over metal. See [the layer model](COATING.md). '
        'Loaded uses the uncompressed survey controls in loaded_dense.jsonl, PEC the corresponding '
        'control in rocket_mixed.jsonl. Layer uses a prior survey solve on disk from `5e5000a`. '
        'The [miter repair](MITER.md) added eight paired edge midpoints to the current survey '
        'mesh, changing the count from 56,772 to 56,844. Compare the threshold trials directly '
        'as well. These tests measure numerical changes. **Physical accuracy is unknown.**','',
        '## Partition rule','',
        'Sort a single physical set of rows along the long axis. Even keeps the original equal '
        'counts. Front counts the actual physical basis supports crossing the candidate plane. '
        'The halo statistic is the geometric mean of the number of row centers on each side of '
        'the plane within a chosen distance. Compute that statistic at 0.16 and 0.55 wavelengths. '
        'Normalize each of the three costs by its median, with a minimum denominator of one. '
        'Halo uses 70% of the shorter cost and 30% of the longer. Both uses weights 0.5, 0.35 '
        'and 0.15 for front, short and long respectively. Discourage separating coincident '
        'centers. Constrain each final physical strip to ±20% of the mean, rounded outward. '
        'Loose allows ±39% with the same combined costs. Place the central cut first and '
        'recurse with the [balance penalties](../checks/cut_cost.py). Keep identical boundaries '
        'in every sector. Leave basis order and sector membership unchanged.','',
        'Each label gives material, GHz, nominal leaf size, rule and minimum eligible size '
        'for a checked packed diagonal. A repeat suffix marks a new invocation. PEC has no such '
        'diagonal. See [individual sector '
        'replays](TREES.md) and [packed factor checks](LEAVES.md). Front and short sum '
        'the raw costs at the chosen internal boundaries. Sizes are sector leaf counts before '
        'any dense fallback. Rank is the largest retained rank, blocks and factors use decimal '
        'MB. Factor storage sums over all sectors although sectors are released after use.','',
        '| Run | Currents | Leaves min/max | Front | Short | Packed successes / tries | Rank | Blocks MB | Factors MB | MiB | Wall s |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in good:
        p = r['partition']
        d = r['details']
        h = d['hierarchy']
        q = h.get('reciprocal_leaves',{})
        trials = q.get('attempts',0)
        out.append(f"| {name(r)} | {d['dof']:,} | {p['leaf_min']} / {p['leaf_max']} | {sum(p['front']):.0f} | "
                  f"{sum(p['neighbors']):.1f} | {trials-q.get('fallbacks',0)} / {trials} | "
                  f"{h['max_rank']:,} | {h['piece_bytes']/1e6:.1f} | {h['factor_bytes']/1e6:.1f} | "
                  f"{r['peak_MiB']:.1f} | {r['wall_s']:.2f} |")
    out += ['','## Sensitivity over every direction','',
            'Shared control is the archived field above. Fixed layout is the even run with a '
            '1,536 threshold at the same frequency, leaf size and material. Use one ratio floor '
            'of 1e−15 times peak for magnitude comparisons.','',
            '| Run | Projected residual | Shared worst dB | Shared weak dB | Fixed worst dB | Fixed weak dB | Fixed ΔF / peak | Cross m |',
            '|:---|---:|---:|---:|---:|---:|---:|---:|']
    for r in good:
        x = load(name(r),CSV)
        base = detail(x,load(ref(r),CSV))
        for k in ('worst_dB','weak_worst_dB','relative_complex_peak'):
            assert abs(r[k]-base[k])<1.e-10
        fixed = name(dict(r,tag='even-1536'))
        z = detail(x,load(fixed,CSV))
        out.append(f"| {name(r)} | {r['details']['relative_residual']:.4g} | {base['worst_dB']:.5g} | "
                   f"{base['weak_worst_dB']:.5g} | {z['worst_dB']:.5g} | {z['weak_worst_dB']:.5g} | "
                   f"{z['relative_complex_peak']:.4g} | {r['leak_m']:.4g} |")
        if r['kind']=='layer' and r['threshold']==1536:
            layer = base
    if any(r['kind']=='layer' and r['threshold']==1536 for r in good):
        out += ['','### Changes over 3 dB from the earlier layer mesh','',
                'Current minus earlier, with negative values indicating a smaller return. '
                'This comparison also spans changes in integrals, processor paths and storage.','',
                '| Azimuth | Channel | Change dB | Below floor |',
                '|---:|:---|---:|:---|']
        for az,ch,err,weak in layer['misses']:
            out.append(f"| {az}° | {ch} | {err:.5f} | {'Yes' if weak else 'No'} |")
    out += ['','## Profile','',
            'Elapsed seconds in selected disjoint stages. Check the raw records for all stages, '
            'actual boundary positions and counts, interpolation acceptance, memory and pivot growth.','',
            '| Run | Integration | Projection into sectors | Compression | Factor | Solve | Integrated % |',
            '|:---|---:|---:|---:|---:|---:|---:|']
    for r in good:
        d = r['details']
        a = d['hierarchy']['axial']
        values = ' | '.join(f"{d['times'].get(k,0.):.3f}" for k in
                ['assembly','reduction','compression','factor','solve'])
        out.append(f"| {name(r)} | {values} | {100*a['integrated_entries']/a['full_entries']:.1f}% |")
    out += ['']
    for r in rows:
        if r['case']=='refused':
            out.append(f"* {name(r)} stopped after {r['seconds']:.3g} s and {r['peak_MiB']:.1f} MiB. "
                       f"{r['reason']}")
        else:
            for msg in r['details']['alerts']:
                out.append(f"* {name(r)} — {msg}")
    if any(r['tag']=='front-768-repeat' for r in good):
        out += ['','## Decision','',
                'The smaller packed threshold saved factor storage on the loaded and layer '
                'runs. It increased time on the resolved layer. With the front rule at 3 GHz '
                'the loaded case ran faster twice than the original even cuts. The front rule '
                'also increased the maximum change through the floor on this solver comparison. '
                'Keep the even partition and 1,536 threshold as defaults. Retain front cuts as '
                'an experiment pending a test on additional bodies.']
    out += ['','## Reproduce from tools/FULL_WAVE','',
         'The last command uses only the committed files. For the production controls see '
         '[the coating runs](COATING.md) and [the historical rocket controls](ROCKET.md). '
         'Use their original revisions for the archived numbers.','',
         '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
         'python -m checks.coated_suite loaded dense --ghz 1.5 3 --options \'{"algorithm":"dense"}\'',
         'python -m checks.coated_suite layer survey --ghz 1.5 --options \'{"miter_limit":12,"scratch_dir":"scratch","cache_waves":true}\'',
         'python -m checks.rocket_suite run mixed --ghz 3 --options \'{"quality":"survey","algorithm":"dense"}\'']
    for file in files:
        out.append('(')
        for r in read(file):
            out.append(f"  python -m checks.cut_cost {r['style']} --kind {r['kind']} --ghz {r['ghz']:g} "
                       f"--leaf {r['options']['leaf_size']} --threshold {r['threshold']} "
                       f"--reference {r['reference']} --tag {r['tag']} || exit")
        out.append(') >'+file)
    cmd = 'python -m checks.cut_report '+' '.join(files)
    out += [cmd+' --collect',cmd,'~~~','']
    (ROOT/'CUTS.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='*',default=['results/cut_runs.jsonl'])
    p.add_argument('--collect',action='store_true')
    write(**vars(p.parse_args()))
