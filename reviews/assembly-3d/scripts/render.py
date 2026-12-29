"""Assemble the offline report from the numeric exports and human interpretation."""
from pathlib import Path
import csv,json,base64
p=Path(__file__).resolve().parents[1]
rs=p/'results'
def rows(f):return list(csv.DictReader((rs/f).open()))
common=rows('common.csv')
table=rows('table.csv')
def find(key,gate=20):
 return next(r for r in table if r['values']==key and int(r['window_below_peak_dB'])==gate)
def n(r,k):return f'{int(r[k]):,}'
def tag(t,inner):return '<'+t+'>'+inner+'</'+t+'>'
def grid(head,rows):
 return '<div class=scroll><table>'+tag('tr',''.join(tag('th',h) for h in head))+''.join(tag('tr',''.join(tag('td',str(h)) for h in row)) for row in rows)+'</table></div>'
def ts(key,g=20):
 r=find(key,g)
 return [n(r,x) for x in ['n','supported_pass','supported_miss','uncertain','raw_misses']]+['%.2f'%float(r['max_abs_db'])]
mainrows=[('Primary · individual panels','main single'),('Primary · separate wing pair','main pair'),('Primary · plain-body openings','main transfer'),('Primary · both openings matched','main matched'),('Slender · individual panels','thin single'),('Slender · separate wing pair','thin pair'),('750 MHz · plain-body openings','upper transfer'),('750 MHz · both openings matched','upper matched'),('1,500 MHz · plain-body openings','high transfer'),('1,500 MHz · both openings matched','high matched')]
def overall(gate):
 return grid(['Assembly inputs','Samples','Pass','Miss','Unresolved','Raw >3 dB','Raw max |dB|'],[[a,*ts(k,gate)] for a,k in mainrows])
def shapes(f):
 ret=[]
 for shape in ['straight','swept','delta','wing']:
  row=[{'straight':'Straight','delta':'Delta','swept':'Swept','wing':'Wings + swept tail'}[shape]]
  for fr in (150,300,450):
   a=ts(f'{f} single {shape} none flat {fr}')
   row.append(a[2]+' / '+a[3]+' / '+a[0])
  ret.append(row)
 return grid(['Planform','150 MHz','300 MHz','450 MHz'],ret)
def installed(gate=20):
 ret=[]
 for r in common:
  if r['inlet']!=r['exhaust'] or int(r['gate'])!=gate:continue
  met=dict(single='All panels separate',transfer='Plain body',matched='Both matched',side='Side matched',aft='Aft matched')[r['method']]
  ret.append([r['band']+' · '+met,*[n(r,k) for k in ('looks','pass','miss','unresolved','raw_over3')],'%.3f'%float(r['max_abs_db'])])
 return grid(['MHz · correction source','Samples','Pass','Miss','Unresolved','Raw >3 dB','Raw max |dB|'],ret)
def opening():
 ret=[]
 for r in common:
  if r['inlet']==r['exhaust'] or int(r['gate'])!=20 or r['method']!='transfer':continue
  t=r['inlet'] if r['exhaust']=='both' else r['exhaust']+' aft'
  ret.append([r['band']+' · '+t,*[n(r,k) for k in ('looks','pass','miss','unresolved','raw_over3')],'%.3f'%float(r['max_abs_db'])])
 return grid(['MHz · choice','Samples','Pass','Miss','Unresolved','Raw >3 dB','Raw max |dB|'],ret)
def fig():
 return '<img alt="Four planforms and side opening locations at the same scale" src="data:image/svg+xml;base64,'+base64.b64encode((p/'checks/planforms.svg').read_bytes()).decode()+'">'
def sample(m):return m.split()
ps=[['Winged failure',sample('main single wing none flat 300 30 VV')],['Exhaust pass',sample('main transfer swept none taper 150 15 HH')],['Thin delta',sample('thin single delta none flat 300 15 VH')],['750 MHz',sample('main transfer wing near straight 750 0 HH')],['1,500 MHz',sample('main transfer wing near straight 1500 0 HH')]]
def go():
 page=(p/'scripts/page.txt').read_text()
 text=(p/'scripts/interpretation.txt').read_text()
 for k,v in dict(TALL=overall(999),TMAIN=overall(20),TCOMMON=installed(),TSECOND=installed(999),TGEOM=fig(),TPLAN=shapes('main'),TTHIN=shapes('thin'),TOPEN=opening()).items():text=text.replace('@@'+k+'@@',v)
 intro,body=text.split('[CUT]')
 page=page.replace('INTRO',intro).replace('BODY',body).replace('PRESETS',json.dumps(ps))
 page=page.replace('KEYDATA',(rs/'keys.json').read_text()).replace('RAWDATA',(rs/'plot.b64').read_text())
 (p/'GRIM-3D-Validation.html').write_text(page)
if __name__=='__main__':go()
