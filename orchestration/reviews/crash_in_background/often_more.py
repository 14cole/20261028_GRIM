"""often.py with six other seeds."""
import runpy
import sys
from pathlib import Path

sys.argv.append('911,912,913,914,915,916')
runpy.run_path(str(Path(__file__).resolve().parent / 'often.py'), run_name='__main__')
