from start import run
ONE, LAYER = 'fastener_exact.py', ('DOME=.05', 'DEEP=.06')
run((ONE, 'half', 'only=0,1,2'), (ONE, 'half', 'only=3,4'), *[(ONE, 'weak', f'only={n}', 'check', 'accept') for n in (5, 6, 7, 8)], *[(ONE, 'air', *LAYER, f'EPS={e}', 'check', 'accept') for e in ('1.05', '1.3')])
