from start import run
ONE = ('fastener_exact.py', 'air', 'DOME=.05', 'DEEP=.06', 'accept', 'both')
run((*ONE, 'EPS=1.05', 'N=-20'), (*ONE, 'EPS=1', 'N=-20'), (*ONE, 'EPS=1.05', 'N=-30'))
