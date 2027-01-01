"""Evaluate the cost of a second radial derivative in two native designs."""
from pathlib import Path
from statistics import median

from .remainder_panels import COMBINED, PREVIOUS, digest
from .rocket_report import read


ROOT = Path('results')
ISOLATED = 'd04b170f63d3040d308b2a5857be440291d612e947db73e6ffed820cb6caa5a2'


def collect(name,sha):
    rows = read(ROOT/f'{name}.jsonl')
    assert [r['kind'] for r in rows]==['pec','loaded']
    for r in rows:
        assert r['case']=='ordinary_panels' and r['current']==sha and r['previous']==PREVIOUS
        assert r['rows']==128 and r['ghz']==3 and r['threads']==1
        assert r['cpu']==rows[0]['cpu'] and r['system']=='linux'
        assert r['dof']==(24744 if r['kind']=='pec' else 49488)
        samples = r['samples']
        assert len(samples)==8
        for trial in range(4):
            subset = samples[trial*2:(trial+1)*2]
            assert [s['variant'] for s in subset]==['previous','current'][::(-1 if trial%2 else 1)]
            for s in subset:
                assert s['trial']==trial and s['wall']>0 and s['cpu_s']>0
                assert s['relative']<1.e-12 and s['maximum']>=0
    return rows


def values(r,key,variant):
    return [s[key] for s in r['samples'] if s['variant']==variant]


def main():
    trial = collect('remainder_panels',COMBINED)
    release = collect('remainder_retest',ISOLATED)
    host = trial[0]
    assert host['cpu']==release[0]['cpu']
    obj, = read(ROOT/'remainder_object.jsonl')
    assert obj['same'] and obj['ordinary_bytes']==obj['modified_bytes']
    assert obj['ordinary']==obj['modified']
    # This comparison predates the mean polarization entry points.
    # The recorded hash was checked in collect. If the original file
    # is available, verify its contents as well.
    from pathlib import Path
    archived = Path('scratch/gradient_control/fullwave/lib/wave.so')
    if archived.is_file():
        assert digest(archived)==ISOLATED
    text = [
        '# Separating the dynamic curl from ordinary assembly','',
        'The [low-frequency transmission](../METHOD.md#low-frequency-transmission) algorithm '
        'needs the radial derivative of a Green function with its static part removed. '
        'A first implementation switched functions inside the same compilation unit. '
        'The second compiles two versions of the shared integrands and calls a separate '
        'scalar entry point only for the new operation. Compare both with the ordinary '
        'kernel from `1a37856`. All three use Zig 0.13.0.','',
        f"Linux x64, {host['cpu']}, one worker, one BLAS thread, other jobs running. "
        f"NumPy {host['numpy']}, SciPy {host['scipy']}. Use 128 uniformly selected rows "
        'from the first axial group on the finned body at 3 GHz, survey quality. '
        'Use metal or an opaque load with two currents. Warm each kernel once, '
        'then measure both in alternating order for four pairs per process. '
        'Wall and CPU columns are medians in seconds for the entire submatrix. '
        'Peak RSS includes both libraries and both complex double results. '
        'Give the worst matrix error over the four trials relative to the previous '
        'kernel in Frobenius norm. These comparisons use no factorization.','',
        '| candidate | body | currents | previous wall | new wall | previous CPU | new CPU | CPU ratio | peak MiB | error |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for tag,group in [('branch',trial),('separate',release)]:
        for r in group:
            def times(key):
                return [median(values(r,key,name)) for name in ('previous','current')]
            x,y = times('wall')
            a,b = times('cpu_s')
            diff = max(values(r,'relative','current'))
            text.append(f"| {tag} | {r['kind']} | {r['dof']} | {x:.3f} | {y:.3f} | {a:.3f} | {b:.3f} | "
                        f"{b/a:.3f} | {r['peak_MiB']:.1f} | {diff:.3g} |")
    text += [
        '', 'The shared branch slowed the PEC pilot. Scheduling and clocks can move '
        'a short trial in either direction. The stronger check compares the raw '
        '`.text` section of the ordinary Linux object on either side of the split. '
        f"All {obj['ordinary_bytes']:,} bytes match. This excludes link addresses and "
        'does not imply a cycle count. Keep the separate version.','',
        f"Ordinary object code SHA-256 `{obj['ordinary']}`. See "
        '[the prototype records](remainder_panels.jsonl) and [the second run](remainder_retest.jsonl) '
        'for all individual samples and the linked shared library hashes.','',
        '## Repeat in the tool directory','',
        'Use a checkout containing `1a37856`, Zig on PATH and GNU objcopy. '
        'The earlier C implementation for comparison is reconstructed in a temporary directory.','',
        '```sh',
        'mkdir -p scratch/gradient_control',
        'git archive 1059fb6 -- fullwave | tar -xf - -C scratch/gradient_control',
        'export PYTHONPATH="$PWD/scratch/gradient_control:$PWD"',
        'git show 1a37856:tools/FULL_WAVE/fullwave/lib/wave.so >scratch/wave-prior.so',
        'python -m checks.remainder_build --combined',
        'python -m checks.remainder_build >results/remainder_object.jsonl',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'for k in pec loaded; do',
        '  nice -n 19 python -P -m checks.remainder_panels "$k" --combined || exit',
        'done >results/remainder_panels.jsonl',
        'for k in pec loaded; do',
        '  nice -n 19 python -P -m checks.remainder_panels "$k" || exit',
        'done >results/remainder_retest.jsonl',
        'unset PYTHONPATH',
        'python -m checks.remainder_report',
        '```','']
    (ROOT/'STATIC_CURL.md').write_text('\n'.join(text),encoding='utf-8')


if __name__=='__main__':
    main()
