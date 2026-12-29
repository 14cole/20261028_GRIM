"""Recheck recipe survivors and search step sensitivity in broader tests."""
from t11extra import *
def check(group,index,which):
    *_,owner,attr,target=list(variants(group))[index]
    before=getattr(owner,attr)
    try:
        setattr(owner,attr,target)
        t=tests([which])[0]
        res=unittest.TestResult()
        res.failfast=True
        t.run(res)
        assert res.testsRun==1 and not res.skipped
        print(json.dumps(dict(group=group,index=index,test=which,killed=not res.wasSuccessful())),flush=True)
    finally:setattr(owner,attr,before)
if __name__=='__main__':
    if sys.argv[1]=='advisories':
        test='test_particle_shape.Recipes.test_advisories'
        assert run(tests([test])[0]).wasSuccessful()
        for idx in (20,21):check('mix',idx,test)
        sys.exit()
    if sys.argv[1]=='mix':
        name='test_particle_shape.Recipes.test_shape_changes_only_the_particle_rules'
        assert run(tests([name])[0]).wasSuccessful()
        for idx in (1,2,20,21):check('mix',idx,name)
    else:
        for item in sys.argv[1:]:
            check('search',int(item),'test_worst_case.Search.test_finds_at_least_what_a_dense_grid_shows')
