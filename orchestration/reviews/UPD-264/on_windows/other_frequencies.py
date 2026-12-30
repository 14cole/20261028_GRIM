from start import run
run(*[('fastener_exact.py', kind, f'only={k}', f'GHZ={ghz}', 'check') for kind, k, ghz in (
    ('half', 1, 3), ('half', 2, 17), ('coated', 0, 3), ('coated', 1, 17), ('weak', 0, 3), ('weak', 1, 17))])
