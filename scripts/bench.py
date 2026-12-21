"""Fresh processes only. Excludes the instrumentation for all-row auditing."""
import collections,json,os,subprocess,sys,tempfile
from pathlib import Path
here=Path(__file__).resolve().parent
raw,ext,dest=map(Path,sys.argv[1:])
arms=['stock-none','repair-none','columns-none','fallback-local','repair-local','columns-local',
      'stock-stockhit','repair-stockhit']
def load(f):
    return json.loads(f.read_bytes())
with tempfile.TemporaryDirectory() as tmp:
    for i in range(3):
        order=(arms if i==0 else arms[::-1] if i==1 else arms[3:]+arms[:3])
        for case in (['lobes0','sister0']if i!=1 else ['sister0','lobes0']):
            for j,arm in enumerate(order):
                policy,mode=arm.split('-')
                name=f'{case}-{arm}'
                path=dest/f'{name}-{i}.json'
                assert not path.exists()
                ref=raw/f'{name}-ok.json'
                if arm=='stock-none':ref=raw/f'{case}-stock.json'
                if not ref.exists():ref=ext/f'{name}.json'
                a=load(ref)
                job=subprocess.run([sys.executable,'-B',str(here/'transaction.py'),case,policy,mode,
                                  'ok','time',tmp,str(raw)],capture_output=True)
                if job.returncode:raise RuntimeError(job.stderr[-1300:])
                t=json.loads(job.stdout)
                # Report rather than hide any divergence.
                t['same']=all(t[k]==a[k]for k in ('backend','digest','condition','gates','ranks','requests','retained'))
                t['round']=i
                t['ordinal']=j
                t['warning']=b'Warning' in job.stderr
                path.write_text(json.dumps(t,separators=(',',':'))+'\n')
                print(i,name,t['same'],round(t['wall'],3),round(t['rss'],2),flush=True)
