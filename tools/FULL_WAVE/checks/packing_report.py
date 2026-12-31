"""Render scratch precision experiments and their reproduction commands."""
import argparse
import json
from pathlib import Path
import numpy as np
from .compact_report import collect
from .metrics import score


def sweep(text,refresh):
    ordered = collect('loaded_packing')+collect('loaded_triangle')
    exact, = collect('loaded_dense64')
    path = Path('results/packing_error.jsonl')
    if refresh:
        ref = np.load(exact['save'])
        rows = []
        original = np.load(ordered[0]['save'])
        for r in ordered:
            field = np.load(r['save'])
            rows.append(dict(save=r['save'],reference=exact['save'],same_as_full=bool(np.array_equal(field,original)),
                peak_all=float(np.max(abs(field-ref))/np.max(abs(ref))),
                **score(field[:,:2],ref[:,:2])))
        path.write_text(''.join(json.dumps(r,allow_nan=False)+'\n' for r in rows),encoding='utf8')
    errors = collect('packing_error')
    assert len(ordered)==len(errors)
    text.extend(['','## Complete loaded sweep','',
        f"The same processor and shared CPU quota. Run the 100 + 15j ohm rocket at "
        f"{exact['ghz']:g} GHz on the {exact['details']['dof']:,}-current survey mesh with one "
        "thread and a 42 MB scratch cap. Each of the 360 looks includes all four polarizations. "
        "Peak field difference uses all channels. Split HH and VV magnitude errors at 40 dB down. "
        "All table errors use the new double dense reference. The raw solver logs also compare "
        "to an older dense run with automatic precision and iterative refinement. "
        "Timing here is sensitive to the load from the parallel experiments. "
        "Only the storage and error comparisons are informative. These figures do not include "
        "mesh error. All compressed runs warn about the low cap before assembly. "
        "RAM blocks are the unspilled strips at the end of assembly. MiB is total peak RSS. "
        "The file peak includes every type of temporary data. The first pair of compressed "
        "runs stored complete diagonal blocks at commit 60d8c05. The control below disables "
        "triangular storage on current code. Only the off-diagonal arrays can lose precision. "
        "The last pair uses the new automatic triangle layout.",'',
        '| Solve | Wall s | MiB | File MB | RAM blocks MB | Relative residual | Worst dB | Weaker dB | Max ΔF / peak |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|',
        f"| Dense double | {exact['seconds']:.2f} | {exact['peak_MiB']:.1f} | 0 | − | "
        f"{exact['details']['relative_residual']:.3g} | reference | reference | reference |"])
    notes = []
    for r,e in zip(ordered,errors):
        assert r['save']==e['save'] and r['threads']==exact['threads']==1
        assert e['reference']==exact['save'] and r['details']['dof']==exact['details']['dof']
        h = r['details']['hierarchy']
        io = h['scratch_io']
        name = 'Packed' if r['options']['pack_scratch'] else 'Ordinary'
        name += ' + triangle' if 'triangle_input_bytes' in io else ' + full'
        text.append(f"| {name} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | {io['peak_bytes']/1.e6:.3f} "
                    f"| {h['axial'].get('resident_matrix_bytes',0)/1.e6:.3f} "
                    f"| {r['details']['relative_residual']:.3g} | {e['worst_dB']:.4g} "
                    f"| {e['weak_worst_dB']:.4g} | {e['peak_all']:.3g} |")
        keep = [f"* {name} saved"]
        if 'pack_input_bytes' in io:
            keep.append(f"{(io['pack_input_bytes']-io['pack_output_bytes'])/1.e6:.3f} MB of "
                        f"off-diagonal data (local change ≤ {io['pack_relative_error']:.4g})")
        if 'triangle_input_bytes' in io:
            if len(keep)>1:
                keep.append("and")
            keep.append(f"{(io['triangle_input_bytes']-io['triangle_output_bytes'])/1.e6:.3f} MB of "
                        "redundant entries in diagonal blocks")
        if len(keep)>1:
            notes.append(' '.join(keep)+'.')
    if errors[2]['same_as_full']:
        notes.append("* Without quantization, all complex fields agreed exactly across layouts.")
    text.extend(['',*notes])


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--score',action='store_true',help='Recompute whole-sweep scores from scratch arrays')
    args = p.parse_args()
    rows = collect('quantize')
    f = rows[0]
    text = ['# Precision of temporary matrix storage','',
        f"Linux x64, {f['cpu']}, one CPU thread on a shared four-core quota. "
        "Times are seconds and memory is peak RSS. These trials shared the host with "
        "the large impedance calculation. See quantize.jsonl for the raw measurements.",'',
        '## Effect on a whole sector','',
        f"The largest {f['ghz']:g} GHz survey sector of the 100 inch metal rocket "
        f"has {f['n']} rows. Simulate encoding the whole matrix including its diagonal, "
        f"factor in double and compare {f['columns']} independent incident columns to "
        "double assembly and LU on exactly the same mesh. Each reaction uses only this "
        "sector. Cancellation between sectors or a mesh error could have a far larger "
        "effect on the complete RCS. Matrix, current and original-system residual errors "
        "are relative Frobenius norms. The dB columns give the largest changes in magnitude "
        "through 40 dB down and at weaker points. The first row stores ordinary float32 "
        "components. Other rows store one float32 maximum per group of real components. "
        "Byte ratios include final padding. Times cover the Python simulation and solve, "
        "excluding input. These times do not measure the native encoder.",'',
        '| Bits | Group | Bytes / float32 | Matrix | Current | Residual | Worst dB | Weaker dB | CPU s | Wall s | MiB |',
        '|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    assert len(rows)==11
    for r in rows:
        assert r['cpu']==f['cpu'] and r['threads']==1
        g = r['group'] if r['bits']!=32 else '−'
        text.append(f"| {r['bits']} | {g} | {r['fraction']:.5f} | {r['relative_matrix']:.3g} "
                    f"| {r['relative_current']:.3g} | {r['residual']:.3g} | {r['worst_dB']:.4g} "
                    f"| {r['weak_worst_dB']:.4g} | {r['cpu_s']:.3f} | {r['seconds']:.3f} "
                    f"| {r['peak_MiB']:.1f} |")
    text.extend(['','The 16-bit and 18-bit formats approach or exceed a 1e−5 rank tolerance '
        'in the matrix alone. Choose 24 bits in groups of 32. This leaves room for '
        'additional rounding when combining pieces. Even the 24-bit case changes the '
        'matrix more than ordinary single storage. Keep this format optional.'])
    sweep(text,args.score)
    text.extend(['',
        '## Reproduce from tools/FULL_WAVE','', '```bash',
        'mkdir -p scratch',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1',
        'python -m checks.factor_trial --ghz 2 --prepare',
        'for bits in 32 16 18 20 22 24; do',
        '  for group in 32 128; do',
        '    if test "$bits" -eq 32 -a "$group" -eq 128; then continue; fi',
        '    nice -n 15 python -m checks.quantize "$bits" "$group" || exit',
        '  done',
        'done >results/quantize.jsonl',
        """python -m checks.coated_suite loaded dense --ghz 1.5 --options '{"algorithm":"dense"}'""",
        """nice -n 15 python -m checks.coated_suite loaded dense64 --threads 1 --ghz 1.5 --reference dense --options '{"algorithm":"dense","precision":"double"}' >results/loaded_dense64.jsonl""",
        """for spec in 'ordinary false' 'packed true'; do""",
        '  set -- $spec',
        r'  nice -n 15 python -m checks.coated_suite loaded "$1" --full-leaves --threads 1 --ghz 1.5 --reference dense --options "{\"scratch_dir\":\"scratch\",\"scratch_gb\":0.042,\"pack_scratch\":$2}" || exit',
        'done >results/loaded_packing.jsonl',
        """for spec in 'triangle false' 'tripack true'; do""",
        '  set -- $spec',
        r'  nice -n 15 python -m checks.coated_suite loaded "$1" --threads 1 --ghz 1.5 --reference dense --options "{\"scratch_dir\":\"scratch\",\"scratch_gb\":0.042,\"pack_scratch\":$2}" || exit',
        'done >results/loaded_triangle.jsonl',
        'python -m checks.packing_report --score',
        'python -m unittest checks.test_pack checks.test_pack_solver checks.test_triangle',
        '```',''])
    Path('results/PACKING.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
