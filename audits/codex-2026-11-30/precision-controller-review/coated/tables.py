from collections import Counter
import json
from common import *
from score import compute
s=compute();row=s['rows']
for label,query in [('all flagged',lambda x:not x['baseline']),('ordinary flagged',lambda x:not x['baseline'] and not x['graded']),('submitted research',lambda x:x['route']=='submitted_p2_p3' and not x['graded']),('supplement',lambda x:x['graded']),('baseline',lambda x:x['baseline'])]:
    take=[x for x in row if query(x)]
    print(label,len(take),Counter((x['target'],x['status'],x.get('classification','')) for x in take));
    pubs=[x for x in take if 'error' in x];
    if pubs:
        best=max(pubs,key=lambda x:max(x['error'].values())/x['target']);print('worst normalized',best['run'],max(best['error'].values())/best['target'])
print('others',[(x['run'],x['route'],x['status'],(x.get('refusal') or '')[:70]) for x in row if x['route']!='submitted_p2_p3' and not x['baseline']]);
print('cost pairs')
for x in row:
 if x['baseline']:
    for y in row:
        if y['run']==x['run'].removesuffix('-stock')+'-p3-1':print(x['run'],x['status'],round(x['process_wall_s'],2),round(x['peak_mib'],1),y['status'],round(y['process_wall_s'],2),round(y['peak_mib'],1));
