"""Run each method in its own process. Dense arrays never leave temporary storage."""
import sys,subprocess,tempfile,json,os
from pathlib import Path
def group(name,description,arms,fold='audit',trial='0'):
    with tempfile.TemporaryDirectory() as folder:
        for arm in arms.split():
            f=Path('raw',fold+'_'+name+'_'+arm+'_'+trial+'.json')
            repeat = arm=='dense' and fold=='audit' and f.exists()
            assert repeat or not f.exists(),f
            output=subprocess.check_output([sys.executable,'-B','src/sample.py',description,arm,fold,name,folder,trial],text=True)
            d=json.loads(output)
            if repeat:
                prior=json.loads(f.read_text())
                assert all(d[k]==prior[k] for k in ('digest','degree','n','core','frequency','kind','threads','condition')),f
                continue
            f.write_text(json.dumps(d,allow_nan=False)+'\n')
            print(name,arm,d['backend'],round(d['wall'],2),int(d['retained']),max(d['ranks']+[0]),d.get('over'),['%.2g'%z for z in d.get('field',[])],['%.2g'%x['total'][1] for x in d.get('checks',[])],flush=True)
if __name__=='__main__':group(*sys.argv[1:])
