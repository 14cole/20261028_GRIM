import json
# Equal amount + asymmetric bounds are distinguishable from an unconstrained search.
case=dict(components=[dict(file='A.csv',parts=20,min=10,max=30,units='volume_percent'),dict(file='B.csv',parts=80,min=0,max=100,units='volume_percent')],expect='Preserve first component [10,30]. Reject malformed modern units, never silently expand the region.',bad_unit='volume_percenx',expected_boolean="Reject string false or coerce to False. No switching axes.",eps=[1.5,[14.130277015756016,-4.692381780609005]],f=9.37,d=.085)
json.dump(case,open('cases/damaged.json','w'))
