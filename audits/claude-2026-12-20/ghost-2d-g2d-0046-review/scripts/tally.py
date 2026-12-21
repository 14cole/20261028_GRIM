import json,sys,collections
g=collections.defaultdict(list)
for l in open(sys.argv[1]):
    d=json.loads(l)
    if 'timeout' in d: g[('TIMEOUT',d['timeout'])].append(d); continue
    g[(d['pin'],d['pipe'],d['mode'],d['close'],d.get('hold',0))].append(d)
print('pin pipe mode close hold | runs stalled outcomes digests units recv(min-max) close_max late_max term kids cb')
for k,v in sorted(g.items(),key=str):
    if k[0]=='TIMEOUT': print(k,len(v)); continue
    oc=collections.Counter(d['outcome'] for d in v)
    print(*k,'|',len(v),sum(d['stalled'] for d in v),dict(oc),sorted({d.get('digest') for d in v if d.get('digest')}),
          sorted({d['units'] for d in v}),min(d['received'] for d in v),max(d['received'] for d in v),
          max(d['close_seconds'] or 0 for d in v),max(d['late'] for d in v),sum(d['terminated'] for d in v),
          max(d['children_left'] for d in v),(min(d['callbacks'] for d in v),max(d['callbacks'] for d in v)),
          'rescued',max(d['rescued'] for d in v), 'lost',sorted({str(d.get('lost')) for d in v}), 'last', sorted({str(d.get('last')) for d in v})[:3])
