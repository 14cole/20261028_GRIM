from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compare import score
from campaign import CASES
if __name__=='__main__':
    inp,dest=map(Path,sys.argv[1:])
    rows={(case,CASES[case],rep,arm):dict(result=json.loads((inp/f'{case}-{rep}-{arm}.json').read_bytes()))
          for case in ['coat','pair','gap'] for rep in (1,2,3) for arm in 'CD'}
    score(rows,dest)
