from compare import *
for name,fn,q in [('plain',mono,1),('inch',mono,1/.0254),('survey',survey,1),('checked',cert,1),('bistatic',bi,1)]:
    r=run('strip'+name,geo(strip,-156,scale=q),fn,units='meters' if q==1 else 'inches')
    if r:
        a=field(r,'VV')
        b=ref('thin',1,'b' if fn==bi else 'm')
        print(name,'VV',a[0],b[0],abs(a-b).max()/abs(b).max(),max(abs(a/b-1)),r['metadata'].get('warnings'))
