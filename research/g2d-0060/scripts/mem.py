# resident memory by solver stage for one run
import sys,os,threading,time,collections,run
from ghost_backend.execution import metrics as M
from ghost_backend.compressed import hmatrix as H
name,s,fs=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]);th=int(sys.argv[4]) if len(sys.argv)>4 else 4
rss=lambda:int(open('/proc/self/statm').read().split()[1])*4096/2**20
peak=collections.OrderedDict();stop=False
def label():
    f=sys._current_frames().get(threading.main_thread().ident);out='?'
    names=[]
    while f:
        n=f.f_code.co_name
        if 'ghost_backend' in f.f_code.co_filename and n in('build','_sample','_validate','_norms','_verify_blocks','fill','_assemble','_assemble_lists','_fit_scales','_build','_condition','inverse','independent_basis','compress','_index','load','__init__','couple','store_near','fit'):names.append(n)
        f=f.f_back
    return '/'.join(names[:2][::-1])
def watch():
    while not stop:
        k=label();peak[k]=max(peak.get(k,0),rss());time.sleep(.02)
t=threading.Thread(target=watch,daemon=True);t.start()
F,m,w=run.call(name,s,'compressed',th,fs);stop=True
print(os.path.basename(os.environ['GHOST_ROOT']),name,m['dense_largest_system'],'%.0f s'%w,'peak',m['runtime_profile']['sampled_peak_process_rss_bytes']>>20,{k:round(v) for k,v in sorted(peak.items(),key=lambda x:-x[1])[:12]})
