"""Do not start until the other experiments finish. Two trials per arm and case."""
from campaign import arms
from meter import trial
arms['shared']='shared'
for i,k in enumerate(['prism','insert','gap','magnet']):
    for r in range(2):
        for a in (['shared','parent'] if (r+i)%2 else ['parent','shared']):
            trial('single',k,a,r)
