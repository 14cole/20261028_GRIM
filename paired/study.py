"""Screening only. Never use these shared-run times for performance claims."""
from pair import *
def jobs():
    series=[(t,f) for t,v in cases.items() for f in v[-1]]
    if len(sys.argv)>1:series=series[int(sys.argv[1])::2]
    for t,f in series:
        for i,cap in enumerate((8,4,2,1)):
            mode='study' if i==0 else 'match'
            filename=here/'raw'/f'{t}_{f:g}_{mode}{cap}_meters_5.json'
            if not filename.exists():
                m=execute(t,f,mode,cap)
            else:m=json.loads(filename.read_text())
            if m.get('match',{}).get('signal_check') or m.get('fill',{}).get('factor',8)==1:break
if __name__=='__main__':jobs()
