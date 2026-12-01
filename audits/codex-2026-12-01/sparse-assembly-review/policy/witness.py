"""Verify the unsampled-entry nullspace on a matrix with a plausible list shape."""
import json
from pathlib import Path
import numpy as np
m,w=110,986
selected_rows=np.array([m//2])
all_cols=np.arange(w); retained={k:np.floor((np.arange(k)+.5)*w/k).astype(int) for k in (8,32)}
j=int(np.setdiff1d(all_cols,np.union1d(retained[8],retained[32]))[0]);i=1
err=np.zeros((m,w),dtype=complex);err[i,j]=5+12j
out=dict(m=m,w=w,changed=[i,j],row_gate=float(np.abs(err[selected_rows]).sum(axis=1).max()),col_gates={k:float(np.abs(err[:,cols]).sum(axis=1).max()) for k,cols in retained.items()},true_worst_row=float(np.abs(err).sum(axis=1).max()))
assert out['row_gate']==0 and set(out['col_gates'].values())=={0} and out['true_worst_row']==13
(Path(__file__).resolve().parent/'results/witness.json').write_text(json.dumps(out,indent=2)+'\n')
print(out)
