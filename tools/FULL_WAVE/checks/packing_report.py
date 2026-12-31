"""Render scratch precision experiments and their reproduction commands."""
from pathlib import Path
from .compact_report import collect


def main():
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
        'matrix more than ordinary single storage. Keep this format optional.','',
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
        'python -m checks.packing_report',
        'python -m unittest checks.test_pack',
        '```',''])
    Path('results/PACKING.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
