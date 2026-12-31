"""Generate resource, solution and residual measurements for dense reciprocal leaves."""
from collections import defaultdict
from pathlib import Path
from statistics import median

from .rocket_report import read


def collect(name):
    return read('results/'+name+'.jsonl')


def main():
    inputs = {r['path']:r for stem in ('leaf_loaded','leaf_layer') for r in collect(stem)}
    first = next(iter(inputs.values()))
    out = ['# Packed block LDL transpose','',
           f"{first['system'].capitalize()} x64 on {first['cpu']}, four-core quota. All one-thread runs "
           'are low priority, concurrent with a large sweep. Times on such a machine are noisy. '
           'Each method uses complex single-precision matrix storage. MiB is process peak RSS. '
           'It includes Python and the reference data and can carry forward between methods. '
           'Factor MB counts only persistent arrays in decimal MB.','',
           '## Prepare the matrices','',
           'Take one contiguous diagonal block of the largest symmetry sector of the 100 inch '
           'assembly rocket on the survey mesh. Loaded is a 100 + 15j ohm surface at 3 GHz. '
           'Layer is an explicit 2 mm thick magnetic dielectric at 1.5 GHz as described in '
           '[COATING.md](COATING.md). Include the full coupled system over that interval. '
           'Report the relative Frobenius norm of A − Aᵀ before averaging. This is a symmetry '
           'check. Physical errors are unknown. One worker with one BLAS thread.','',
           '| Material | Unknowns | Leaf | Wall s | CPU s | MiB | Relative skew |',
           '|:---|---:|---:|---:|---:|---:|---:|']
    for r in inputs.values():
        out.append(f"| {r['kind']} | {r['dof']:,} | {r['size']:,} | {r['seconds']:.3f} | "
                   f"{r['cpu_s']:.3f} | {r['peak_MiB']:.1f} | {r['defect']:.4g} |")
    out.extend(['','## Fixed matrices and known solutions','',
         'Generate 256 independent complex test solutions X and form B = A X in double. '
         'Round B to storage precision. After the solve, recompute the original residual in double. '
         'Solution and residual columns show the maximum relative 2-norm over all right-hand sides. '
         'Time the setup and all 256 solutions separately. Exclude copying the shared input, '
         'generation and independent scoring. Report medians over alternating forward and reverse '
         'passes and the worst errors. LU is the full partial-pivoted factor. SYTRF uses LAPACK '
         'on the full array. A number gives the width of the diagonal block in the packed '
         'method. Local orders diagonal strengths within groups of four panels and carries out '
         'the local pivot calculation in double. The trial without verification disables the '
         'final pair of solution checks. A high multiplier or bad pivot can still reject a trial. '
         'Verification times include any fallback to LU.'])
    series = [('Initial one-thread comparisons',['leaf_first','leaf_rawlayer']),
              ('One thread with stability checks',['leaf_verify','leaf_layerverify','leaf_local'])]
    four = Path('results/leaf-layer_four.jsonl').exists()
    if four:
        series.append(('Four threads without a competing solver',['leaf_four','leaf-layer_four']))
    for title,stems in series:
        out.extend(['','### '+title,'',
                    '| Material | Method | Passes | Setup s | Solve s | Setup CPU s | Solve CPU s | MiB | Factor MB | Fallbacks | Solution | Residual |',
                    '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
        for name in stems:
            groups = defaultdict(list)
            for r in collect(name):
                assert r['cpu']==first['cpu'] and r['threads']==(4 if name.endswith('_four') else 1)
                groups[r['method']].append(r)
            for method,rows in groups.items():
                def m(k):
                    return median(r[k] for r in rows)
                def high(k):
                    return max(r[k] for r in rows)
                count = sum(bool(r.get('fallback')) for r in rows)
                label = inputs[rows[0]['path']]['kind']
                out.append(f"| {label} | {method} | {len(rows)} | {m('setup_s'):.4f} | {m('solve_s'):.4f} | "
                           f"{m('setup_cpu'):.4f} | {m('solve_cpu'):.4f} | {high('peak_MiB'):.1f} | "
                           f"{high('factor_bytes')/1.e6:.2f} | {count} | {high('relative_solution'):.3g} | "
                           f"{high('residual'):.3g} |")
    out.extend(['','## Static pivots on the dielectric layer','',
           'One thread, one run each on the 3626-current diagonal. All methods use 256-wide panels. '
           'The setup includes picking the order or scaling. Reverse flips the order of all currents. '
           'Diagonal ranks them by decreasing diagonal magnitude. Strength divides this by column norm. '
           'Local sorts by magnitude within groups of four panels. Odd separates the two parities of the '
           'index. Random uses a fixed permutation. Equilibrate divides by the square roots of diagonal '
           'magnitudes on both sides. Binary rounds these scales to powers of two. Mixed uses double '
           'precision for the small pivot blocks and their triangular solves. Growth is the largest '
           'absolute multiplier outside a pivot block. No solution is scored if that value exceeds 12. '
           'These experiments bypass the final check to measure uncorrected errors.','',
           '| Order | Arithmetic | Setup s | Solve s | Setup CPU s | Solve CPU s | MiB | Growth | Solution | Residual |',
           '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for stem,label in [('leaf_order','single'),('leaf_mixed','mixed')]:
        for r in collect(stem):
            ok = r['case']=='ordering'
            solve = f"{r['solve_s']:.4f}" if ok else '–'
            cpu = f"{r['solve_cpu']:.4f}" if ok else '–'
            checks = (f"{r['growth']:.3g} | {r['relative_solution']:.3g} | {r['residual']:.3g}"
                      if ok else 'rejected | – | –')
            out.append(f"| {r['method']} | {label} | {r['setup_s']:.4f} | {solve} | {r['setup_cpu']:.4f} | "
                       f"{cpu} | {r['peak_MiB']:.1f} | {checks} |")
    out.extend(['','With natural order the one-thread layer case exceeded the single-precision residual tolerance and '
              'fell back to ordinary LU. The local mixed trial passed and retained about half the storage. '
              'Keep the stability and workspace checks. The examples cover one leaf per material. '
              'They cannot establish unconditional stability or whole-sweep time savings.'])
    if four:
        out.extend(['','At four threads the natural order passed the two-column check, '
                    'although an independent residual reached 5.8e−6 in the 256-column test. '
                    'Roundoff depends on BLAS scheduling. The two-column sample can miss the '
                    'largest error. Use the local mixed strategy on regional problems. In the '
                    'four-thread layer test its setup took longer than full LU. The storage and '
                    'solution error were both smaller. Use the ordinary panel order on exterior '
                    'impedance problems.'])
    sweep = Path('results/leaf_sweep.jsonl').exists()
    if sweep:
        out.extend(['','## Complete survey cut','',
             'Four threads without another solver, 1.5 GHz, 360 directions on the loaded rocket. '
             'Compare VV and HH with the dense calculation on the same mesh. The last two columns '
             'show the worst absolute dB changes through and below 40 dB down from the joint peak. '
             'The absolute physical error is unknown. Factor MB sums all sectors, even when released '
             'in sequence. The retained factors can be smaller even if the peak rises during the trial.','',
             '| Method | Packed / tried | Wall s | MiB | Factor MB | Factor s | Solve s | Residual | Worst dB | Weaker dB |',
             '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
        for label,r in zip(('LU','Packed'),collect('leaf_sweep'),strict=True):
            d = r['details']
            h = d['hierarchy']
            log = h.get('reciprocal_leaves',dict(attempts=0,fallbacks=0))
            out.append(f"| {label} | {log['attempts']-log['fallbacks']} / {log['attempts']} | "
                       f"{r['seconds']:.3f} | {r['peak_MiB']:.1f} | {h['factor_bytes']/1.e6:.2f} | "
                       f"{d['times']['factor']:.3f} | {d['times']['solve']:.3f} | "
                       f"{d['relative_residual']:.4g} | {r['worst_dB']:.4g} | {r['weak_worst_dB']:.4g} |")
    out.extend(['','## Reproduce from tools/FULL_WAVE','',
                '```bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1',
                'nice -n 15 python -m checks.leaf_data >results/leaf_loaded.jsonl',
                'nice -n 15 python -m checks.leaf_data --kind layer --ghz 1.5 --index 1 --output leaf-layer.npy >results/leaf_layer.jsonl',
                'nice -n 15 python -m checks.leaf_trial scratch/leaf.npy --cycles 3 >results/leaf_first.jsonl',
                'nice -n 15 python -m checks.leaf_trial scratch/leaf.npy --cycles 3 --methods lu 256 --verify >results/leaf_verify.jsonl',
                'nice -n 15 python -m checks.leaf_trial scratch/leaf-layer.npy --cycles 1 --methods lu 256 128 512 >results/leaf_rawlayer.jsonl',
                'nice -n 15 python -m checks.leaf_trial scratch/leaf-layer.npy --cycles 3 --methods lu 256 --verify >results/leaf_layerverify.jsonl',
                'nice -n 15 python -m checks.leaf_order scratch/leaf-layer.npy >results/leaf_order.jsonl',
                'nice -n 15 python -m checks.leaf_mixed scratch/leaf-layer.npy >results/leaf_mixed.jsonl',
                'nice -n 15 python -m checks.leaf_trial scratch/leaf-layer.npy --methods lu local256 --cycles 3 --verify >results/leaf_local.jsonl',
                'python -m unittest checks.test_reciprocal_leaf checks.test_blocked checks.test_symmetric checks.test_factor_store checks.test_axial checks.test_hierarchy checks.test_pack_solver checks.test_disk'])
    if four:
        out.extend(['export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4','for tag in leaf leaf-layer; do',
          '    python -m checks.leaf_trial "scratch/$tag.npy" --cycles 5 --methods lu 256 local256 --verify >"results/${tag}_four.jsonl"',
          'done'])
    if sweep:
        out.extend(["""python -m checks.coated_suite loaded dense --ghz 1.5 --options '{"algorithm":"dense"}'""",
           'for meth in leaf_control measure; do',
           """    python -m checks."$meth" rocket 1.5 --options '{"quality":"survey","algorithm":"symmetric","threads":4,"leaf_size":2048}' --model '{"blocks":{"*":{"minus":"pec","plus":"air","impedance":[100,15]}}}' --save "scratch/loaded-$meth-rocket-1.5.npy" --compare scratch/loaded-dense-rocket-1.5.npy""",
           'done >results/leaf_sweep.jsonl'])
    out.extend(['python -m checks.leaf_report','```',''])
    Path('results/LEAVES.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    main()
