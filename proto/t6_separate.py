"""Repeat the F31 comparison with a guaranteed gap between spheres."""
import t6_compare as t
import json
from pathlib import Path
t.d=.33
rows=json.loads(Path('cases/t6_separate.json').read_text())
for row in rows:
    for rule in t.c.MIX_RULES:
        p=t.compare(row,rule)
        print(row['seed'],row['N'],rule,'at 12GHz',p['db'][-1],row['db'][-1],p['err'][-1],p['warning'])
