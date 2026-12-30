from start import run
run(*[('fastener_exact.py', 'air', 'DOME=.05', 'DEEP=.06', 'EPS=' + eps, 'accept', 'both') for eps in ('1', '1.05', '1.3', '1.6')])
