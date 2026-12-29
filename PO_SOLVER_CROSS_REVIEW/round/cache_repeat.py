"""Benchmark warm reuse against uncached magnetic-fin calls with alternating order."""
import cache as c
import csv,numpy as np,time,tempfile
if __name__=='__main__':
 with tempfile.TemporaryDirectory(dir='.') as d,open('cache_repeat.csv','w') as w:
  writer=csv.writer(w)
  writer.writerow(['case','wall_s','cpu_s','dispatch_wall_s','max_difference_m'])
  c.record=True
  a,t=c.run(d,'seed','dielectric')
  entry=c.store.copy()
  c.record=False
  ref=None
  for i,label in enumerate(['miss','hit','hit','miss','hit','miss']):
   c.store.clear()
   if label=='hit':c.store.update(entry)
   cpu=time.process_time()
   x,t=c.run(d,'variant'+str(i),'magnetic')
   cpu=time.process_time()-cpu
   if ref is None:ref=x
   assert c.rows[-1][0]==('cached' if label=='hit' else 'real')
   print(label,'max error',abs(ref-x).max(),'CPU',cpu)
   writer.writerow([label,t,cpu,c.rows[-1][1],abs(ref-x).max()])
   w.flush()
