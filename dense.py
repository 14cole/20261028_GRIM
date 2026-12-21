"""Linux. One candidate audit with the original bench worker, and direct dense reference."""
import json
from pathlib import Path
import shutil
import sys

def run():
    out=Path('dense-standalone').resolve()
    out.mkdir()
    board=Path(sys.argv[1]).resolve()/'orchestration/tools'
    sys.path[:0]=[str(board/'bench'),str(board)]
    import campaign, catalog
    roots={}
    for arm,tree in (('A','main'),('B','combo')):
        roots[arm]=shutil.copytree(Path(tree)/'tools/GHOST',out/arm)
    job=dict(catalog.settings('control','auto','auto',None),arm='B',pair=0)
    (out/'stage').mkdir()
    data=campaign.one(out/'stage',out,job,roots,160,{},'isolated','standalone')
    keep=('checks','validation','field_hash','reference_hash','mesh_digest','job')
    result={k:data[k] for k in keep}
    for name in ['run','reference']:
        s=data[name]
        result[name]={k:s[k] for k in ('seconds','geometry','native','plan','units','resources')}
    with open('audit.json','x') as f:
        json.dump(result,f,indent=2,allow_nan=False)
        f.write('\n')
    print(data['validation'],data['field_hash'])
if __name__=='__main__':run()
