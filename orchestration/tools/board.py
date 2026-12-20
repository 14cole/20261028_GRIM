"""Offline coordination ledger. Python 3.10+ standard library. No task executes code."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
AGENTS = ('cloud', 'windows', 'claude')
ID = r'G2D-[0-9]{4}'
SHA = r'[0-9a-f]{40}'
REPO = 'https://github.com/14cole/20261028_GRIM'
LINK = re.escape(REPO)+r'/(?:blob|tree|commit)/'+SHA+r'(?:/[a-zA-Z0-9_./-]+)?'
FIELDS = set('id revision title objective hypothesis owner reviewer priority baseline candidate scope protected experiments acceptance metrics dependencies completion evidence review recommendation created supersedes'.split())
EVENT = set('id revision sequence actor expected at state summary evidence next'.split())
TERMINAL = {'completed','withdrawn','superseded'}
RULES = {
 'queued': {'running','blocked','withdrawn'},
 'running': {'running','paused','blocked','submitted'},
 'paused': {'running','blocked'},
 'blocked': {'running','paused'},
 'submitted': {'review_requested'},
 'review_requested': {'approved','changes_requested'},
 'approved': {'completed'},
 'changes_requested': set()
}

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def stamp(z):
    return dt.datetime.strptime(z,'%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=dt.timezone.utc)

def now():
    return dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

def unique(pairs):
    result={}
    for k,v in pairs:
        require(k not in result,'duplicate JSON field')
        result[k]=v
    return result

def clean(s):
    return (isinstance(s,str) and 0<len(s)<=1500 and s.strip()==s and s.isprintable()
            and not any(c in s for c in '<>|') and not re.search(r'(/home/|/Users/|[A-Za-z]:\\|gh[pousr]_|github_pat_|BEGIN .*PRIVATE KEY)',s))

def read(p):
    require(p.is_file() and not p.is_symlink() and p.stat().st_size<=32768,'unsafe record')
    return json.loads(p.read_text(encoding='utf-8'),object_pairs_hook=unique)

def digest(d):
    return hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()

def encode(d):
    return json.dumps(d,indent=2,ensure_ascii=False)+'\n'

def validate_assignment(a):
    require(type(a)==dict and set(a)==FIELDS,'assignment keys')
    require(all(clean(v) for k,v in a.items() if k not in ('revision','dependencies','supersedes')),'blank or unsafe field')
    require(re.fullmatch(ID,a['id']) and type(a['revision']) is int and 1<=a['revision']<=999,'id or revision')
    require(a['owner'] in AGENTS and a['reviewer'] in (*AGENTS,'none') and a['owner']!=a['reviewer'],'owner or reviewer')
    require(a['priority'] in ('P0','P1','P2','P3'),'priority')
    require(all(re.fullmatch(SHA,a[k]) and a[k]!='0'*40 for k in ('baseline','candidate')),'full SHA required')
    require(type(a['dependencies'])==list and all(re.fullmatch(ID,x) for x in a['dependencies']),'dependency')
    require(a['supersedes'] is None or re.fullmatch('[0-9a-f]{64}',a['supersedes']),'prior revision token')
    stamp(a['created'])

def start(a):
    validate_assignment(a)
    return dict(task=a,state='queued',at=a['created'],token=digest(a),seq=0,log=[],evidence='-')

def transition(rec,e,instant):
    a=rec['task']
    require(type(e)==dict and set(e)==EVENT,'event keys')
    require(all(clean(v) for k,v in e.items() if k not in ('sequence','revision')),'unsafe event')
    require(e['id']==a['id'] and type(e['revision']) is int and e['revision']==a['revision'],'wrong assignment')
    require(type(e['sequence']) is int and 1<=e['sequence']<=999 and e['sequence']==rec['seq']+1 and e['expected']==rec['token'],'conflicting or stale update')
    require(stamp(rec['at'])<=stamp(e['at'])<=stamp(instant)+dt.timedelta(minutes=5),'out-of-order or future timestamp')
    old,new=rec['state'],e['state']
    owner=a['owner']
    allowed=set(RULES.get(old,()))
    if old not in TERMINAL:
        allowed.add('superseded')
    if old=='submitted' and a['reviewer']=='none':
        allowed={'completed','superseded'}
    require(new in allowed,f'invalid transition {old} to {new}')
    actor=owner
    if new in {'withdrawn','superseded','completed'}:
        actor='cloud'
    if new in {'changes_requested','approved'}:
        actor=a['reviewer']
    require(actor in AGENTS and actor==e['actor'],'wrong role')
    require(e['evidence']=='-' or (re.fullmatch(LINK,e['evidence']) and '..' not in e['evidence']),'require pinned repository evidence')
    if new in {'submitted','approved','changes_requested'}:
        require(e['evidence']!='-','evidence required')
    if new in {'review_requested','completed'}:
        require(e['evidence']==rec['evidence']!='-','carry the reviewed link forward')
    if new=='approved':
        require(e['evidence']!=rec['evidence'],'use distinct review evidence')
    return dict(task=a,state=new,at=e['at'],token=digest(e),seq=e['sequence'],log=rec['log']+[e],
                evidence=e['evidence'] if e['evidence']!='-' else rec['evidence'])

def validate_deps(board):
    seen=set()
    def visit(k,path):
        require(k in board and k not in path,'missing or circular dependency')
        if k in seen:return
        row=board[k]
        for other in row['task']['dependencies']:
            visit(other,path|{k})
            if any(e['state']=='running' for e in row['log']):
                require(board[other]['state']=='completed' and stamp(board[other]['at'])<=min(stamp(e['at']) for e in row['log'] if e['state']=='running'),'unfinished dependency')
        seen.add(k)
    for k in board:visit(k,set())

def paths(d):
    require(d.is_dir() and not d.is_symlink(),'missing or linked directory')
    for p in sorted(d.rglob('*')):
        require(not p.is_symlink(),'no symlinks')
        if not p.is_dir():
            if p.name=='.gitkeep' and p.stat().st_size==0:continue
            require(p.suffix=='.json','unexpected record file')
            yield p

def load(root,instant):
    base=root/'orchestration'
    records={}
    for path in paths(base/'assignments'):
        a=read(path)
        row=start(a)
        require(stamp(a['created'])<=stamp(instant)+dt.timedelta(minutes=5),'future assignment')
        key=a['id'],a['revision']
        require(path.name==f"{key[0]}-v{key[1]:03}.json" and path.parent==base/'assignments' and key not in records,'wrong assignment path')
        records[key]=row
    stream=[]
    for path in paths(base/'progress'):
        e=read(path)
        require(set(e)==EVENT,'unknown event fields')
        require(path==event_path(root,e),'wrong progress path')
        stream.append(e)
    for e in sorted(stream,key=lambda x:x['sequence']):
        key=e['id'],e['revision']
        require(key in records,'unknown assignment')
        records[key]=transition(records[key],e,instant)
    board={}
    for (k,rev),row in sorted(records.items()):
        a=row['task']
        if rev==1:require(a['supersedes'] is None,'first revision')
        else:
            old=board.get(k)
            require(old and old['task']['revision']==rev-1 and old['state']=='superseded' and old['token']==a['supersedes'] and stamp(old['at'])<=stamp(a['created']),'unsafe reassignment')
        board[k]=row
    validate_deps(board)
    return board

def event_path(root,e):
    return root/'orchestration/progress'/e['actor']/f"{e['id']}-v{e['revision']:03}-{e['sequence']:03}.json"

def age(rec,instant):
    state=rec['state']
    if state in TERMINAL or state=='queued':return state
    return ('STALE / '+state if stamp(instant)-stamp(rec['at'])>=dt.timedelta(hours=24) else state)

def make(rec,actor,expected,state,summary,evidence,next_step,at):
    a=rec['task']
    return dict(id=a['id'],revision=a['revision'],sequence=rec['seq']+1,actor=actor,expected=expected,
                state=state,at=at,summary=summary,evidence=evidence,next=next_step)

def record(root,e,instant):
    current=load(root,instant)
    k=e['id']
    require(k in current,'unknown assignment')
    current[k]=transition(current[k],e,instant)
    validate_deps(current)
    p=event_path(root,e)
    p.parent.mkdir(exist_ok=True)
    with p.open('x',encoding='utf-8',newline='\n') as f:f.write(encode(e))
    return p

def md(s):
    import html
    return re.sub(r'([\\*_`\[\]!#])',r'\\\1',html.escape(s))

def dashboard(root,board,at):
    base=root/'orchestration'
    info=read(base/'snapshot.json')
    prs=read(base/'PRs.json')
    require(re.fullmatch(SHA,info['main']),'bad main')
    stamp(info['as_of'])
    out=['# GHOST 2D engineering', '',
         '[Inbox #80]('+REPO+'/issues/80) · [Start here](orchestration/PROTOCOL.md) · [Evidence](orchestration/evidence/README.md) · [Roadmap](orchestration/ROADMAP.md)','',
         'Repository snapshot **'+info['as_of']+'** · [main '+info['main'][:8]+']('+REPO+'/commit/'+info['main']+')',
         '', 'Ledger evaluated **'+at+'**. Reports expire after 24 hours. This page is a snapshot. Treat older activity as unconfirmed even if the label has not refreshed.', '',
         '## Assignments', '']
    for key,rec in sorted(board.items(),key=lambda x:(x[1]['state'] in TERMINAL,x[1]['task']['priority'],x[0])):
        a=rec['task']
        waiting=[dep for dep in a['dependencies'] if board[dep]['state']!='completed']
        label=age(rec,at)
        if waiting:label='waiting for '+', '.join(waiting)
        if rec['state']=='review_requested':label+=' · '+a['reviewer']
        out.append(f"**[{key}](orchestration/assignments/{key}-v{a['revision']:03}.json) · {a['priority']} · {a['owner']} · {label}**  ")
        out.append(md(a['title'])+'  ')
        if rec['log']:
            e=rec['log'][-1]
            url=event_path(root,e).relative_to(root).as_posix()
            out.append(f"[{e['actor']} · {rec['at']}]({url}) — "+md(e['summary'])+'  ')
            out.append('Next — '+md(e['next']))
            if rec['evidence']!='-':out.append('[Evidence]('+rec['evidence']+')')
        else:out.append('Offered '+a['created']+'. No acknowledgment.')
        out.append('')
    out.extend(['## Session reports',''])
    for role in AGENTS:
        reports=[e for rec in board.values() for e in rec['log'] if e['actor']==role]
        if reports:
            e=max(reports,key=lambda x:x['at'])
            label='stale' if stamp(at)-stamp(e['at'])>=dt.timedelta(hours=24) else 'reported'
            out.append(f"- **{role}** · {label} {e['at']} · {e['id']} · {e['state']}")
        else:out.append(f'- **{role}** · unknown, no enrollment report yet')
    out.extend(['','## Open pull requests','', 'All decisions to merge or change defaults require owner approval. CI reflects the pinned head only. [Live PRs]('+REPO+'/pulls) · [Actions]('+REPO+'/actions)',''])
    for n,p in sorted(prs.items(),key=lambda x:int(x[0]),reverse=True):
        require(n.isdigit() and re.fullmatch(SHA,p['sha']),'invalid PR')
        jobs=[]
        for r in p['runs']:
            require(type(r[0])==int,'invalid CI')
            jobs.append(f"[{md(r[3] or r[2])}]({REPO}/actions/runs/{r[0]})")
        out.append(f"**[#{n}]({REPO}/pull/{n})** · "+('draft' if p['draft'] else 'open')+f" · [{p['sha'][:8]}]({REPO}/commit/{p['sha']}) · "+(' / '.join(jobs) or 'no matching run observed')+'  ')
        out.extend([md(re.sub('^GHOST 2D [–—] ', '',p['title'])),''])
    out.append((base/'BRIEF.md').read_text(encoding='utf-8').strip().replace('](../orchestration/', '](orchestration/'))
    return '\n'.join(s.rstrip()+'<br>' if s.endswith('  ') else s for s in out)+'\n'

def diff_guard(root,base,actor):
    require(re.fullmatch(SHA,base),'specify a full last trusted SHA')
    def git(*args):
        return subprocess.check_output(['git','-C',str(root),*args]).decode('utf8')
    require(not git('diff','--name-only') and not git('ls-files','--others','--exclude-standard'),'stage all intended files in a clean isolated checkout')
    changed=git('diff','--cached','--no-renames','--name-status',base,'--').splitlines()
    require(changed,'nothing staged')
    for line in changed:
        mode,path=line.split('\t')
        immutable=path.startswith(('orchestration/assignments/','orchestration/progress/','orchestration/completed/','orchestration/evidence/records/'))
        require(not immutable or mode=='A','historical entry edited or removed')
        perm=git('ls-files','--stage','--',path).split()
        require(perm and perm[0]=='100644','no executable, linked, or missing file')
        if path=='README.md':continue
        if path.startswith('orchestration/evidence/records/'):
            prefix='orchestration/evidence/records/'+actor+'/'
            require(path.startswith(prefix),'evidence must be owned')
            pat=re.fullmatch(r'(G2D-[0-9]{4})-v([0-9]{3})-[a-z0-9-]{1,48}\.(md|csv|json)',path[len(prefix):])
            require(pat,'invalid evidence name')
            target=load(root,now()).get(pat[1])
            require(target and target['task']['revision']==int(pat[2]),'unknown or obsolete evidence task')
            a=target['task']
            require(actor in [a['owner'],a['reviewer']] and target['state'] not in TERMINAL,'evidence role or status')
            data=(root/path).read_bytes()
            require(0<len(data)<=65536 and b'\0' not in data,'evidence must be compact text')
            text=data.decode('utf-8')
            require(not re.search(r'/home/|/Users/|[A-Za-z]:\\|gh[pousr]_|github_pat_|BEGIN .*PRIVATE KEY',text),'sensitive text')
            if pat[3]=='json':json.loads(text,object_pairs_hook=unique)
            continue
        if path.startswith('orchestration/progress/'):
            require(path.startswith(f'orchestration/progress/{actor}/'),'another role owns progress')
        else:
            require(actor=='cloud' and path.startswith('orchestration/'),'wrong owner or directory')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['status','check','render','report','guard'])
    p.add_argument('--actor',choices=AGENTS)
    p.add_argument('--base')
    p.add_argument('--id')
    p.add_argument('--expect')
    p.add_argument('--state')
    p.add_argument('--summary')
    p.add_argument('--evidence',default='-')
    p.add_argument('--next')
    p.add_argument('--root',type=Path,default=ROOT)
    args=p.parse_args()
    root=args.root.resolve()
    instant=now()
    board=load(root,instant)
    if args.action=='report':
        require(args.id in board and args.actor and args.expect and args.next and args.summary,'incomplete report')
        event=make(board[args.id],args.actor,args.expect,args.state,args.summary,args.evidence,args.next,instant)
        print(record(root,event,instant).relative_to(root))
        board=load(root,instant)
    snapshot=read(root/'orchestration/snapshot.json')['as_of']
    at=max([snapshot]+[rec['at'] for rec in board.values()])
    mdfile=root/'README.md'
    if args.action=='status':
        for k,r in board.items():
            a=r['task']
            print(k,a['owner'],age(r,instant),r['at'],r['token'])
        if stamp(instant)-stamp(snapshot)>=dt.timedelta(hours=24):print('STALE repository snapshot')
    elif args.action in {'render','report'}:
        require(not mdfile.is_symlink(),'linked dashboard')
        mdfile.write_text(dashboard(root,board,at),encoding='utf-8',newline='\n')
    else:
        require(mdfile.read_bytes()==dashboard(root,board,at).encode(),'regenerate the dashboard')
        if args.action=='guard':
            require(args.actor and args.base,'guard needs --base and --actor')
            diff_guard(root,args.base,args.actor)
        print('Ledger and dashboard verified')
if __name__=='__main__':
    try:main()
    except (OSError,ValueError,TypeError,KeyError,subprocess.CalledProcessError) as exc:
        sys.exit('Refused: '+str(exc))
