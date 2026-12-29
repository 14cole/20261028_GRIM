"""Pair the first three positive controls across poses and coordinate precision."""
from recognition import trial,HERE
from itertools import product
import csv

if __name__=='__main__':
    rows=[]
    for i,rotate,translate,binary in product(range(3),[False,True],[False,True],[False,True]):
        row=trial(i,rotate,translate,binary)
        rows.append(dict(rotate=rotate,translate=translate,binary32=binary,**row))
    with (HERE/'poses.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
