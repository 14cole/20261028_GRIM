from start import run
run(*[('same_as_before.py', str(seed), '5') for seed in range(1, 5)], at_once=4)
