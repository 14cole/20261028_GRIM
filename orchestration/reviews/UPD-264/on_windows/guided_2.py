from start import run
run(*[('fastener_exact.py', 'guided', f'only={k}') for k in (2, 3)])
