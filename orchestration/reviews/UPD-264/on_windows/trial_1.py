from start import run
ONE, LAYER = 'fastener_exact.py', ('DOME=.05', 'DEEP=.06')
run((ONE, 'air', *LAYER, 'EPS=1.05'), (ONE, 'air', *LAYER, 'EPS=1.3', 'accept'), (ONE, 'air', *LAYER, 'EPS=1', 'accept'), (ONE, 'weak', 'only=5,6', 'accept'), (ONE, 'weak', 'only=7,8', 'accept'))
