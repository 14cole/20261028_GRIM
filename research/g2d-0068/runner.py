"""Place one arm per child. Preserve failures and prohibit accidental replacement."""
from pathlib import Path
import sys,os,subprocess,json,time
def one(group,k,f,arm,rep=0,policy='automatic',threads=1,gb=7.,mesh='global'):
    d=Path('data')/group/k/format(f,'g')
    d.mkdir(parents=True,exist_ok=True)
    label=arm+str(rep)
    j=d/(label+'.json')
    if (d/(label+'.cost')).exists():
        info=json.loads(j.read_bytes())
        assert info['arm']==arm and info['policy']==policy and info['threads']==threads and info['budget']==gb and info['strategy']==mesh
        return
    with (d/(label+'.log')).open('xb') as log:
        begin=os.times()
        t=time.perf_counter()
        code=subprocess.call([sys.executable,'q/drive.py',arm,k,str(f),str(d),label,policy,str(threads),str(gb),mesh],stdout=log,stderr=log)
        wall=time.perf_counter()-t
        after=os.times()
    cpu=after.children_user+after.children_system-begin.children_user-begin.children_system
    cost=dict(wall=wall,cpu=cpu,exit=code)
    if code:
        (d/(label+'.failed')).write_text(json.dumps(cost))
        print('FAILED',d,label,code,flush=True)
        return
    doc=json.loads(j.read_bytes())
    (d/(label+'.cost')).write_text(json.dumps(cost))
    print(d,label,doc['n'],doc['backend'],round(wall,2),round(cpu,2),round(doc['peak']),flush=True)
def pair(group,k,f,reverse,rep=0,**kw):
    for a in (['shared','stock'] if reverse else ['stock','shared']):
        one(group,k,f,a,rep,**kw)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):
        pair('range','airfoil',i,i%2==0)
