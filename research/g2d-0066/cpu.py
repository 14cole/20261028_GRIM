"""Supplementary paired timings. One child at a time, account for scheduler wait."""
from campaign import Path,run
import time,os
for case,order in [('notch',['parent','solo','lean','combo','half']),
                   ('insert',['half','combo','lean','solo','parent'])]:
    d=Path('cpu')/case
    for i,items in enumerate([order,order[::-1]]):
        for arm in items:
            tag=f'time{i}{arm}'
            assert not (d/(tag+'.json')).exists()
            before=os.times()
            run(d,case,arm,tag)
            after=os.times()
            used=after.children_user-before.children_user+after.children_system-before.children_system
            (d/(tag+'.cpu')).write_text(str(used)+'\n')
