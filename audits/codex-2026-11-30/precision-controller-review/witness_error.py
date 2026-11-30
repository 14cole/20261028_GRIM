"""Compare both submitted orders with the independently refined twin reference."""
import json
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent/'gap'
with np.load(root/'scan/B4.4/fields.npz') as z,np.load(root/'witness/N12a/fields.npz') as n:
    assert np.array_equal(z['angles'],n['angles']); report={}
    for p in ('TE','TM'):
        base=z['0_base_'+p]; fine=z['0_fine_'+p]; ref=n[p]; scale=max(abs(ref))
        d=fine-base; b=base-ref; f=fine-ref; i=int(np.argmax(abs(f)))
        report[p]=dict(maximum_error_P2=float(max(abs(b))/scale),maximum_error_P3=float(max(abs(f))/scale),worst_P3_angle_deg=float(z['angles'][i]),at_that_angle_P2_error=float(abs(b[i])/scale),at_that_angle_P3_error=float(abs(f[i])/scale),at_that_angle_pair_change=float(abs(d[i])/scale),angle_between_P2_and_P3_errors_deg=float(abs(np.angle(b[i]*np.conj(f[i]),deg=True))))
print(json.dumps(report,indent=2))
