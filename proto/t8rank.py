from t8 import *
ranking=json.load(open('cases/t8rank.json'))
p=[t.Parameter(i,k,w,'%','Uniform','',1.) for i,(k,w) in enumerate([('sheet_resistance',20),('thickness',17)])]
correct=np.argmax([y for x,y in ranking])
a=[]
for seed in range(17200,17264):
 x,y=np.concatenate(list(t.sampled_deviations(p,65536,seed,4096))).T
 f=[]
 for rs,expected in ranking:
  g=1/(rs*(1+.2*x))-1j/np.tan(np.pi/2*(1+.17*y))
  f.append(np.cumsum(abs((1-g)/(1+g))<=.1)[2**np.arange(6,17)-1])
 a.append(np.sum(np.array(f)>=f[correct],axis=0)==1)
print('unique correct winner among 64 scrambles',2**np.arange(6,17),np.sum(a,0))
