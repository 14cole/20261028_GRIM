"""Peak-normalized complex field differences per channel; handles nonuniform angles."""
import json
from pathlib import Path
import numpy as np

d=Path("results")
s={}
def score(a,b,delta=(0.,0.)):
    with np.load(d/f"{a}.npz") as x, np.load(d/f"{b}.npz") as y:
        np.testing.assert_array_equal(x["angles"],y["angles"])
        phi=np.deg2rad(x["angles"])
        path=delta[0]*np.cos(phi)+delta[1]*np.sin(phi)
        factor=np.exp(2j*(2*np.pi*2.45e9/299792458.)*path)
        return {p:float(np.max(np.abs(x[p]-y[p]*factor))/np.max(np.abs(y[p]))) for p in ("VV","HH")}
for method in ("fixed","automatic"):
    for a,b,delta in [("candidate_moved","stock_moved",(0,0)),("candidate_origin","stock_origin",(0,0)),("stock_moved","stock_origin",(13.25,-27.5)),("candidate_moved","candidate_origin",(13.25,-27.5)),("revised_moved","candidate_moved",(0,0))]:
        a=f"{method}_{a}";b=f"{method}_{b}"
        if (d/f"{a}.npz").is_file() and (d/f"{b}.npz").is_file(): s[f"{a} vs {b}"]=score(a,b,delta)
(d/"fields_summary.json").write_text(json.dumps(s,indent=2)+"\n")
print(json.dumps(s,indent=2))
