"""Score saved fields and summarize fresh-process memory high-water marks."""
import json
from pathlib import Path
from cases import np,reference,pec,KA,RADIUS


def error(arr,truth):
    return (float(np.max(abs(arr-truth))/np.max(abs(truth))),
            float(np.max(abs(20*np.log10(abs(arr/truth))))))


def passes(arr,truth):
    amplitude,db=error(arr,truth)
    return amplitude<=.02 and db<=.25


def main(chords=64):
    truth=reference()
    print('analytic F in meters',truth,'cutoff relative change',abs(pec(KA,20)/pec(KA,32)-1))
    print('Rayleigh relative errors',[float(abs(pec(x,10)/(1.5*x*x)-1)) for x in (.02,.01,.005)])
    with np.load(f'stock-{chords}.npz') as f:
        stock=f['field']
    assert passes(stock,truth)
    assert not passes(stock*1.05,truth)
    print('5 percent amplitude fault caught',error(stock*1.05,truth))
    for mode in ('stock','small','tiles','near','angle'):
        path=Path(f'{mode}-{chords}.npz')
        if not path.exists():
            continue
        record=json.loads(Path(mode+'.log').read_text().splitlines()[-1])
        peak=record['peak_mib']
        if mode=='stock':
            base=peak
        with np.load(path) as saved:
            arr=saved['field']
        assert passes(arr,truth) and error(arr,stock)[0]<1e-6
        print(mode,'RSS MiB',peak,'reduction %',100*(1-peak/base),
              'vs exact (relative, dB)',error(arr,truth),'vs stock',error(arr,stock))


if __name__=='__main__':
    main()
