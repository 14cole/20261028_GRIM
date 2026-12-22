import json,statistics as st,collections,re,glob
R=[json.loads(l) for l in open('e2e/rows.jsonl')];D=collections.defaultdict(dict)
print(len(R),{r['backend'] for r in R})
for r in R:D[(r['engine'],r['key'])][r['rep']]=r
for a,b in(('stock','stockx'),('shared','sharedx')):
  for g in'468':
    k=f'airfoil:{g}:automatic:7';A,B=D[a,k],D[b,k]
    f=lambda q:[q(B[i])/q(A[i]) for i in(1,2,3)]
    c=lambda r:r['stages']['condition_estimation']
    same=len({r['fields'] for r in[*A.values(),*B.values()]})==1,len({r['cond'] for r in[*A.values(),*B.values()]})==1
    out=lambda q:'%.3f [%.3f-%.3f]'%(st.median(f(q)),min(f(q)),max(f(q)))
    m=lambda D,q:st.median(q(r) for r in D.values())
    print(a,g,A[1]['n'],'solve %.1f>%.1f'%(m(A,lambda r:r['solve']),m(B,lambda r:r['solve'])),out(lambda r:r['solve']),'cond %.2f>%.2f'%(m(A,c),m(B,c)),out(c),'peak %.0f'%m(A,lambda r:r['peak']),out(lambda r:r['peak']),'MiB',A[1]['MiB'],B[1]['MiB'],'same',same)
    print('   solve pairs',[(round(A[i]['solve'],1),round(B[i]['solve'],1)) for i in(1,2,3)],'cond',[(round(c(A[i]),2),round(c(B[i]),2)) for i in(1,2,3)])
for g in'468':
  k=f'airfoil:{g}:automatic:7';print(g,'shared/stock cond',[round(D['shared',k][i]['stages']['condition_estimation']/D['stock',k][i]['stages']['condition_estimation'],3) for i in(1,2,3)],'solve',[round(D['shared',k][i]['solve']/D['stock',k][i]['solve'],3) for i in(1,2,3)],
   'overlay',[round(D['sharedx',k][i]['stages']['condition_estimation']/D['stock',k][i]['stages']['condition_estimation'],3) for i in(1,2,3)])
for f in sorted(glob.glob('rep-*.txt')):
  t=open(f).read();print(f,'cases',len(re.findall(r'^\w+x ',t,re.M)),'F',t.count('identical False'),t.count('FAIL'))
  h=None
  for l in t.splitlines():
    if not l.startswith(' '):h=l.split()
    else:
      x=l.split();print('  ',h[1],h[2],h[4],h[5],x[1],x[2],x[4],x[6],x[8],x[10])
