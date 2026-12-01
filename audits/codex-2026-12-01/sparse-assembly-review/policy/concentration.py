"""Distribution of the complete 24 GHz relative error on fully checked lists."""
from pathlib import Path
import json
import numpy as np
root=Path(__file__).resolve().parent/'results'
records=[]
def record(file,name,totals,peakrow):
    i=int(totals.argmax())
    largest=np.sort(peakrow)[::-1].cumsum()
    cover={str(fraction):int(np.searchsorted(largest,fraction*largest[-1])+1) for fraction in (.5,.9,.99)}
    return dict(file=file,channel=name,m=len(totals),w=len(peakrow),max=float(totals[i]),nrows_exceed=int(np.sum(totals>1)),worst_row=i,columns_for_fraction_of_its_error=cover)
for f in sorted(root.glob('*.blocks.npz')):
    with np.load(f) as bank:
        for name in bank.files:
            error=bank[name];total=error.sum(axis=1)
            records.append(record(f.name,name,total,error[total.argmax()]))
for f in sorted(root.glob('*.compliant.npz')):
    with np.load(f) as bank:
        for name in bank.files:
            if name.endswith('_sum'):
                nm=name.removesuffix('_sum')
                records.append(record(f.name,nm,bank[name],bank[nm+'_peakrow']))
(root/'concentration.json').write_text(json.dumps(records,indent=2)+'\n')
for r in records: print(r['file'],r['channel'],r['nrows_exceed'],r['max'],r['columns_for_fraction_of_its_error'])
