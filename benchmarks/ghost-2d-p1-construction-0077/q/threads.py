"""Fresh 4-thread processes, one job at a time, reversing order."""
from runner import one
for i,key in enumerate(['fin','prism','insert','loose']):
    for rep in (0,1,2,3):
        order=['stock','rc']
        if (i+rep)%2:order.reverse()
        for arm in order:one('multi',key,0,arm,rep,policy='compressed',threads=4,gb=3)
