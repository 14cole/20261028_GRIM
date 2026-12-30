from start import run
run(*[('regions_exact.py', f'GHZ={ghz}', f'N={n}') for ghz, n in ((3, 0), (6.546, 0), (10.72, 0), (12, -20))], at_once=3)
