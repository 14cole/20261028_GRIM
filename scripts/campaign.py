from live import *
def seq():
    fr=(1.01,1.,1.025)
    with tempfile.TemporaryDirectory() as folder:
        t=Path(folder)
        def rec(name,loc,cause,**args):
            q=probe(False,store=t/loc,cause=cause,fr=fr,where=1,**args)
            write(name,q)
            return q
        ctl=rec('intact','intact','rebuild')
        early=rec('interrupted','resume','abort')
        resumed=rec('resumed','resume','rebuild')
        hot=rec('hot','resume','none')
        assert early['saved']==[fr[0]] and 'interrupted' in early['error']
        assert resumed['seen']==[1,2] and hot['seen']==[]
        for q in (ctl,resumed,hot):assert q['fields']==ctl['fields'] and q['order']==ctl['order'] and q['saved']==list(fr)
        args=parameters(False,list(fr))
        cp=ck.FrequencyCheckpoints(t/'resume',ck.input_identity(args,settings(),'double',False),False)
        path=cp._path(fr[1])
        assert path.exists() and cp.available(fr[1])
        with path.open('r+b')as f:f.truncate(57)
        assert not cp.available(fr[1])
        regen=rec('regenerated','resume','rebuild')
        assert regen['seen']==[1] and regen['fields']==ctl['fields'] and regen['order']==ctl['order']
        assert not list(ck.missing_frequencies(args,t/'resume',settings(),'double',False))
        newargs=parameters(False,list(fr),41)
        assert list(ck.missing_frequencies(newargs,t/'resume',settings(),'double',False))==list(fr)
        print('identity change and regenerated state verified')
def desk():
    with tempfile.TemporaryDirectory() as folder:
        r=probe(True,fr=(1.01,1.,1.025),cause='rebuild',where=1,desktop=folder)
        write('partialstream',r)
        assert r['saved']==[1.01] and r['partial'] and r['seen']==[0,1] and 'Discard' in r['error']
        r=probe(False,fr=(1.01,1.),cause='rebuild',where=1,desktop=folder)
        write('deskmono',r)
        assert r['saved']==[1.01,1.] and r['fields']==r['snapshot']['fields'] and r['order']==r['snapshot']['order']
def probeone(name,cause,t):
    with tempfile.TemporaryDirectory()as folder:
        q=probe(name.startswith('bi'),desktop=folder,cause=cause,trigger=t)
        write(name,q)
if __name__=='__main__':
 if sys.argv[1]=='seq':seq()
 elif sys.argv[1]=='desk':desk()
 else:
    for x in sys.argv[1:]:
       name,cause,t=x.split(':')
       probeone(name,cause,int(t))
