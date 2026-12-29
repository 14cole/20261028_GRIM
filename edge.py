from compare import *
for n in range(153,161):
    r=run('narrow'+str(n),geo(strip,-n),compute_condition_number=True)
    if r:
        x=field(r,'VV')
        y=ref('thin',1,'m')
        print(n,r['metadata']['panel_count'],x[0],max(abs(x-y))/max(abs(y)),max(abs(x/y-1)),r['metadata'].get('warnings'))
