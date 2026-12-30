from start import run
ONE = ('fastener_exact.py', 'air', 'DOME=.05', 'DEEP=.06', 'check', 'accept', 'both')
run((*ONE, 'EPS=1.05'), (*ONE, 'EPS=1.3'), ('fastener_exact.py', 'weak', 'only=5', 'check', 'accept', 'both'), ('fastener_exact.py', 'weak', 'only=6', 'check', 'accept', 'both'))
