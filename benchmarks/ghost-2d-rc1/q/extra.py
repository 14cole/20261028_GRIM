from harness import audit
for f in (1,2,3):
    for family in ('duet','mantle'):
        audit('wide',f'test_{family}_{f}')
