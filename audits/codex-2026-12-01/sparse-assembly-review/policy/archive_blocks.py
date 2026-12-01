"""Retain every failing 24 GHz block and a compact, exact check for compliant flagged blocks."""
from pathlib import Path
import hashlib,json
import numpy as np
def preserve(path):
    screen=path.with_name(path.name.replace('.blocks.npz','.screen.json'))
    rows={int(d['cluster']):d for d in json.loads(screen.read_text())['lists']}
    full={};sums={};hashes={}
    with np.load(path) as bank:
        for name in bank.files:
            e=bank[name];i,j=map(int,name.removeprefix('cluster').split('_pol'))
            if max(rows[i]['fresh_truth'])>1:
                full[name]=e
            else:
                hashes[name]=hashlib.sha256(np.ascontiguousarray(e).view(np.uint8)).hexdigest()
                rs=e.sum(axis=1);sums[name+'_sum']=rs;sums[name+'_peakrow']=e[rs.argmax()]
                for k in (8,32):
                    cols=np.floor((np.arange(k)+.5)*e.shape[1]/k).astype(int)
                    sums[name+'_sample'+str(k)]=e[:,cols]
    if not sums:return
    np.savez_compressed(path.with_name(path.name.replace('.blocks.npz','.compliant.npz')),**sums)
    path.with_name(path.name.replace('.blocks.npz','.compliant.sha256.json')).write_text(json.dumps(hashes,indent=1)+'\n')
    np.savez_compressed(path,**full)
if __name__=='__main__':
    for f in (Path(__file__).resolve().parent/'results').glob('*.blocks.npz'):preserve(f)
