"""Extend the pinned 0027 live harness only in this disposable process."""
import json,os,sys,tempfile
from pathlib import Path
p=Path(sys.argv[1])/'scripts/live.py'
src=p.read_text().split("if __name__==")[0]
def edit(a,b):
    global src
    assert src.count(a)==1,a
    src=src.replace(a,b)
edit("trace['delivered'].append([ch,i])","""trace['delivered'].append([ch,i])
        if cur==where and ch%2==channel and cause=='consumer' and i==19:
          sent.append(ConsumerError('callback', i))
          raise sent[-1]""")
edit("first=f.a.assembly_generation","""first=f.a.assembly_generation
    if cur==where and ch%2==channel and k==trigger and cause in errors:
      sent.append(errors[cause]('batch'))
      raise sent[-1]""")
edit("except (RuntimeError,InterruptedError,MemoryError) as err:","""except BaseException as err:
      trace.update(notes=getattr(err,'__notes__',[]),discard=getattr(err,'ghost_discard_frequency_ghz',None),same=(err is sent[-1]) if sent else None)""")
class ConsumerError(RuntimeError):
    def __init__(self,kind,i):
        super().__init__(kind,i)
errors=dict(memory=MemoryError,interrupt=KeyboardInterrupt,cancel=InterruptedError)
ns=dict(errors=errors,ConsumerError=ConsumerError)
exec(compile(src,'live_0027','exec'),ns)
out={}
for i,case in enumerate(['none','skip','twice','memory','consumer','interrupt','cancel','before','vvlate','vv_twice','hh_late','second','hhclean','restart','firstdouble']):
    a,k,c,fr=1,1,case,(1.,)
    if case in ['memory','interrupt','cancel']:k=3
    if case=='before':a,c=0,'memory'
    if case=='vvlate':a,c,k=0,'skip',2
    if case=='vv_twice':a,c,k=0,'twice',2
    if case=='hh_late':c,k='rebuild',3
    if case=='second':fr,c=(1.,1.1),'memory'
    if case=='hhclean':c='rebuild'
    if case=='restart':c='none'
    if case=='firstdouble':a,c=0,'guard'
    ns['sent']=[]
    with tempfile.TemporaryDirectory() as folder:
        t=ns['probe'](True,cause=c,trigger=k,channel=a,where=len(fr)-1,fr=fr,desktop=folder)
    t['delivered']=len(t['delivered'])
    print(case,t['error_class'] if t['error'] else 'ok',t['delivered'],t.get('discard'),t.get('same'),t['saved'],flush=True)
    out[case]=t
    Path(sys.argv[2]).write_text(json.dumps(out,indent=1,allow_nan=False)+'\n')
