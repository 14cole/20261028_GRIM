"""Run the original 15 checks with only the joint patch, accepting exactly the seven unrelated failures."""
import json,sys
from candidate import trial,HERE,R3
import run
if __name__=='__main__':
    folder=HERE/'evidence'/'strict'
    folder.mkdir(exist_ok=True,parents=True)
    sys.argv=[sys.argv[0],'--write',str(folder)]
    with trial():
        rc=run.main()
    expected=json.loads((R3/'R2/evidence/observations.json').read_text())['status']
    expected['Frequency.test_joint']='PASS'
    if rc!=1 or json.loads((folder/'observations.json').read_text())['status']!=expected:
        raise RuntimeError('Changed failures, review strict results')
    print('Joint now passes. All seven controls pass. Seven separate failures remain.')
