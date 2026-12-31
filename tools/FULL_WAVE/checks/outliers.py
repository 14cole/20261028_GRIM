"""Publish every threshold miss, including sub-floor VV and HH samples."""
import csv
from pathlib import Path
import sys
import numpy as np
from .baseline import fixture
import json


def rows(table):
    for r in map(json.loads,Path(table).read_text().splitlines()):
        name,ghz = r['name'],r['ghz']
        _,az,el,truth = fixture(name,ghz)
        path = r.get('save',f'scratch/family-base-{name}-{ghz:g}.npy')
        predicted = np.load(path)[:,:2]
        peak = np.abs(truth).max()
        diff = 20*np.log10(np.maximum(abs(predicted)/peak,1.e-15)/np.maximum(abs(truth)/peak,1.e-15))
        good = np.abs(truth)>=.01*peak
        for i,j in zip(*np.where(abs(diff)>1.)):
            yield [Path(table).stem,name,f'{ghz:g}',f'{az[i]:g}',f'{el[i]:g}',('VV','HH')[j],
                   'within_40dB' if good[i,j] else 'weak',
                   f'{20*np.log10(max(abs(truth[i,j])/peak,1.e-15)):.6f}',f'{diff[i,j]:.6f}',
                   f'{abs(predicted[i,j]-truth[i,j]):.9g}']


if __name__=='__main__':
    w = csv.writer(sys.stdout,lineterminator='\n')
    w.writerow(['run','shape','GHz','azimuth_deg','elevation_deg','channel','band',
                'reference_dB_from_peak','prediction_minus_reference_dB','absolute_complex_error_m'])
    for arg in sys.argv[1:]:
        w.writerows(rows(arg))
