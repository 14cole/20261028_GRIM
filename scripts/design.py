from pathlib import Path
s=Path('src/version.py').read_text()
def sub(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
sub('peak=resource.getrusage','peakrss=resource.getrusage')
sub("rss=peak,sha","rss=peakrss,sha")
sub("basis_order=3","basis_order=int(os.getenv('DEG','3'))")
sub("solver(case,[1.0]","solver(case,[float(os.getenv('FREQ','1'))]")
sub("start=time.perf_counter()", """from policy import install
    counts=install(hm,os.environ.get('RULE','base'))
    start=time.perf_counter()""")
sub('out=dict(target=target',"""out=dict(ops=[{k:o['compressed'].get(k) for k in ('max_rank','retained_bytes','geometry_coefficients','tolerance')} for o in m.get('compressed_factors',[])],counts=counts,target=target""")
sub("if tag.endswith('base'):np.save(ref/'first',x)","")
sub("calls=[];probes", "blocks=[];peaks=[];calls=[];probes")
sub("if audit:\n            buffers", """if audit==2 and not dense and len(blocks)<=channel:
            blocks.append((factor.a.far+factor.a.near+factor.a.dense_far,factor.a.order.copy()))
        if audit:
            buffers""")
sub("if not dense:\n                    col", """if audit==2 and not dense:
                    j=int(np.argmax(ph))
                    if len(peaks)<=chan or peaks[chan][0]<ph[j]:
                        row=int(np.argmax(abs(r[:,j])))
                        z=y[:,j].copy()
                        if len(peaks)<=chan:peaks.append(None)
                        peaks[chan]=[float(ph[j]),row,z,float(abs(r[row,j]))]
                if not dense:
                    col""")
sub('target={}',"""if peaks:
        for chan,(p,row,z,err) in enumerate(peaks):
            A=np.load(ref/f'a{chan}.npy',mmap_mode='r')
            bl,order=blocks[chan]
            ri=np.where(order==row)[0][0]
            for block in bl:
                if not block.start<=ri<block.stop:continue
                cols=order[block.columns]
                v=A[row,cols];w=block.values(np.array([ri-block.start]))[0]
                print('contrib',chan,p,row,block.row,block.stop-block.start,len(cols),block.kind,block.rank,'fraction',float(abs((v-w)@z[cols])/err),'entry',float(np.max(abs(v-w))),flush=True)
    target={}""")
sub('with tagpath.open','print(out["counts"],out["ops"],flush=True)\n    with tagpath.open')
sub('threads,width,trigger,audit,seed=map',"""shape=os.getenv("SHAPE","skew")
    if shape in ('circle','grain','oval','petal','lossy'):
        from sample import shape as build
        case=build(int(os.getenv('NODES')),int(os.getenv('CORE')),shape)
    elif shape=='wing':
        from run import load_geometry_snapshot
        case=load_geometry_snapshot(os.environ['WING'])
    else:
        assert shape in ('skew','mag','rotate')
        if shape=='mag':case['dielectrics'][0]=['1','4.1','-0.32','1.5','-0.02']
        for seg in case['segments']:
            seg['properties'][1]=os.getenv('PANELS','120')
            if shape=='rotate':
                for pair in seg['point_pairs']:
                    for j in ('1','2'):
                        x,y=pair['x'+j],pair['y'+j]
                        pair['x'+j]=.8*x-.6*y
                        pair['y'+j]=.6*x+.8*y
    threads,width,trigger,audit,seed=map""")
sub("geometry_units='meters'","geometry_units='inches' if shape=='wing' else 'meters'")
sub("if worst:", "if worst and audit==2:")
sub("os.environ['GHOST_HMATRIX_EXPERIMENT']='weighted'","os.environ['GHOST_HMATRIX_EXPERIMENT']=os.getenv('FIT','weighted')")
sub("if dense:np.save(ref/'reference',x)", """if dense:np.save(ref/'reference',x)
    if shape=='circle':
        from series import backscatter,error
        counts['analytic']=error(x,int(os.getenv('CORE')),float(os.getenv('FREQ','1')))
        refseries=backscatter(int(os.getenv('CORE')),float(os.getenv('FREQ','1')),48)
        counts['series']=[[float(v.real),float(v.imag)] for v in refseries]
        counts['amplitude']=[[float(v.real),float(v.imag)] for v in x[0]]
        counts['variation']=np.max(abs(x-x[0]),axis=0).tolist()""")
sub("out=dict(ops=", """out=dict(stages=m.get('runtime_profile',{}).get('stage_seconds'),freq=float(os.getenv('FREQ','1')),shape=shape,degree=settings['basis_order'],arm=os.getenv('RULE'),ops=""")
Path("src/probe.py").write_text(s)
