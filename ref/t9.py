import json,random
rng=random.Random(41176)
actions=['edit','restore','replace','touch','angle','switch','exportname','run','backing','step']
s=[0,0,0,0]
last=s.copy()
out=[]
for i in range(2304):
 a=rng.choices(actions,[20,14,12,8,10,10,8,1,8,10])[0]
 if a=='run':last=s.copy()
 if a=='restore':s=last.copy()
 for j,x in enumerate(('edit','replace','backing','step')):
  if a==x:s[j]=1-s[j]
 out.append([a,*s,s!=last])
json.dump(out,open('cases/t9.json','w'))
