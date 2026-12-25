"""UPD-071: the largest radomes with metal inside, solved with the fast multipole method (FMM), against the exact series.

    largest_radomes.py CHECKOUT

Runs ../large_radomes/round_radomes.py for diameters of 100 and 150 wavelengths, up to 27,000 unknowns, where Dense would need more memory than the
machine has. For the Windows runner: it brings mpmath, which GRIM doesn't need.
"""
import os
import subprocess
import sys

try:
    import mpmath
except ImportError:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--quiet', 'mpmath'], check=True)
script = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'large_radomes', 'round_radomes.py')
sys.exit(subprocess.run([sys.executable, '-W', 'ignore', '-u', script, os.path.abspath(sys.argv[1]), '100,150', 'metal']).returncode)
