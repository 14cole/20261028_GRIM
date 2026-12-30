"""Run all 15 round 3 checks with R1 and R5 active."""
from replay import HERE, patch, candidate, Combined
import json,sys
import run
if __name__=='__main__':
    folder=HERE/'evidence'/'strict'
    folder.mkdir(exist_ok=True,parents=True)
    sys.argv=[sys.argv[0],'--write',str(folder)]
    with patch.object(candidate.checks.m,'Joints',Combined):
        rc=run.main()
    prior=json.loads((HERE.parent/'R1/evidence/strict/observations.json').read_text())
    if rc!=1 or json.loads((folder/'observations.json').read_text())['status']!=prior['status']:
        raise RuntimeError('Changed failures, review strict results')
    print('Joint and all seven controls pass. Seven independent failures remain.')
