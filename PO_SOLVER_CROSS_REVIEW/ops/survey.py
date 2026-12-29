"""Time the tab's background survey and one-mode prototype. Solver code is untouched."""
from workflow_cases import *
from GRIM_Backend.po import workspace as ws
from GRIM_Backend.po.calculation import estimate_advice as ad, mesh_estimate as me
from contextlib import ExitStack
from unittest.mock import patch

def inspect(method,tag,source):
    costs={}
    def stage(who,func):
        orig=getattr(who,func)
        def sub(*a,**kw):
            start=time.process_time()
            try:return orig(*a,**kw)
            finally:
                key=func if func!='measured_speed' else f"trial-coated{kw['coated']}-bounces{kw['bounces']}"
                costs[key]=time.process_time()-start
        return patch.object(who,func,sub)
    with ExitStack() as stack:
        for name,fn in [(ws,'read_surface_blocks'),(ws,'for_the_view'),(ws.round_body,'find_round_body'),
                        (ad,'shape_of'),(ad,'tried_edges'),(ad,'measured_speed')]:
            stack.enter_context(stage(name,fn))
        start=time.process_time()
        obj=method(str(source))
        obj._thread.join()
        cpu=time.process_time()-start
    print(tag,cpu,costs,obj.speeds.keys(),obj.problem,flush=True)
    return obj,cpu
class CurrentModeOnly(MeshSurvey):
    def _try_looks(self):
        if self._stopped():return
        edges=ad.tried_edges(self._shape,self._stopped)
        s=ad.measured_speed(self._shape,coated=False,bounces=None,edges=edges,
                            cancel_check=self._stopped)
        self.speeds={(False,False):s}
        self._shape=None

def compare(a,b):
    assert a.blocks==b.blocks and a.open_parts==b.open_parts and a.good_to_ghz==b.good_to_ghz
    for u,v in zip(a.shown,b.shown):
        for i,j in zip(u,v):np.testing.assert_array_equal(i,j)
    for i,j in zip(a.round_body,b.round_body):np.testing.assert_array_equal(i,j)

if __name__=='__main__':
    ex=Path(me.__file__).parents[1]/'example'/'rocket.exo'
    assert ex.exists()
    initial=MeshSurvey(str(ex),held=True)
    initial._thread.join()
    assert not initial.problem
    e,_=ad.tried_edges(initial._shape)
    print('trial low steps',len(e.low.height),e.rungs.shape)
    before=[];after=[]
    for method in [MeshSurvey,CurrentModeOnly,CurrentModeOnly,MeshSurvey]:
        obj,t=inspect(method,method.__name__,ex)
        compare(initial,obj)
        (before if method is MeshSurvey else after).append(t)
    print('mean',np.mean(before),np.mean(after),'ratio',np.mean(before)/np.mean(after))
