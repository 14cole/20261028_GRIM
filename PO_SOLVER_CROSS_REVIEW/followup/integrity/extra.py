from experiments import *
for k in ['four','rocket']:
 run(k,'raw',['diagonal'])
 run(k,'new',['diagonal'])
 run(k,'planar',['original','diagonal'])
