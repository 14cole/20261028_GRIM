import os,sys,random
sys.path.insert(0,os.environ['G'])
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from ghost_backend.execution import frequency_sweep as fs
from test_width import rec
data=[dict(rec(1,1,.408),paired_memory_gib=.409),dict(rec(2,1,.56),paired_memory_gib=.562)]
fs._fund_copy_slack(data,2,2.)
fs._fund_dense_partners(data,2,2.)
assert data[0]['memory_gib']==.408+.25
rng=random.Random(6087)
for k in range(3000):
    width=rng.randint(2,8)
    count=rng.randint(width,width*3)
    rows=[rec(i,1,.25+rng.random()) for i in range(count)]
    for j in rows:
        if rng.random()<.8:j['paired_memory_gib']=j['memory_gib']+rng.random()*.3
    avail=sum(sorted((j['memory_gib'] for j in rows),reverse=True)[:width])+rng.random()*2.
    fs._fund_copy_slack(rows,width,avail)
    future=rows[-width:]
    old=[j['memory_gib'] for j in future]
    fs._fund_dense_partners(future,width,avail)
    assert all(j['memory_gib']>=p for j,p in zip(future,old))
    assert sum(j['memory_gib'] for j in future)<=avail+1e-12
print('One direct regression and 3000 randomized reservation scenarios passed')
