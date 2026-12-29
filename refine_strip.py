from compare import *
for mm in (.4995,.5005,.499,.501,.498,.502):
    d=mm*.001
    r=run(f'survey{mm}',geo(strip,-156,surf={5:f'thin_dielectric {d} 3'}),survey)
    if r:
        a=field(r,'VV')
        b=ref('thin',1,'m')*mm/.5
        m=r['metadata']
        print(mm,m['panel_count'],m['condition_est_max'],a[0],abs(a-b).max()/abs(b).max(),max(abs(a/b-1)),m['warnings'])
