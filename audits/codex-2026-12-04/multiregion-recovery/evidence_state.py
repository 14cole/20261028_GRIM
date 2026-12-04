"""Write hashes for the raw records and identify the exact sources and reference artifact."""
import hashlib,json
from pathlib import Path
root=Path(__file__).resolve().parent
files=sorted(x for x in (root/'results').rglob('*') if x.is_file())
data={
 'product':'1f64447df3246497b1f5747174db188a50bbd279',
 'funded_dense':'5d39208da8635c4390de291b92991aed0ff39937',
 'reference_actions_run':47443641955,
 'reference_artifact_id':15899541116,
 'reference_download_sha256':'ffea29ec1ba667629f3d83d04e6fe792ff48383292e998467735a6a431d60192',
 'geometry_sha256':hashlib.sha256((root/'mixed15.geo').read_bytes()).hexdigest(),
 'files':{str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
print(json.dumps(data,indent=2))
