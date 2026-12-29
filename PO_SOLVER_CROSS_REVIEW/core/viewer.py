import csv,json,pathlib
def read(filename):
 with open(filename+'.csv') as f:
  return list(csv.DictReader(f))
data={}
for r in read('absolute')+read('contrasts'):
 paired='B' in r
 tag=r['A']+' → '+r['B'] if paired else r['model']
 title=tag+'  ·  '+r['GHz']+' GHz'
 key=(title,r['el'],r['pol'],int(r['az']))
 if key not in data:
  data[key]=[int(r['stable']),int(r['ref_n']),round(float(r['ref_B_minus_A' if paired else 'ref_dBsm']),6),round(float(r['refinement_change']),6) if not paired else round(max(float(r[p]) for p in ('A_residual','B_residual','change_residual')),6),round(float(r['ref_A_depth' if paired else 'below_ref_peak']),6),round(float(r['ref_B_depth']),6) if paired else None,None,None]
 data[key][6 if r['mode']=='all' else 7]=round(float(r['test_B_minus_A' if paired else 'test_dBsm']),6)
items=[list(k)+v for k,v in data.items()]
assert all(x[-2] is not None for x in items)
html=pathlib.Path('page.html').read_text().replace('RECORDS_HERE',json.dumps(items,separators=(',',':')))
pathlib.Path('PO_looks.html').write_text(html)
