"""Perform the predeclared lip experiment. Try the denser controls separately."""
from lips import *
todo=[('D',3),('E',3),('C',2.5),('A',2.97),('A',2.975),('A',3),('A',3.05),('A',3.5),('C',3),('E',3.05),('D',2.98),('D',3.02)]
rest=[(t,f) for t,r in cases.items() for f in r[-1] if (t,f) not in todo]
for t,f in todo+rest:
    cap=8
    while True:
        path=here/'lip32'/f'{t}_{f:g}_match{cap}_meters_5.json'
        meta=json.loads(path.read_text()) if path.exists() else lips(t,f,32,cap)
        if meta.get('match',{}).get('signal_check') or meta.get('fill',{}).get('factor')==1 or cap==1:break
        cap=cap//2
