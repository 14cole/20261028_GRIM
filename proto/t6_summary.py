"""Summarize the saved comparison. No solver calls."""
from t6_compare import D
from pathlib import Path
import numpy as np,json
rows=json.loads(Path('out/t6_comparison.json').read_text())
group=lambda a,b:np.array([r['err'] for r in rows if a<=r['sample']<a+12 and r['rule']==b])
labels=[r['rule'] for r in rows[:6]]
for i,r in enumerate(D['samples'][:12]):
    db=np.array([D['samples'][j+i]['db'] for j in (0,12,24)])
    print('geometry',i,r['kind'],r['p'],r['contrast'],'fractions',*(round(D['samples'][i+j]['fraction'],4) for j in (0,12,24)),
          'max dB variation, N & seed',*(round(np.max(abs(a-db[0])),4) for a in db[2:0:-1]))
for label in labels:
    x,y,h=[group(i,label) for i in (0,12,24)]
    z=np.stack([x,y,h])
    mask=(np.max(abs(z),axis=(0,2))<=3)
    fail=(np.min(np.max(abs(z),axis=2),axis=0)>3)
    print(label,'all rows within 3dB in three tests',np.where(mask)[0], 'all runs have a miss',np.where(fail)[0],
          'fine error',np.round(np.max(abs(h),axis=1),2),'fine missed freq/cases',np.count_nonzero(abs(h)>3))
    for item in rows:
        if item['rule']!=label or item['sample']<24 or item['warning']:continue
        i=item['sample']-24
        j=np.argmax(abs(h[i]))
        if abs(h[i,j])<=3:continue
        print('no advisory',label,i,D['f'][j],np.round(z[:,i,j],3),item['db'][j],D['samples'][24+i]['db'][j])
table=['Rule | sphere | flake | fiber | fine rows >3 dB | no advisory, >3 dB','---|---|---|---|---:|---:']
for label in labels:
    z=np.stack([group(i,label) for i in (0,12,24)])
    marks=['✓' if np.max(abs(e))<=3 else '×' if np.min(np.max(abs(e),axis=1))>3 else '?' for e in z.transpose(1,0,2)]
    peaks=np.max(abs(z[2]),axis=1)
    lines=[' '.join(marks[j]+f'{peaks[j]:.1f}' for j in range(i,i+4)) for i in (0,4,8)]
    no=sum(np.count_nonzero(abs(np.array(item['err']))>3) for item in rows if item['rule']==label and item['sample']>=24 and not item['warning'])
    table.append(' | '.join([label]+lines+[str(np.count_nonzero(abs(z[2])>3)),str(no)]))
print(*table,sep='\n')
Path('out/t6_table.md').write_text('\n'.join(table)+'\n')
