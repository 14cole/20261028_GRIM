"""Repeat or render the connected-sector and separated-strip experiments."""
from argparse import ArgumentParser
import os
from pathlib import Path
import subprocess
import sys
from .compact_report import collect


def measure():
    env = dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    Path('scratch').mkdir(exist_ok=True)
    def command(program,*args):
        return subprocess.check_output([sys.executable,'-m','checks.'+program,*map(str,args)],
                                       env=env,text=True)
    command('factor_trial','--ghz',2,'--prepare')
    sector = [('dense',),('direct',)]+[('butterfly','--depth',i) for i in range(4)]
    for file,prog,params in [('butterfly','butterfly_trial',sector),
                             ('butterfly_strip','butterfly_strip',[(i,) for i in (-1,0,2,3,4,5,6)])]:
        values = [command(prog,*args) for args in params]
        Path(f'results/{file}.jsonl').write_text(''.join(values),encoding='utf8')


def main():
    sector = collect('butterfly')
    strip = collect('butterfly_strip')
    assert len(sector)==6 and len(strip)==7
    s,t = sector[0],strip[0]
    assert all(r['threads']==1 and r['cpu']==s['cpu'] for r in sector+strip)
    text = ['# Complementary low-rank transfer chains','',
        f"Linux x64, {s['cpu']}. One thread in each fresh process. Tests shared a four-core "
        "quota with a large sweep. Times exclude construction of the common dense matrix. "
        "CPU s is total process time during setup and application. MiB is peak process RSS, "
        "including the full dense control, Python, input and error evaluation. The matrix "
        "fraction counts complex entries retained by the operator, including all transfers "
        "and final bases. Identity transfers use no storage. Depth zero is an ordinary SVD. "
        f"Every truncated block has relative Frobenius budget {s['tolerance']:g}.",'',
        '## Connected conductor','',
        f"Use the largest symmetry matrix of the 100 inch rocket, {s['ghz']:g} GHz, "
        f"{s['dof']} rows, {s['columns']} independent columns. Order the supports along the "
        f"long axis, split into {s['groups']} equal groups and retain the diagonal and its two "
        "neighbors in full. Use block LU on those three diagonals to precondition GMRES "
        f"from the right, with {s['block']} columns per batch, stopping at 1e−8. Only the "
        "six separated blocks use butterfly factors. Direct uses the full matrix in GMRES "
        "with the same preconditioner. Dense uses pivoted LU. Factor MB is the storage of "
        "the preconditioner or dense factor, separate from the matrix fraction. Residual "
        "is the maximum relative column residual against the original system. The dB "
        "columns compare sector reactions against the double solution, split at 40 dB "
        "below peak. They are not complete RCS measurements.",'',
        '| Method | Depth | Matrix | Factor MB | Setup s | Solve s | CPU s | MiB | Steps | Residual | Worst dB | Weaker dB |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in sector:
        assert r['converged']
        d = r['depth'] if r['method']=='butterfly' else '–'
        text.append(f"| {r['method']} | {d} | {r['operator_fraction']:.3%} | {r['factor_bytes']/1.e6:.2f} "
                    f"| {r['setup_s']:.3f} | {r['solve_s']:.3f} | {r['cpu_s']:.3f} | {r['peak_MiB']:.1f} "
                    f"| {max(r['steps'],default=0)} | {r['residual_full']:.3g} "
                    f"| {r['worst_dB']:.3g} | {r['weak_worst_dB']:.3g} |")
    text.extend(['','## Long separated strips','',
        f"Parallel strips {t['width']:g} wavelengths long with their centerlines half that "
        "length apart. Use one diagonal edge per square of side one eighth wavelength on "
        f"each strip. The resulting {t['n']} by {t['n']} EFIE interaction is Toeplitz. "
        "Build it once per run by translation and verify an evenly sampled submatrix by "
        "direct integration. Compare products with the same dense matrix applied to "
        f"{t['columns']} complex Gaussian columns. Apply s is the average of {t['products']} "
        "products. Error is the worst relative product error over the columns. This "
        "is a test of separated kernel compression without a solve.",'',
        '| Depth | Matrix | Setup s | Apply s | CPU s | MiB | Relative discard | Error | Max ranks by level |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|:---|'])
    for r in strip:
        d = r['depth'] if r['depth']>=0 else 'Dense'
        ranks = ', '.join(map(str,r['peak_ranks'])) or '–'
        text.append(f"| {d} | {r['operator_fraction']:.3%} | {r['setup_s']:.3f} "
                    f"| {r['apply_s']:.5f} | {r['cpu_s']:.3f} | {r['peak_MiB']:.1f} "
                    f"| {r['discarded']:.3g} | {r['relative_product']:.3g} | {ranks} |")
    text.extend(['','## Repeat','','    python -m checks.butterfly_report --measure','',
                 'Omit --measure to read the stored rows. The connected trial needs '
                 'the assembly rocket from the pinned repository checkout.',''])
    Path('results/BUTTERFLY.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--measure',action='store_true')
    if p.parse_args().measure:
        measure()
    main()
