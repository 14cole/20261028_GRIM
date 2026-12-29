from compare import *
for pre in ['m','b','auto','fixed','against_fem_']:
    records=[]
    for name in models:
        if name=='touch': continue
        r=read(pre+name)['result']
        for j,p in enumerate(('HH','VV')):
            a=field(r,p)
            b=ref(name,j,'b' if pre in ('b','fixed') else 'm')
            i=abs(a-b).argmax()
            records.append((abs(a[i]-b[i])/abs(b).max(),abs(a[i]/b[i]-1),name,p,i,a[i],b[i],20*np.log10(abs(a[i]/b[i]))))
    print(pre,'largest peak normalized with local at same angle',*max(records))
for tag in ['probe_short_1_point_0.005_123','probe_film_1_point_0.01_123']:
    r=read(tag)
    print(tag,r['warnings'],[(v.get('compressed') or {}).get('operator') for v in r['result']['metadata']['compressed_factors']])
    for pol in ['HH','VV']:
        a=field(r['result'],pol)
        b=field(read(tag.replace('_0.005_','_0_').replace('_0.01_','_0_'))['result'],pol)
        i=abs(a-b).argmax()
        print(pol,i,a[i],b[i],abs(a[i]-b[i])/abs(b).max(),abs(a[i]/b[i]-1),20*np.log10(abs(a[i]/b[i])))
z=[]
for tag in Path('raw').glob('auto*.json.gz'):
    d=read(tag.name.split('.')[0])
    if 'result' not in d: continue
    m=d['result']['metadata']
    z.append((m['cpu_factorization_requested'],m['polynomial_degree'],m['mesh_strategy_used'],m['panel_count']))
print(sorted(z))
for x in ['before','after']:
    v=read('windowsaveasextra'+x)['samples']
    a=np.array([complex(t['rcs_amp_real'],t['rcs_amp_imag']) for t in v if t['polarization']=='VV'])
    if x=='before': old=a
print('window',abs((old-a)/a),abs(old-a)/abs(a).max())
