"""Run beside lab and mutants after mutate.py. Anonymous counts only.
Will refuse to publish an incomplete or inconsistent campaign.
"""
from mutate import edits,results
from collections import Counter
from pathlib import Path
import csv,json,ast,re
ed=edits()
rows=[]
for i,e in enumerate(ed):
    r=json.loads((results/f'{i:03}.json').read_text())
    assert r[:2]==[i,None if not e else list(e[:6])]
    _,_,code,count,seconds=r
    log=(results/f'{i:03}.log').read_text(errors='replace')
    if i==0:
        assert count>0 and code==0 and re.search('^OK',log,re.M)
        base=count
        continue
    if code==0 and count==base and re.search('^OK',log,re.M):
        outcome='survived'
    elif code==1 and count==base and re.search('^FAILED',log,re.M):
        outcome='detected'
    elif code==1 and re.search('^FAILED',log,re.M):
        outcome='suite error'
    else:
        outcome='inconclusive'
    name,func,lineno,col,old,new,_=e
    if new.startswith('(not ('):description='negate comparison'
    elif old in ['True','False']:description='toggle boolean'
    elif re.match('^([0-9.]|0[xX])',old) and old.replace('.','').isdigit():description='increment number'
    else:
        try:node=ast.parse(old,mode='eval').body
        except SyntaxError:node=None
        if isinstance(node,ast.BinOp):description='change '+type(node.op).__name__
        elif isinstance(node,ast.Call):description='replace '+node.func.attr
        elif isinstance(node,ast.Constant):description='increment number'
        else:description='replace expression'
    rows.append([i,name,func,lineno,col,description,outcome,code,count,seconds])
print('baseline',base)
print(Counter(x[6] for x in rows))
with Path('campaign.csv').open('w',newline='') as fp:
    w=csv.writer(fp)
    w.writerow(['id','module','function','line','byte_offset','change','outcome','exit','tests','seconds'])
    w.writerows(rows)
for name in sorted(set(x[1] for x in rows)):
    print(name,Counter(x[6] for x in rows if x[1]==name))
