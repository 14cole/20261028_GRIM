import sys
from cases77 import panel,large
from runner import one
lane=int(sys.argv[1])
for i,key in enumerate(panel[lane::4]+[large[lane]]):
    for rep in range(2 if key in large else 3):
        arms=['stock','rc']
        if rep!=2 and key not in large:
            arms.insert(1,'rc1')
        if (rep+i+lane)%2:arms.reverse()
        for arm in arms:one('time',key,0,arm,rep,policy='compressed',threads=1,gb=3)
