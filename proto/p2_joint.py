"""Normal incidence on PEC. Use the independent refenv. No application imports.
Read arrays of shared-scale cases in the format of cases/t2_joint.json.
Report 'unresolved' unless every requested frequency gets a certificate.
"""
from pathlib import Path
import argparse,json,sys,time,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ref'))
from t2_joint import certify_joint
from t2_cert import short

def certificate(j,cap=500,eps='0.04'):
    if (j.get('independent') or j.get('deg',0)!=0 or j.get('angle',0)!=0
        or j.get('backing','pec')!='pec' or not j['layers'] or not j['GHz']
        or len(j['tol'])!=3 or not any(j['tol'])
        or any(not 0<=x<1 for x in j['tol'])
        or any(f<=0 or not math.isfinite(f) for f in j['GHz'])
        or j.get('R') is not None and (j['R']<=0 or not math.isfinite(j['R']))
        or any(len(row)!=4 or not all(map(math.isfinite,row)) or min(row[:3])<=0 or row[3]<0 for row in j['layers'])):
        return None
    if short(j) is not None:return [0.,0.,0]
    intervals=[]
    for f in j['GHz']:
        single=dict(j,GHz=[f])
        # Transfer matrices work well with the high-contrast pairs. Switch
        # representation first for ordinary and well matched lossy layers.
        first=all(l>.0001 for d,e,m,l in j['layers'])
        for method in (first,not first):
            v=certify_joint(single,eps=eps,cap=cap,travelling=method)
            if v:break
        if not v:return None
        intervals.append(v)
    return [max(s[0] for s in intervals),min(0.,max(s[1] for s in intervals)),sum(s[2] for s in intervals)]
if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('files',nargs='*',default=['cases/t2_joint.json'])
    args.add_argument('--threshold',type=float,default=-10.)
    args.add_argument('--cap',type=int,default=500)
    a=args.parse_args()
    for path in a.files:
        for case in json.loads(Path(path).read_text()):
            t0=time.process_time()
            proof=certificate(case,a.cap)
            verdict='unresolved'
            if proof:
                if proof[0]>a.threshold:verdict='fail'
                if proof[1]<=a.threshold:verdict='pass'
                assert proof[0]<=proof[1] and proof[1]-proof[0]<.040001
                if 'lower' in case:assert proof[0]<=case['upper'] and proof[1]>=case['lower']
            print(case['name'],verdict,proof,round(time.process_time()-t0,4),flush=True)
