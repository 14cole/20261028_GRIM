"""Summarize strip splitting by work, relative block difference and field error."""
from pathlib import Path
import json
from .compact_report import collect


def main():
    metal = collect('split_pec')
    loaded = collect('split_loaded')
    blocks = collect('split_blocks')
    text = ['# Partly separated source intervals','',
        f"Linux x64, {metal[0]['cpu']}, four-core quota. One BLAS thread and one native "
        "worker, sharing the CPU with a large impedance sweep. MiB is process peak RSS. "
        "Wall times include contention. Use per-process CPU times to compare work on the "
        "same strip. All fixtures here are the 100 inch assembly rocket with PEC or a "
        "100 + 15j ohm skin.",'',
        '## Pilot on the 10 GHz survey mesh','',
        "Sample every eighth strip plus extra strips around the middle and the last one. "
        "This overweights the difficult interval at the middle of the body. At each strip "
        "predict the number of pairs that will be integrated, in millions. Full counts "
        "the raw rectangle before sampling, with the lower half omitted for impedance. "
        "Whole tries groups of separated intervals. Split also tries dropping one, two "
        "or three quarters of an interval at the near end. Only the retained portion is "
        "interpolated. Include costs for the training and held-out columns and for "
        "complete control rows. A failed pilot increases cost. The pilot omits the "
        "subsequent full-row error test, the extra geometric and memory checks and "
        "all compression. Its seconds cover the pilot only, excluding common setup. "
        "The 16,000-column cutoff here is deliberately permissive.",'',
        '| Skin | Currents | Leaf cap | Sampled strips | Full M | Whole M | Split M | Reduction | Max held column | Pilot CPU s | Pilot wall s | MiB |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for rows in (metal,loaded):
        r = rows[0]
        total = lambda key: sum(x[key] for x in rows)
        text.append(f"| {r['kind']} | {r['dof']} | {r['leaf']} | {len(rows)} | "
                    f"{total('full')/1e6:.2f} | {total('whole')/1e6:.2f} | {total('partial')/1e6:.2f} | "
                    f"{1-total('partial')/total('whole'):.2%} | {max(x['max_column'] for x in rows):.3g} | "
                    f"{total('cpu_s'):.2f} | {total('seconds'):.2f} | {max(x['peak_MiB'] for x in rows):.1f} |")
    text += ['','## Direct and split on one complete block','',
        'Take a test strip beside the middle and the entire opposite half of the survey mesh. '
        'Integrate every physical column for the direct control. Attempt one split for the '
        'second pass. Compare each after ordinary compression against the uncompressed '
        'sector array from direct integration (complex64). Report the worst '
        'relative Frobenius norm over sectors. Also compare the interpolated sector arrays '
        'before compression and check the residual projection on the same control rows. '
        'The reciprocal path integrates control rows separately in the full solve. Both '
        'methods share the process peak, which also includes storage of the control. '
        'CPU and wall times exclude the common mesh, setup and independent comparison.', '',
        '| Skin | GHz | Strip | Pass | Million integrated | Far rank | CPU s | Wall s | MiB | Interpolation | After compression | Projection |',
        '|:---|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in blocks:
        for key in ('direct','trial'):
            t = r[key]
            worst = lambda field: max(v[field] for v in r['errors'])
            projection = '−' if key=='direct' or r['errors'][0]['sketch'] is None else f"{worst('sketch'):.3g}"
            before = '−' if key=='direct' else f"{worst('interpolation'):.3g}"
            norm = worst('direct' if key=='direct' else 'total')
            text.append(f"| {r['kind']} | {r['ghz']:g} | {r['strip']} | {key} | "
                        f"{t['integrated_entries']/1.e6:.3f} | {t['maximum_rank']} | "
                        f"{t['cpu_s']:.3f} | {t['seconds']:.3f} | {r['peak_MiB']:.1f} | "
                        f"{before} | {norm:.3g} | {projection} |")
    text += ['', 'All four blocks took less process CPU time with the split. Wall time '
        'increased in two cases. The largest intervals show the largest absolute savings. '
        'Keep this enabled only for wide siblings in the optional axial and symmetric '
        'paths. Production requires at least 32,000 physical columns in the sibling and '
        'a gap of at least 2.5 wavelengths to the interpolated portion. The savings on '
        'these selected blocks cannot be applied to the whole solve.', '',
        '## Whole sweep check','',
        'At 1.5 GHz lower the split threshold to a single column in the test harness. '
        'Use the same spacing, rim refinement, 512-current leaves and other settings. '
        'Compare the original run with the finer control from [EDGES.md](EDGES.md). '
        'Compare the split run directly with the original run. Score VV and HH through '
        '40 dB below the reference peak, and report the weaker points separately. '
        'This checks the effect of changing the algorithm on a fixed mesh.', '',
        '| Pass | Reference | Splits | Integrated M | Wall s | MiB | Projected residual | Worst dB | Weak worst dB | Peak-normalized field change |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    commands = []
    for name,label,control in [('profile_1.5','Original','Finer'),('split_1.5','Split','Original')]:
        r, = collect(name)
        a = r['details']['hierarchy']['axial']
        count = a.get('split',{}).get('accepted',0)
        assert label!='Split' or count
        text.append(f"| {label} | {control} | {count} | {a['integrated_entries']/1.e6:.3f} | "
                    f"{r['seconds']:.2f} | {r['peak_MiB']:.1f} | {r['details']['relative_residual']:.3g} | "
                    f"{r['worst_dB']:.5g} | {r['weak_worst_dB']:.5g} | {r['relative_complex_peak']:.4g} |")
        commands.append(f"python -m checks.split_control {int(label=='Split')} rocket 1.5 "
                        f"--options '{json.dumps(r['options'])}' --save {r['save']} "
                        f"--compare {r['comparison']} >results/{name}.jsonl")
        if label=='Original':
            profile = r['details']['hierarchy']['factor_profile']
    text += ['', 'The original sweep timed these parts of each factor. Times are in '
        'seconds within that same process. The largest sector runs last. Join times '
        'include solving for the low-rank coupling and factoring the small correction.', '',
        '| Size | Dense subtrees | Largest dense | Joins | Largest rank | Combine | Expand | LU | Join | Transfer | Total |',
        '|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for p in profile:
        t = p['times']
        text.append(f"| {p['size']} | {p['dense_blocks']} | {p['largest_dense']} | {p['joins']} | "
                    f"{p['largest_rank']} | {t['combine']:.4f} | {t['expand']:.4f} | {t['lu']:.4f} | "
                    f"{t['join']:.4f} | {t['transfer']:.4f} | {p['seconds']:.4f} |")
    text += ['', '## Reproduce','',
        'Generate the 1.5 GHz fine control with the command for control in EDGES.md first. '
        'Use the checkout and fixture setup from [ROCKET.md](ROCKET.md).', '',
        '```sh','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1',
        'python -m checks.split_cost >results/split_pec.jsonl',
        'python -m checks.split_cost --kind loaded --leaf 2048 >results/split_loaded.jsonl',
        "for args in '--ghz 6' '--ghz 6 --index 0' '--ghz 4' '--ghz 6 --kind loaded --leaf 2048'; do",
        '  python -m checks.split_trial $args || exit 1','done >results/split_blocks.jsonl',
        *commands,'python -m checks.split_report','```','']
    Path('results/SPLIT.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
