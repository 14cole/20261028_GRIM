"""Backtest direct and extrapolation changes against the sphere reference fields."""
from argparse import ArgumentParser
import csv
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from fullwave import Result
from fullwave.refinement import MAIN,WEAK,compare_samples
from fullwave.review import review
from .electrical_report import values
from .rocket_report import read
from .tensor_cases import directions


ROOT = Path('results')


def flags(s):
    return (s.relative>np.where(s.main,MAIN,WEAK)) & (s.stronger>=s.peak*1.e-4)


def counts(row,folder):
    x,f,c,y = [values(row,k) for k in ('field','fine','coarse','truth')]
    az,el,tx = directions(False)
    delta = f-c
    direct = compare_samples(f,c)
    update = compare_samples(x,f,reference=True)
    physical = compare_samples(x,y,reference=True)
    old,new = flags(direct),flags(update)
    extra = new&~old
    finite = abs(y)>physical.peak*1.e-12
    one = (abs(physical.db)>1.)&finite
    three = (abs(physical.db)>3.)&finite
    # Exercise the public file path, including the reconstruction from
    # only the difference, returned value and scale. Use all channels.
    shape = len(az),len(el),1,4
    data = Result(az,el,np.array([row['ghz']]),x.reshape(shape),[row['details']],
                  tx,direct.db.reshape(shape),delta.reshape(shape))
    path = folder/'fields.grim'
    output = folder/'change.csv'
    data.save(path)
    summary = review(path,correction=True,csv_path=output)
    d, = summary['frequencies']
    assert d['through_floor']['samples']==int(update.main.sum())
    np.testing.assert_allclose(d['worst_absolute_error_m'],abs(x-f).max(),rtol=1.e-10)
    with output.open(encoding='utf8') as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows)==x.size
    for k,expected in [('returned',x),('fine',f)]:
        actual = np.array([complex(float(line[k+'_real_m']),float(line[k+'_imag_m'])) for line in rows])
        np.testing.assert_allclose(actual,expected.ravel(),atol=1.e-14,rtol=2.e-12)
    seen = np.array([int(line['complex_flag']) for line in rows]).reshape(x.shape)
    visible = update.stronger>=update.peak*1.e-4
    np.testing.assert_array_equal(seen[visible],new[visible])
    return np.array([x.size,old.sum(),new.sum(),extra.sum(),(extra&one).sum(),(extra&three).sum(),
                     three.sum(),(three&~old).sum(),(three&~(old|new)).sum()],int)


def main():
    p = ArgumentParser()
    p.add_argument('--release',action='store_true')
    a = p.parse_args()
    lines = ['# Change due to extrapolation alone','',
             'Use the exact [sphere controls and timing records](ELECTRICAL.md). '
             'Rebuild a separate FULL_WAVE archive for each run from its complex field, '
             'direct difference and scale. Reopen it with `fullwave.review` using '
             '`--correction`. Check every real and imaginary part in the exported CSV '
             'against the two original arrays. The following tests use the series for '
             'diagnosis only. Each decision in the solver uses its own two grids.','',
             'Direct counts local flags on the fine and coarse fields. Correction '
             'compares the returned field with the direct fine field. Count relative '
             'complex changes greater than the equivalent of 1 dB in band and 3 dB '
             'below it. Ignore changes for which both amplitudes are more than 80 dB '
             'down. Use the fine peak, and classify a sample in band by the stronger '
             'direct field for the first check and by the fine field for the second. '
             'Extra marks a correction flag without a direct flag. Count extras where '
             'the final magnitude actually missed the exact value by over 1 or 3 dB. '
             'Exclude exact nulls from dB error counts. Quiet counts errors above '
             '3 dB missed by the direct condition alone or by the union of both tests.','',
             '| Input | Samples | Direct | Correction | Extra | Extra >1 | Extra >3 | All >3 | Quiet direct | Quiet both |',
             '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    files = ['electrical_cells','electrical_finer']
    if a.release:
        files += ['electrical_release']
    with TemporaryDirectory() as tmp:
        for name in files:
            total = np.zeros(9,int)
            for r in read(ROOT/f'{name}.jsonl'):
                entry = counts(r,Path(tmp))
                total += entry
                lines.append(f"| {r['name']} {r['ppw']} | "+' | '.join(map(str,entry))+' |')
            lines.append(f'| **{name}** | '+' | '.join(map(str,total))+' |')
    lines += ['','Review the size and phase of the correction separately. Large '
              'extrapolation changes can improve a weak answer, so their presence '
              'does not establish an accuracy failure. The direct-grid flags, '
              'large-correction rejection and any warnings specific to either '
              'participating grid are still relevant.','',
              '## Repeat in tools/FULL_WAVE','',
              'Regenerate the inputs with [ELECTRICAL](ELECTRICAL.md).','',
              '~~~sh','python -m checks.extrapolation_review'+(' --release' if a.release else ''),'~~~','']
    (ROOT/'EXTRAPOLATION.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    main()
