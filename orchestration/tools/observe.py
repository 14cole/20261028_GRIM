"""Optional cloud snapshot check. Uses only GET through an existing gh login."""
import argparse,json,re,subprocess,sys
import board as b
from pathlib import Path

REPO='14cole/20261028_GRIM'
def get(path):
    return json.loads(subprocess.check_output(['gh','api','--method','GET','repos/'+REPO+'/'+path],timeout=45))

def inspect(root,update=False):
    base=root/'orchestration'
    old=b.read(base/'snapshot.json')
    prs=b.read(base/'PRs.json')
    main=get('git/ref/heads/main')['object']['sha']
    opened=get('pulls?state=open&per_page=100')
    assert_count=len(opened)
    b.require(assert_count<100,'pagination required, inspect manually')
    changes=[]
    if main!=old['main']:changes.append('main moved')
    if set(prs)!={str(p['number']) for p in opened}:changes.append('PR set changed')
    for p in opened:
        number=str(p['number'])
        if number not in prs:continue
        ref=prs[number]
        if (ref['sha'],ref['base'],ref['head'])!=(p['head']['sha'],p['base']['ref'],p['head']['ref']):
            changes.append('#'+number+' revision changed')
        ref['draft']=bool(p['draft'])
        ref['updated']=p['updated_at']
    ci=get('actions/runs?per_page=100')['workflow_runs']
    for k,p in prs.items():
        heads={}
        for run in ci:
            if run['head_sha']!=p['sha'] or run['event'] not in ('pull_request','push'):continue
            name=run['name']
            if name not in heads and name.startswith('GHOST 2D'):
                heads[name]=[run['id'],name,run['status'],run['conclusion'],run['created_at']]
        oldruns={r[1]:r for r in p['runs']}
        if heads and {x[0] for x in heads.values()}!={x[0] for x in oldruns.values()}:
            changes.append('#'+k+' run set changed, check all head runs')
        if not heads and oldruns:changes.append('#'+k+' CI outside window')
        if not heads:continue
        for name,r in heads.items():
            if name in oldruns and oldruns[name][2:4]!=r[2:4]:print('#'+k,'status change',r[0],r[2],r[3])
        p['runs']=list(heads.values())
    tip=get('git/ref/heads/ghost-2d/orchestration')['object']['sha']
    inbox=get('issues/80')
    print('Coordination tip',tip,'inbox',inbox['comments'],'comments, updated',inbox['updated_at'])
    print('Main',main,'open PRs',assert_count,'CI observations',len(ci))
    if changes:sys.exit('Hold snapshot. '+', '.join(changes))
    if update:
        local=subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip()
        b.require(local==tip,'refresh from the remote tip')
        old['as_of']=b.now()
        (base/'PRs.json').write_text(b.encode(prs),encoding='utf-8',newline='\n')
        (base/'snapshot.json').write_text(b.encode(old),encoding='utf-8',newline='\n')
        print('Pending local files only. Check status, render, inspect, stage and guard before publishing.')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--refresh',action='store_true')
    p.add_argument('--root',type=Path,default=b.ROOT)
    args=p.parse_args()
    inspect(args.root.resolve(),args.refresh)
