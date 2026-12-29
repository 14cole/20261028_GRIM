from t11_witness import *
resolvers=[
    ('core',6,'test_worst_case.Search.test_finds_at_least_what_a_dense_grid_shows'),
    *(('core',idx,'test_worst_case.Pages.test_impedance_shows_a_peak_between_the_cases') for idx in (23,24,32))]
if "grid" in sys.argv:resolvers=[("grid",8,"test_inverse_design.BlockKernel.test_every_objective_matches_design_by_design_scoring")]
for group,idx,test in resolvers:
    *_,owner,attr,target=catalogue(group)[idx]
    old=getattr(owner,attr)
    try:
        setattr(owner,attr,target)
        t=tests([test])[0]
        res=unittest.TestResult()
        res.failfast=True
        t.run(res)
        print(group,idx,test,res.wasSuccessful(),res.testsRun,len(res.skipped),flush=True)
        if not res.wasSuccessful():print((res.failures+res.errors)[0][-1][-220:],flush=True)
    finally:setattr(owner,attr,old)
