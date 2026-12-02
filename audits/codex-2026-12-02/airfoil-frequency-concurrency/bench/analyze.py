import json,sys,statistics
from pathlib import Path
import numpy as np
def amplitude(d):
    if 'rcs_complex' in d.files:
        assert str(d['storage_domain'])=='raw_field' and bool(d['raw_complex_amplitude_preserved'])
        return d['rcs_complex']
    return d['rcs_amp_real']+1j*d['rcs_amp_imag']
def data(root):
    info=json.loads((root/'inputs.json').read_text())
    resource=[(t,{int(k):v for k,v in procs.items()}) for t,procs in map(json.loads,(root/'resources.jsonl').read_text().splitlines())]
    events=list(map(json.loads,(root/'events.jsonl').read_text().splitlines()))
    summary=json.loads((root/'summary.json').read_text()) if (root/'summary.json').is_file() else {}
    begins={};intervals=[];changes=[];publish=[]
    for e in events:
        f=e.get('frequency');kind=e['event']
        if kind=='worker_start': begins[f]=e
        if kind in ('worker_end','worker_error'):
            a=begins[f]
            intervals.append(dict(frequency=f,pid=e['pid'],start=round(a['monotonic']-info['start'],3),end=round(e['monotonic']-info['start'],3),cpus=a['cpus'],reserve_gib=a['ram_gib'],outcome=kind))
            changes.extend([(a['monotonic'],1),(e['monotonic'],-1)])
        if kind=='frequency_published': publish.append(f)
    n=0;peak=0;duration={};previous=info['start']
    for t,d in sorted(changes):
        duration[n]=duration.get(n,0)+t-previous;n+=d;peak=max(peak,n);previous=t
    if 'elapsed_s' in summary:
        duration[0]=duration.get(0,0)+info['start']+summary['elapsed_s']-previous
    child_pids={e['pid'] for e in events if e['event']=='worker_start'}
    busy=[]
    for (t0,d0),(t1,d1) in zip(resource,resource[1:]):
        busy.append(sum(pid in d0 and pid in d1 and d1[pid][1]-d0[pid][1]>=.05 for pid in child_pids))
    max_rss=max(sum(a[0] for a in d.values())/1024**3 for _,d in resource)
    cpu_by_pid={pid:max(d[pid][1] for _,d in resource if pid in d) for pid in {pid for _,d in resource for pid in d}}
    from hashlib import sha256
    result=dict(seconds=summary.get('elapsed_s'),tree_rss_gib=round(max_rss,4),cpu_seconds=sum(cpu_by_pid.values()),max_actual_workers=peak,busy_worker_counts={i:busy.count(i) for i in set(busy)},worker_seconds={i:round(v,3) for i,v in duration.items()},intervals=sorted(intervals,key=lambda v:v['start']),execution=summary.get('execution'),published=publish,geometry_sha256=sha256((root/'airfoil.geo').read_bytes()).hexdigest(),status=summary.get('status'),plans=[e for e in events if e['event']=='plan'])
    if (root/'result.grim').exists():
        with np.load(root/'result.grim',allow_pickle=False) as data_file:
            result['field_keys']=list(data_file)
            result['shape']=list(amplitude(data_file).shape)
            result['polarizations']=data_file['polarizations'].tolist()
            result['frequencies']=data_file['frequencies'].tolist()
    diag=[]
    if (root/'result.grim').is_file():
        with np.load(root/'result.grim',allow_pickle=False) as d:
            rows=json.loads(str(d['solver_metadata_json']))['metadata'].get('frequency_metadata',[])
            diag.extend((r['frequency_ghz'],r['metadata']) for r in rows)
    if not diag:
        for f in root.glob('Run_Recovery/*/completed/*.grim'):
            with np.load(f,allow_pickle=False) as d:
                diag.append((float(d['frequencies'][0]),json.loads(str(d['solver_metadata_json']))['metadata']))
    per_freq=[]
    for freq,m in diag:
        prof=m.get('runtime_profile',{})
        per_freq.append(dict(frequency=freq, panel_count=m['panel_count'],linear_backend=m['linear_backend'],p=m.get('polynomial_degree'),certified=m.get('mesh_convergence_certified'),reserved_gib=m.get('execution_memory_reservation_gib'),solver_tree_peak_gib=prof['sampled_peak_process_tree_rss_bytes']/1024**3 if prof.get('sampled_peak_process_tree_rss_bytes') else None, wall=prof.get('wall_seconds'),kernel_eval=sorted({r.get('evaluation_backend') for r in m.get('experimental_cpu',{}).get('kernel_tables',[]) if r.get('used')})))
    result['frequency_diagnostics']=sorted(per_freq,key=lambda x:x['frequency'])
    return result

def compare(a,b):
    with np.load(a/'result.grim') as p,np.load(b/'result.grim') as q:
        for key in ('polarizations','azimuths','elevations','frequencies'):
            assert np.array_equal(p[key],q[key]),key
        x=amplitude(p);y=amplitude(q)
        assert x.shape==y.shape and np.isfinite(x).all() and np.isfinite(y).all()
        err=np.max(np.abs(x-y),axis=(0,1))/np.maximum(np.max(np.abs(x),axis=(0,1)),1e-300)
        return {'relative_error_to_per_frequency_polarization_peak':err.tolist(),'max_relative_error':float(np.max(err)),'identical':bool(np.array_equal(x,y)),'compared_complex_values':int(x.size),'frequencies_ghz':p['frequencies'].tolist(),'polarizations':p['polarizations'].tolist(),'angular_axis_0_start_stop':[float(p['azimuths'][0]),float(p['azimuths'][-1])]}
if __name__=='__main__':
    args=list(map(Path,sys.argv[1:]))
    for p in args:
        analysis=data(p)
        (p/'analysis.json').write_text(json.dumps(analysis,indent=2))
        print(p,{k:v for k,v in analysis.items() if k in ('seconds','tree_rss_gib','cpu_seconds','max_actual_workers','worker_seconds','busy_worker_counts','published','shape')})
    if len(args)>1:
        d=compare(*args[:2])
        print('comparison',d)
        (args[1]/'comparison.json').write_text(json.dumps(d,indent=2))
