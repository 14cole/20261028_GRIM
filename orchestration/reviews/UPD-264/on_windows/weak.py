from start import run
run(*[('fastener_exact.py', 'weak', f'only={k}', 'GHZ=10') for k in range(5)])
