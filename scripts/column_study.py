"""No command execution from case records. Use a fresh Python process."""
import sys,json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from cases import driver,cases,extra
from screen36 import hm,SAMPLE,rank,positions,census
from stripes import screen

class Done(BaseException):pass
def run(key,raw,out,ref):
    early=key not in extra
    def install(lib,rule,seed):
        hm.secrets=SimpleNamespace(randbits=lambda n:seed)
        def sample(oracle,ops,count,*,validation=False):
            if not validation:return SAMPLE(oracle,ops,count)
            state=rank(ops)
            SAMPLE(oracle,ops,count,validation=True)
            for t in ops:t._validate()
            state['hold']=ops[0].sample_rows.tolist()
            state['extra']=positions(state,ops[0].sample_rows).tolist()
            if early:
                prior=json.loads((raw/(key+'-list.json')).read_bytes())
                for k in ('hold','cal','winner','extra'):assert prior[k]==state[k]
            else:
                census(oracle,ops,state)
                (raw/(key+'-list.json')).write_text(json.dumps(state,separators=(',',':'))+'\n')
            obs={}
            idx=screen(oracle,ops,lambda q:None,state,obs,True)
            obs['nominated']=idx.tolist()
            (out/(key+'.json')).write_text(json.dumps(obs,separators=(',',':'))+'\n')
            if early:raise Done
        hm._sample=sample
        return []
    driver.install=install
    try:
        driver.run(cases[key],'stock','timed' if early else 'audit',key,ref,'36')
    except Done:
        assert early
        return
    assert not early
if __name__=='__main__':run(sys.argv[1],Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4])
