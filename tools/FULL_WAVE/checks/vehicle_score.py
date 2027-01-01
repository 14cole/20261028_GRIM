"""Absolute dBsm scoring on the review grid, retaining every failed sample."""
from dataclasses import dataclass
from pathlib import Path
import csv

import numpy as np

from .vehicles import AZ,EL,CHANNELS

FLOOR = -40.
LIMIT = 3.
HEAD = ['test','comparison','control','row','from_nose_deg','az_deg','el_deg',
        'channel','control_dBsm','test_dBsm','signed_dB','reason','complex_difference_m']


def dbsm(f):
    with np.errstate(divide='ignore'):
        return 10.*np.log10(4.*np.pi*np.square(np.abs(f)))


@dataclass
class Score:
    control: np.ndarray
    predicted: np.ndarray
    difference: np.ndarray
    strong: np.ndarray
    main_miss: np.ndarray
    weak_miss: np.ndarray
    magnitude: np.ndarray
    relative_complex: float

    @property
    def failed(self):
        return self.main_miss|self.weak_miss

    def stats(self):
        e = abs(self.difference[self.strong])
        return dict(samples=self.control.size,strong=int(len(e)),weak=int((~self.strong).sum()),
                    close=int((e<=1.).sum()),strong_errors=int(self.main_miss.sum()),
                    weak_errors=int(self.weak_miss.sum()),worst_dB=float(e.max(initial=0.)),
                    errors=int(self.failed.sum()),complex_peak=self.relative_complex)

    def rows(self,test,kind,base):
        for i,j in np.argwhere(self.failed):
            row,look = divmod(int(i),len(AZ))
            yield [test,kind,base,i,look,int(AZ[::-1][look]),int(EL[row]),CHANNELS[j],
                   self.control[i,j],self.predicted[i,j],self.difference[i,j],
                   'weak crossed -40' if self.weak_miss[i,j] else 'over 3 dB',self.magnitude[i,j]]


def score(f,y):
    """The stronger/weak decision depends only on the reference, once per channel."""
    f,y = np.asarray(f),np.asarray(y)
    if f.shape!=y.shape or f.ndim!=2 or not np.isfinite([f,y]).all():
        raise ValueError('Need two finite complex arrays of the same shape')
    a,b = dbsm(f),dbsm(y)
    main = b>=FLOOR
    # Equal structural zeros pass. Either zero can occur independently.
    with np.errstate(invalid='ignore'):
        delta = np.where(a==b,0.,a-b)
    miss = main&(abs(delta)>LIMIT)
    crossing = (~main)&(a>=FLOOR)
    diff = abs(f-y)
    peak = float(abs(y).max(initial=0.))
    complex_error = float(diff.max(initial=0.))/peak if peak else float(diff.max(initial=0.))
    return Score(b,a,delta,main,miss,crossing,diff,complex_error)


def combine(records):
    if not records:
        raise ValueError('No cases to combine')
    keys = ['samples','strong','weak','close','strong_errors','weak_errors','errors']
    out = {k:sum(r[k] for r in records) for k in keys}
    out.update({k:max(r[k] for r in records) for k in ('worst_dB','complex_peak')})
    return out


def audit_score(f,y,result):
    """Independently count failures with linear field thresholds."""
    floor = .01/np.sqrt(4.*np.pi)
    a,b = abs(f),abs(y)
    main = b>=floor
    large = (a>b*10**.15)|(a<b/10**.15)
    np.testing.assert_array_equal(result.strong,main)
    np.testing.assert_array_equal(result.main_miss,main&large)
    np.testing.assert_array_equal(result.weak_miss,(~main)&(a>=floor))
    if len(a)!=len(AZ)*len(EL) or a.shape[1] not in (2,4):
        raise ValueError('Unexpected grid')


def write_csv(path,header,records):
    with Path(path).open('w',encoding='utf8',newline='') as out:
        writer = csv.writer(out,lineterminator='\n')
        writer.writerow(header)
        writer.writerows(records)


def check_rule():
    target = np.array([[-40.,-39.,-39.,-41.,-40.00001,-100.,-41.,-60.,-np.inf]])
    test = np.array([[-43.1,-40.,-42.2,-40.,-39.99999,-40.0001,-90.,-np.inf,-np.inf]])
    def meters(db):
        return (10**(db/20.)/np.sqrt(4*np.pi)).T
    actual = score(meters(test),meters(target))
    np.testing.assert_array_equal(actual.strong.T,[[1,1,1,0,0,0,0,0,0]])
    np.testing.assert_array_equal(actual.main_miss.T,[[1,0,1,0,0,0,0,0,0]])
    np.testing.assert_array_equal(actual.weak_miss.T,[[0,0,0,1,1,0,0,0,0]])
    assert len(list(actual.rows('test','self','expected')))==4


if __name__=='__main__':
    check_rule()
    print('Absolute RCS floor and sample counts checked.')
