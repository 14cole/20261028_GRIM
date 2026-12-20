"""Use the same reference as the cached-coefficient study, under a separate output path."""
import sys
from pathlib import Path
from flux_ref import scene, execute, b, validate_options, linear_precision, reference
if __name__=="__main__":reference(sys.argv[1],Path(sys.argv[2]),"native")
