"""t25.py TREE SECONDS: how often the outline goes out to the fins' tips: fin cans of 2, 3 or 4 shells, each one solid with its fin(s), at random turns; body of one solid and nose + tube"""
src=open(__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/t21.py').read().split('for cover,cnt in')[0]; exec(src.replace('want=sys.argv[2:]','want=[]'))
secs=float(sys.argv[2]); one2=[('body',rev(one,24,3,None),one)]; S2=[('body',rev(front,24,3),front),('body',rev(back,30,5,None),back)]
for thick in (.002,.004,.006):
    for cover,cnt in ((86,4),(70,4),(115,3)):
        for b,what in ((one2,'one solid  '),(S2,'nose + tube')):
            t0=time.time(); bad=n=ref=0; rng=np.random.default_rng(5)
            while time.time()-t0<secs and n<20:
                a0=rng.uniform(0,360); T=np.concatenate([p[1] for p in b]+[footed(R,.004,.05,.3,cover,a0+360*i/cnt,.12,24,thick) for i in range(cnt)]); n+=1
                try: q=rb.find_round_body(MeshShape(np.asarray(T,np.float32).astype(float)).triangles)
                except Exception: ref+=1; continue
                bad+= q.outline[:,0].max()>.15
            print(f'{TREE} {cnt} shells of {cover} deg, fins {1e3*thick:g} mm thick, {what}: outline out to the fin tips in {bad} of {n}, refused {ref}',flush=True)
